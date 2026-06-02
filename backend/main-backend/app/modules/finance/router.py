import hashlib
import hmac
import os
from datetime import date, datetime, timezone
from decimal import Decimal
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from sqlalchemy import func, literal_column, select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_roles
from app.db.session import get_db
from app.models import Expense, Notification, PaymentTransaction, Scholarship, School, StaffProfile, StaffSalary, Student, StudentFee, User, UserRole
from app.modules.realtime.router import publish_realtime_event
from app.modules.tenant import resolve_school_id


router = APIRouter(prefix="/finance", tags=["finance"])
FINANCE_ROLES = (UserRole.ADMIN, UserRole.ACCOUNTANT, UserRole.PRINCIPAL, UserRole.MANAGEMENT)
FINANCE_MONITOR_ROLES = (UserRole.SUPER_ADMIN, *FINANCE_ROLES)


def _money(value: object) -> float:
    if value is None:
        return 0.0
    if isinstance(value, Decimal):
        return float(value)
    return float(value)


def _month_key(raw: date | datetime | str | None) -> str:
    if isinstance(raw, datetime):
        return raw.strftime("%Y-%m")
    if isinstance(raw, date):
        return raw.strftime("%Y-%m")
    return str(raw or "")[:7]


def _status_label(status_value: str | None, month: str | None = None) -> str:
    normalized = (status_value or "pending").lower()
    if normalized != "paid" and month and month < datetime.now(timezone.utc).strftime("%Y-%m"):
        return "Overdue"
    return {
        "paid": "Paid",
        "pending": "Pending",
        "partial": "Partial",
        "overdue": "Overdue",
    }.get(normalized, normalized.title())


def _fee_student(db: Session, fee: StudentFee) -> Student:
    student = db.get(Student, fee.student_id)
    if not student:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Student for fee record not found")
    return student


def _authorize_fee_access(db: Session, fee: StudentFee, current_user: User) -> Student:
    student = _fee_student(db, fee)
    if current_user.role in {role.value for role in FINANCE_ROLES}:
        resolve_school_id(db, current_user, fee.school_id)
        return student
    if current_user.role == UserRole.PARENT.value:
        if student.school_id != current_user.school_id or (student.parent_email or "").lower() != current_user.email.lower():
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Fee data is isolated by tenant and guardian")
        return student
    if current_user.role == UserRole.STUDENT.value:
        if student.school_id != current_user.school_id or student.user_id != current_user.id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Students can only access their own fee records")
        return student
    raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Insufficient permissions")


def _transaction_record(transaction: PaymentTransaction) -> dict:
    return {
        "id": transaction.id,
        "schoolId": transaction.school_id,
        "feeId": transaction.student_fee_id,
        "studentId": transaction.student_id,
        "gateway": transaction.gateway,
        "gatewayOrderId": transaction.gateway_order_id,
        "gatewayPaymentId": transaction.gateway_payment_id,
        "amount": _money(transaction.amount),
        "currency": transaction.currency,
        "status": transaction.status,
        "receiptNumber": transaction.receipt_number,
        "invoiceNumber": transaction.invoice_number,
        "createdAt": transaction.created_at.isoformat() if transaction.created_at else None,
        "verifiedAt": transaction.verified_at.isoformat() if transaction.verified_at else None,
        "receiptUrl": f"/finance/payments/{transaction.id}/receipt.pdf" if transaction.receipt_number else None,
    }


def _fee_record(db: Session, fee: StudentFee, student: Student | None = None) -> dict:
    student = student or _fee_student(db, fee)
    transactions = list(
        db.scalars(
            select(PaymentTransaction)
            .where(PaymentTransaction.school_id == fee.school_id, PaymentTransaction.student_fee_id == fee.id)
            .order_by(PaymentTransaction.created_at.desc())
        ).all()
    )
    paid_amount = sum(_money(transaction.amount) for transaction in transactions if transaction.status == "verified")
    return {
        "id": fee.id,
        "schoolId": fee.school_id,
        "studentId": fee.student_id,
        "studentName": student.full_name,
        "month": fee.month,
        "amount": _money(fee.amount),
        "paidAmount": round(paid_amount, 2),
        "balanceAmount": round(max(_money(fee.amount) - paid_amount, 0), 2),
        "status": _status_label(fee.status, fee.month),
        "rawStatus": fee.status,
        "paymentMode": fee.payment_mode,
        "paidAt": fee.paid_at.isoformat() if fee.paid_at else None,
        "invoiceUrl": f"/finance/fees/{fee.id}/invoice.pdf",
        "transactions": [_transaction_record(transaction) for transaction in transactions],
    }


def _gateway_secret() -> str | None:
    return os.getenv("PAYMENT_GATEWAY_SECRET") or os.getenv("RAZORPAY_KEY_SECRET")


