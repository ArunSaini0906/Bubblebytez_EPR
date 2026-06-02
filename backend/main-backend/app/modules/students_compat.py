from datetime import date

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from app.api.deps import get_current_user, require_roles
from app.core.security import hash_password
from app.db.session import get_db
from app.models import Progress, SchoolClass, Section, Student, StudentLocation, User, UserRole
from app.modules.tenant import resolve_school_id


router = APIRouter(prefix="/students", tags=["students"])

BLOOD_GROUPS = {"A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-"}


def _student_record(student: Student, avg_completion: float | None = None) -> dict:
    user = student.user
    section = student.section
    class_ = section.class_ if section else None
    name = student.full_name or (user.name if user else "Unnamed Student")
    email = student.email or (user.email if user else "")
    class_name = class_.name if class_ else "Unassigned"
    section_name = section.name if section else ""
    return {
        "id": student.id,
        "studentId": student.admission_number or f"STU{student.id:04d}",
        "userId": student.user_id,
        "schoolId": student.school_id,
        "sectionId": student.section_id,
        "classId": class_.id if class_ else None,
        "name": name,
        "email": email,
        "phone": student.phone or "",
        "className": class_name,
        "grade": class_name,
        "section": section_name,
        "rollNo": student.roll_no or student.id,
        "attendance": student.attendance or "0%",
        "fees": student.fees_status or "Pending",
        "feesStatus": student.fees_status or "Pending",
        "status": student.status or "Active",
        "academicStatus": student.academic_status or "Active",
        "gpa": student.gpa or f"{round((avg_completion or 0) / 25, 1)}",
        "gender": student.gender or "",
        "dob": student.dob.isoformat() if student.dob else "",
        "parentName": student.parent_name or "",
        "parentPhone": student.parent_phone or "",
        "parentEmail": student.parent_email or "",
        "address": student.address or "",
        "bloodGroup": student.blood_group or "",
        "lat": student.lat,
        "lng": student.lng,
        "admissionDate": student.enrollment_date.isoformat() if student.enrollment_date else "",
        "enrollmentDate": student.enrollment_date.isoformat() if student.enrollment_date else "",
    }


def _student_structure_record(student: Student) -> dict:
    section = student.section
    class_ = section.class_ if section else None
    name = student.full_name or (student.user.name if student.user else "Unnamed Student")
    return {
        "id": student.id,
        "studentId": student.admission_number or f"STU{student.id:04d}",
        "schoolId": student.school_id,
        "sectionId": student.section_id,
        "classId": class_.id if class_ else None,
        "name": name,
        "className": class_.name if class_ else "Unassigned",
        "grade": class_.name if class_ else "Unassigned",
        "section": section.name if section else "",
        "rollNo": student.roll_no or student.id,
        "status": student.status or "Active",
        "transport": {
            "lat": student.lat,
            "lng": student.lng,
            "allocated": student.lat is not None and student.lng is not None,
        },
    }


def _parse_date(value: str | None) -> date | None:
    if not value:
        return None
    return date.fromisoformat(value[:10])


def _query_students(db: Session, school_id: int) -> list[Student]:
    return list(
        db.scalars(
            select(Student)
            .options(joinedload(Student.user), joinedload(Student.section).joinedload(Section.class_))
            .where(Student.school_id == school_id)
            .join(Section, Section.id == Student.section_id, isouter=True)
            .join(SchoolClass, SchoolClass.id == Section.class_id, isouter=True)
            .order_by(func.length(SchoolClass.name), SchoolClass.name, Section.name, Student.full_name, Student.id)
        ).all()
    )


