from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import School, User, UserRole


def resolve_school_id(db: Session, current_user: User, requested_school_id: int | None = None) -> int:
    if current_user.role == UserRole.SUPER_ADMIN.value:
        if requested_school_id is None:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="school_id is required for platform-level structural access",
            )
        school = db.get(School, requested_school_id)
        if not school:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="School not found")
        return school.id

    if current_user.school_id is None:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="User is not assigned to an institute")

    if requested_school_id is not None and requested_school_id != current_user.school_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="School data is isolated by tenant")
    return current_user.school_id


def can_monitor_library(current_user: User) -> bool:
    return current_user.role in {
        UserRole.ADMIN.value,
        UserRole.LIBRARIAN.value,
    }