def _expected_signature(order_id: str, payment_id: str, secret: str) -> str:
    return hmac.new(secret.encode("utf-8"), f"{order_id}|{payment_id}".encode("utf-8"), hashlib.sha256).hexdigest()


def _signature_valid(order_id: str, payment_id: str, signature: str | None) -> bool:
    secret = _gateway_secret()
    if not secret:
        return signature in {None, "", "demo"} or bool(payment_id)
    if not signature:
        return False
    return hmac.compare_digest(signature, _expected_signature(order_id, payment_id, secret))


def _pdf_response(lines: list[str], filename: str) -> Response:
    safe_lines = [line.replace("\\", "\\\\").replace("(", "[").replace(")", "]")[:110] for line in lines]
    text_ops = ["BT /F1 12 Tf 72 740 Td"]
    for index, line in enumerate(safe_lines):
        if index:
            text_ops.append("0 -18 Td")
        text_ops.append(f"({line}) Tj")
    text_ops.append("ET")
    stream = "\n".join(text_ops)
    pdf = (
        "%PDF-1.4\n"
        "1 0 obj << /Type /Catalog /Pages 2 0 R >> endobj\n"
        "2 0 obj << /Type /Pages /Kids [3 0 R] /Count 1 >> endobj\n"
        "3 0 obj << /Type /Page /Parent 2 0 R /Resources << /Font << /F1 4 0 R >> >> "
        "/MediaBox [0 0 612 792] /Contents 5 0 R >> endobj\n"
        "4 0 obj << /Type /Font /Subtype /Type1 /BaseFont /Helvetica >> endobj\n"
        f"5 0 obj << /Length {len(stream.encode('latin-1', errors='ignore'))} >> stream\n"
        f"{stream}\n"
        "endstream endobj\n"
        "trailer << /Root 1 0 R >>\n%%EOF"
    )
    return Response(
        content=pdf.encode("latin-1", errors="ignore"),
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


def _sync_fee_status_from_transactions(db: Session, fee: StudentFee) -> str:
    verified_total = db.scalar(
        select(func.coalesce(func.sum(PaymentTransaction.amount), 0)).where(
            PaymentTransaction.school_id == fee.school_id,
            PaymentTransaction.student_fee_id == fee.id,
            PaymentTransaction.status == "verified",
        )
    )
    paid_amount = _money(verified_total)
    if paid_amount >= _money(fee.amount):
        fee.status = "paid"
        fee.paid_at = datetime.now(timezone.utc)
    elif paid_amount > 0:
        fee.status = "partial"
        fee.paid_at = None
    elif fee.month < datetime.now(timezone.utc).strftime("%Y-%m"):
        fee.status = "overdue"
        fee.paid_at = None
    else:
        fee.status = "pending"
        fee.paid_at = None
    fee.payment_mode = "online" if paid_amount > 0 else fee.payment_mode
    student = _fee_student(db, fee)
    student.fees_status = _status_label(fee.status, fee.month)
    return fee.status


def _complete_transaction(
    db: Session,
    *,
    transaction: PaymentTransaction,
    gateway_payment_id: str,
    gateway_signature: str | None,
    raw_payload: dict,
    actor_user: User | None = None,
) -> PaymentTransaction:
    if not _signature_valid(transaction.gateway_order_id, gateway_payment_id, gateway_signature):
        transaction.status = "failed"
        transaction.raw_payload = raw_payload
        publish_realtime_event(
            db,
            school_id=transaction.school_id,
            event_type="payment.failed",
            channel="payments",
            payload={"transactionId": transaction.id, "feeId": transaction.student_fee_id},
            actor_user=actor_user,
        )
        return transaction

    transaction.status = "verified"
    transaction.gateway_payment_id = gateway_payment_id
    transaction.gateway_signature = gateway_signature
    transaction.verified_at = datetime.now(timezone.utc)
    transaction.raw_payload = raw_payload
    transaction.receipt_number = transaction.receipt_number or f"RCPT-{transaction.school_id}-{transaction.id:08d}"
    transaction.invoice_number = transaction.invoice_number or f"INV-{transaction.school_id}-{transaction.student_fee_id:08d}"
    transaction.receipt_pdf_path = f"/finance/payments/{transaction.id}/receipt.pdf"
    fee = db.get(StudentFee, transaction.student_fee_id)
    if not fee or fee.school_id != transaction.school_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Fee record not found for transaction")
    fee_status = _sync_fee_status_from_transactions(db, fee)
    student = _fee_student(db, fee)
    db.add(
        Notification(
            school_id=fee.school_id,
            audience_role=UserRole.PARENT.value,
            title=f"Fee payment {fee_status}",
            body=f"{student.full_name}'s {fee.month} fee status is now {_status_label(fee.status, fee.month)}.",
            delivery_status="queued",
        )
    )
    db.add(
        Notification(
            school_id=fee.school_id,
            audience_role=UserRole.STUDENT.value,
            title="Fee status updated",
            body=f"Your {fee.month} fee status is now {_status_label(fee.status, fee.month)}.",
            delivery_status="queued",
        )
    )
    publish_realtime_event(
        db,
        school_id=fee.school_id,
        event_type="fee.status_updated",
        channel="fee_status",
        payload={
            "fee": _fee_record(db, fee, student),
            "transaction": _transaction_record(transaction),
        },
        actor_user=actor_user,
    )
    publish_realtime_event(
        db,
        school_id=fee.school_id,
        event_type="dashboard.refresh_requested",
        channel="analytics",
        payload={"reason": "fee_payment_verified", "feeId": fee.id, "studentId": student.id},
        actor_user=actor_user,
    )
    return transaction


@router.get("/dashboard")
def finance_dashboard(
    school_id: int | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(*FINANCE_MONITOR_ROLES)),
) -> dict:
    scoped_school_id = resolve_school_id(db, current_user, school_id)
    total_revenue = db.scalar(
        select(func.coalesce(func.sum(PaymentTransaction.amount), 0)).where(
            PaymentTransaction.school_id == scoped_school_id,
            PaymentTransaction.status == "verified",
        )
    )
    verified_by_fee = (
        select(
            PaymentTransaction.student_fee_id.label("fee_id"),
            func.coalesce(func.sum(PaymentTransaction.amount), 0).label("paid_amount"),
        )
        .where(PaymentTransaction.school_id == scoped_school_id, PaymentTransaction.status == "verified")
        .group_by(PaymentTransaction.student_fee_id)
        .subquery()
    )
    pending_dues = db.scalar(
        select(func.coalesce(func.sum(StudentFee.amount - func.coalesce(verified_by_fee.c.paid_amount, 0)), 0))
        .join(verified_by_fee, verified_by_fee.c.fee_id == StudentFee.id, isouter=True)
        .where(
            StudentFee.school_id == scoped_school_id,
            StudentFee.status.in_(["pending", "partial", "overdue"]),
        )
    )
    salary_expenses = db.scalar(
        select(func.coalesce(func.sum(StaffSalary.net_amount), 0)).where(StaffSalary.school_id == scoped_school_id)
    )
    operating_expenses = db.scalar(
        select(func.coalesce(func.sum(Expense.amount), 0)).where(
            Expense.school_id == scoped_school_id,
            Expense.deleted_at.is_(None),
            Expense.status.in_(["approved", "paid"]),
        )
    )
    scholarships = db.scalar(
        select(func.coalesce(func.sum(Scholarship.amount), 0)).where(
            Scholarship.school_id == scoped_school_id,
            Scholarship.deleted_at.is_(None),
            Scholarship.status.in_(["approved", "awarded", "disbursed"]),
        )
    )
    return {
        "schoolId": scoped_school_id,
        "totalRevenue": round(_money(total_revenue), 2),
        "pendingDues": round(_money(pending_dues), 2),
        "salaryExpenses": round(_money(salary_expenses), 2),
        "operatingExpenses": round(_money(operating_expenses), 2),
        "scholarships": round(_money(scholarships), 2),
    }


