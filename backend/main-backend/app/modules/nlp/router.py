from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models import BookInventory, Course, Progress, School, StaffProfile, Student, StudentFee, TransportRoute, User, UserRole
from app.modules.ai.client import post_to_ai_service
from app.modules.nlp.service import classify_query, route_chat, suggestions_for_role
from app.modules.tenant import resolve_school_id
from app.schemas.ai import NLPChatRequest, NLPChatResponse, NLPQueryRequest, NLPQueryResponse


router = APIRouter(prefix="/nlp", tags=["nlp"])
FINANCE_ASSISTANT_ROLES = {
    UserRole.ADMIN.value,
    UserRole.ACCOUNTANT.value,
    UserRole.PRINCIPAL.value,
    UserRole.MANAGEMENT.value,
}


def _authorize_target_user(db: Session, current_user: User, target_user_id: int) -> User:
    target = db.get(User, target_user_id)
    if not target:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Target user not found")
    if target_user_id == current_user.id:
        return target
    if current_user.role not in {UserRole.ADMIN.value, UserRole.TEACHER.value}:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Insufficient permissions")
    if target.school_id != current_user.school_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="School data is isolated by tenant")
    return target


@router.post("/query", response_model=NLPQueryResponse)
async def resolve_query(
    payload: NLPQueryRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> NLPQueryResponse:
    ai_parse = await post_to_ai_service("/nlp/query", {"query": payload.query})
    if ai_parse and "intent" in ai_parse:
        intent = ai_parse["intent"]
        entities = ai_parse.get("entities", {})
    else:
        intent, entities = classify_query(payload.query)

    target_user_id = int(entities.get("student_id") or payload.user_id or current_user.id)
    target_user = _authorize_target_user(db, current_user, target_user_id)
    action = "none"
    data: dict = {}

    if intent == "progress_report":
        query = (
            select(Progress, Course)
            .join(Course, Course.id == Progress.course_id)
            .where(Progress.user_id == target_user_id, Progress.school_id == target_user.school_id)
        )
        course_name = entities.get("course_name")
        if course_name:
            query = query.where(Course.title.ilike(f"%{course_name}%"))
        rows = db.execute(query).all()
        action = "/progress"
        data = {
            "user_id": target_user_id,
            "progress": [
                {"course_id": progress.course_id, "course": course.title, "completion": progress.completion}
                for progress, course in rows
            ],
        }
    elif intent == "check_course":
        course_name = entities.get("course_name")
        query = select(Course).where(Course.school_id == target_user.school_id).order_by(Course.title)
        if course_name:
            query = query.where(Course.title.ilike(f"%{course_name}%"))
        data = {"courses": [{"id": course.id, "title": course.title} for course in db.scalars(query).all()]}
        action = "/courses"
    elif intent == "transport_query":
        route_query = select(TransportRoute).order_by(TransportRoute.vehicle)
        if current_user.role != UserRole.SUPER_ADMIN.value:
            route_query = route_query.where(TransportRoute.school_id == current_user.school_id)
        routes = db.scalars(route_query).all()
        data = {
            "routes": [
                {
                    "id": route.id,
                    "schoolId": route.school_id,
                    "vehicle": route.vehicle,
                    "capacity": route.capacity,
                    "cost": None if current_user.role == UserRole.SUPER_ADMIN.value else route.cost,
                }
                for route in routes
            ]
        }
        action = "/transport/routes"
    else:
        action = "student_support_queue"
        data = {
            "message": "Question classified for teacher follow-up",
            "query": payload.query,
        }

    return NLPQueryResponse(intent=intent, entities=entities, action=action, data=data)


@router.post("/chat", response_model=NLPChatResponse)
def role_chat(
    payload: NLPChatRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> NLPChatResponse:
    intent, entities, routed_role, confidence = route_chat(payload.message, payload.recipient_role)
    valid_roles = {role.value for role in UserRole}
    if routed_role not in valid_roles:
        routed_role = "TEACHER"

    scoped_school_id: int | None = None
    if current_user.role != UserRole.SUPER_ADMIN.value or payload.school_id is not None:
        scoped_school_id = resolve_school_id(db, current_user, payload.school_id)

    data: dict = {"fromRole": current_user.role, "schoolId": scoped_school_id}
    reply = "I routed this request to the right ERP role."

    if intent == "fee_query":
        if current_user.role not in FINANCE_ASSISTANT_ROLES:
            data["permissionDenied"] = True
            reply = "I cannot expose finance, fee, payroll, or dues information to this role."
            return NLPChatResponse(
                intent=intent,
                routedTo="ACCOUNTANT",
                confidence=round(confidence, 2),
                reply=reply,
                suggestions=suggestions_for_role(current_user.role),
                data=data,
            )
        query = select(
            func.coalesce(func.sum(StudentFee.amount).filter(StudentFee.status == "paid"), 0),
            func.coalesce(func.sum(StudentFee.amount).filter(StudentFee.status == "pending"), 0),
        )
        if scoped_school_id is not None:
            query = query.where(StudentFee.school_id == scoped_school_id)
        paid, pending = db.execute(query).one()
        data.update({"paidFees": float(paid or 0), "pendingFees": float(pending or 0)})
        reply = f"Finance summary: paid fees are {float(paid or 0):.2f}, pending fees are {float(pending or 0):.2f}."
    elif intent == "transport_query":
        route_query = select(TransportRoute).order_by(TransportRoute.school_id, TransportRoute.vehicle)
        if scoped_school_id is not None:
            route_query = route_query.where(TransportRoute.school_id == scoped_school_id)
        routes = db.scalars(route_query).all()
        data["routes"] = [
            {
                "id": route.id,
                "schoolId": route.school_id,
                "vehicle": route.vehicle,
                "capacity": route.capacity,
                "cost": None if current_user.role == UserRole.SUPER_ADMIN.value else route.cost,
            }
            for route in routes
        ]
        reply = f"I found {len(routes)} active transport routes for transport review."
    elif intent == "library_query":
        query = select(func.count(BookInventory.id), func.coalesce(func.sum(BookInventory.available_copies), 0))
        if scoped_school_id is not None:
            query = query.where(BookInventory.school_id == scoped_school_id)
        books, available = db.execute(query).one()
        data.update({"titles": int(books or 0), "availableCopies": int(available or 0)})
        reply = f"Library summary: {int(books or 0)} titles with {int(available or 0)} available copies."
    elif intent in {"progress_report", "attendance_query", "check_course", "ask_doubt"}:
        student_query = select(func.count(Student.id))
        if scoped_school_id is not None:
            student_query = student_query.where(Student.school_id == scoped_school_id)
        student_count = db.scalar(student_query) or 0
        data["studentsInScope"] = int(student_count)
        reply = f"Academic request routed to {routed_role}. There are {student_count} students in the current scope."
    elif intent == "admin_support":
        if current_user.role == UserRole.SUPER_ADMIN.value and scoped_school_id is None:
            school_query = select(func.count(School.id), func.count(School.id).filter(School.active.is_(True)))
            total_schools, active_schools = db.execute(school_query).one()
            data.update({"totalSchools": int(total_schools or 0), "activeSchools": int(active_schools or 0)})
            reply = f"Platform summary: {int(active_schools or 0)} active schools out of {int(total_schools or 0)} total."
        else:
            school = db.get(School, scoped_school_id)
            data.update({"schoolId": scoped_school_id, "schoolName": school.name if school else None})
            reply = f"School admin request routed for {school.name if school else 'this institute'}."

    if current_user.role == UserRole.SUPER_ADMIN.value and scoped_school_id is None:
        staff_count = db.scalar(select(func.count(StaffProfile.id))) or 0
        data["globalStaff"] = int(staff_count)

    return NLPChatResponse(
        intent=intent,
        routedTo=routed_role,
        confidence=round(confidence, 2),
        reply=reply,
        suggestions=suggestions_for_role(routed_role),
        data=data,
    )
