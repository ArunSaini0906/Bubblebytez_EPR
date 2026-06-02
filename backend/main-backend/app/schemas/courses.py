from pydantic import BaseModel, ConfigDict, Field

from app.schemas.users import UserRead


class CourseCreate(BaseModel):
    title: str = Field(min_length=2, max_length=180)
    school_id: int | None = None
    teacher_id: int | None = None


class CourseRead(BaseModel):
    id: int
    school_id: int | None
    title: str
    teacher_id: int | None
    teacher: UserRead | None = None

    model_config = ConfigDict(from_attributes=True)


class EnrollmentCreate(BaseModel):
    user_id: int
    course_id: int


class EnrollmentRead(BaseModel):
    id: int
    school_id: int | None
    user_id: int
    course_id: int
    course: CourseRead | None = None

    model_config = ConfigDict(from_attributes=True)


class ProgressUpsert(BaseModel):
    user_id: int
    course_id: int
    completion: float = Field(ge=0, le=100)


class ProgressRead(BaseModel):
    id: int
    school_id: int | None
    user_id: int
    course_id: int
    completion: float
    course: CourseRead | None = None

    model_config = ConfigDict(from_attributes=True)
