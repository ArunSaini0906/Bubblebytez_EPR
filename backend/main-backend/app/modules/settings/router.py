from datetime import date

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import require_roles
from app.db.session import get_db
from app.models import AcademicYear, AppSetting, School, User, UserRole
from app.modules.tenant import resolve_school_id


router = APIRouter(prefix="/settings", tags=["settings"])

DEFAULT_PERMISSIONS = {
    "SUPER_ADMIN": ["platform:schools", "platform:admins", "platform:counts", "platform:structure"],
    "ADMIN": ["monitoring", "academics:write", "finance:write", "settings:write"],
    "PRINCIPAL": ["monitoring", "academics:review", "staff:review", "finance:read"],
    "MANAGEMENT": ["monitoring", "analytics:read", "finance:read"],
    "TEACHER": ["academics:write", "portal:write"],
    "ACCOUNTANT": ["finance:write", "reports:finance"],
    "HR": ["staff:write", "attendance:staff", "performance:write"],
    "LIBRARIAN": ["library:write"],
    "TRANSPORT_MANAGER": ["transport:write", "safety:write"],
    "BUS_OPERATOR": ["transport:write", "staff:self"],
    "SECURITY_GUARD": ["security:write", "visitor:write"],
    "STAFF": ["staff:self"],
    "STUDENT": ["portal:read"],
    "PARENT": ["portal:read"],
}


def _upsert_setting(db: Session, school_id: int, key: str, value: dict) -> AppSetting:
    setting = db.scalar(select(AppSetting).where(AppSetting.school_id == school_id, AppSetting.key == key))
    if setting:
        setting.value = value
    else:
        setting = AppSetting(school_id=school_id, key=key, value=value)
        db.add(setting)
    return setting


@router.get("")
def get_settings_panel(
    school_id: int | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.ADMIN, UserRole.PRINCIPAL, UserRole.MANAGEMENT)),
) -> dict:
    scoped_school_id = resolve_school_id(db, current_user, school_id)
    school = db.get(School, scoped_school_id)
    if not school:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="School not found")
    settings = {
        setting.key: setting.value
        for setting in db.scalars(select(AppSetting).where(AppSetting.school_id == scoped_school_id)).all()
    }
    academic_year = db.scalar(
        select(AcademicYear)
        .where(AcademicYear.school_id == scoped_school_id, AcademicYear.is_active.is_(True))
        .order_by(AcademicYear.id.desc())
    )
    return {
        "school": {
            "id": school.id,
            "name": school.name,
            "address": school.address,
            "city": school.city,
            "logoUrl": school.logo_url,
            "lat": school.lat,
            "lng": school.lng,
        },
        "rolesPermissions": settings.get("roles_permissions", DEFAULT_PERMISSIONS),
        "academicYear": {
            "id": academic_year.id,
            "name": academic_year.name,
            "startsOn": academic_year.starts_on.isoformat(),
            "endsOn": academic_year.ends_on.isoformat(),
            "isActive": academic_year.is_active,
        }
        if academic_year
        else None,
    }


@router.put("/school")
def update_school_info(
    payload: dict,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.ADMIN)),
) -> dict:
    school_id = resolve_school_id(db, current_user, payload.get("school_id") or payload.get("schoolId"))
    school = db.get(School, school_id)
    if not school:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="School not found")
    for field in ["name", "address", "city", "lat", "lng"]:
        if field in payload:
            setattr(school, field, payload[field])
    if "logoUrl" in payload or "logo_url" in payload:
        school.logo_url = payload.get("logoUrl") or payload.get("logo_url")
    db.commit()
    db.refresh(school)
    return {"id": school.id, "name": school.name, "address": school.address, "city": school.city, "logoUrl": school.logo_url}


@router.put("/logo")
def update_logo(
    payload: dict,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.ADMIN)),
) -> dict:
    school_id = resolve_school_id(db, current_user, payload.get("school_id") or payload.get("schoolId"))
    logo_url = payload.get("logoUrl") or payload.get("logo_url")
    if not logo_url:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="logoUrl is required")
    school = db.get(School, school_id)
    if not school:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="School not found")
    school.logo_url = logo_url
    db.commit()
    return {"schoolId": school.id, "logoUrl": school.logo_url}


@router.put("/roles-permissions")
def update_roles_permissions(
    payload: dict,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.ADMIN)),
) -> dict:
    school_id = resolve_school_id(db, current_user, payload.get("school_id") or payload.get("schoolId"))
    permissions = payload.get("rolesPermissions") or payload.get("roles_permissions")
    if not isinstance(permissions, dict):
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="rolesPermissions must be an object")
    _upsert_setting(db, school_id, "roles_permissions", permissions)
    db.commit()
    return {"schoolId": school_id, "rolesPermissions": permissions}


@router.put("/academic-year")
def upsert_academic_year(
    payload: dict,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.ADMIN)),
) -> dict:
    school_id = resolve_school_id(db, current_user, payload.get("school_id") or payload.get("schoolId"))
    name = payload.get("name")
    starts_on = payload.get("startsOn") or payload.get("starts_on")
    ends_on = payload.get("endsOn") or payload.get("ends_on")
    if not name or not starts_on or not ends_on:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="name, startsOn, and endsOn are required")
    db.execute(
        AcademicYear.__table__.update()
        .where(AcademicYear.school_id == school_id)
        .values(is_active=False)
    )
    year = AcademicYear(
        school_id=school_id,
        name=name,
        starts_on=date.fromisoformat(starts_on[:10]),
        ends_on=date.fromisoformat(ends_on[:10]),
        is_active=True,
    )
    db.add(year)
    db.commit()
    db.refresh(year)
    return {
        "id": year.id,
        "schoolId": year.school_id,
        "name": year.name,
        "startsOn": year.starts_on.isoformat(),
        "endsOn": year.ends_on.isoformat(),
        "isActive": year.is_active,
    }
