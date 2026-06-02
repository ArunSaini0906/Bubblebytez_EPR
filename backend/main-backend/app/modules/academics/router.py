from datetime import date

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from app.api.deps import get_current_user, require_roles
from app.core.security import hash_password
from app.db.session import get_db
from app.models import School, SchoolClass, Section, StaffProfile, Student, StudentAttendance, User, UserRole
from app.modules.realtime.router import publish_realtime_event
from app.modules.tenant import resolve_school_id


router = APIRouter(tags=["academics"])

STAFF_DETAIL_ROLES = [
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


def _tenant_slug(school: School) -> str:
    slug = "".join(ch if ch.isalnum() else "-" for ch in school.name.lower()).strip("-")
    while "--" in slug:
        slug = slug.replace("--", "-")
    return slug or f"institute-{school.id}"


def _school_record(
    school: School,
    student_count: int = 0,
    teacher_count: int = 0,
    staff_count: int = 0,
    admin_count: int = 0,
) -> dict:
    tenant = {
        "id": str(school.id),
        "name": school.name,
        "slug": _tenant_slug(school),
        "plan": school.subscription_plan or "trial",
        "status": school.subscription_status or "trial",
        "active": bool(school.active),
    }
    return {
        "id": school.id,
        "name": school.name,
        "address": school.address,
        "city": school.city,
        "board": school.board,
        "academicYear": school.academic_year,
        "subscriptionPlan": school.subscription_plan,
        "subscriptionStatus": school.subscription_status,
        "active": school.active,
        "logoUrl": school.logo_url,
        "lat": school.lat,
        "lng": school.lng,
        "studentCount": student_count,
        "teacherCount": teacher_count,
        "staffCount": staff_count,
        "staffMemberCount": staff_count,
        "adminCount": admin_count,
        "activePlan": tenant,
        "tenant": tenant,
    }


def _user_record(user: User) -> dict:
    return {
        "id": user.id,
        "schoolId": user.school_id,
        "name": user.name,
        "email": user.email,
        "role": user.role,
        "location": user.location,
        "active": user.active,
    }


def _student_portal_record(student: Student) -> dict:
    section = student.section
    class_ = section.class_ if section else None
    return {
        "id": student.id,
        "studentId": student.admission_number or f"STU{student.id:04d}",
        "schoolId": student.school_id,
        "name": student.full_name or (student.user.name if student.user else "Unnamed Student"),
        "email": student.email or (student.user.email if student.user else ""),
        "className": class_.name if class_ else "Unassigned",
        "section": section.name if section else "",
        "rollNo": student.roll_no or student.id,
        "status": student.status or "Active",
        "academicStatus": student.academic_status or "Active",
    }


def _staff_portal_record(profile: StaffProfile, user: User) -> dict:
    return {
        "id": profile.id,
        "userId": user.id,
        "schoolId": profile.school_id,
        "name": user.name,
        "email": user.email,
        "role": user.role,
        "department": profile.department,
        "designation": profile.designation,
        "employeeCode": profile.employee_code,
        "active": profile.active and user.active,
    }


@router.get("/schools")
def list_schools(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[dict]:
    query = select(School).order_by(School.name)
    if current_user.role != UserRole.SUPER_ADMIN.value and current_user.school_id is not None:
        query = query.where(School.id == current_user.school_id)
    schools = db.scalars(query).all()
    if not schools:
        return []
    school_ids = [school.id for school in schools]
    student_counts = dict(
        db.execute(
            select(Student.school_id, func.count(Student.id))
            .where(Student.school_id.in_(school_ids))
            .group_by(Student.school_id)
        ).all()
    )
    staff_counts = dict(
        db.execute(
            select(User.school_id, func.count(User.id))
            .where(
                User.school_id.in_(school_ids),
                User.role.in_(STAFF_DETAIL_ROLES),
            )
            .group_by(User.school_id)
        ).all()
    )
    teacher_counts = dict(
        db.execute(
            select(User.school_id, func.count(User.id))
            .where(User.school_id.in_(school_ids), User.role == UserRole.TEACHER.value)
            .group_by(User.school_id)
        ).all()
    )
    admin_counts = dict(
        db.execute(
            select(User.school_id, func.count(User.id))
            .where(User.school_id.in_(school_ids), User.role == UserRole.ADMIN.value)
            .group_by(User.school_id)
        ).all()
    )
    return [
        _school_record(
            school,
            int(student_counts.get(school.id, 0)),
            int(teacher_counts.get(school.id, 0)),
            int(staff_counts.get(school.id, 0)),
            int(admin_counts.get(school.id, 0)),
        )
        for school in schools
    ]


@router.post("/schools", status_code=status.HTTP_201_CREATED)
def create_school(
    payload: dict,
    db: Session = Depends(get_db),
    _: User = Depends(require_roles(UserRole.SUPER_ADMIN)),
) -> dict:
    name = (payload.get("name") or "").strip()
    if not name:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="School name is required")
    if db.scalar(select(School.id).where(School.name == name)):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="School already exists")
    school = School(
        name=name,
        address=payload.get("address"),
        city=payload.get("city"),
        board=payload.get("board"),
        academic_year=payload.get("academicYear") or payload.get("academic_year"),
        subscription_plan=payload.get("subscriptionPlan") or payload.get("subscription_plan") or "trial",
        subscription_status=payload.get("subscriptionStatus") or payload.get("subscription_status") or "trial",
        active=payload.get("active", True),
        logo_url=payload.get("logoUrl") or payload.get("logo_url"),
        lat=payload.get("lat"),
        lng=payload.get("lng"),
    )
    db.add(school)
    db.commit()
    db.refresh(school)
    return _school_record(school)


