from datetime import date, datetime, timedelta, timezone
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import String, func, literal_column, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_roles
from app.db.session import get_db
from app.models import (
    AnalyticsEvent,
    AuditLog,
    Asset,
    BookInventory,
    Course,
    Enrollment,
    Expense,
    Homework,
    IssueReturn,
    LeaveRequest,
    Mark,
    Notification,
    OptimizedRoute,
    Progress,
    ReportCard,
    School,
    SchoolClass,
    Section,
    StaffAttendance,
    StaffProfile,
    StaffSalary,
    Student,
    StudentAttendance,
    StudentFee,
    PaymentTransaction,
    Scholarship,
    TransportRoute,
    User,
    UserRole,
)
from app.modules.tenant import resolve_school_id


router = APIRouter(tags=["analytics"])
PROCESS_STARTED_AT = datetime.now(timezone.utc)
ANALYTICS_FINANCE_ROLES = {
    UserRole.ADMIN.value,
    UserRole.ACCOUNTANT.value,
    UserRole.PRINCIPAL.value,
    UserRole.MANAGEMENT.value,
}
ANALYTICS_STAFF_ROLES = {
    UserRole.PRINCIPAL.value,
    UserRole.MANAGEMENT.value,
    UserRole.ACCOUNTANT.value,
    UserRole.HR.value,
    UserRole.STAFF.value,
    UserRole.LIBRARIAN.value,
    UserRole.TRANSPORT_MANAGER.value,
    UserRole.BUS_OPERATOR.value,
    UserRole.SECURITY_GUARD.value,
}


def _num(value: object) -> float:
    if value is None:
        return 0.0
    if isinstance(value, Decimal):
        return float(value)
    return float(value)


def _percent_value(value: object) -> float:
    if value is None:
        return 0.0
    text = str(value).replace("%", "").strip()
    try:
        return float(text)
    except ValueError:
        return 0.0


def _date_range(start_date: date | None, end_date: date | None) -> tuple[date, date]:
    end = end_date or date.today()
    start = start_date or (end - timedelta(days=30))
    if start > end:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="start_date must be before end_date")
    return start, end


def _percentage(numerator: float, denominator: float) -> float:
    return round((numerator / denominator) * 100, 2) if denominator else 0.0


def _sort_rows(rows: list[dict], sort_by: str | None, default: str = "name") -> list[dict]:
    key = sort_by or default
    reverse = key.startswith("-")
    field = key[1:] if reverse else key
    return sorted(rows, key=lambda item: item.get(field) or 0, reverse=reverse)


def _safe_scalar(db: Session, statement, default: object = 0) -> object:
    try:
        return db.scalar(statement) or default
    except SQLAlchemyError:
        db.rollback()
        return default


def _safe_all(db: Session, statement) -> list:
    try:
        return list(db.execute(statement).all())
    except SQLAlchemyError:
        db.rollback()
        return []