@router.get("/analytics")
def finance_analytics(
    school_id: int | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(*FINANCE_MONITOR_ROLES)),
) -> dict:
    if current_user.role == UserRole.SUPER_ADMIN.value and school_id is None:
        scoped_school_id = db.scalar(select(School.id).order_by(School.name))
        if scoped_school_id is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No institutes found")
    else:
        scoped_school_id = resolve_school_id(db, current_user, school_id)
    transaction_month = func.to_char(PaymentTransaction.created_at, literal_column("'YYYY-MM'"))
    expense_month = func.to_char(Expense.expense_date, literal_column("'YYYY-MM'"))
    transaction_rows = db.execute(
        select(
            transaction_month,
            PaymentTransaction.status,
            func.coalesce(func.sum(PaymentTransaction.amount), 0),
            func.count(PaymentTransaction.id),
        )
        .where(PaymentTransaction.school_id == scoped_school_id)
        .group_by(transaction_month, PaymentTransaction.status)
        .order_by(transaction_month)
    ).all()
    fee_rows = db.execute(
        select(StudentFee.month, StudentFee.status, func.coalesce(func.sum(StudentFee.amount), 0), func.count(StudentFee.id))
        .where(StudentFee.school_id == scoped_school_id)
        .group_by(StudentFee.month, StudentFee.status)
        .order_by(StudentFee.month)
    ).all()
    expense_rows = db.execute(
        select(Expense.category, func.coalesce(func.sum(Expense.amount), 0), func.count(Expense.id))
        .where(Expense.school_id == scoped_school_id, Expense.deleted_at.is_(None))
        .group_by(Expense.category)
        .order_by(func.sum(Expense.amount).desc())
    ).all()
    expense_month_rows = db.execute(
        select(expense_month, func.coalesce(func.sum(Expense.amount), 0))
        .where(Expense.school_id == scoped_school_id, Expense.deleted_at.is_(None))
        .group_by(expense_month)
        .order_by(expense_month)
    ).all()
    scholarship_rows = db.execute(
        select(Scholarship.category, func.coalesce(func.sum(Scholarship.amount), 0), func.count(Scholarship.id))
        .where(Scholarship.school_id == scoped_school_id, Scholarship.deleted_at.is_(None))
        .group_by(Scholarship.category)
        .order_by(func.sum(Scholarship.amount).desc())
    ).all()
    payroll_rows = db.execute(
        select(StaffSalary.month, func.coalesce(func.sum(StaffSalary.net_amount), 0), func.count(StaffSalary.id))
        .where(StaffSalary.school_id == scoped_school_id)
        .group_by(StaffSalary.month)
        .order_by(StaffSalary.month)
    ).all()
    institute_finance: list[dict] = []
    if current_user.role == UserRole.SUPER_ADMIN.value:
        school_rows = db.execute(select(School.id, School.name, School.city).order_by(School.name)).all()
        collected_by_school = dict(
            db.execute(
                select(PaymentTransaction.school_id, func.coalesce(func.sum(PaymentTransaction.amount), 0))
                .where(PaymentTransaction.status == "verified")
                .group_by(PaymentTransaction.school_id)
            ).all()
        )
        pending_by_school = dict(
            db.execute(
                select(StudentFee.school_id, func.coalesce(func.sum(StudentFee.amount), 0))
                .where(StudentFee.status.in_(["pending", "partial", "overdue"]))
                .group_by(StudentFee.school_id)
            ).all()
        )
        expenses_by_school = dict(
            db.execute(
                select(Expense.school_id, func.coalesce(func.sum(Expense.amount), 0))
                .where(Expense.deleted_at.is_(None), Expense.status.in_(["approved", "paid"]))
                .group_by(Expense.school_id)
            ).all()
        )
        payroll_by_school = dict(
            db.execute(
                select(StaffSalary.school_id, func.coalesce(func.sum(StaffSalary.net_amount), 0))
                .group_by(StaffSalary.school_id)
            ).all()
        )
        scholarships_by_school = dict(
            db.execute(
                select(Scholarship.school_id, func.coalesce(func.sum(Scholarship.amount), 0))
                .where(Scholarship.deleted_at.is_(None), Scholarship.status.in_(["approved", "awarded", "disbursed"]))
                .group_by(Scholarship.school_id)
            ).all()
        )
        institute_finance = [
            {
                "schoolId": row_id,
                "school": name,
                "city": city,
                "collected": round(_money(collected_by_school.get(row_id)), 2),
                "pendingDues": round(_money(pending_by_school.get(row_id)), 2),
                "operatingExpenses": round(_money(expenses_by_school.get(row_id)), 2),
                "payroll": round(_money(payroll_by_school.get(row_id)), 2),
                "scholarships": round(_money(scholarships_by_school.get(row_id)), 2),
                "netCashFlow": round(
                    _money(collected_by_school.get(row_id))
                    - _money(expenses_by_school.get(row_id))
                    - _money(payroll_by_school.get(row_id))
                    - _money(scholarships_by_school.get(row_id)),
                    2,
                ),
            }
            for row_id, name, city in school_rows
        ]

    monthly: dict[str, dict] = {}
    for month, status_value, amount, _ in fee_rows:
        row = monthly.setdefault(month, {"month": month, "revenue": 0.0, "pendingDues": 0.0, "expenses": 0.0, "payroll": 0.0})
        if status_value == "paid":
            row["revenue"] += round(_money(amount), 2)
        elif status_value in {"pending", "partial", "overdue"}:
            row["pendingDues"] += round(_money(amount), 2)
    for month, amount in expense_month_rows:
        monthly.setdefault(month, {"month": month, "revenue": 0.0, "pendingDues": 0.0, "expenses": 0.0, "payroll": 0.0})["expenses"] += round(_money(amount), 2)
    for month, amount, _ in payroll_rows:
        monthly.setdefault(month, {"month": month, "revenue": 0.0, "pendingDues": 0.0, "expenses": 0.0, "payroll": 0.0})["payroll"] += round(_money(amount), 2)

    collected = sum(_money(amount) for _, status_value, amount, _ in transaction_rows if status_value == "verified")
    pending = sum(_money(amount) for _, status_value, amount, _ in fee_rows if status_value in {"pending", "partial", "overdue"})
    expenses = sum(_money(amount) for _, amount in expense_month_rows)
    payroll = sum(_money(amount) for _, amount, _ in payroll_rows)
    scholarships = sum(_money(amount) for _, amount, _ in scholarship_rows)

    return {
        "schoolId": scoped_school_id,
        "currency": "INR",
        "privacy": {
            "sensitivePaymentDataStored": False,
            "allowedFields": ["transaction id", "amount", "status", "method", "gateway reference", "invoice number"],
        },
        "totals": {
            "collected": round(collected, 2),
            "pendingDues": round(pending, 2),
            "operatingExpenses": round(expenses, 2),
            "payroll": round(payroll, 2),
            "scholarships": round(scholarships, 2),
            "netCashFlow": round(collected - expenses - payroll - scholarships, 2),
        },
        "monthlyCashFlow": list(monthly.values()),
        "expenseCategories": [
            {"category": category, "amount": round(_money(amount), 2), "count": int(count)}
            for category, amount, count in expense_rows
        ],
        "scholarshipAnalytics": [
            {"category": category, "amount": round(_money(amount), 2), "awards": int(count)}
            for category, amount, count in scholarship_rows
        ],
        "payrollSummaries": [
            {"month": month, "netAmount": round(_money(amount), 2), "employees": int(count)}
            for month, amount, count in payroll_rows
        ],
        "collectionTrend": [
            {"month": month, "status": status_value, "amount": round(_money(amount), 2), "transactions": int(count)}
            for month, status_value, amount, count in transaction_rows
        ],
        "instituteFinance": institute_finance,
    }


