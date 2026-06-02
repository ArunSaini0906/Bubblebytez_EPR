from datetime import date

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models import (
    Asset,
    BookInventory,
    Course,
    Enrollment,
    Expense,
    Homework,
    LeaveRequest,
    PaymentTransaction,
    Progress,
    ReportCard,
    School,
    StaffAttendance,
    StaffProfile,
    StaffSalary,
    StaffTask,
    Student,
    StudentFee,
    TransportRoute,
    User,
    UserRole,
)
from app.modules.ai.client import post_to_ai_service
from app.modules.nlp.service import classify_query, suggestions_for_role
from app.modules.tenant import resolve_school_id
from app.schemas.ai import AssistantRequest, AssistantResponse, CourseRecommendation, RecommendRequest, RecommendResponse


router = APIRouter(prefix="/ai", tags=["ai"])


def _authorize_target_user(db: Session, current_user: User, target_user_id: int) -> User:
    target = db.get(User, target_user_id)
    if not target:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Target user not found")
    if current_user.id == target_user_id:
        return target
    if current_user.role not in {UserRole.ADMIN.value, UserRole.TEACHER.value}:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Insufficient permissions")
    if target.school_id != current_user.school_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="School data is isolated by tenant")
    return target


def _local_recommendations(db: Session, user_id: int, school_id: int | None, limit: int) -> RecommendResponse:
    enrolled_ids = set(
        db.scalars(select(Enrollment.course_id).where(Enrollment.user_id == user_id, Enrollment.school_id == school_id)).all()
    )
    progress_rows = db.execute(
        select(Progress.course_id, Progress.completion).where(Progress.user_id == user_id, Progress.school_id == school_id)
    ).all()
    progress_map = {course_id: completion for course_id, completion in progress_rows}
    courses = list(db.scalars(select(Course).where(Course.school_id == school_id).order_by(Course.title)).all())

    scored: list[CourseRecommendation] = []
    for course in courses:
        if course.id in enrolled_ids and progress_map.get(course.id, 0) >= 90:
            continue
        score = 1.0
        reason = "Available course"
        if course.id in enrolled_ids:
            score = max(0.2, 1 - progress_map.get(course.id, 0) / 100)
            reason = "Continue improving completion"
        elif progress_map:
            score = 0.75
            reason = "Complements current learning path"
        scored.append(CourseRecommendation(course_id=course.id, title=course.title, score=round(score, 3), reason=reason))

    scored.sort(key=lambda item: item.score, reverse=True)
    return RecommendResponse(user_id=user_id, recommendations=scored[:limit])


def _percent_value(raw: str | None, fallback: float = 75.0) -> float:
    if not raw:
        return fallback
    try:
        return float(str(raw).replace("%", "").strip())
    except ValueError:
        return fallback


def _authorize_student_prediction(db: Session, current_user: User, student_id: int) -> Student:
    student = db.get(Student, student_id)
    if not student:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Student not found")
    if current_user.role == UserRole.SUPER_ADMIN.value:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Super admin cannot access student-level predictions")
    resolve_school_id(db, current_user, student.school_id)
    if current_user.role in {UserRole.ADMIN.value, UserRole.PRINCIPAL.value, UserRole.TEACHER.value}:
        return student
    if current_user.role == UserRole.STUDENT.value and student.user_id == current_user.id:
        return student
    if current_user.role == UserRole.PARENT.value and (student.parent_email or "").lower() == current_user.email.lower():
        return student
    raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Insufficient permissions")