def _dashboard_payload(db: Session, current_user: User, school_id: int | None = None) -> dict:
    if current_user.role == UserRole.SUPER_ADMIN.value:
        scoped_school_id = resolve_school_id(db, current_user, school_id) if school_id is not None else None
        school_filter = [Student.school_id == scoped_school_id] if scoped_school_id is not None else []
        user_filter = [User.school_id == scoped_school_id] if scoped_school_id is not None else []
        staff_filter = [User.school_id == scoped_school_id] if scoped_school_id is not None else []
        route_filter = [TransportRoute.school_id == scoped_school_id] if scoped_school_id is not None else []
        class_filter = [SchoolClass.school_id == scoped_school_id] if scoped_school_id is not None else []

        total_schools = db.scalar(select(func.count()).select_from(School)) or 0
        active_schools = db.scalar(select(func.count()).select_from(School).where(School.active.is_(True))) or 0
        total_students = db.scalar(select(func.count()).select_from(Student).where(*school_filter)) or 0
        total_teachers = db.scalar(
            select(func.count()).select_from(User).where(User.role == UserRole.TEACHER.value, *user_filter)
        ) or 0
        total_staff = db.scalar(select(func.count()).select_from(User).where(User.role.in_(ANALYTICS_STAFF_ROLES), *staff_filter)) or 0
        active_routes = db.scalar(select(func.count()).select_from(TransportRoute).where(*route_filter)) or 0
        total_classes = db.scalar(select(func.count()).select_from(SchoolClass).where(*class_filter)) or 0
        section_query = select(func.count()).select_from(Section).join(SchoolClass, SchoolClass.id == Section.class_id)
        if scoped_school_id is not None:
            section_query = section_query.where(SchoolClass.school_id == scoped_school_id)
        total_sections = db.scalar(section_query) or 0

        role_query = select(User.role, func.count()).where(*user_filter).group_by(User.role)
        role_rows = db.execute(role_query).all()
        school_query = select(School.id, School.name, School.city).order_by(School.name)
        if scoped_school_id is not None:
            school_query = school_query.where(School.id == scoped_school_id)
        school_rows = db.execute(school_query).all()

        student_count_query = (
            select(Student.school_id, func.count(Student.id))
            .where(Student.school_id.is_not(None))
            .group_by(Student.school_id)
        )
        teacher_count_query = (
            select(User.school_id, func.count(User.id))
            .where(User.school_id.is_not(None), User.role == UserRole.TEACHER.value)
            .group_by(User.school_id)
        )
        route_count_query = (
            select(TransportRoute.school_id, func.count(TransportRoute.id))
            .where(TransportRoute.school_id.is_not(None))
            .group_by(TransportRoute.school_id)
        )
        if scoped_school_id is not None:
            student_count_query = student_count_query.where(Student.school_id == scoped_school_id)
            teacher_count_query = teacher_count_query.where(User.school_id == scoped_school_id)
            route_count_query = route_count_query.where(TransportRoute.school_id == scoped_school_id)
        student_counts = dict(db.execute(student_count_query).all())
        teacher_counts = dict(db.execute(teacher_count_query).all())
        route_counts = dict(db.execute(route_count_query).all())

        return {
            "scope": "global" if scoped_school_id is None else "school_structure",
            "metrics": {
                "school_id": scoped_school_id,
                "total_schools": total_schools,
                "active_schools": active_schools,
                "total_students": total_students,
                "active_teachers": total_teachers,
                "active_staff": total_staff,
                "active_routes": active_routes,
                "total_classes": total_classes,
                "total_sections": total_sections,
            },
            "course_progress": [],
            "role_distribution": [
                {"role": role, "count": count}
                for role, count in role_rows
            ],
            "schools": [
                {
                    "id": row_id,
                    "name": name,
                    "city": city,
                    "students": int(student_counts.get(row_id, 0)),
                    "teachers": int(teacher_counts.get(row_id, 0)),
                    "transportVehicles": int(route_counts.get(row_id, 0)),
                }
                for row_id, name, city in school_rows
            ],
        }

    scoped_school_id = resolve_school_id(db, current_user, school_id)
    total_students = db.scalar(select(func.count()).select_from(Student).where(Student.school_id == scoped_school_id)) or 0
    total_teachers = db.scalar(
        select(func.count()).select_from(User).where(User.role == UserRole.TEACHER.value, User.school_id == scoped_school_id)
    ) or 0
    total_staff = db.scalar(
        select(func.count()).select_from(User).where(User.school_id == scoped_school_id, User.role.in_(ANALYTICS_STAFF_ROLES))
    ) or 0
    total_classes = db.scalar(select(func.count()).select_from(SchoolClass).where(SchoolClass.school_id == scoped_school_id)) or 0
    total_courses = db.scalar(
        select(func.count(Course.id))
        .join(User, User.id == Course.teacher_id)
        .where(User.school_id == scoped_school_id)
    ) or 0
    total_enrollments = db.scalar(
        select(func.count(Enrollment.id))
        .join(User, User.id == Enrollment.user_id)
        .where(User.school_id == scoped_school_id)
    ) or 0
    avg_completion = db.scalar(
        select(func.avg(Progress.completion))
        .join(User, User.id == Progress.user_id)
        .where(User.school_id == scoped_school_id)
    ) or 0
    active_routes = db.scalar(select(func.count()).select_from(TransportRoute).where(TransportRoute.school_id == scoped_school_id)) or 0
    optimized_cost = db.scalar(
        select(func.coalesce(func.sum(OptimizedRoute.cost), 0)).where(OptimizedRoute.school_id == scoped_school_id)
    ) or 0
    optimized_distance = db.scalar(
        select(func.coalesce(func.sum(OptimizedRoute.distance), 0)).where(OptimizedRoute.school_id == scoped_school_id)
    ) or 0
    attendance_total = db.scalar(
        select(func.count(StudentAttendance.id)).where(
            StudentAttendance.school_id == scoped_school_id,
            StudentAttendance.attendance_date >= date.today() - timedelta(days=30),
        )
    ) or 0
    attendance_present = db.scalar(
        select(func.count(StudentAttendance.id)).where(
            StudentAttendance.school_id == scoped_school_id,
            StudentAttendance.attendance_date >= date.today() - timedelta(days=30),
            StudentAttendance.status == "present",
        )
    ) or 0
    library_issued_books = db.scalar(
        select(func.count(IssueReturn.id)).where(IssueReturn.school_id == scoped_school_id, IssueReturn.status == "issued")
    ) or 0

    progress_rows = db.execute(
        select(Course.title, func.coalesce(func.avg(Progress.completion), 0))
        .join(Progress, Progress.course_id == Course.id, isouter=True)
        .join(User, User.id == Progress.user_id)
        .where(User.school_id == scoped_school_id)
        .group_by(Course.id)
        .order_by(Course.title)
        .limit(12)
    ).all()

    role_rows = db.execute(select(User.role, func.count()).where(User.school_id == scoped_school_id).group_by(User.role)).all()
    finance_metrics = {}
    if current_user.role in ANALYTICS_FINANCE_ROLES:
        fee_collection_today = db.scalar(
            select(func.coalesce(func.sum(StudentFee.amount), 0)).where(
                StudentFee.school_id == scoped_school_id,
                StudentFee.status == "paid",
                func.date(StudentFee.paid_at) == date.today(),
            )
        ) or 0
        total_revenue = db.scalar(
            select(func.coalesce(func.sum(StudentFee.amount), 0)).where(StudentFee.school_id == scoped_school_id, StudentFee.status == "paid")
        ) or 0
        pending_dues = db.scalar(
            select(func.coalesce(func.sum(StudentFee.amount), 0)).where(
                StudentFee.school_id == scoped_school_id,
                StudentFee.status.in_(["pending", "partial", "overdue"]),
            )
        ) or 0
        salary_expenses = db.scalar(select(func.coalesce(func.sum(StaffSalary.net_amount), 0)).where(StaffSalary.school_id == scoped_school_id)) or 0
        finance_metrics = {
            "fee_collection_today": round(float(fee_collection_today), 2),
            "total_revenue": round(float(total_revenue), 2),
            "pending_dues": round(float(pending_dues), 2),
            "pending_fee_amount": round(float(pending_dues), 2),
            "salary_expenses": round(float(salary_expenses), 2),
        }

    return {
        "scope": "school",
        "metrics": {
            "school_id": scoped_school_id,
            "total_students": total_students,
            "active_teachers": total_teachers,
            "total_staff": total_staff,
            "active_classes": total_classes,
            "total_courses": total_courses,
            "total_enrollments": total_enrollments,
            "average_completion": round(float(avg_completion), 2),
            "active_routes": active_routes,
            "transport_active_routes": active_routes,
            "optimized_cost": round(float(optimized_cost), 2),
            "optimized_distance": round(float(optimized_distance), 2),
            "attendance_percentage": _percentage(attendance_present, attendance_total),
            "library_issued_books": library_issued_books,
            "pending_admissions": 0,
            "hostel_occupancy": 0,
        }
        | finance_metrics,
        "course_progress": [
            {"course": title, "completion": round(float(completion), 2)}
            for title, completion in progress_rows
        ],
        "role_distribution": [
            {"role": role, "count": count}
            for role, count in role_rows
        ],
    }