@router.get("/expenses")
def list_expenses(
    school_id: int | None = None,
    category: str | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(*FINANCE_ROLES)),
) -> list[dict]:
    scoped_school_id = resolve_school_id(db, current_user, school_id)
    query = (
        select(Expense)
        .where(Expense.school_id == scoped_school_id, Expense.deleted_at.is_(None))
        .order_by(Expense.expense_date.desc(), Expense.id.desc())
    )
    if category:
        query = query.where(Expense.category == category)
    return [
        {
            "id": expense.id,
            "schoolId": expense.school_id,
            "category": expense.category,
            "description": expense.description,
            "amount": _money(expense.amount),
            "status": expense.status,
            "vendorName": expense.vendor_name,
            "invoiceNumber": expense.invoice_number,
            "expenseDate": expense.expense_date.isoformat() if expense.expense_date else None,
            "createdAt": expense.created_at.isoformat() if expense.created_at else None,
        }
        for expense in db.scalars(query).all()
    ]


@router.post("/expenses", status_code=status.HTTP_201_CREATED)
def create_expense(
    payload: dict,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.ADMIN, UserRole.ACCOUNTANT, UserRole.PRINCIPAL)),
) -> dict:
    scoped_school_id = resolve_school_id(db, current_user, payload.get("school_id") or payload.get("schoolId"))
    expense_date = date.fromisoformat(payload.get("expenseDate") or payload.get("expense_date") or date.today().isoformat())
    expense = Expense(
        school_id=scoped_school_id,
        category=str(payload.get("category") or "Operations"),
        description=payload.get("description"),
        amount=_money(payload.get("amount")),
        status=str(payload.get("status") or "approved").lower(),
        vendor_name=payload.get("vendorName") or payload.get("vendor_name"),
        invoice_number=payload.get("invoiceNumber") or payload.get("invoice_number"),
        expense_date=expense_date,
        recorded_by_user_id=current_user.id,
        metadata_json={"source": "finance_expense_api"},
    )
    db.add(expense)
    db.flush()
    publish_realtime_event(
        db,
        school_id=scoped_school_id,
        event_type="finance.expense_created",
        channel="finance",
        payload={"expenseId": expense.id, "category": expense.category, "amount": _money(expense.amount)},
        actor_user=current_user,
    )
    db.commit()
    return {"id": expense.id, "schoolId": expense.school_id, "category": expense.category, "amount": _money(expense.amount)}


