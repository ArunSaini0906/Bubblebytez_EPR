import os

import httpx
from fastapi import FastAPI
from pydantic import BaseModel, Field

from services.nlp_service import NLPResolver
from services.moderation_service import blocked_reason
from services.prediction_service import registry
from services.rag_services import SchoolMemoryStore
from services.transport_optimizer import Location, optimize_transport


app = FastAPI(title="Bubblebytez AI Service", version="1.0.0")
nlp_resolver = NLPResolver()
memory_store = SchoolMemoryStore()


class CoursePayload(BaseModel):
    id: int
    title: str


class ProgressPayload(BaseModel):
    course_id: int
    completion: float


class RecommendPayload(BaseModel):
    user_id: int
    limit: int = Field(default=5, ge=1, le=20)
    courses: list[CoursePayload] = []
    progress: list[ProgressPayload] = []


class StudentLocationPayload(BaseModel):
    user_id: int
    lat: float = Field(ge=-90, le=90)
    lng: float = Field(ge=-180, le=180)


class OptimizePayload(BaseModel):
    student_locations: list[StudentLocationPayload]
    bus_capacity: int = Field(gt=0, le=120)
    depot_lat: float = Field(default=28.6139, ge=-90, le=90)
    depot_lng: float = Field(default=77.2090, ge=-180, le=180)
    fuel_cost_per_km: float = Field(default=1.2, ge=0)
    load_efficiency_weight: float = Field(default=8.0, ge=0)


class NLPQueryPayload(BaseModel):
    query: str = Field(min_length=2, max_length=500)


class AssistantPayload(BaseModel):
    role: str
    school_id: int | None = None
    message: str = Field(min_length=2, max_length=2000)
    task: str | None = None
    context: dict = {}
    permissions: list[str] = []


class PerformancePredictionPayload(BaseModel):
    attendance: float = Field(ge=0, le=100)
    homework_completion: float = Field(ge=0, le=100)
    previous_marks: float = Field(ge=0, le=100)
    participation: float = Field(ge=0, le=100)
    test_scores: float = Field(ge=0, le=100)


class AttendancePredictionPayload(BaseModel):
    attendance: float = Field(ge=0, le=100)
    homework_completion: float = Field(ge=0, le=100)
    participation: float = Field(ge=0, le=100)


class FeeDefaultPredictionPayload(BaseModel):
    days_after_due: float = Field(default=0, ge=0, le=365)
    previous_delay_count: float = Field(default=0, ge=0, le=24)
    partial_payment_count: float = Field(default=0, ge=0, le=24)
    parent_engagement: float = Field(default=70, ge=0, le=100)


class StudentRiskPayload(PerformancePredictionPayload):
    days_after_due: float = Field(default=0, ge=0, le=365)
    previous_delay_count: float = Field(default=0, ge=0, le=24)
    partial_payment_count: float = Field(default=0, ge=0, le=24)
    parent_engagement: float = Field(default=70, ge=0, le=100)


ROLE_SYSTEM_PROMPTS = {
    "SUPER_ADMIN": "You are a SaaS platform controller. You may discuss institute lifecycle, admins, aggregate counts, aggregate finance, and aggregate assets. Never reveal individual student fee records, employee salary records, liabilities, bank data, or confidential operations.",
    "ADMIN": "You are an institute ERP copilot for the school admin with institute-level operating authority.",
    "TEACHER": "You help teachers create homework, assignments, question papers, MCQs, and teaching interventions without finance or payroll data.",
    "STUDENT": "You are a student tutor. Explain topics, create study plans, and avoid exposing other users or school operations.",
    "PARENT": "You help parents understand their child's published performance, attendance trends, and reminders without exposing internal operations.",
}


