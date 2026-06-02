from datetime import date
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_roles
from app.db.session import get_db
from app.models import Exam, Mark, Notification, ReportCard, SchoolClass, Section, Student, User, UserRole
from app.modules.realtime.router import publish_realtime_event
from app.modules.reports.service import generate_report_cards, report_card_pdf_bytes
from app.modules.tenant import resolve_school_id


router = APIRouter(tags=["exams-report-cards"])
ACADEMIC_WRITE_ROLES = (UserRole.ADMIN, UserRole.PRINCIPAL, UserRole.TEACHER)
REPORT_READ_ROLES = {
    UserRole.ADMIN.value,
    UserRole.PRINCIPAL.value,
    UserRole.TEACHER.value,
    UserRole.STUDENT.value,
    UserRole.PARENT.value,
}


def _num(value: object) -> float:
    if isinstance(value, Decimal):
        return float(value)
    return float(value or 0)


def _exam_scope(db: Session, exam_id: int, current_user: User) -> Exam:
    exam = db.get(Exam, exam_id)
    if not exam:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Exam not found")
    resolve_school_id(db, current_user, exam.school_id)
    return exam


def _section_scope(db: Session, section_id: int, current_user: User) -> Section:
    section = db.scalar(select(Section).join(SchoolClass, SchoolClass.id == Section.class_id).where(Section.id == section_id))
    if not section:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Section not found")
    resolve_school_id(db, current_user, section.class_.school_id)
    return section


def _report_card_record(card: ReportCard, student: Student | None = None, exam: Exam | None = None) -> dict:
    return {
        "id": card.id,
        "schoolId": card.school_id,
        "examId": card.exam_id,
        "examName": exam.name if exam else None,
        "term": exam.term if exam else None,
        "studentId": card.student_id,
        "studentName": student.full_name if student else None,
        "totalMarks": _num(card.total_marks),
        "maxMarks": _num(card.max_marks),
        "percentage": _num(card.percentage),
        "grade": card.grade,
        "gpa": _num(card.gpa),
        "cgpa": _num(card.cgpa),
        "rank": card.rank,
        "teacherRemarks": card.teacher_remarks,
        "attendanceSummary": card.attendance_summary,
        "analytics": card.analytics_payload,
        "publishedAt": card.published_at.isoformat() if card.published_at else None,
        "pdfUrl": f"/report-cards/{card.id}/pdf",
    }


def _can_read_student_report(current_user: User, student: Student) -> bool:
    if current_user.role in {UserRole.ADMIN.value, UserRole.PRINCIPAL.value, UserRole.TEACHER.value}:
        return current_user.school_id == student.school_id
    if current_user.role == UserRole.STUDENT.value:
        return student.user_id == current_user.id
    if current_user.role == UserRole.PARENT.value:
        return (student.parent_email or "").lower() == current_user.email.lower()
    return False


@router.get("/exams")
def list_exams(
    section_id: int | None = None,
    school_id: int | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[dict]:
    if current_user.role not in REPORT_READ_ROLES:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Insufficient permissions")
    scoped_school_id = resolve_school_id(db, current_user, school_id)
    query = select(Exam).where(Exam.school_id == scoped_school_id).order_by(Exam.exam_date.desc(), Exam.name)
    if section_id is not None:
        _section_scope(db, section_id, current_user)
        query = query.where(Exam.section_id == section_id)
    exams = db.scalars(query).all()
    return [
        {
            "id": exam.id,
            "schoolId": exam.school_id,
            "sectionId": exam.section_id,
            "name": exam.name,
            "term": exam.term,
            "academicYear": exam.academic_year,
            "examDate": exam.exam_date.isoformat() if exam.exam_date else None,
            "maxMarks": _num(exam.max_marks),
            "status": exam.status,
        }
        for exam in exams
    ]


@router.post("/exams", status_code=status.HTTP_201_CREATED)
def create_exam(
    payload: dict,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(*ACADEMIC_WRITE_ROLES)),
) -> dict:
    section_id = int(payload.get("section_id") or payload.get("sectionId"))
    section = _section_scope(db, section_id, current_user)
    name = (payload.get("name") or "").strip()
    if not name:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Exam name is required")
    exam = Exam(
        school_id=section.class_.school_id,
        section_id=section.id,
        name=name,
        term=payload.get("term") or "term-1",
        academic_year=payload.get("academicYear") or payload.get("academic_year"),
        exam_date=date.fromisoformat(payload["examDate"][:10]) if payload.get("examDate") else None,
        max_marks=payload.get("maxMarks") or payload.get("max_marks") or 100,
        status=payload.get("status") or "draft",
    )
    db.add(exam)
    db.commit()
    db.refresh(exam)
    return {"id": exam.id, "schoolId": exam.school_id, "sectionId": exam.section_id, "name": exam.name, "term": exam.term}