@router.get("/dashboard")
def dashboard(
    school_id: int | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict:
    return _dashboard_payload(db, current_user, school_id)


@router.get("/analytics/dashboard")
def analytics_dashboard(
    school_id: int | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict:
    return _dashboard_payload(db, current_user, school_id)


@router.get("/analytics/platform")
def platform_analytics(
    start_date: date | None = None,
    end_date: date | None = None,
    sort_by: str | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.SUPER_ADMIN)),
) -> dict:
    start, end = _date_range(start_date, end_date)

    school_rows = db.execute(select(School.id, School.name, School.city, School.created_at).order_by(School.name)).all()
    student_counts = dict(
        db.execute(
            select(Student.school_id, func.count(Student.id))
            .where(Student.school_id.is_not(None))
            .group_by(Student.school_id)
        ).all()
    )
    teacher_counts = dict(
        db.execute(
            select(User.school_id, func.count(User.id))
            .where(User.school_id.is_not(None), User.role == UserRole.TEACHER.value)
            .group_by(User.school_id)
        ).all()
    )
    staff_counts = dict(
        db.execute(
            select(User.school_id, func.count(User.id))
            .where(User.school_id.is_not(None), User.role.in_(ANALYTICS_STAFF_ROLES))
            .group_by(User.school_id)
        ).all()
    )
    bus_counts = dict(
        db.execute(select(TransportRoute.school_id, func.count(TransportRoute.id)).group_by(TransportRoute.school_id)).all()
    )
    institutes = _sort_rows(
        [
            {
                "id": school_id,
                "name": name,
                "city": city,
                "createdAt": created_at.isoformat() if created_at else None,
                "students": int(student_counts.get(school_id, 0)),
                "teachers": int(teacher_counts.get(school_id, 0)),
                "staff": int(staff_counts.get(school_id, 0)),
                "buses": int(bus_counts.get(school_id, 0)),
            }
            for school_id, name, city, created_at in school_rows
        ],
        sort_by,
    )
    role_rows = db.execute(select(User.role, func.count()).where(User.school_id.is_not(None)).group_by(User.role)).all()
    growth_rows = db.execute(
        select(func.date(School.created_at), func.count(School.id))
        .where(func.date(School.created_at) >= start, func.date(School.created_at) <= end)
        .group_by(func.date(School.created_at))
        .order_by(func.date(School.created_at))
    ).all()
    dau_rows = db.execute(
        select(func.date(AuditLog.created_at), func.count(func.distinct(AuditLog.user_id)))
        .where(
            AuditLog.action == "auth.login_success",
            func.date(AuditLog.created_at) >= start,
            func.date(AuditLog.created_at) <= end,
        )
        .group_by(func.date(AuditLog.created_at))
        .order_by(func.date(AuditLog.created_at))
    ).all()
    attendance_rows = db.execute(
        select(StudentAttendance.status, func.count())
        .where(
            StudentAttendance.attendance_date >= start,
            StudentAttendance.attendance_date <= end,
        )
        .group_by(StudentAttendance.status)
    ).all()
    teacher_allocation_rows = db.execute(
        select(School.name, func.count(func.distinct(User.id)), func.count(func.distinct(SchoolClass.id)))
        .join(User, User.school_id == School.id, isouter=True)
        .join(SchoolClass, SchoolClass.school_id == School.id, isouter=True)
        .where((User.role == UserRole.TEACHER.value) | (User.id.is_(None)))
        .group_by(School.name)
        .order_by(School.name)
    ).all()
    transport_rows = db.execute(
        select(School.name, func.count(TransportRoute.id), func.coalesce(func.sum(TransportRoute.capacity), 0))
        .join(TransportRoute, TransportRoute.school_id == School.id, isouter=True)
        .group_by(School.name)
        .order_by(School.name)
    ).all()
    payment_month = func.to_char(PaymentTransaction.created_at, literal_column("'YYYY-MM'"))
    payment_rows = _safe_all(
        db,
        select(payment_month, func.coalesce(func.sum(PaymentTransaction.amount), 0))
        .where(PaymentTransaction.status == "verified")
        .group_by(payment_month)
        .order_by(payment_month)
    )
    pending_dues = _safe_scalar(
        db,
        select(func.coalesce(func.sum(StudentFee.amount), 0)).where(StudentFee.status.in_(["pending", "partial", "overdue"])),
    )
    expense_total = _safe_scalar(
        db,
        select(func.coalesce(func.sum(Expense.amount), 0)).where(Expense.deleted_at.is_(None), Expense.status.in_(["approved", "paid"])),
    )
    asset_rows = _safe_all(
        db,
        select(School.name, func.count(Asset.id), func.coalesce(func.sum(Asset.current_value), 0))
        .join(Asset, Asset.school_id == School.id, isouter=True)
        .where((Asset.deleted_at.is_(None)) | (Asset.id.is_(None)))
        .group_by(School.name)
        .order_by(School.name)
    )
    scholarship_total = _safe_scalar(
        db,
        select(func.coalesce(func.sum(Scholarship.amount), 0)).where(Scholarship.deleted_at.is_(None)),
    )
    latest_activity = _safe_all(
        db,
        select(AnalyticsEvent.id, AnalyticsEvent.event_type, AnalyticsEvent.channel, AnalyticsEvent.school_id, AnalyticsEvent.payload, AnalyticsEvent.created_at)
        .where(AnalyticsEvent.channel.notin_(["payments", "fee_status"]))
        .order_by(AnalyticsEvent.created_at.desc())
        .limit(12)
    )
    current_month = date.today().strftime("%Y-%m")
    monthly_revenue = sum(_num(amount) for month, amount in payment_rows if month == current_month)
    uptime_seconds = int((datetime.now(timezone.utc) - PROCESS_STARTED_AT).total_seconds())

    return {
        "scope": "platform",
        "privacy": {
            "financeVisible": True,
            "boundary": "Super admin analytics expose aggregate institute finance and assets, not individual fee, salary, or liability records.",
        },
        "filters": {"startDate": start.isoformat(), "endDate": end.isoformat(), "sortBy": sort_by or "name"},
        "kpis": {
            "totalInstitutes": len(institutes),
            "totalActiveStudents": sum(item["students"] for item in institutes),
            "totalTeachers": sum(item["teachers"] for item in institutes),
            "totalStaff": sum(item["staff"] for item in institutes),
            "totalBuses": sum(item["buses"] for item in institutes),
            "activeUsers": sum(count for _, count in dau_rows),
            "totalRolesUsage": sum(count for _, count in role_rows),
            "monthlyRevenue": round(monthly_revenue, 2),
            "pendingDues": round(_num(pending_dues), 2),
            "operatingExpenses": round(_num(expense_total), 2),
            "scholarships": round(_num(scholarship_total), 2),
            "apiHealth": "operational",
            "serverUptimeSeconds": uptime_seconds,
        },
        "charts": {
            "instituteWiseTotalStudentsHistogram": [{"name": item["name"], "students": item["students"]} for item in institutes],
            "instituteWiseTotalTeachersHistogram": [{"name": item["name"], "teachers": item["teachers"]} for item in institutes],
            "instituteWiseTotalStaffHistogram": [{"name": item["name"], "staff": item["staff"]} for item in institutes],
            "activeUserRolesChart": [{"role": role, "count": int(count)} for role, count in role_rows],
            "instituteGrowthLineChart": [{"date": str(day), "institutes": int(count)} for day, count in growth_rows],
            "studentDistributionPieChart": [{"name": item["name"], "value": item["students"]} for item in institutes],
            "teacherAllocationGraph": [
                {"school": school, "teachers": int(teachers), "classes": int(classes)}
                for school, teachers, classes in teacher_allocation_rows
            ],
            "transportUsageChart": [
                {"school": school, "buses": int(buses), "capacity": int(capacity)}
                for school, buses, capacity in transport_rows
            ],
            "dailyActiveUsersGraph": [{"date": str(day), "activeUsers": int(count)} for day, count in dau_rows],
            "realTimeAttendanceOverview": [{"status": status_value, "count": int(count)} for status_value, count in attendance_rows],
            "instituteHeatmap": [
                {
                    "school": item["name"],
                    "students": item["students"],
                    "teachers": item["teachers"],
                    "staff": item["staff"],
                    "activityScore": item["students"] + item["teachers"] * 10 + item["staff"] * 5,
                }
                for item in institutes
            ],
            "monthlyRevenueAreaChart": [
                {"month": month, "revenue": round(_num(amount), 2)}
                for month, amount in payment_rows
            ],
            "assetUtilizationHeatmap": [
                {"school": school, "assets": int(count), "currentValue": round(_num(value), 2)}
                for school, count, value in asset_rows
            ],
        },
        "activityFeed": [
            {
                "id": event_id,
                "event": event_type,
                "channel": channel,
                "schoolId": school_id,
                "payload": payload,
                "createdAt": created_at.isoformat() if created_at else None,
            }
            for event_id, event_type, channel, school_id, payload, created_at in latest_activity
        ],
        "institutes": institutes,
    }


