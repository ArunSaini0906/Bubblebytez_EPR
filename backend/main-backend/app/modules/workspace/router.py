from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_roles
from app.db.session import get_db
from app.models import (
    AuditLog,
    BookInventory,
    Notification,
    School,
    SchoolClass,
    Section,
    StaffProfile,
    StaffTask,
    Student,
    TransportRoute,
    User,
    UserRole,
)
from app.modules.audit import record_audit_log
from app.modules.tenant import resolve_school_id


router = APIRouter(tags=["enterprise-workspace"])


ROLE_WORKFLOWS = {
    "SUPER_ADMIN": ["Institutes", "Subscriptions", "Activity counts", "Structure monitor", "Backups", "AI safety"],
    "ADMIN": ["Admissions", "Classes", "Staff", "Fees", "Compliance", "Reports"],
    "PRINCIPAL": ["School KPIs", "Academic reviews", "Teacher performance", "Parent escalations", "Compliance"],
    "MANAGEMENT": ["Revenue overview", "Enrollment trends", "Academic risk", "Staff productivity"],
    "TEACHER": ["Assigned classes", "Attendance", "Homework", "Exams", "Parent communication", "AI question papers"],
    "ACCOUNTANT": ["Fee collection", "Payroll", "Receipts", "Tax reports", "Defaulter prediction"],
    "HR": ["Recruitment", "Employee records", "Leave approvals", "Performance reviews", "Attrition risk"],
    "STAFF": ["Tasks", "Attendance", "Shift updates", "Internal notices"],
    "LIBRARIAN": ["Inventory", "Issue return", "Reservations", "Fines", "E-library"],
    "TRANSPORT_MANAGER": ["Live buses", "Route optimization", "Pickup mapping", "Safety alerts", "Fuel analytics"],
    "BUS_OPERATOR": ["Assigned route", "Pickup verification", "Driver attendance", "SOS alerts"],
    "SECURITY_GUARD": ["Visitors", "Gate passes", "Student exit tracking", "Emergency alerts"],
    "STUDENT": ["Attendance", "Homework", "Exams", "Results", "AI tutor", "Badges"],
    "PARENT": ["Attendance alerts", "Homework tracking", "Fee reminders", "Bus location", "Teacher chat"],
}

ROLE_AUTOMATIONS = {
    "TEACHER": ["Generate assignments", "Detect weak students", "Create MCQs", "Predict performance"],
    "STUDENT": ["Revision plan", "Adaptive quiz", "Homework helper", "Topic difficulty analysis"],
    "PARENT": ["Absent alert", "Fee due reminder", "Homework reminder", "Bus arrival alert"],
    "ACCOUNTANT": ["Revenue forecast", "Defaulter prediction", "Expense anomaly detection"],
    "HR": ["Resume ranking", "Auto schedule generation", "Attrition prediction"],
    "TRANSPORT_MANAGER": ["K-means stop clustering", "Shortest route planning", "Occupancy balancing"],
    "LIBRARIAN": ["Reading habit analytics", "Fine calculation", "Book recommendations"],
    "SECURITY_GUARD": ["Visitor risk flags", "Gate-pass validation"],
}


def _metric(label: str, value: object, tone: str = "neutral") -> dict:
    return {"label": label, "value": value, "tone": tone}


def _workspace_school_scope(db: Session, current_user: User, requested_school_id: int | None) -> int | None:
    if current_user.role == UserRole.SUPER_ADMIN.value and requested_school_id is None:
        return None
    return resolve_school_id(db, current_user, requested_school_id)


def _workspace_metrics(db: Session, school_id: int | None, current_user: User) -> list[dict]:
    if school_id is None:
        return [
            _metric("Schools", db.scalar(select(func.count()).select_from(School)) or 0),
            _metric("Active Schools", db.scalar(select(func.count()).select_from(School).where(School.active.is_(True))) or 0),
            _metric("Students", db.scalar(select(func.count()).select_from(Student)) or 0),
            _metric("Teachers", db.scalar(select(func.count()).select_from(User).where(User.role == UserRole.TEACHER.value)) or 0),
            _metric("Staff", db.scalar(select(func.count()).select_from(StaffProfile)) or 0),
            _metric("Transport Vehicles", db.scalar(select(func.count()).select_from(TransportRoute)) or 0),
        ]

    if current_user.role == UserRole.SUPER_ADMIN.value:
        section_count = db.scalar(
            select(func.count())
            .select_from(Section)
            .join(SchoolClass, SchoolClass.id == Section.class_id)
            .where(SchoolClass.school_id == school_id)
        ) or 0
        return [
            _metric("Students", db.scalar(select(func.count()).select_from(Student).where(Student.school_id == school_id)) or 0),
            _metric("Teachers", db.scalar(select(func.count()).select_from(User).where(User.school_id == school_id, User.role == UserRole.TEACHER.value)) or 0),
            _metric("Staff", db.scalar(select(func.count()).select_from(StaffProfile).where(StaffProfile.school_id == school_id)) or 0),
            _metric("Classes", db.scalar(select(func.count()).select_from(SchoolClass).where(SchoolClass.school_id == school_id)) or 0),
            _metric("Sections", section_count),
            _metric("Transport Vehicles", db.scalar(select(func.count()).select_from(TransportRoute).where(TransportRoute.school_id == school_id)) or 0),
        ]

    return [
        _metric("Students", db.scalar(select(func.count()).select_from(Student).where(Student.school_id == school_id)) or 0),
        _metric("Teachers", db.scalar(select(func.count()).select_from(User).where(User.school_id == school_id, User.role == UserRole.TEACHER.value)) or 0),
        _metric("Staff", db.scalar(select(func.count()).select_from(StaffProfile).where(StaffProfile.school_id == school_id)) or 0),
        _metric("Routes", db.scalar(select(func.count()).select_from(TransportRoute).where(TransportRoute.school_id == school_id)) or 0),
        _metric("Library Titles", db.scalar(select(func.count()).select_from(BookInventory).where(BookInventory.school_id == school_id)) or 0),
        _metric("Open Tasks", db.scalar(select(func.count()).select_from(StaffTask).where(StaffTask.school_id == school_id, StaffTask.status != "closed")) or 0),
    ]