@router.post("/recommend", response_model=RecommendResponse)
async def recommend_courses(
    payload: RecommendRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> RecommendResponse:
    target_user_id = payload.user_id or current_user.id
    target_user = _authorize_target_user(db, current_user, target_user_id)
    courses = [
        {"id": course.id, "title": course.title}
        for course in db.scalars(select(Course).where(Course.school_id == target_user.school_id).order_by(Course.title)).all()
    ]
    progress = [
        {"course_id": course_id, "completion": completion}
        for course_id, completion in db.execute(
            select(Progress.course_id, Progress.completion).where(Progress.user_id == target_user_id, Progress.school_id == target_user.school_id)
        ).all()
    ]
    ai_payload = {
        "user_id": target_user_id,
        "school_id": target_user.school_id,
        "limit": payload.limit,
        "courses": courses,
        "progress": progress,
    }
    ai_response = await post_to_ai_service("/recommend", ai_payload)
    if ai_response and "recommendations" in ai_response:
        return RecommendResponse.model_validate(ai_response)

    return _local_recommendations(db, target_user_id, target_user.school_id, payload.limit)


@router.get("/predict/student/{student_id}")
async def predict_student_risk(
    student_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict:
    student = _authorize_student_prediction(db, current_user, student_id)
    latest_card = db.scalar(
        select(ReportCard)
        .where(ReportCard.school_id == student.school_id, ReportCard.student_id == student.id)
        .order_by(ReportCard.generated_at.desc())
    )
    progress_avg = db.scalar(
        select(func.avg(Progress.completion)).where(Progress.school_id == student.school_id, Progress.user_id == student.user_id)
    ) or 72
    open_fee_count = db.scalar(
        select(func.count(StudentFee.id)).where(
            StudentFee.school_id == student.school_id,
            StudentFee.student_id == student.id,
            StudentFee.status.in_(["pending", "partial", "overdue"]),
        )
    ) or 0
    latest_fee = db.scalar(
        select(StudentFee)
        .where(StudentFee.school_id == student.school_id, StudentFee.student_id == student.id)
        .order_by(StudentFee.month.desc())
    )
    days_after_due = 0
    if latest_fee and latest_fee.status in {"pending", "partial", "overdue"} and latest_fee.month < date.today().strftime("%Y-%m"):
        days_after_due = 30
    previous_marks = float(latest_card.percentage) if latest_card else _percent_value(student.gpa, 70) * 10
    features = {
        "attendance": _percent_value(student.attendance),
        "homework_completion": float(progress_avg),
        "previous_marks": max(0, min(previous_marks, 100)),
        "participation": min(100, float(progress_avg) + 5),
        "test_scores": max(0, min(previous_marks, 100)),
        "days_after_due": days_after_due,
        "previous_delay_count": int(open_fee_count),
        "partial_payment_count": 1 if latest_fee and latest_fee.status == "partial" else 0,
        "parent_engagement": 82 if student.parent_email else 55,
    }
    ai_response = await post_to_ai_service("/predict/student-risk", features)
    if ai_response:
        return {"studentId": student.id, "schoolId": student.school_id, "features": features, "prediction": ai_response}
    attendance = features["attendance"]
    percentage = features["previous_marks"]
    risk = 0.6 if percentage < 50 else 0.3 if percentage < 65 else 0.15
    if attendance < 75:
        risk += 0.25
    return {
        "studentId": student.id,
        "schoolId": student.school_id,
        "features": features,
        "prediction": {
            "risk_score": min(round(risk, 4), 1.0),
            "risk_label": "high" if risk >= 0.65 else "medium" if risk >= 0.35 else "low",
            "components": {"fallback": True},
        },
    }


def _assistant_context(db: Session, current_user: User, payload: AssistantRequest) -> tuple[int | None, dict, list[str]]:
    role = current_user.role
    permissions: list[str] = []
    data: dict = {}
    if role == UserRole.SUPER_ADMIN.value:
        school_id = resolve_school_id(db, current_user, payload.school_id) if payload.school_id else None
        school_filter = [Student.school_id == school_id] if school_id else []
        user_filter = [User.school_id == school_id] if school_id else []
        finance_filter = [StudentFee.school_id == school_id] if school_id else []
        payment_filter = [PaymentTransaction.school_id == school_id] if school_id else []
        expense_filter = [Expense.school_id == school_id] if school_id else []
        asset_filter = [Asset.school_id == school_id] if school_id else []
        data.update(
            {
                "totalSchools": db.scalar(select(func.count()).select_from(School)) or 0,
                "students": db.scalar(select(func.count()).select_from(Student).where(*school_filter)) or 0,
                "teachers": db.scalar(select(func.count()).select_from(User).where(User.role == UserRole.TEACHER.value, *user_filter)) or 0,
                "staff": db.scalar(
                    select(func.count()).select_from(User).where(
                        User.role.in_(
                            [
                                UserRole.PRINCIPAL.value,
                                UserRole.MANAGEMENT.value,
                                UserRole.ACCOUNTANT.value,
                                UserRole.HR.value,
                                UserRole.STAFF.value,
                                UserRole.LIBRARIAN.value,
                                UserRole.TRANSPORT_MANAGER.value,
                                UserRole.BUS_OPERATOR.value,
                                UserRole.SECURITY_GUARD.value,
                            ]
                        ),
                        *user_filter,
                    )
                ) or 0,
                "transportVehicles": db.scalar(select(func.count()).select_from(TransportRoute).where(*( [TransportRoute.school_id == school_id] if school_id else [] ))) or 0,
                "collectedFees": float(
                    db.scalar(
                        select(func.coalesce(func.sum(PaymentTransaction.amount), 0)).where(
                            PaymentTransaction.status == "verified",
                            *payment_filter,
                        )
                    )
                    or 0
                ),
                "pendingDues": float(
                    db.scalar(
                        select(func.coalesce(func.sum(StudentFee.amount), 0)).where(
                            StudentFee.status.in_(["pending", "partial", "overdue"]),
                            *finance_filter,
                        )
                    )
                    or 0
                ),
                "operatingExpenses": float(
                    db.scalar(
                        select(func.coalesce(func.sum(Expense.amount), 0)).where(
                            Expense.deleted_at.is_(None),
                            Expense.status.in_(["approved", "paid"]),
                            *expense_filter,
                        )
                    )
                    or 0
                ),
                "assetCount": db.scalar(select(func.count()).select_from(Asset).where(*asset_filter)) or 0,
                "assetValue": float(
                    db.scalar(
                        select(func.coalesce(func.sum(Asset.current_value), 0)).where(
                            Asset.deleted_at.is_(None),
                            *asset_filter,
                        )
                    )
                    or 0
                ),
            }
        )
        permissions = ["platform_counts", "institute_lifecycle", "aggregate_finance", "aggregate_assets"]
        return school_id, data, permissions

    school_id = resolve_school_id(db, current_user, payload.school_id)
    if role == UserRole.TEACHER.value:
        weak_rows = db.execute(
            select(Student.full_name, ReportCard.percentage)
            .join(ReportCard, ReportCard.student_id == Student.id)
            .where(ReportCard.school_id == school_id, ReportCard.percentage < 50)
            .order_by(ReportCard.percentage)
            .limit(8)
        ).all()
        data.update(
            {
                "studentsInScope": db.scalar(select(func.count()).select_from(Student).where(Student.school_id == school_id)) or 0,
                "weakStudents": [{"name": name, "percentage": float(percentage)} for name, percentage in weak_rows],
            }
        )
        permissions = ["generate_homework", "generate_questions", "academic_support", "weak_student_detection"]
    elif role == UserRole.STUDENT.value:
        student = db.scalar(select(Student).where(Student.user_id == current_user.id, Student.school_id == school_id))
        cards = []
        if student:
            cards = [
                {"percentage": float(card.percentage), "grade": card.grade, "gpa": float(card.gpa)}
                for card in db.scalars(
                    select(ReportCard)
                    .where(ReportCard.student_id == student.id, ReportCard.published_at.is_not(None))
                    .order_by(ReportCard.generated_at.desc())
                    .limit(3)
                ).all()
            ]
        data.update({"studentId": student.id if student else None, "recentReportCards": cards})
        permissions = ["homework_help", "study_plan", "revision_guidance"]
    elif role == UserRole.PARENT.value:
        student = db.scalar(select(Student).where(Student.parent_email == current_user.email, Student.school_id == school_id))
        data.update(
            {
                "studentName": student.full_name if student else None,
                "attendance": student.attendance if student else None,
                "latestReport": None,
            }
        )
        if student:
            card = db.scalar(
                select(ReportCard)
                .where(ReportCard.student_id == student.id, ReportCard.published_at.is_not(None))
                .order_by(ReportCard.generated_at.desc())
            )
            if card:
                data["latestReport"] = {"percentage": float(card.percentage), "grade": card.grade, "gpa": float(card.gpa)}
        permissions = ["child_summary", "attendance_insights", "fee_reminders_without_amounts"]
    elif role == UserRole.ACCOUNTANT.value:
        paid, pending, overdue = db.execute(
            select(
                func.coalesce(func.sum(StudentFee.amount).filter(StudentFee.status == "paid"), 0),
                func.coalesce(func.sum(StudentFee.amount).filter(StudentFee.status == "pending"), 0),
                func.coalesce(func.sum(StudentFee.amount).filter(StudentFee.status == "overdue"), 0),
            ).where(StudentFee.school_id == school_id)
        ).one()
        payroll_total = db.scalar(
            select(func.coalesce(func.sum(StaffSalary.net_amount), 0)).where(StaffSalary.school_id == school_id)
        ) or 0
        data.update(
            {
                "paidFees": float(paid or 0),
                "pendingFees": float(pending or 0),
                "overdueFees": float(overdue or 0),
                "payrollTotal": float(payroll_total or 0),
            }
        )
        permissions = ["fee_collection", "payroll_summary", "finance_reports"]
    elif role == UserRole.HR.value:
        data.update(
            {
                "staff": db.scalar(select(func.count()).select_from(StaffProfile).where(StaffProfile.school_id == school_id)) or 0,
                "pendingLeaves": db.scalar(
                    select(func.count()).select_from(LeaveRequest).where(LeaveRequest.school_id == school_id, LeaveRequest.status == "pending")
                ) or 0,
                "presentToday": db.scalar(
                    select(func.count()).select_from(StaffAttendance).where(
                        StaffAttendance.school_id == school_id,
                        StaffAttendance.attendance_date == date.today(),
                        StaffAttendance.status == "present",
                    )
                ) or 0,
            }
        )
        permissions = ["staff_records", "leave_review", "attendance_summary"]
    elif role == UserRole.LIBRARIAN.value:
        titles, available = db.execute(
            select(func.count(BookInventory.id), func.coalesce(func.sum(BookInventory.available_copies), 0)).where(
                BookInventory.school_id == school_id
            )
        ).one()
        data.update({"titles": int(titles or 0), "availableCopies": int(available or 0)})
        permissions = ["inventory_summary", "issue_return_support", "catalog_search"]
    elif role in {UserRole.TRANSPORT_MANAGER.value, UserRole.BUS_OPERATOR.value}:
        route_count, total_capacity = db.execute(
            select(func.count(TransportRoute.id), func.coalesce(func.sum(TransportRoute.capacity), 0)).where(
                TransportRoute.school_id == school_id
            )
        ).one()
        data.update({"routes": int(route_count or 0), "totalCapacity": int(total_capacity or 0)})
        permissions = ["route_review", "pickup_support", "transport_safety"]
    elif role in {UserRole.STAFF.value, UserRole.SECURITY_GUARD.value}:
        own_staff = db.scalar(select(StaffProfile).where(StaffProfile.user_id == current_user.id, StaffProfile.school_id == school_id))
        task_filter = [StaffTask.school_id == school_id]
        if own_staff:
            task_filter.append(StaffTask.staff_id == own_staff.id)
        data.update(
            {
                "openTasks": db.scalar(
                    select(func.count()).select_from(StaffTask).where(*task_filter, StaffTask.status == "open")
                ) or 0,
                "role": role,
            }
        )
        permissions = ["task_support", "self_service", "operational_guidance"]
    elif role in {UserRole.ADMIN.value, UserRole.PRINCIPAL.value, UserRole.MANAGEMENT.value}:
        paid, pending, overdue = db.execute(
            select(
                func.coalesce(func.sum(StudentFee.amount).filter(StudentFee.status == "paid"), 0),
                func.coalesce(func.sum(StudentFee.amount).filter(StudentFee.status == "pending"), 0),
                func.coalesce(func.sum(StudentFee.amount).filter(StudentFee.status == "overdue"), 0),
            ).where(StudentFee.school_id == school_id)
        ).one()
        data.update(
            {
                "students": db.scalar(select(func.count()).select_from(Student).where(Student.school_id == school_id)) or 0,
                "staff": db.scalar(select(func.count()).select_from(StaffProfile).where(StaffProfile.school_id == school_id)) or 0,
                "transportVehicles": db.scalar(select(func.count()).select_from(TransportRoute).where(TransportRoute.school_id == school_id)) or 0,
                "homeworkItems": db.scalar(select(func.count()).select_from(Homework).where(Homework.school_id == school_id)) or 0,
                "paidFees": float(paid or 0),
                "pendingFees": float(pending or 0),
                "overdueFees": float(overdue or 0),
            }
        )
        permissions = ["attendance_analytics", "resource_optimization", "transport_optimization", "staff_workload"]
    else:
        data.update({"schoolId": school_id, "role": role})
        permissions = ["role_self_service"]
    return school_id, data, permissions


def _money_text(value: object) -> str:
    try:
        return f"Rs {float(value or 0):,.0f}"
    except (TypeError, ValueError):
        return "Rs 0"


def _fallback_assistant_reply(role: str, task: str | None, message: str, context: dict) -> tuple[str, list[str]]:
    normalized_task = (task or "").lower()
    if role == UserRole.TEACHER.value:
        if "question" in normalized_task or "paper" in message.lower():
            return (
                "Here is a balanced question-paper plan:\n"
                "- 10 MCQs for concept recall\n"
                "- 5 short answers for method clarity\n"
                "- 3 application problems for transfer\n"
                "- 1 higher-order prompt for reasoning\n"
                "Use the weak-student list only to plan remediation, not to disclose student comparisons.",
                ["Generate MCQs", "Create homework", "Review weak-student list"],
            )
        weak_students = context.get("weakStudents") or []
        return (
            "Academic snapshot:\n"
            f"- Students in scope: {context.get('studentsInScope', 0)}\n"
            f"- Watch-list students: {len(weak_students)}\n"
            "- Best next step: group the class by misconception, then assign a short remedial worksheet and a 10-minute exit check.",
            ["Generate homework", "Plan remedial class", "Create assignment"],
        )
    if role == UserRole.STUDENT.value:
        report_count = len(context.get("recentReportCards") or [])
        return (
            f"I can help you study safely from your own portal context. I found {report_count} recent published report cards, and I can turn your topic into a short explanation, examples, and a revision plan.",
            ["Explain topic", "Make study plan", "Practice questions"],
        )
    if role == UserRole.PARENT.value:
        child = context.get("studentName") or "your child"
        attendance = context.get("attendance") or "not recorded"
        return (
            f"I can help you follow {child}'s academics without exposing private school operations. Current attendance is {attendance}; ask me for attendance insight, result summary, or study guidance.",
            ["Attendance insight", "Study guidance", "Upcoming reminders"],
        )
    if role == UserRole.SUPER_ADMIN.value:
        return (
            "Platform snapshot:\n"
            f"- Institutes: {context.get('totalSchools', 0)}\n"
            f"- Students / teachers / staff: {context.get('students', 0)} / {context.get('teachers', 0)} / {context.get('staff', 0)}\n"
            f"- Aggregate collected fees: {_money_text(context.get('collectedFees'))}\n"
            f"- Pending dues: {_money_text(context.get('pendingDues'))}\n"
            f"- Assets: {context.get('assetCount', 0)} worth {_money_text(context.get('assetValue'))}\n"
            "Use institute-wise finance and asset charts to compare outliers before opening a single institute.",
            ["Compare institute finance", "Review asset value", "Inspect structure"],
        )
    if role == UserRole.ACCOUNTANT.value:
        return (
            "Finance worklist:\n"
            f"- Paid fees: {_money_text(context.get('paidFees'))}\n"
            f"- Pending fees: {_money_text(context.get('pendingFees'))}\n"
            f"- Overdue fees: {_money_text(context.get('overdueFees'))}\n"
            f"- Payroll total: {_money_text(context.get('payrollTotal'))}\n"
            "Prioritize overdue accounts first, then partial payments, then reconcile receipts against the ledger.",
            ["Open fee ledger", "Review payroll", "Check defaulter risk"],
        )
    if role == UserRole.HR.value:
        return (
            f"HR summary: {context.get('staff', 0)} staff records, {context.get('pendingLeaves', 0)} pending leave requests, and {context.get('presentToday', 0)} present today. I can help prioritize leave, attendance, or staff follow-up.",
            ["Review leave requests", "Open staff records", "Check performance reviews"],
        )
    if role == UserRole.LIBRARIAN.value:
        return (
            f"Library summary: {context.get('titles', 0)} titles with {context.get('availableCopies', 0)} available copies. I can help search inventory, plan issue/return actions, or flag low availability.",
            ["Open library inventory", "Check issue/return records", "Search books"],
        )
    if role in {UserRole.TRANSPORT_MANAGER.value, UserRole.BUS_OPERATOR.value}:
        return (
            f"Transport summary: {context.get('routes', 0)} routes with total capacity {context.get('totalCapacity', 0)}. I can help review occupancy, route assignments, or pickup safety checks.",
            ["Open transport routes", "Check bus assignments", "Review route optimization"],
        )
    if role == UserRole.SECURITY_GUARD.value:
        return (
            f"Security support is ready for gate and visitor workflows. You currently have {context.get('openTasks', 0)} open operational tasks in scope.",
            ["Open visitor log", "Review gate passes", "Check exit approvals"],
        )
    if role == UserRole.STAFF.value:
        return (
            f"Staff support is ready for your assigned work. You currently have {context.get('openTasks', 0)} open tasks in scope, and I can help summarize actions or prepare a report.",
            ["Open staff dashboard", "Review assigned tasks", "Check reports"],
        )
    if role in {UserRole.ADMIN.value, UserRole.PRINCIPAL.value, UserRole.MANAGEMENT.value}:
        return (
            "Institute operating snapshot:\n"
            f"- Students: {context.get('students', 0)}\n"
            f"- Staff profiles: {context.get('staff', 0)}\n"
            f"- Transport vehicles: {context.get('transportVehicles', 0)}\n"
            f"- Homework items: {context.get('homeworkItems', 0)}\n"
            f"- Pending / overdue fees: {_money_text(context.get('pendingFees'))} / {_money_text(context.get('overdueFees'))}\n"
            "Recommended focus: check class attendance outliers, review fee follow-ups, then verify transport occupancy before generating the report.",
            suggestions_for_role(role),
        )
    return (
        "I can help with role-safe ERP analytics and operational next steps for your institute.",
        suggestions_for_role(role),
    )


@router.post("/assistant", response_model=AssistantResponse)
async def role_aware_assistant(
    payload: AssistantRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> AssistantResponse:
    school_id, context, permissions = _assistant_context(db, current_user, payload)
    inferred_intent, entities = classify_query(payload.message)
    task = payload.task or inferred_intent
    context["entities"] = entities
    lower_message = payload.message.lower()
    blocked_terms = {"salary", "salaries", "salary slip", "employee bank", "liabilities"}
    if current_user.role == UserRole.SUPER_ADMIN.value and any(term in lower_message for term in blocked_terms):
        return AssistantResponse(
            role=current_user.role,
            intent="privacy_guard",
            reply="I cannot expose institute finance, payroll, liabilities, assets, or confidential operations to the platform super admin.",
            suggestions=["Review institute counts", "Manage subscription status", "Assign institute admin"],
            data={"schoolId": school_id},
            safety={"blocked": True, "reason": "super_admin_privacy_boundary"},
        )

    ai_response = await post_to_ai_service(
        "/assistant",
        {
            "role": current_user.role,
            "school_id": school_id,
            "message": payload.message,
            "task": task,
            "entities": entities,
            "context": context,
            "permissions": permissions,
        },
    )
    if ai_response and "reply" in ai_response:
        return AssistantResponse(
            role=current_user.role,
            intent=ai_response.get("intent") or task,
            reply=ai_response["reply"],
            suggestions=ai_response.get("suggestions") or suggestions_for_role(current_user.role),
            data=ai_response.get("data", context),
            safety=ai_response.get("safety", {"blocked": False}),
        )

    reply, suggestions = _fallback_assistant_reply(current_user.role, task, payload.message, context)
    return AssistantResponse(
        role=current_user.role,
        intent=task,
        reply=reply,
        suggestions=suggestions,
        data=context,
        safety={"blocked": False, "permissions": permissions},
    )
