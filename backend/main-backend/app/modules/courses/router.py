from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.api.deps import get_current_user, require_roles
from app.db.session import get_db
from app.models import Course, User, UserRole
from app.modules.tenant import resolve_school_id
from app.schemas.courses import CourseCreate, CourseRead


router = APIRouter(prefix="/courses", tags=["courses"])


@router.get("", response_model=list[CourseRead])
def list_courses(
    school_id: int | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[Course]:
    scoped_school_id = resolve_school_id(db, current_user, school_id)
    return list(
        db.scalars(
            select(Course)
            .options(selectinload(Course.teacher))
            .where(Course.school_id == scoped_school_id)
            .order_by(Course.title)
        ).all()
    )


@router.post("", response_model=CourseRead, status_code=status.HTTP_201_CREATED)
def create_course(
    payload: CourseCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.ADMIN, UserRole.TEACHER)),
) -> Course:
    scoped_school_id = resolve_school_id(db, current_user, payload.school_id)
    teacher_id = payload.teacher_id or (current_user.id if current_user.role == UserRole.TEACHER.value else None)
    if teacher_id:
        teacher = db.get(User, teacher_id)
        if not teacher or teacher.role != UserRole.TEACHER.value:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="teacher_id must reference a teacher")
        if teacher.school_id != scoped_school_id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="School data is isolated by tenant")

    course = Course(school_id=scoped_school_id, title=payload.title, teacher_id=teacher_id)
    db.add(course)
    db.commit()
    db.refresh(course)
    return course


@router.get("/{course_id}", response_model=CourseRead)
def get_course(
    course_id: int,
    school_id: int | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Course:
    scoped_school_id = resolve_school_id(db, current_user, school_id)
    course = db.scalar(
        select(Course).options(selectinload(Course.teacher)).where(Course.id == course_id, Course.school_id == scoped_school_id)
    )
    if not course:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Course not found")
    return course