@router.get("/fees")
def list_student_fees(
    school_id: int | None = None,
    status_filter: str | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(*FINANCE_ROLES)),
) -> list[dict]:
    scoped_school_id = resolve_school_id(db, current_user, school_id)
    query = (
        select(StudentFee, Student.full_name)
        .join(Student, Student.id == StudentFee.student_id)
        .where(StudentFee.school_id == scoped_school_id)
        .order_by(StudentFee.month.desc(), Student.full_name)
    )
    if status_filter:
        query = query.where(StudentFee.status == status_filter.lower())
    rows = db.execute(query).all()
    records = []
    for fee, student_name in rows:
        record = _fee_record(db, fee)
        record["studentName"] = student_name
        records.append(record)
    return records


@router.post("/fees/{fee_id}/collect")
def collect_fee(
    fee_id: int,
    payload: dict,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(*FINANCE_ROLES)),
) -> dict:
    fee = db.get(StudentFee, fee_id)
    if not fee:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Fee record not found")
    resolve_school_id(db, current_user, fee.school_id)
    student = _fee_student(db, fee)
    amount = _money(payload.get("amount") or fee.amount)
    transaction = PaymentTransaction(
        school_id=fee.school_id,
        student_fee_id=fee.id,
        student_id=fee.student_id,
        initiated_by_user_id=current_user.id,
        gateway="offline",
        gateway_order_id=f"OFF-{fee.school_id}-{uuid4().hex[:16]}",
        gateway_payment_id=f"OFFLINE-{uuid4().hex[:12]}",
        amount=amount,
        currency=payload.get("currency") or "INR",
        status="verified",
        receipt_number=f"RCPT-{fee.school_id}-{uuid4().hex[:10].upper()}",
        invoice_number=f"INV-{fee.school_id}-{fee.id:08d}",
        raw_payload={"source": "manual_collect_fee", **payload},
        verified_at=datetime.now(timezone.utc),
    )
    db.add(transaction)
    db.flush()
    _sync_fee_status_from_transactions(db, fee)
    fee.payment_mode = payload.get("paymentMode") or payload.get("payment_mode") or "offline"
    publish_realtime_event(
        db,
        school_id=fee.school_id,
        event_type="fee.status_updated",
        channel="fee_status",
        payload={"fee": _fee_record(db, fee, student), "transaction": _transaction_record(transaction)},
        actor_user=current_user,
    )
    db.commit()
    db.refresh(fee)
    return _fee_record(db, fee, student)