@router.get("/classes")
def list_student_classes(
    school_id: int | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[dict]:
    scoped_school_id = resolve_school_id(db, current_user, school_id)
    rows = db.execute(
        select(
            SchoolClass.id,
            SchoolClass.name,
            SchoolClass.room,
            User.name,
            func.count(Student.id),
        )
        .join(Section, Section.class_id == SchoolClass.id, isouter=True)
        .join(Student, Student.section_id == Section.id, isouter=True)
        .join(User, User.id == SchoolClass.class_teacher_id, isouter=True)
        .where(SchoolClass.school_id == scoped_school_id)
        .group_by(SchoolClass.id, SchoolClass.name, SchoolClass.room, User.name)
        .order_by(func.length(SchoolClass.name), SchoolClass.name)
    ).all()
    return [
        {
            "id": class_id,
            "schoolId": scoped_school_id,
            "name": name,
            "grade": name,
            "room": room or "TBD",
            "classTeacher": teacher_name or "Unassigned",
            "totalStudents": count,
        }
        for class_id, name, room, teacher_name, count in rows
    ]


@router.get("")
def list_students(
    className: str | None = None,
    section_id: int | None = None,
    school_id: int | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[dict]:
    scoped_school_id = resolve_school_id(db, current_user, school_id)
    query = (
        select(Student)
        .options(joinedload(Student.user), joinedload(Student.section).joinedload(Section.class_))
        .where(Student.school_id == scoped_school_id)
    )
    if section_id is not None:
        query = query.where(Student.section_id == section_id)
    if className:
        query = query.join(Section, Section.id == Student.section_id).join(SchoolClass, SchoolClass.id == Section.class_id)
        query = query.where(SchoolClass.name == className)
    else:
        query = query.join(Section, Section.id == Student.section_id, isouter=True).join(SchoolClass, SchoolClass.id == Section.class_id, isouter=True)

    query = query.order_by(func.length(SchoolClass.name), SchoolClass.name, Section.name, Student.full_name, Student.id)

    students = db.scalars(query).unique().all()
    if current_user.role == UserRole.SUPER_ADMIN.value:
        return [_student_structure_record(student) for student in students]
    averages = dict(
        db.execute(select(Progress.user_id, func.avg(Progress.completion)).group_by(Progress.user_id)).all()
    )
    return [_student_record(student, averages.get(student.user_id)) for student in students]


@router.get("/{student_id}")
def get_student(
    student_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict:
    student = db.scalar(
        select(Student)
        .options(joinedload(Student.user), joinedload(Student.section).joinedload(Section.class_))
        .where(Student.id == student_id)
    )
    if not student:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Student not found")
    resolve_school_id(db, current_user, student.school_id)
    if current_user.role == UserRole.SUPER_ADMIN.value:
        return _student_structure_record(student)
    avg_completion = db.scalar(select(func.avg(Progress.completion)).where(Progress.user_id == student.user_id))
    return _student_record(student, avg_completion)


@router.post("", status_code=status.HTTP_201_CREATED)
def create_student(
    payload: dict,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.ADMIN)),
) -> dict:
    scoped_school_id = resolve_school_id(db, current_user, payload.get("school_id") or payload.get("schoolId"))
    section_id = payload.get("section_id") or payload.get("sectionId")
    if not section_id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="section_id is required")
    section = db.scalar(
        select(Section)
        .join(SchoolClass, SchoolClass.id == Section.class_id)
        .where(Section.id == int(section_id), SchoolClass.school_id == scoped_school_id)
    )
    if not section:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Section not found")

    name = (payload.get("name") or payload.get("full_name") or "").strip()
    if not name:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Student name is required")

    blood_group = payload.get("blood_group") or payload.get("bloodGroup")
    if blood_group and blood_group not in BLOOD_GROUPS:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Invalid blood group")

    admission_number = payload.get("admission_number") or payload.get("studentId")
    email = (payload.get("email") or f"{name.replace(' ', '.').lower()}.{scoped_school_id}@student.bubblebytez.local").lower()
    if db.scalar(select(User).where(User.email == email)):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Email is already registered")
    if admission_number and db.scalar(select(Student).where(Student.admission_number == admission_number)):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Admission number is already registered")

    user = User(
        role=UserRole.STUDENT.value,
        school_id=scoped_school_id,
        name=name,
        email=email,
        password_hash=hash_password(payload.get("password") or "Student@123"),
        location=f"{section.class_.name}-{section.name}",
    )
    db.add(user)
    db.flush()

    student = Student(
        user_id=user.id,
        school_id=scoped_school_id,
        section_id=section.id,
        admission_number=admission_number,
        full_name=name,
        email=email,
        phone=payload.get("phone"),
        gender=payload.get("gender"),
        dob=_parse_date(payload.get("dob")),
        parent_name=payload.get("parentName") or payload.get("parent_name"),
        parent_phone=payload.get("parentPhone") or payload.get("parent_phone"),
        parent_email=payload.get("parentEmail") or payload.get("parent_email"),
        address=payload.get("address"),
        blood_group=blood_group,
        lat=payload.get("lat"),
        lng=payload.get("lng"),
        roll_no=payload.get("rollNo") or payload.get("roll_no"),
        enrollment_date=_parse_date(payload.get("enrollmentDate") or payload.get("admissionDate")),
        status=payload.get("status") or "Active",
    )
    db.add(student)
    if student.lat is not None and student.lng is not None:
        db.add(StudentLocation(user_id=user.id, school_id=scoped_school_id, lat=float(student.lat), lng=float(student.lng)))
    db.commit()
    db.refresh(student)
    return _student_record(student)