@router.post("/exams/{exam_id}/marks")
def upsert_marks(
    exam_id: int,
    payload: dict,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(*ACADEMIC_WRITE_ROLES)),
) -> dict:
    exam = _exam_scope(db, exam_id, current_user)
    rows = payload.get("marks")
    if not isinstance(rows, list) or not rows:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="marks must be a non-empty list")
    saved = 0
    for row in rows:
        student_id = int(row.get("student_id") or row.get("studentId"))
        subject = (row.get("subject") or "").strip()
        if not subject:
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="subject is required")
        student = db.get(Student, student_id)
        if not student or student.school_id != exam.school_id or student.section_id != exam.section_id:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Student {student_id} is not in this exam section")
        mark = db.scalar(
            select(Mark).where(
                Mark.school_id == exam.school_id,
                Mark.exam_id == exam.id,
                Mark.student_id == student.id,
                Mark.subject == subject,
            )
        )
        if not mark:
            mark = Mark(school_id=exam.school_id, exam_id=exam.id, student_id=student.id, subject=subject)
            db.add(mark)
        mark.marks_obtained = row.get("marksObtained") or row.get("marks_obtained") or row.get("score") or 0
        mark.max_marks = row.get("maxMarks") or row.get("max_marks") or exam.max_marks
        mark.teacher_id = current_user.id if current_user.role == UserRole.TEACHER.value else row.get("teacherId") or row.get("teacher_id")
        mark.remarks = row.get("remarks")
        saved += 1
    exam.status = "marks_entered"
    db.commit()
    return {"examId": exam.id, "saved": saved, "status": exam.status}


@router.get("/exams/{exam_id}/marks")
def list_marks(
    exam_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(*ACADEMIC_WRITE_ROLES)),
) -> list[dict]:
    exam = _exam_scope(db, exam_id, current_user)
    rows = db.execute(
        select(Mark, Student.full_name)
        .join(Student, Student.id == Mark.student_id)
        .where(Mark.school_id == exam.school_id, Mark.exam_id == exam.id)
        .order_by(Student.roll_no, Mark.subject)
    ).all()
    return [
        {
            "id": mark.id,
            "studentId": mark.student_id,
            "studentName": student_name,
            "subject": mark.subject,
            "marksObtained": _num(mark.marks_obtained),
            "maxMarks": _num(mark.max_marks),
            "remarks": mark.remarks,
        }
        for mark, student_name in rows
    ]


@router.post("/report-cards/generate", status_code=status.HTTP_201_CREATED)
def generate_reports(
    payload: dict,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(*ACADEMIC_WRITE_ROLES)),
) -> dict:
    exam = _exam_scope(db, int(payload.get("exam_id") or payload.get("examId")), current_user)
    cards = generate_report_cards(
        db,
        exam,
        publish=bool(payload.get("publish", True)),
        teacher_remarks=payload.get("teacherRemarks") or payload.get("teacher_remarks"),
    )
    if payload.get("publish", True):
        db.add(
            Notification(
                school_id=exam.school_id,
                audience_role=UserRole.PARENT.value,
                title=f"Marks published: {exam.name}",
                body="Report cards are available in the portal.",
                delivery_status="queued",
            )
        )
        db.add(
            Notification(
                school_id=exam.school_id,
                audience_role=UserRole.STUDENT.value,
                title=f"Marks published: {exam.name}",
                body="Your report card is available in the portal.",
                delivery_status="queued",
            )
        )
    publish_realtime_event(
        db,
        school_id=exam.school_id,
        event_type="report_cards.generated",
        channel="analytics",
        payload={"examId": exam.id, "generated": len(cards), "published": bool(payload.get("publish", True))},
        actor_user=current_user,
    )
    db.commit()
    return {"examId": exam.id, "generated": len(cards), "published": bool(payload.get("publish", True))}


@router.get("/report-cards")
def list_report_cards(
    student_id: int | None = None,
    exam_id: int | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[dict]:
    if current_user.role not in REPORT_READ_ROLES:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Insufficient permissions")
    query = select(ReportCard, Student, Exam).join(Student, Student.id == ReportCard.student_id).join(Exam, Exam.id == ReportCard.exam_id)
    if current_user.role in {UserRole.ADMIN.value, UserRole.PRINCIPAL.value, UserRole.TEACHER.value}:
        query = query.where(ReportCard.school_id == current_user.school_id)
    elif current_user.role == UserRole.STUDENT.value:
        query = query.where(Student.user_id == current_user.id, ReportCard.published_at.is_not(None))
    elif current_user.role == UserRole.PARENT.value:
        query = query.where(Student.parent_email == current_user.email, ReportCard.published_at.is_not(None))
    if student_id is not None:
        query = query.where(ReportCard.student_id == student_id)
    if exam_id is not None:
        query = query.where(ReportCard.exam_id == exam_id)
    rows = db.execute(query.order_by(Exam.exam_date.desc(), Student.roll_no)).all()
    records = []
    for card, student, exam in rows:
        if not _can_read_student_report(current_user, student):
            continue
        records.append(_report_card_record(card, student, exam))
    return records


@router.get("/report-cards/{card_id}/pdf")
def download_report_card_pdf(
    card_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Response:
    row = db.execute(
        select(ReportCard, Student, Exam)
        .join(Student, Student.id == ReportCard.student_id)
        .join(Exam, Exam.id == ReportCard.exam_id)
        .where(ReportCard.id == card_id)
    ).first()
    if not row:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Report card not found")
    card, student, _ = row
    if not _can_read_student_report(current_user, student):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Insufficient permissions")
    if current_user.role in {UserRole.STUDENT.value, UserRole.PARENT.value} and not card.published_at:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Report card not published")
    pdf = report_card_pdf_bytes(db, card)
    return Response(
        content=pdf,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="report-card-{card_id}.pdf"'},
    )