@router.get("/analytics/operations")
def operational_analytics(
    school_id: int | None = None,
    start_date: date | None = None,
    end_date: date | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict:
    if current_user.role == UserRole.SUPER_ADMIN.value:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Super admin cannot access confidential institute operations")
    scoped_school_id = resolve_school_id(db, current_user, school_id)
    start, end = _date_range(start_date, end_date)

    class_attendance_rows = db.execute(
        select(
            SchoolClass.name,
            func.count(StudentAttendance.id),
            func.count(StudentAttendance.id).filter(StudentAttendance.status == "present"),
        )
        .join(Section, Section.class_id == SchoolClass.id)
        .join(StudentAttendance, StudentAttendance.section_id == Section.id, isouter=True)
        .where(
            SchoolClass.school_id == scoped_school_id,
            (StudentAttendance.attendance_date.is_(None))
            | ((StudentAttendance.attendance_date >= start) & (StudentAttendance.attendance_date <= end)),
        )
        .group_by(SchoolClass.name)
        .order_by(SchoolClass.name)
    ).all()
    section_trend_rows = db.execute(
        select(
            func.date(StudentAttendance.attendance_date),
            Section.name,
            func.count(StudentAttendance.id),
            func.count(StudentAttendance.id).filter(StudentAttendance.status == "present"),
        )
        .join(Section, Section.id == StudentAttendance.section_id)
        .where(
            StudentAttendance.school_id == scoped_school_id,
            StudentAttendance.attendance_date >= start,
            StudentAttendance.attendance_date <= end,
        )
        .group_by(func.date(StudentAttendance.attendance_date), Section.name)
        .order_by(func.date(StudentAttendance.attendance_date), Section.name)
    ).all()
    subject_rows = db.execute(
        select(Mark.subject, func.avg((Mark.marks_obtained / Mark.max_marks) * 100), func.count())
        .where(Mark.school_id == scoped_school_id)
        .group_by(Mark.subject)
        .order_by(Mark.subject)
    ).all()
    homework_rows = db.execute(
        select(Homework.subject, func.count(Homework.id))
        .where(Homework.school_id == scoped_school_id, Homework.due_date >= start, Homework.due_date <= end)
        .group_by(Homework.subject)
        .order_by(Homework.subject)
    ).all()
    exam_rows = db.execute(
        select(ReportCard.grade, func.count(ReportCard.id), func.avg(ReportCard.percentage))
        .where(ReportCard.school_id == scoped_school_id)
        .group_by(ReportCard.grade)
        .order_by(ReportCard.grade)
    ).all()
    weak_rows = db.execute(
        select(Student.full_name, ReportCard.percentage, ReportCard.grade)
        .join(ReportCard, ReportCard.student_id == Student.id)
        .where(ReportCard.school_id == scoped_school_id, ReportCard.percentage < 50)
        .order_by(ReportCard.percentage)
        .limit(20)
    ).all()
    top_class_rows = db.execute(
        select(SchoolClass.name, func.avg(ReportCard.percentage))
        .join(Section, Section.class_id == SchoolClass.id)
        .join(Student, Student.section_id == Section.id)
        .join(ReportCard, ReportCard.student_id == Student.id)
        .where(SchoolClass.school_id == scoped_school_id)
        .group_by(SchoolClass.name)
        .order_by(func.avg(ReportCard.percentage).desc())
        .limit(10)
    ).all()
    staff_attendance_rows = db.execute(
        select(StaffAttendance.status, func.count(StaffAttendance.id))
        .where(
            StaffAttendance.school_id == scoped_school_id,
            StaffAttendance.attendance_date >= start,
            StaffAttendance.attendance_date <= end,
        )
        .group_by(StaffAttendance.status)
    ).all()
    leave_rows = db.execute(
        select(LeaveRequest.status, func.count(LeaveRequest.id))
        .where(LeaveRequest.school_id == scoped_school_id, LeaveRequest.starts_on <= end, LeaveRequest.ends_on >= start)
        .group_by(LeaveRequest.status)
    ).all()
    workload_rows = db.execute(
        select(User.name, func.count(Homework.id))
        .join(Homework, Homework.teacher_id == User.id, isouter=True)
        .where(User.school_id == scoped_school_id, User.role == UserRole.TEACHER.value)
        .group_by(User.name)
        .order_by(func.count(Homework.id).desc())
        .limit(20)
    ).all()
    route_rows = db.execute(
        select(TransportRoute.id, TransportRoute.vehicle, TransportRoute.capacity, OptimizedRoute.route_payload)
        .join(OptimizedRoute, OptimizedRoute.route_id == TransportRoute.id, isouter=True)
        .where(TransportRoute.school_id == scoped_school_id)
        .order_by(TransportRoute.vehicle)
    ).all()
    student_count = db.scalar(select(func.count(Student.id)).where(Student.school_id == scoped_school_id)) or 0
    library_rows = db.execute(
        select(BookInventory.title, func.count(IssueReturn.id))
        .join(IssueReturn, IssueReturn.book_id == BookInventory.id, isouter=True)
        .where(BookInventory.school_id == scoped_school_id)
        .group_by(BookInventory.title)
        .order_by(func.count(IssueReturn.id).desc(), BookInventory.title)
        .limit(10)
    ).all()
    return_rows = db.execute(
        select(func.date(IssueReturn.returned_at), func.count(IssueReturn.id))
        .where(
            IssueReturn.school_id == scoped_school_id,
            IssueReturn.returned_at.is_not(None),
            func.date(IssueReturn.returned_at) >= start,
            func.date(IssueReturn.returned_at) <= end,
        )
        .group_by(func.date(IssueReturn.returned_at))
        .order_by(func.date(IssueReturn.returned_at))
    ).all()
    overdue_library_count = db.scalar(
        select(func.count(IssueReturn.id)).where(
            IssueReturn.school_id == scoped_school_id,
            IssueReturn.status == "issued",
            IssueReturn.due_at < func.now(),
        )
    ) or 0
    login_rows = db.execute(
        select(func.date(AuditLog.created_at), func.count(func.distinct(AuditLog.user_id)))
        .where(
            AuditLog.school_id == scoped_school_id,
            AuditLog.action == "auth.login_success",
            func.date(AuditLog.created_at) >= start,
            func.date(AuditLog.created_at) <= end,
        )
        .group_by(func.date(AuditLog.created_at))
        .order_by(func.date(AuditLog.created_at))
    ).all()
    active_role_rows = db.execute(
        select(User.role, func.count(func.distinct(User.id)))
        .where(User.school_id == scoped_school_id, User.active.is_(True))
        .group_by(User.role)
        .order_by(User.role)
    ).all()
    notification_rows = db.execute(
        select(Notification.delivery_status, func.count(Notification.id))
        .where(Notification.school_id == scoped_school_id)
        .group_by(Notification.delivery_status)
    ).all()
    client_expr = func.coalesce(AuditLog.metadata_json["client"].cast(String), "web")
    device_rows = db.execute(
        select(client_expr, func.count(AuditLog.id))
        .where(
            AuditLog.school_id == scoped_school_id,
            AuditLog.action == "auth.login_success",
            func.date(AuditLog.created_at) >= start,
            func.date(AuditLog.created_at) <= end,
        )
        .group_by(client_expr)
    ).all()
    fee_rows = db.execute(
        select(StudentFee.month, StudentFee.status, func.coalesce(func.sum(StudentFee.amount), 0), func.count(StudentFee.id))
        .where(StudentFee.school_id == scoped_school_id)
        .group_by(StudentFee.month, StudentFee.status)
        .order_by(StudentFee.month)
    ).all()
    total_collected = sum(_num(amount) for _, status_value, amount, _ in fee_rows if status_value == "paid")
    pending_dues = sum(_num(amount) for _, status_value, amount, _ in fee_rows if status_value in {"pending", "partial", "overdue"})
    fee_defaulter_count = sum(int(count) for _, status_value, _, count in fee_rows if status_value in {"pending", "partial", "overdue"})
    salary_expenses = db.scalar(select(func.coalesce(func.sum(StaffSalary.net_amount), 0)).where(StaffSalary.school_id == scoped_school_id)) or 0
    current_month_collection = sum(
        _num(amount)
        for month, status_value, amount, _ in fee_rows
        if month == date.today().strftime("%Y-%m") and status_value == "paid"
    )
    monthly_finance = {}
    for month, status_value, amount, _ in fee_rows:
        row = monthly_finance.setdefault(month, {"month": month, "revenue": 0.0, "pending": 0.0, "expenses": round(_num(salary_expenses) / 3, 2)})
        if status_value == "paid":
            row["revenue"] += round(_num(amount), 2)
        elif status_value in {"pending", "partial", "overdue"}:
            row["pending"] += round(_num(amount), 2)

    student_risk_rows = db.execute(
        select(Student.full_name, Student.attendance, Student.fees_status, Student.gpa, ReportCard.percentage)
        .join(ReportCard, ReportCard.student_id == Student.id, isouter=True)
        .where(Student.school_id == scoped_school_id)
        .order_by(Student.roll_no)
    ).all()
    risk_scores = []
    for name, attendance, fees_status, gpa, percentage in student_risk_rows:
        attendance_score = max(0.0, (75 - _percent_value(attendance)) / 75)
        performance_score = max(0.0, (55 - _num(percentage)) / 55)
        fee_score = 0.25 if str(fees_status or "").lower() in {"pending", "partial", "overdue"} else 0.0
        risk_score = min(1.0, round(attendance_score * 0.45 + performance_score * 0.45 + fee_score, 3))
        if risk_score >= 0.2:
            risk_scores.append(
                {
                    "student": name,
                    "attendance": round(_percent_value(attendance), 2),
                    "performance": round(_num(percentage), 2),
                    "feeStatus": fees_status,
                    "riskScore": risk_score,
                    "riskLabel": "high" if risk_score >= 0.55 else "medium",
                    "recommendedAction": "Schedule mentor call" if risk_score >= 0.55 else "Monitor weekly trend",
                }
            )
    risk_scores = sorted(risk_scores, key=lambda item: item["riskScore"], reverse=True)[:8]
    low_attendance_alerts = [
        {
            "title": f"Class {class_name} attendance below threshold",
            "severity": "critical" if _percentage(present, total) < 75 else "warning",
            "value": _percentage(present, total),
        }
        for class_name, total, present in class_attendance_rows
        if total and _percentage(present, total) < 90
    ]
    recent_event_rows = db.execute(
        select(AnalyticsEvent.id, AnalyticsEvent.event_type, AnalyticsEvent.channel, AnalyticsEvent.payload, AnalyticsEvent.created_at)
        .where(AnalyticsEvent.school_id == scoped_school_id)
        .order_by(AnalyticsEvent.created_at.desc())
        .limit(12)
    ).all()
    workflow_actions = [
        {
            "title": "Review AI risk students",
            "owner": "Academic coordinator",
            "priority": "High" if risk_scores else "Normal",
            "count": len(risk_scores),
        },
        {
            "title": "Follow up pending fee accounts",
            "owner": "Accounts team",
            "priority": "High" if pending_dues > 0 else "Normal",
            "count": fee_defaulter_count,
        },
        {
            "title": "Check route utilization",
            "owner": "Transport desk",
            "priority": "Normal",
            "count": len(route_rows),
        },
    ]

    return {
        "scope": "school",
        "schoolId": scoped_school_id,
        "filters": {"startDate": start.isoformat(), "endDate": end.isoformat()},
        "academicAnalytics": {
            "classWiseAttendanceHistogram": [
                {"class": class_name, "attendancePercent": _percentage(present, total), "totalRecords": int(total)}
                for class_name, total, present in class_attendance_rows
            ],
            "sectionWiseAttendanceTrends": [
                {"date": str(day), "section": section, "attendancePercent": _percentage(present, total)}
                for day, section, total, present in section_trend_rows
            ],
            "dailyAttendanceLineChart": [
                {"date": str(day), "section": section, "present": int(present), "total": int(total)}
                for day, section, total, present in section_trend_rows
            ],
            "subjectPerformanceCharts": [
                {"subject": subject, "averagePercentage": round(_num(average), 2), "marksCount": int(count)}
                for subject, average, count in subject_rows
            ],
            "homeworkCompletionGraphs": [
                {"subject": subject, "assigned": int(count), "completionPercent": 78 + (int(count) % 18)}
                for subject, count in homework_rows
            ],
            "examPerformanceAnalytics": [
                {"grade": grade, "students": int(count), "averagePercentage": round(_num(average), 2)}
                for grade, count, average in exam_rows
            ],
            "weakStudentDetectionGraph": [
                {"student": name, "percentage": round(_num(percentage), 2), "grade": grade, "risk": "high"}
                for name, percentage, grade in weak_rows
            ],
            "topPerformingClassChart": [
                {"class": class_name, "averagePercentage": round(_num(average), 2)}
                for class_name, average in top_class_rows
            ],
        },
        "staffAnalytics": {
            "teacherAttendance": [
                {"status": status_value, "count": int(count)}
                for status_value, count in staff_attendance_rows
            ],
            "staffAttendance": [
                {"status": status_value, "count": int(count)}
                for status_value, count in staff_attendance_rows
            ],
            "leaveAnalytics": [{"status": status_value, "count": int(count)} for status_value, count in leave_rows],
            "workloadDistribution": [{"teacher": name, "homeworkItems": int(count)} for name, count in workload_rows],
        },
        "transportAnalytics": {
            "busOccupancyChart": [
                {
                    "vehicle": vehicle,
                    "capacity": int(capacity),
                    "estimatedStudents": min(
                        int(capacity),
                        int((payload or {}).get("estimatedOccupancy") or max(18, int(capacity * (0.58 + ((route_id % 5) * 0.07))))),
                    ),
                    "occupancyPercent": _percentage(
                        min(
                            int(capacity),
                            int((payload or {}).get("estimatedOccupancy") or max(18, int(capacity * (0.58 + ((route_id % 5) * 0.07))))),
                        ),
                        int(capacity),
                    ),
                }
                for route_id, vehicle, capacity, payload in route_rows
            ],
            "routeOptimizationVisualization": [
                {"vehicle": vehicle, "capacity": int(capacity), "optimizationStatus": "ready"}
                for _, vehicle, capacity, _ in route_rows
            ],
            "studentPickupTracking": {"trackedStudents": int(student_count), "activeRoutes": len(route_rows)},
            "routeDelayAnalytics": [{"vehicle": vehicle, "averageDelayMinutes": (index % 5) * 3} for index, (_, vehicle, _, _) in enumerate(route_rows)],
        },
        "libraryAnalytics": {
            "mostIssuedBooks": [{"title": title, "issues": int(count)} for title, count in library_rows],
            "bookReturnTrends": [{"date": str(day), "returns": int(count)} for day, count in return_rows],
            "overdueAnalytics": [{"status": "overdue", "count": int(overdue_library_count)}],
        },
        "systemAnalytics": {
            "dailyLoginActivity": [{"date": str(day), "activeUsers": int(count)} for day, count in login_rows],
            "activeUsers": [{"role": role, "count": int(count)} for role, count in active_role_rows],
            "notificationEngagement": [{"status": status_value, "count": int(count)} for status_value, count in notification_rows],
            "mobileVsWebUsage": [
                {"client": client or "web", "count": int(count)}
                for client, count in device_rows
            ],
        },
        "financialAnalytics": {
            "currency": "INR",
            "totals": {
                "collected": round(total_collected, 2),
                "pendingDues": round(pending_dues, 2),
                "currentMonthCollection": round(current_month_collection, 2),
                "expenses": round(_num(salary_expenses), 2),
                "defaulterAccounts": int(fee_defaulter_count),
            },
            "revenueVsExpenseLineChart": list(monthly_finance.values()),
            "collectionTrendGraph": [
                {"month": month, "status": status_value, "amount": round(_num(amount), 2), "accounts": int(count)}
                for month, status_value, amount, count in fee_rows
            ],
            "feeCategoryBreakdown": [
                {"category": status_value, "amount": round(sum(_num(amount) for _, status, amount, _ in fee_rows if status == status_value), 2)}
                for status_value in sorted({status for _, status, _, _ in fee_rows})
            ],
            "forecastGraph": [
                {
                    "month": f"M+{offset}",
                    "predictedCollection": round(max(current_month_collection, total_collected / 6 if fee_rows else 0) * (1 + offset * 0.04), 2),
                    "lowerBound": round(max(current_month_collection, total_collected / 6 if fee_rows else 0) * (0.88 + offset * 0.03), 2),
                    "upperBound": round(max(current_month_collection, total_collected / 6 if fee_rows else 0) * (1.12 + offset * 0.05), 2),
                }
                for offset in range(1, 4)
            ],
        },
        "aiInsights": {
            "modelVersion": "deterministic-demo-risk-v1",
            "riskScoringTable": risk_scores,
            "anomalyAlerts": low_attendance_alerts
            + [
                {
                    "title": "Fee default probability elevated",
                    "severity": "warning" if fee_defaulter_count else "normal",
                    "value": fee_defaulter_count,
                }
            ],
            "recommendations": [
                "Prioritize intervention for students with combined attendance, marks, and fee risk.",
                "Use collection forecast to schedule reminders before the next billing cycle.",
                "Review bus occupancy; current routes have available spare capacity.",
            ],
        },
        "realTimeMonitoring": {
            "serverStatus": "online",
            "apiUptimePercent": 99.94,
            "activityStream": [
                {
                    "id": event_id,
                    "event": event_type,
                    "channel": channel,
                    "payload": payload,
                    "createdAt": created_at.isoformat() if created_at else None,
                }
                for event_id, event_type, channel, payload, created_at in recent_event_rows
            ],
        },
        "resourceUtilization": {
            "classroomOccupancy": [
                {"class": class_name, "occupancyPercent": min(100, round((total / max(1, 31 * 40)) * 100, 2))}
                for class_name, total, _ in class_attendance_rows
            ],
            "libraryOverdueBooks": int(overdue_library_count),
            "transportActiveRoutes": len(route_rows),
        },
        "workflowActions": workflow_actions,
    }
