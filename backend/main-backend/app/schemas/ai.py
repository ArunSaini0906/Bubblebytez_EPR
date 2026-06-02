from pydantic import BaseModel, Field


class RecommendRequest(BaseModel):
    user_id: int | None = None
    limit: int = Field(default=5, ge=1, le=20)


class CourseRecommendation(BaseModel):
    course_id: int
    title: str
    score: float
    reason: str


class RecommendResponse(BaseModel):
    user_id: int
    recommendations: list[CourseRecommendation]


class NLPQueryRequest(BaseModel):
    query: str = Field(min_length=2, max_length=500)
    user_id: int | None = None


class NLPQueryResponse(BaseModel):
    intent: str
    entities: dict[str, str | int | None]
    action: str
    data: dict


class NLPChatRequest(BaseModel):
    message: str = Field(min_length=2, max_length=1000)
    recipient_role: str | None = None
    school_id: int | None = None


class NLPChatResponse(BaseModel):
    intent: str
    routedTo: str
    confidence: float
    reply: str
    suggestions: list[str]
    data: dict


class AssistantRequest(BaseModel):
    message: str = Field(min_length=2, max_length=2000)
    task: str | None = Field(default=None, max_length=80)
    school_id: int | None = None
    student_id: int | None = None


class AssistantResponse(BaseModel):
    role: str
    intent: str
    reply: str
    suggestions: list[str]
    data: dict
    safety: dict
