import logging

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import require_roles
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_refresh_token,
    hash_password,
    verify_password,
)
from app.db.session import get_db
from app.models import User, UserRole
from app.modules.audit import record_audit_log
from app.schemas.users import LoginRequest, TokenResponse, UserCreate, UserRead


router = APIRouter(prefix="/auth", tags=["auth"])
logger = logging.getLogger(__name__)


@router.post("/register", response_model=UserRead, status_code=status.HTTP_201_CREATED)
def register(
    payload: UserCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.ADMIN)),
) -> User:
    existing = db.scalar(select(User).where(User.email == payload.email.lower()))
    if existing:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Email is already registered")
    if current_user.school_id is None:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Institute admin account is not scoped")
    if payload.school_id is not None and payload.school_id != current_user.school_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="School data is isolated by tenant")

    user = User(
        role=payload.role.value,
        school_id=current_user.school_id,
        name=payload.name,
        email=payload.email.lower(),
        password_hash=hash_password(payload.password),
        location=payload.location,
        active=payload.active,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, request: Request, db: Session = Depends(get_db)) -> TokenResponse:
    logger.info("Login attempt email=%s", payload.email.lower())
    user = db.scalar(select(User).where(User.email == payload.email.lower()))
    if not user or not user.active or not verify_password(payload.password, user.password_hash):
        logger.warning("Login failed email=%s reason=invalid_credentials", payload.email.lower())
        record_audit_log(
            db,
            action="auth.login_failed",
            user=user,
            entity="user",
            entity_id=user.id if user else None,
            metadata={"email": payload.email.lower()},
            ip_address=request.client.host if request.client else None,
        )
        db.commit()
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password")

    record_audit_log(
        db,
        action="auth.login_success",
        user=user,
        entity="user",
        entity_id=user.id,
        metadata={
            "email": payload.email.lower(),
            "role": user.role,
            "client": request.headers.get("x-client-platform") or request.headers.get("x-platform") or "web",
        },
        ip_address=request.client.host if request.client else None,
    )
    db.commit()
    token = create_access_token(subject=str(user.id), role=user.role, school_id=user.school_id)
    refresh_token = create_refresh_token(subject=str(user.id), role=user.role, school_id=user.school_id)
    user_read = UserRead.model_validate(user)
    return TokenResponse(token=token, access_token=token, refresh_token=refresh_token, user=user_read)


@router.post("/refresh", response_model=TokenResponse)
def refresh_session(payload: dict, db: Session = Depends(get_db)) -> TokenResponse:
    refresh_token = payload.get("refresh_token") or payload.get("refreshToken")
    if not refresh_token:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="refresh_token is required")
    token_payload = decode_refresh_token(refresh_token)
    if not token_payload or not token_payload.get("sub"):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired refresh token")
    user = db.get(User, int(token_payload["sub"]))
    if not user or not user.active:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User account is inactive")
    token = create_access_token(subject=str(user.id), role=user.role, school_id=user.school_id)
    next_refresh_token = create_refresh_token(subject=str(user.id), role=user.role, school_id=user.school_id)
    user_read = UserRead.model_validate(user)
    return TokenResponse(token=token, access_token=token, refresh_token=next_refresh_token, user=user_read)
