from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.api.deps import get_current_user, require_roles
from app.db.session import get_db
from app.models import Course, Enrollment, Progress, User, UserRole
from app.modules.tenant import resolve_school_id
from app.schemas.courses import EnrollmentCreate, EnrollmentRead, ProgressRead, ProgressUpsert


router = APIRouter(tags=["enrollments"])


@router.get("/enrollments", response_model=list[EnrollmentRead])
def list_enrollments(
    user_id: int | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[Enrollment]:
    target_user_id = user_id or current_user.id
    if target_user_id != current_user.id and current_user.role not in {UserRole.ADMIN.value, UserRole.TEACHER.value}:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Insufficient permissions")
    target_user = db.get(User, target_user_id)
    if not target_user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    resolve_school_id(db, current_user, target_user.school_id)

    return list(
        db.scalars(
            select(Enrollment)
            .options(selectinload(Enrollment.course))
            .where(Enrollment.user_id == target_user_id, Enrollment.school_id == target_user.school_id)
            .order_by(Enrollment.created_at.desc())
        ).all()
    )


@router.post("/enrollments", response_model=EnrollmentRead, status_code=status.HTTP_201_CREATED)
def create_enrollment(
    payload: EnrollmentCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.ADMIN, UserRole.TEACHER)),
) -> Enrollment:
    user = db.get(User, payload.user_id)
    course = db.get(Course, payload.course_id)
    if not user or user.role != UserRole.STUDENT.value:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="user_id must reference a student")
    if not course:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="course_id does not exist")
    school_id = resolve_school_id(db, current_user, user.school_id)
    if course.school_id != school_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="School data is isolated by tenant")

    existing = db.scalar(
        select(Enrollment).where(
            Enrollment.school_id == school_id,
            Enrollment.user_id == payload.user_id,
            Enrollment.course_id == payload.course_id,
        )
    )
    if existing:
        return existing

    enrollment = Enrollment(school_id=school_id, user_id=payload.user_id, course_id=payload.course_id)
    db.add(enrollment)
    db.commit()
    db.refresh(enrollment)
    return enrollment


@router.get("/progress", response_model=list[ProgressRead])
def list_progress(
    user_id: int | None = None,
    course_id: int | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[Progress]:
    target_user_id = user_id or current_user.id
    if target_user_id != current_user.id and current_user.role not in {UserRole.ADMIN.value, UserRole.TEACHER.value}:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Insufficient permissions")
    target_user = db.get(User, target_user_id)
    if not target_user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    resolve_school_id(db, current_user, target_user.school_id)

    query = (
        select(Progress)
        .options(selectinload(Progress.course))
        .where(Progress.user_id == target_user_id, Progress.school_id == target_user.school_id)
        .order_by(Progress.updated_at.desc())
    )
    if course_id:
        query = query.where(Progress.course_id == course_id)
    return list(db.scalars(query).all())


@router.post("/progress", response_model=ProgressRead)
def upsert_progress(
    payload: ProgressUpsert,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.ADMIN, UserRole.TEACHER)),
) -> Progress:
    user = db.get(User, payload.user_id)
    course = db.get(Course, payload.course_id)
    if not user or not course:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid user_id or course_id")
    school_id = resolve_school_id(db, current_user, user.school_id)
    if course.school_id != school_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="School data is isolated by tenant")

    progress = db.scalar(
        select(Progress).where(
            Progress.school_id == school_id,
            Progress.user_id == payload.user_id,
            Progress.course_id == payload.course_id,
        )
    )
    if progress:
        progress.completion = payload.completion
    else:
        progress = Progress(
            school_id=school_id,
            user_id=payload.user_id,
            course_id=payload.course_id,
            completion=payload.completion,
        )
        db.add(progress)

    db.commit()
    db.refresh(progress)
    return progress