@router.get("/schools/{school_id}/portal")
def get_school_portal(
    school_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_roles(UserRole.SUPER_ADMIN)),
) -> dict:
    school = db.get(School, school_id)
    if not school:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="School not found")

    students = list(
        db.scalars(
            select(Student)
            .options(joinedload(Student.user), joinedload(Student.section).joinedload(Section.class_))
            .where(Student.school_id == school.id)
            .order_by(Student.full_name, Student.id)
        )
        .unique()
        .all()
    )
    teachers = list(
        db.scalars(
            select(User)
            .where(User.school_id == school.id, User.role == UserRole.TEACHER.value)
            .order_by(User.name)
        ).all()
    )
    staff_rows = db.execute(
        select(StaffProfile, User)
        .join(User, User.id == StaffProfile.user_id)
        .where(StaffProfile.school_id == school.id, User.role.in_(STAFF_DETAIL_ROLES))
        .order_by(User.name)
    ).all()
    admins = list(
        db.scalars(
            select(User)
            .where(User.school_id == school.id, User.role == UserRole.ADMIN.value)
            .order_by(User.name)
        ).all()
    )

    return {
        "school": _school_record(
            school,
            student_count=len(students),
            teacher_count=len(teachers),
            staff_count=len(staff_rows),
            admin_count=len(admins),
        ),
        "tenant": _school_record(school)["tenant"],
        "students": [_student_portal_record(student) for student in students],
        "teachers": [_user_record(teacher) for teacher in teachers],
        "staff": [_staff_portal_record(profile, user) for profile, user in staff_rows],
        "admins": [_user_record(admin) for admin in admins],
    }


@router.put("/schools/{school_id}")
def update_school(
    school_id: int,
    payload: dict,
    db: Session = Depends(get_db),
    _: User = Depends(require_roles(UserRole.SUPER_ADMIN)),
) -> dict:
    school = db.get(School, school_id)
    if not school:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="School not found")
    for field in ["name", "address", "city", "lat", "lng", "active"]:
        if field in payload:
            setattr(school, field, payload[field])
    field_map = {
        "subscriptionPlan": "subscription_plan",
        "subscription_plan": "subscription_plan",
        "subscriptionStatus": "subscription_status",
        "subscription_status": "subscription_status",
    }
    for incoming, model_field in field_map.items():
        if incoming in payload:
            setattr(school, model_field, payload[incoming])
    db.commit()
    db.refresh(school)
    return _school_record(school)


