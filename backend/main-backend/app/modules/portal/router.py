from datetime import date

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_roles
from app.db.session import get_db
from app.models import ExamSchedule, Homework, Notification, SchoolClass, Section, Timetable, User, UserRole
from app.modules.tenant import resolve_school_id


router = APIRouter(prefix="/portal", tags=["student-parent-portal"])


def _section_scope(db: Session, section_id: int, current_user: User) -> Section:
    section = db.scalar(select(Section).join(SchoolClass, SchoolClass.id == Section.class_id).where(Section.id == section_id))
    if not section:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Section not found")
    resolve_school_id(db, current_user, section.class_.school_id)
    return section


@router.get("/timetable")
def timetable(
    section_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[dict]:
    _section_scope(db, section_id, current_user)
    rows = db.scalars(
        select(Timetable).where(Timetable.section_id == section_id).order_by(Timetable.day_of_week, Timetable.period)
    ).all()
    return [
        {
            "id": row.id,
            "sectionId": row.section_id,
            "dayOfWeek": row.day_of_week,
            "period": row.period,
            "subject": row.subject,
            "teacherId": row.teacher_id,
        }
        for row in rows
    ]


@router.get("/exams")
def exam_schedule(
    section_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[dict]:
    _section_scope(db, section_id, current_user)
    rows = db.scalars(
        select(ExamSchedule).where(ExamSchedule.section_id == section_id).order_by(ExamSchedule.exam_date)
    ).all()
    return [
        {
            "id": row.id,
            "sectionId": row.section_id,
            "subject": row.subject,
            "examDate": row.exam_date.isoformat(),
            "startsAt": row.starts_at,
        }
        for row in rows
    ]


@router.get("/homework")
def list_homework(
    section_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[dict]:
    _section_scope(db, section_id, current_user)
    rows = db.scalars(
        select(Homework).where(Homework.section_id == section_id).order_by(Homework.due_date.desc())
    ).all()
    return [
        {
            "id": row.id,
            "sectionId": row.section_id,
            "teacherId": row.teacher_id,
            "subject": row.subject,
            "title": row.title,
            "description": row.description,
            "dueDate": row.due_date.isoformat(),
        }
        for row in rows
    ]


@router.post("/homework", status_code=status.HTTP_201_CREATED)
def create_homework(
    payload: dict,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.TEACHER, UserRole.ADMIN)),
) -> dict:
    section_id = int(payload.get("section_id") or payload.get("sectionId"))
    section = _section_scope(db, section_id, current_user)
    subject = (payload.get("subject") or "").strip()
    title = (payload.get("title") or "").strip()
    description = (payload.get("description") or "").strip()
    due_date_value = payload.get("dueDate") or payload.get("due_date")
    if not subject or not title or not description or not due_date_value:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="subject, title, description, and dueDate are required")
    homework = Homework(
        school_id=section.class_.school_id,
        section_id=section.id,
        teacher_id=current_user.id,
        subject=subject,
        title=title,
        description=description,
        due_date=date.fromisoformat(due_date_value[:10]),
    )
    db.add(homework)
    db.flush()
    db.add(
        Notification(
            school_id=section.class_.school_id,
            audience_role=UserRole.STUDENT.value,
            title=f"New homework: {title}",
            body=f"{subject} homework is due on {homework.due_date.isoformat()}",
            delivery_status="queued",
        )
    )
    db.add(
        Notification(
            school_id=section.class_.school_id,
            audience_role=UserRole.PARENT.value,
            title=f"New homework: {title}",
            body=f"{subject} homework is due on {homework.due_date.isoformat()}",
            delivery_status="queued",
        )
    )
    db.commit()
    db.refresh(homework)
    return {"id": homework.id, "sectionId": homework.section_id, "title": homework.title, "notificationStatus": "queued"}


@router.get("/notifications")
def notifications(
    audience_role: str | None = None,
    school_id: int | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[dict]:
    scoped_school_id = resolve_school_id(db, current_user, school_id)
    role = audience_role or current_user.role
    query = (
        select(Notification)
        .where(Notification.school_id == scoped_school_id, Notification.audience_role.in_([role, "ALL"]))
        .order_by(Notification.created_at.desc())
    )
    rows = db.scalars(query).all()
    return [
        {
            "id": row.id,
            "audienceRole": row.audience_role,
            "title": row.title,
            "body": row.body,
            "deliveryStatus": row.delivery_status,
            "createdAt": row.created_at.isoformat() if row.created_at else None,
        }
        for row in rows
    ]
