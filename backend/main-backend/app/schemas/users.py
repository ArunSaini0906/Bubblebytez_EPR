from pydantic import BaseModel, ConfigDict, Field

from app.models import UserRole


class UserBase(BaseModel):
    role: UserRole
    school_id: int | None = None
    name: str = Field(min_length=2, max_length=120)
    email: str = Field(min_length=5, max_length=180)
    location: str | None = Field(default=None, max_length=255)
    active: bool = True


class UserCreate(UserBase):
    password: str = Field(min_length=6, max_length=128)


class UserRead(UserBase):
    id: int

    model_config = ConfigDict(from_attributes=True)


class LoginRequest(BaseModel):
    email: str
    password: str


class TokenResponse(BaseModel):
    token: str
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    user: UserRead