@router.patch("/schools/{school_id}/status")
def update_school_status(
    school_id: int,
    payload: dict,
    db: Session = Depends(get_db),
    _: User = Depends(require_roles(UserRole.SUPER_ADMIN)),
) -> dict:
    school = db.get(School, school_id)
    if not school:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="School not found")
    status_value = (payload.get("status") or payload.get("subscriptionStatus") or school.subscription_status or "active").lower()
    school.subscription_status = status_value
    school.active = status_value not in {"suspended", "deleted", "inactive"}
    db.commit()
    db.refresh(school)
    return _school_record(school)


@router.delete("/schools/{school_id}")
def delete_school(
    school_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_roles(UserRole.SUPER_ADMIN)),
) -> dict:
    school = db.get(School, school_id)
    if not school:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="School not found")
    school.active = False
    school.subscription_status = "deleted"
    db.commit()
    return {"id": school.id, "active": school.active, "subscriptionStatus": school.subscription_status}


@router.post("/schools/{school_id}/admins", status_code=status.HTTP_201_CREATED)
def create_school_admin(
    school_id: int,
    payload: dict,
    db: Session = Depends(get_db),
    _: User = Depends(require_roles(UserRole.SUPER_ADMIN)),
) -> dict:
    school = db.get(School, school_id)
    if not school:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="School not found")
    name = (payload.get("name") or "").strip()
    email = (payload.get("email") or "").lower().strip()
    password = payload.get("password") or "Admin@123"
    if not name or not email:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="name and email are required")
    existing = db.scalar(select(User).where(User.email == email))
    if existing:
        existing.role = UserRole.ADMIN.value
        existing.school_id = school.id
        existing.name = name
        if payload.get("password"):
            existing.password_hash = hash_password(password)
        admin = existing
    else:
        admin = User(
            role=UserRole.ADMIN.value,
            school_id=school.id,
            name=name,
            email=email,
            password_hash=hash_password(password),
            location=school.city,
        )
        db.add(admin)
    db.commit()
    db.refresh(admin)
    return {"id": admin.id, "schoolId": admin.school_id, "name": admin.name, "email": admin.email, "role": admin.role}


@router.get("/classes")
def list_classes(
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
            "section": "",
            "room": room or "TBD",
            "classTeacher": teacher_name or "Unassigned",
            "totalStudents": count,
        }
        for class_id, name, room, teacher_name, count in rows
    ]


@router.post("/classes", status_code=status.HTTP_201_CREATED)
def create_class(
    payload: dict,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.ADMIN)),
) -> dict:
    school_id = resolve_school_id(db, current_user, payload.get("school_id") or payload.get("schoolId"))
    name = (payload.get("name") or "").strip()
    if not name:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Class name is required")
    existing = db.scalar(select(SchoolClass).where(SchoolClass.school_id == school_id, SchoolClass.name == name))
    if existing:
        return {"id": existing.id, "schoolId": existing.school_id, "name": existing.name, "grade": existing.name, "section": "", "room": existing.room}
    class_ = SchoolClass(school_id=school_id, name=name, room=payload.get("room"))
    db.add(class_)
    db.commit()
    db.refresh(class_)
    return {"id": class_.id, "schoolId": class_.school_id, "name": class_.name, "grade": class_.name, "section": "", "room": class_.room}