async def _openai_reply(payload: AssistantPayload, memories: list[dict]) -> str | None:
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        return None
    model = os.getenv("OPENAI_MODEL", "gpt-4.1-mini")
    system_prompt = ROLE_SYSTEM_PROMPTS.get(payload.role.upper(), "You are a role-aware educational ERP assistant.")
    content = {
        "message": payload.message,
        "task": payload.task,
        "permissions": payload.permissions,
        "context": payload.context,
        "retrievedMemory": memories,
    }
    try:
        async with httpx.AsyncClient(timeout=12.0) as client:
            response = await client.post(
                "https://api.openai.com/v1/chat/completions",
                headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
                json={
                    "model": model,
                    "messages": [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": str(content)},
                    ],
                    "temperature": 0.4,
                },
            )
            response.raise_for_status()
            data = response.json()
            return data["choices"][0]["message"]["content"]
    except Exception:
        return None


def _money_text(value: object) -> str:
    try:
        return f"Rs {float(value or 0):,.0f}"
    except (TypeError, ValueError):
        return "Rs 0"


def _deterministic_reply(payload: AssistantPayload, memories: list[dict]) -> tuple[str, list[str]]:
    role = payload.role.upper()
    message = payload.message.lower()
    context = payload.context or {}
    if role == "TEACHER":
        if "mcq" in message or "question" in message:
            return (
                "Assessment plan:\n"
                "- 10 MCQs for recall and quick misconceptions\n"
                "- 5 short-answer questions for method clarity\n"
                "- 3 application questions for transfer\n"
                "- 1 higher-order prompt for reasoning\n"
                "Use weak-student signals only for remediation planning.",
                ["Generate MCQs", "Create answer key", "Plan remediation"],
            )
        return (
            "Academic snapshot:\n"
            f"- Students in scope: {context.get('studentsInScope', 0)}\n"
            f"- Watch-list students: {len(context.get('weakStudents') or [])}\n"
            "- Next action: plan a 20-minute reteach, assign focused practice, and check results with a short exit ticket.",
            ["Generate homework", "Detect weak students", "Create assignment"],
        )
    if role == "STUDENT":
        return (
            "Start with a short concept explanation, then solve two examples, then revise with a 20-minute quiz. I will only use your own published academic context.",
            ["Explain topic", "Make study plan", "Practice quiz"],
        )
    if role == "PARENT":
        return (
            "I can summarize attendance and published report-card trends for your child and suggest practical support steps.",
            ["Attendance insight", "Performance summary", "Revision support"],
        )
    if role == "SUPER_ADMIN":
        return (
            "Platform snapshot:\n"
            f"- Institutes: {context.get('totalSchools', 0)}\n"
            f"- Students / teachers / staff: {context.get('students', 0)} / {context.get('teachers', 0)} / {context.get('staff', 0)}\n"
            f"- Aggregate collected fees: {_money_text(context.get('collectedFees'))}\n"
            f"- Pending dues: {_money_text(context.get('pendingDues'))}\n"
            f"- Assets: {context.get('assetCount', 0)} worth {_money_text(context.get('assetValue'))}\n"
            "Compare institute-wise charts first, then open the institute with the largest gap.",
            ["Compare institute finance", "Review assets", "Inspect structure"],
        )
    if role == "ACCOUNTANT":
        return (
            "Finance worklist:\n"
            f"- Paid fees: {_money_text(context.get('paidFees'))}\n"
            f"- Pending fees: {_money_text(context.get('pendingFees'))}\n"
            f"- Overdue fees: {_money_text(context.get('overdueFees'))}\n"
            f"- Payroll total: {_money_text(context.get('payrollTotal'))}\n"
            "Prioritize overdue accounts, reconcile partial payments, then export the monthly report.",
            ["Open fee ledger", "Review payroll", "Check defaulter risk"],
        )
    if role in {"ADMIN", "PRINCIPAL", "MANAGEMENT"}:
        return (
            "Institute operating snapshot:\n"
            f"- Students: {context.get('students', 0)}\n"
            f"- Staff profiles: {context.get('staff', 0)}\n"
            f"- Transport vehicles: {context.get('transportVehicles', 0)}\n"
            f"- Homework items: {context.get('homeworkItems', 0)}\n"
            f"- Pending / overdue fees: {_money_text(context.get('pendingFees'))} / {_money_text(context.get('overdueFees'))}\n"
            "Recommended focus: attendance outliers, fee follow-ups, transport occupancy, then report export.",
            ["Attendance analytics", "Finance follow-up", "Transport review"],
        )
    return (
        "I can help with role-safe ERP analytics, workload review, attendance patterns, and transport/resource optimization. Ask for a summary, an action plan, or a report-ready insight.",
        ["Attendance analytics", "Staff workload", "Transport optimization"],
    )


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "service": "ai-service"}