@router.get("/my-fees")
def list_my_fees(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[dict]:
    if current_user.role == UserRole.PARENT.value:
        student = db.scalar(
            select(Student).where(Student.school_id == current_user.school_id, Student.parent_email == current_user.email)
        )
    elif current_user.role == UserRole.STUDENT.value:
        student = db.scalar(select(Student).where(Student.school_id == current_user.school_id, Student.user_id == current_user.id))
    else:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only parent and student portals can use this endpoint")
    if not student:
        return []
    fees = db.scalars(
        select(StudentFee)
        .where(StudentFee.school_id == student.school_id, StudentFee.student_id == student.id)
        .order_by(StudentFee.month.desc())
    ).all()
    return [_fee_record(db, fee, student) for fee in fees]


@router.post("/payments/initiate", status_code=status.HTTP_201_CREATED)
def initiate_payment(
    payload: dict,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict:
    fee_id = int(payload.get("feeId") or payload.get("fee_id"))
    fee = db.get(StudentFee, fee_id)
    if not fee:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Fee record not found")
    student = _authorize_fee_access(db, fee, current_user)
    if fee.status == "paid":
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Fee is already paid")
    amount = _money(payload.get("amount") or fee.amount)
    if amount <= 0 or amount > _money(fee.amount):
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Payment amount is invalid")
    gateway = (payload.get("gateway") or "demo").lower()
    order_id = f"{gateway.upper()}-{fee.school_id}-{uuid4().hex[:18]}"
    transaction = PaymentTransaction(
        school_id=fee.school_id,
        student_fee_id=fee.id,
        student_id=student.id,
        initiated_by_user_id=current_user.id,
        gateway=gateway,
        gateway_order_id=order_id,
        amount=amount,
        currency=payload.get("currency") or "INR",
        status="initiated",
        invoice_number=f"INV-{fee.school_id}-{fee.id:08d}",
        raw_payload={"source": "portal_payment_initiate", **payload},
    )
    db.add(transaction)
    db.flush()
    publish_realtime_event(
        db,
        school_id=fee.school_id,
        event_type="payment.initiated",
        channel="payments",
        payload={"fee": _fee_record(db, fee, student), "transaction": _transaction_record(transaction)},
        actor_user=current_user,
    )
    db.commit()
    db.refresh(transaction)
    return {
        "transaction": _transaction_record(transaction),
        "gatewayCheckout": {
            "provider": gateway,
            "orderId": transaction.gateway_order_id,
            "amount": _money(transaction.amount),
            "currency": transaction.currency,
            "demoPaymentId": f"pay_{transaction.id}_{uuid4().hex[:8]}",
            "signatureMode": "hmac-sha256" if _gateway_secret() else "demo",
        },
    }


@router.post("/payments/verify")
def verify_payment(
    payload: dict,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict:
    transaction_id = int(payload.get("transactionId") or payload.get("transaction_id"))
    transaction = db.get(PaymentTransaction, transaction_id)
    if not transaction:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Transaction not found")
    fee = db.get(StudentFee, transaction.student_fee_id)
    if not fee:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Fee record not found")
    student = _authorize_fee_access(db, fee, current_user)
    gateway_payment_id = payload.get("gatewayPaymentId") or payload.get("gateway_payment_id") or payload.get("paymentId")
    if not gateway_payment_id:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="gatewayPaymentId is required")
    gateway_signature = payload.get("gatewaySignature") or payload.get("gateway_signature") or payload.get("signature")
    _complete_transaction(
        db,
        transaction=transaction,
        gateway_payment_id=str(gateway_payment_id),
        gateway_signature=gateway_signature,
        raw_payload={"source": "portal_payment_verify", **payload},
        actor_user=current_user,
    )
    db.commit()
    db.refresh(transaction)
    db.refresh(fee)
    if transaction.status != "verified":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Payment verification failed")
    return {"fee": _fee_record(db, fee, student), "transaction": _transaction_record(transaction)}


@router.post("/payments/webhook")
async def payment_webhook(request: Request, db: Session = Depends(get_db)) -> dict:
    payload = await request.json()
    order_id = payload.get("gatewayOrderId") or payload.get("gateway_order_id") or payload.get("order_id")
    payment_id = payload.get("gatewayPaymentId") or payload.get("gateway_payment_id") or payload.get("payment_id")
    signature = request.headers.get("x-payment-signature") or payload.get("signature")
    if not order_id or not payment_id:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="order_id and payment_id are required")
    transaction = db.scalar(select(PaymentTransaction).where(PaymentTransaction.gateway_order_id == str(order_id)))
    if not transaction:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Transaction not found")
    _complete_transaction(
        db,
        transaction=transaction,
        gateway_payment_id=str(payment_id),
        gateway_signature=signature,
        raw_payload={"source": "gateway_webhook", **payload},
    )
    db.commit()
    return {"transactionId": transaction.id, "status": transaction.status}


@router.get("/payments")
def list_transactions(
    fee_id: int | None = None,
    school_id: int | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[dict]:
    if current_user.role in {role.value for role in FINANCE_ROLES}:
        scoped_school_id = resolve_school_id(db, current_user, school_id)
        query = select(PaymentTransaction).where(PaymentTransaction.school_id == scoped_school_id)
        if fee_id is not None:
            query = query.where(PaymentTransaction.student_fee_id == fee_id)
    elif current_user.role in {UserRole.PARENT.value, UserRole.STUDENT.value}:
        fees = list_my_fees(db, current_user)
        fee_ids = [fee["id"] for fee in fees]
        if not fee_ids:
            return []
        query = select(PaymentTransaction).where(PaymentTransaction.student_fee_id.in_(fee_ids))
        if fee_id is not None:
            query = query.where(PaymentTransaction.student_fee_id == fee_id)
    else:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Insufficient permissions")
    transactions = db.scalars(query.order_by(PaymentTransaction.created_at.desc())).all()
    return [_transaction_record(transaction) for transaction in transactions]


@router.get("/fees/{fee_id}/invoice.pdf")
def download_fee_invoice(
    fee_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Response:
    fee = db.get(StudentFee, fee_id)
    if not fee:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Fee record not found")
    student = _authorize_fee_access(db, fee, current_user)
    return _pdf_response(
        [
            "Bubblebytez ERP Fee Invoice",
            f"Invoice: INV-{fee.school_id}-{fee.id:08d}",
            f"Student: {student.full_name}",
            f"Month: {fee.month}",
            f"Amount: {_money(fee.amount):.2f}",
            f"Status: {_status_label(fee.status, fee.month)}",
            "Payment modes: online gateway, accountant collection, verified webhook",
        ],
        f"invoice-{fee.id}.pdf",
    )


@router.get("/payments/{transaction_id}/receipt.pdf")
def download_payment_receipt(
    transaction_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Response:
    transaction = db.get(PaymentTransaction, transaction_id)
    if not transaction:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Transaction not found")
    fee = db.get(StudentFee, transaction.student_fee_id)
    if not fee:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Fee record not found")
    student = _authorize_fee_access(db, fee, current_user)
    if transaction.status != "verified":
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Receipt is available after verification")
    return _pdf_response(
        [
            "Bubblebytez ERP Payment Receipt",
            f"Receipt: {transaction.receipt_number or 'Pending'}",
            f"Invoice: {transaction.invoice_number or f'INV-{fee.school_id}-{fee.id:08d}'}",
            f"Student: {student.full_name}",
            f"Month: {fee.month}",
            f"Paid Amount: {_money(transaction.amount):.2f} {transaction.currency}",
            f"Gateway: {transaction.gateway}",
            f"Payment Id: {transaction.gateway_payment_id or transaction.id}",
            f"Verified At: {transaction.verified_at.isoformat() if transaction.verified_at else ''}",
        ],
        f"receipt-{transaction.id}.pdf",
    )


@router.post("/payroll/generate", status_code=status.HTTP_201_CREATED)
def generate_monthly_payroll(
    payload: dict,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.ADMIN, UserRole.ACCOUNTANT)),
) -> dict:
    scoped_school_id = resolve_school_id(db, current_user, payload.get("school_id") or payload.get("schoolId"))
    month = payload.get("month") or datetime.now().strftime("%Y-%m")
    staff_members = db.scalars(
        select(StaffProfile).where(StaffProfile.school_id == scoped_school_id, StaffProfile.active.is_(True))
    ).all()
    generated = 0
    skipped = 0
    for staff in staff_members:
        existing = db.scalar(select(StaffSalary).where(StaffSalary.staff_id == staff.id, StaffSalary.month == month))
        if existing:
            skipped += 1
            continue
        gross = _money(staff.base_salary)
        deductions = round(gross * 0.02, 2)
        db.add(
            StaffSalary(
                staff_id=staff.id,
                school_id=scoped_school_id,
                month=month,
                gross_amount=gross,
                deductions=deductions,
                net_amount=round(gross - deductions, 2),
                status="generated",
            )
        )
        generated += 1
    db.commit()
    return {"schoolId": scoped_school_id, "month": month, "generated": generated, "skipped": skipped}


@router.get("/payroll")
def list_payroll(
    school_id: int | None = None,
    month: str | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(*FINANCE_ROLES)),
) -> list[dict]:
    scoped_school_id = resolve_school_id(db, current_user, school_id)
    query = (
        select(StaffSalary, StaffProfile, User.name)
        .join(StaffProfile, StaffProfile.id == StaffSalary.staff_id)
        .join(User, User.id == StaffProfile.user_id)
        .where(StaffSalary.school_id == scoped_school_id)
        .order_by(StaffSalary.month.desc(), User.name)
    )
    if month:
        query = query.where(StaffSalary.month == month)
    rows = db.execute(query).all()
    return [
        {
            "id": salary.id,
            "staffId": staff.id,
            "staffName": staff_name,
            "department": staff.department,
            "designation": staff.designation,
            "month": salary.month,
            "grossAmount": _money(salary.gross_amount),
            "deductions": _money(salary.deductions),
            "netAmount": _money(salary.net_amount),
            "status": salary.status,
        }
        for salary, staff, staff_name in rows
    ]


@router.get("/payslips/{salary_id}")
def export_payslip_pdf(
    salary_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(*FINANCE_ROLES)),
) -> Response:
    row = db.execute(
        select(StaffSalary, StaffProfile, User.name)
        .join(StaffProfile, StaffProfile.id == StaffSalary.staff_id)
        .join(User, User.id == StaffProfile.user_id)
        .where(StaffSalary.id == salary_id)
    ).first()
    if not row:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Payslip not found")
    salary, staff, staff_name = row
    resolve_school_id(db, current_user, salary.school_id)
    lines = [
        "Bubblebytez ERP Payslip",
        f"Employee: {staff_name}",
        f"Department: {staff.department}",
        f"Designation: {staff.designation}",
        f"Month: {salary.month}",
        f"Gross: {_money(salary.gross_amount):.2f}",
        f"Deductions: {_money(salary.deductions):.2f}",
        f"Net Pay: {_money(salary.net_amount):.2f}",
    ]
    text = "\\n".join(lines)
    pdf = (
        "%PDF-1.4\n"
        "1 0 obj << /Type /Catalog /Pages 2 0 R >> endobj\n"
        "2 0 obj << /Type /Pages /Kids [3 0 R] /Count 1 >> endobj\n"
        "3 0 obj << /Type /Page /Parent 2 0 R /Resources << /Font << /F1 4 0 R >> >> "
        "/MediaBox [0 0 612 792] /Contents 5 0 R >> endobj\n"
        "4 0 obj << /Type /Font /Subtype /Type1 /BaseFont /Helvetica >> endobj\n"
        f"5 0 obj << /Length {len(text) + 64} >> stream\n"
        "BT /F1 14 Tf 72 720 Td "
        f"({text.replace('(', '[').replace(')', ']')}) Tj ET\n"
        "endstream endobj\n"
        "trailer << /Root 1 0 R >>\n%%EOF"
    )
    return Response(
        content=pdf.encode("latin-1", errors="ignore"),
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="payslip-{salary_id}.pdf"'},
    )