@router.get("/sections")
def list_sections(
    class_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[dict]:
    class_ = db.get(SchoolClass, class_id)
    if not class_:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Class not found")
    resolve_school_id(db, current_user, class_.school_id)
    rows = db.execute(
        select(Section.id, Section.name, Section.capacity, func.count(Student.id))
        .join(Student, Student.section_id == Section.id, isouter=True)
        .where(Section.class_id == class_id)
        .group_by(Section.id, Section.name, Section.capacity)
        .order_by(Section.name)
    ).all()
    return [
        {
            "id": section_id,
            "classId": class_id,
            "name": name,
            "capacity": capacity,
            "totalStudents": count,
        }
        for section_id, name, capacity, count in rows
    ]


@router.post("/sections", status_code=status.HTTP_201_CREATED)
def create_section(
    payload: dict,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.ADMIN)),
) -> dict:
    class_id = payload.get("class_id") or payload.get("classId")
    class_ = db.get(SchoolClass, int(class_id)) if class_id else None
    if not class_:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Class not found")
    resolve_school_id(db, current_user, class_.school_id)
    name = (payload.get("name") or "").strip()
    if not name:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Section name is required")
    existing = db.scalar(select(Section).where(Section.class_id == class_.id, Section.name == name))
    if existing:
        return {"id": existing.id, "classId": existing.class_id, "name": existing.name}
    section = Section(school_id=class_.school_id, class_id=class_.id, name=name, capacity=payload.get("capacity"))
    db.add(section)
    db.commit()
    db.refresh(section)
    return {"id": section.id, "classId": section.class_id, "name": section.name, "capacity": section.capacity}


@router.get("/attendance/students")
def list_student_attendance(
    section_id: int,
    attendance_date: date | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[dict]:
    section = db.get(Section, section_id)
    if not section:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Section not found")
    school_id = section.school_id or db.get(SchoolClass, section.class_id).school_id
    resolve_school_id(db, current_user, school_id)
    target_date = attendance_date or date.today()
    rows = db.execute(
        select(Student, StudentAttendance)
        .join(
            StudentAttendance,
            (StudentAttendance.student_id == Student.id) & (StudentAttendance.attendance_date == target_date),
            isouter=True,
        )
        .where(Student.school_id == school_id, Student.section_id == section_id)
        .order_by(Student.roll_no, Student.full_name)
    ).all()
    return [
        {
            "studentId": student.id,
            "studentName": student.full_name,
            "sectionId": section_id,
            "date": target_date.isoformat(),
            "status": attendance.status if attendance else "unmarked",
            "source": attendance.source if attendance else None,
        }
        for student, attendance in rows
    ]


@router.post("/attendance/students")
def upsert_student_attendance(
    payload: dict,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.ADMIN, UserRole.PRINCIPAL, UserRole.TEACHER)),
) -> dict:
    section_id = int(payload.get("sectionId") or payload.get("section_id"))
    section = db.get(Section, section_id)
    if not section:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Section not found")
    class_ = db.get(SchoolClass, section.class_id)
    school_id = section.school_id or (class_.school_id if class_ else None)
    if school_id is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Section school scope not found")
    resolve_school_id(db, current_user, school_id)
    target_date = date.fromisoformat((payload.get("attendanceDate") or payload.get("attendance_date") or date.today().isoformat())[:10])
    records = payload.get("records")
    if not isinstance(records, list) or not records:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="records must be a non-empty list")
    saved = 0
    for record in records:
        student_id = int(record.get("studentId") or record.get("student_id"))
        status_value = (record.get("status") or "present").lower()
        if status_value not in {"present", "absent", "late", "excused"}:
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Unsupported attendance status")
        student = db.get(Student, student_id)
        if not student or student.school_id != school_id or student.section_id != section_id:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Student {student_id} is not in this section")
        attendance = db.scalar(
            select(StudentAttendance).where(
                StudentAttendance.school_id == school_id,
                StudentAttendance.student_id == student_id,
                StudentAttendance.attendance_date == target_date,
            )
        )
        if not attendance:
            attendance = StudentAttendance(
                school_id=school_id,
                student_id=student_id,
                section_id=section_id,
                attendance_date=target_date,
            )
            db.add(attendance)
        attendance.status = status_value
        attendance.source = payload.get("source") or "teacher_panel"
        attendance.recorded_by = current_user.id
        saved += 1
    publish_realtime_event(
        db,
        school_id=school_id,
        event_type="attendance.updated",
        channel="attendance",
        payload={"sectionId": section_id, "date": target_date.isoformat(), "saved": saved},
        actor_user=current_user,
    )
    db.commit()
    return {"schoolId": school_id, "sectionId": section_id, "date": target_date.isoformat(), "saved": saved}