@app.post("/recommend")
def recommend(payload: RecommendPayload) -> dict:
    progress_map = {item.course_id: item.completion for item in payload.progress}
    scored = []
    for course in payload.courses:
        completion = progress_map.get(course.id)
        if completion is None:
            score = 0.75
            reason = "Complements current learning path"
        elif completion >= 90:
            score = 0.2
            reason = "Mastery is high; revisit only if needed"
        else:
            score = round(1 - completion / 100, 3)
            reason = "Completion gap indicates useful next practice"
        scored.append({"course_id": course.id, "title": course.title, "score": score, "reason": reason})

    scored.sort(key=lambda item: item["score"], reverse=True)
    return {"user_id": payload.user_id, "recommendations": scored[: payload.limit]}


@app.post("/transport/optimize")
def optimize(payload: OptimizePayload) -> dict:
    locations = [
        Location(user_id=item.user_id, lat=item.lat, lng=item.lng)
        for item in payload.student_locations
    ]
    routes = optimize_transport(
        students=locations,
        capacity=payload.bus_capacity,
        depot_lat=payload.depot_lat,
        depot_lng=payload.depot_lng,
        fuel_cost_per_km=payload.fuel_cost_per_km,
        load_efficiency_weight=payload.load_efficiency_weight,
    )
    return {
        "total_distance": round(sum(route["distance"] for route in routes), 2),
        "total_cost": round(sum(route["cost"] for route in routes), 2),
        "routes": routes,
    }


@app.get("/models/metrics")
def model_metrics() -> dict:
    return {
        "algorithms": registry.available_algorithms,
        "metrics": {
            name: registry._metric_dict(metric)
            for name, metric in registry.metrics.items()
        },
    }


@app.post("/predict/performance")
def predict_performance(payload: PerformancePredictionPayload) -> dict:
    return registry.performance(payload.model_dump())


@app.post("/predict/attendance")
def predict_attendance(payload: AttendancePredictionPayload) -> dict:
    return registry.attendance(payload.model_dump())


@app.post("/predict/fee-default")
def predict_fee_default(payload: FeeDefaultPredictionPayload) -> dict:
    return registry.fee_default(payload.model_dump())


@app.post("/predict/student-risk")
def predict_student_risk(payload: StudentRiskPayload) -> dict:
    return registry.student_risk(payload.model_dump())


@app.post("/nlp/query")
def resolve_nlp(payload: NLPQueryPayload) -> dict:
    return nlp_resolver.parse(payload.query)


@app.post("/assistant")
async def assistant(payload: AssistantPayload) -> dict:
    reason = blocked_reason(payload.role, payload.message)
    if reason:
        return {
            "intent": "privacy_guard",
            "reply": "I cannot provide that information for this role.",
            "suggestions": ["Ask for role-safe summary", "Open permitted module"],
            "data": {"reason": reason},
            "safety": {"blocked": True, "reason": reason},
        }

    memory_store.add(
        school_id=payload.school_id,
        role=payload.role,
        text=f"{payload.task or 'assistant'}: {payload.message}",
        metadata={"permissions": payload.permissions},
    )
    memories = memory_store.search(
        school_id=payload.school_id,
        role=payload.role,
        query=payload.message,
        limit=3,
    )
    reply = await _openai_reply(payload, memories)
    suggestions: list[str]
    if reply is None:
        reply, suggestions = _deterministic_reply(payload, memories)
    else:
        suggestions = ["Review answer", "Save prompt", "Create workflow"]
    return {
        "intent": payload.task or "assistant",
        "reply": reply,
        "suggestions": suggestions,
        "data": {"context": payload.context, "memories": memories},
        "safety": {"blocked": False, "permissions": payload.permissions},
    }