@router.get("/workspace")
def workspace(
    school_id: int | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict:
    scoped_school_id = _workspace_school_scope(db, current_user, school_id)
    notifications = []
    if current_user.role != UserRole.SUPER_ADMIN.value:
        notification_query = select(Notification).order_by(Notification.created_at.desc()).limit(8)
        if scoped_school_id is not None:
            notification_query = notification_query.where(Notification.school_id == scoped_school_id)
        notification_query = notification_query.where(Notification.audience_role.in_([current_user.role, "ALL"]))
        notifications = db.scalars(notification_query).all()

    school = db.get(School, scoped_school_id) if scoped_school_id is not None else None
    return {
        "role": current_user.role,
        "schoolId": scoped_school_id,
        "schoolName": school.name if school else None,
        "scope": "global" if scoped_school_id is None else "school",
        "metrics": _workspace_metrics(db, scoped_school_id, current_user),
        "workflows": ROLE_WORKFLOWS.get(current_user.role, ROLE_WORKFLOWS["STAFF"]),
        "automations": ROLE_AUTOMATIONS.get(current_user.role, ["Role chatbot", "Smart reminders", "Anomaly detection"]),
        "notifications": [
            {
                "id": item.id,
                "audienceRole": item.audience_role,
                "title": item.title,
                "body": item.body,
                "deliveryStatus": item.delivery_status,
                "createdAt": item.created_at.isoformat() if item.created_at else None,
            }
            for item in notifications
        ],
    }


@router.post("/notifications", status_code=status.HTTP_201_CREATED)
def create_notification(
    payload: dict,
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_roles(
            UserRole.ADMIN,
            UserRole.PRINCIPAL,
            UserRole.TEACHER,
            UserRole.HR,
            UserRole.ACCOUNTANT,
            UserRole.LIBRARIAN,
            UserRole.TRANSPORT_MANAGER,
        )
    ),
) -> dict:
    school_id = resolve_school_id(db, current_user, payload.get("school_id") or payload.get("schoolId"))
    title = (payload.get("title") or "").strip()
    body = (payload.get("body") or "").strip()
    audience_role = (payload.get("audienceRole") or payload.get("audience_role") or "ALL").strip().upper()
    if not title or not body:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="title and body are required")
    notification = Notification(
        school_id=school_id,
        audience_role=audience_role,
        title=title,
        body=body,
        delivery_status=payload.get("deliveryStatus") or payload.get("delivery_status") or "queued",
    )
    db.add(notification)
    record_audit_log(
        db,
        action="notification.create",
        user=current_user,
        school_id=school_id,
        entity="notification",
        metadata={"audienceRole": audience_role, "title": title},
    )
    db.commit()
    db.refresh(notification)
    return {"id": notification.id, "schoolId": school_id, "audienceRole": audience_role, "deliveryStatus": notification.delivery_status}


@router.get("/audit-logs")
def audit_logs(
    school_id: int | None = None,
    limit: int = 50,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.ADMIN, UserRole.PRINCIPAL, UserRole.MANAGEMENT)),
) -> list[dict]:
    scoped_school_id = _workspace_school_scope(db, current_user, school_id)
    query = select(AuditLog, User.name).join(User, User.id == AuditLog.user_id, isouter=True).order_by(AuditLog.created_at.desc()).limit(min(limit, 100))
    if scoped_school_id is not None:
        query = query.where(AuditLog.school_id == scoped_school_id)
    rows = db.execute(query).all()
    return [
        {
            "id": log.id,
            "schoolId": log.school_id,
            "userId": log.user_id,
            "userName": user_name,
            "action": log.action,
            "entity": log.entity,
            "entityId": log.entity_id,
            "metadata": log.metadata_json,
            "ipAddress": log.ip_address,
            "createdAt": log.created_at.isoformat() if log.created_at else None,
        }
        for log, user_name in rows
    ]
