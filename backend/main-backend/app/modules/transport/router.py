import logging

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_roles
from app.db.session import get_db
from app.models import OptimizedRoute, School, Student, StudentLocation, TransportRoute, User, UserRole
from app.modules.ai.client import post_to_ai_service
from app.modules.realtime.router import publish_realtime_event
from app.modules.tenant import resolve_school_id
from app.modules.transport.optimizer import optimize_routes
from app.schemas.transport import (
    OptimizeTransportRequest,
    OptimizeTransportResponse,
    OptimizedRouteRead,
    StudentLocationInput,
    StudentLocationRead,
    TransportRouteCreate,
    TransportRouteRead,
)


logger = logging.getLogger(__name__)
router = APIRouter(prefix="/transport", tags=["transport"])


def _optional_school_scope(db: Session, current_user: User, requested_school_id: int | None) -> int | None:
    if current_user.role == UserRole.SUPER_ADMIN.value and requested_school_id is None:
        return None
    return resolve_school_id(db, current_user, requested_school_id)


@router.get("/routes", response_model=list[TransportRouteRead])
def list_routes(
    school_id: int | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[TransportRoute | dict]:
    scoped_school_id = _optional_school_scope(db, current_user, school_id)
    query = select(TransportRoute).order_by(TransportRoute.school_id, TransportRoute.vehicle)
    if scoped_school_id is not None:
        query = query.where(TransportRoute.school_id == scoped_school_id)
    routes = list(db.scalars(query).all())
    if current_user.role == UserRole.SUPER_ADMIN.value:
        return [
            {
                "id": route.id,
                "school_id": route.school_id,
                "vehicle": route.vehicle,
                "capacity": route.capacity,
                "cost": None,
            }
            for route in routes
        ]
    return routes


@router.post("/routes", response_model=TransportRouteRead, status_code=status.HTTP_201_CREATED)
def create_route(
    payload: TransportRouteCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.ADMIN, UserRole.TRANSPORT_MANAGER)),
) -> TransportRoute:
    scoped_school_id = resolve_school_id(db, current_user, payload.school_id)
    route = TransportRoute(school_id=scoped_school_id, vehicle=payload.vehicle, capacity=payload.capacity, cost=payload.cost)
    db.add(route)
    db.commit()
    db.refresh(route)
    return route


@router.get("/locations", response_model=list[StudentLocationRead])
def list_student_locations(
    school_id: int | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[StudentLocationRead]:
    scoped_school_id = resolve_school_id(db, current_user, school_id)
    rows = db.execute(
        select(User.id, Student.lat, Student.lng, Student.full_name)
        .join(User, User.id == Student.user_id)
        .where(Student.school_id == scoped_school_id, Student.lat.is_not(None), Student.lng.is_not(None))
        .order_by(Student.full_name)
    ).all()
    if not rows:
        rows = db.execute(
            select(StudentLocation.user_id, StudentLocation.lat, StudentLocation.lng, User.name)
            .join(User, User.id == StudentLocation.user_id)
            .where(User.school_id == scoped_school_id)
            .order_by(User.name)
        ).all()
    return [
        StudentLocationRead(user_id=user_id, lat=lat, lng=lng, name=name)
        for user_id, lat, lng, name in rows
    ]


@router.post("/locations", response_model=StudentLocationRead)
def upsert_student_location(
    payload: StudentLocationInput,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> StudentLocationRead:
    if current_user.role == UserRole.STUDENT.value and current_user.id != payload.user_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Students can only update their own location")
    if current_user.role not in {
        UserRole.ADMIN.value,
        UserRole.TEACHER.value,
        UserRole.STUDENT.value,
        UserRole.TRANSPORT_MANAGER.value,
        UserRole.BUS_OPERATOR.value,
    }:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Insufficient permissions")

    user = db.get(User, payload.user_id)
    if not user or user.role != UserRole.STUDENT.value:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="user_id must reference a student")
    resolve_school_id(db, current_user, user.school_id)

    location = db.get(StudentLocation, payload.user_id)
    if location:
        location.school_id = user.school_id
        location.lat = payload.lat
        location.lng = payload.lng
    else:
        location = StudentLocation(user_id=payload.user_id, school_id=user.school_id, lat=payload.lat, lng=payload.lng)
        db.add(location)
    db.commit()
    db.refresh(location)
    return StudentLocationRead(user_id=user.id, lat=location.lat, lng=location.lng, name=user.name)


@router.post("/optimize", response_model=OptimizeTransportResponse)
async def optimize_transport(
    payload: OptimizeTransportRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.ADMIN, UserRole.TEACHER, UserRole.TRANSPORT_MANAGER, UserRole.BUS_OPERATOR)),
) -> OptimizeTransportResponse:
    scoped_school_id = resolve_school_id(db, current_user, payload.school_id)
    school = db.get(School, scoped_school_id)
    depot_lat = school.lat if school and school.lat is not None else payload.depot_lat
    depot_lng = school.lng if school and school.lng is not None else payload.depot_lng
    routes = list(
        db.scalars(
            select(TransportRoute)
            .where(TransportRoute.school_id == scoped_school_id)
            .order_by(TransportRoute.id)
        ).all()
    )
    selected_routes = [route for route in routes if not payload.route_ids or route.id in payload.route_ids]
    capacity = payload.bus_capacity or (selected_routes[0].capacity if selected_routes else 40)

    students = payload.student_locations
    if students is None:
        students = [
            StudentLocationInput(user_id=user_id, lat=lat, lng=lng)
            for user_id, lat, lng in db.execute(
                select(User.id, Student.lat, Student.lng)
                .join(User, User.id == Student.user_id)
                .where(Student.school_id == scoped_school_id, Student.lat.is_not(None), Student.lng.is_not(None))
            ).all()
        ]
        if not students:
            students = [
                StudentLocationInput(user_id=location.user_id, lat=location.lat, lng=location.lng)
                for location in db.scalars(
                    select(StudentLocation)
                    .join(User, User.id == StudentLocation.user_id)
                    .where(User.school_id == scoped_school_id)
                ).all()
            ]

    if not students:
        return OptimizeTransportResponse(
            total_distance=0,
            total_cost=0,
            routes=[],
            school_location={"lat": float(depot_lat), "lng": float(depot_lng)},
        )

    response_routes: list[OptimizedRouteRead] = []

    ai_response = await post_to_ai_service(
        "/transport/optimize",
        {
            "student_locations": [student.model_dump() for student in students],
            "bus_capacity": capacity,
            "depot_lat": depot_lat,
            "depot_lng": depot_lng,
            "fuel_cost_per_km": payload.fuel_cost_per_km,
            "load_efficiency_weight": payload.load_efficiency_weight,
        },
    )

    if ai_response and "routes" in ai_response:
        for idx, plan in enumerate(ai_response["routes"]):
            route = selected_routes[idx] if idx < len(selected_routes) else None
            ordered_stops = [StudentLocationInput(**stop) for stop in plan.get("ordered_stops", [])]
            response_routes.append(
                OptimizedRouteRead(
                    route_id=route.id if route else None,
                    vehicle=route.vehicle if route else None,
                    distance=round(float(plan.get("distance", 0)), 2),
                    cost=round(float(plan.get("cost", 0)), 2),
                    assigned_students=[int(item) for item in plan.get("assigned_students", [])],
                    ordered_stops=ordered_stops,
                )
            )
    else:
        base_costs = [route.cost for route in selected_routes] if selected_routes else None
        plans = optimize_routes(
            students=students,
            capacity=capacity,
            depot_lat=depot_lat,
            depot_lng=depot_lng,
            fuel_cost_per_km=payload.fuel_cost_per_km,
            load_efficiency_weight=payload.load_efficiency_weight,
            route_base_costs=base_costs,
        )
        for idx, plan in enumerate(plans):
            route = selected_routes[idx] if idx < len(selected_routes) else None
            response_routes.append(
                OptimizedRouteRead(
                    route_id=route.id if route else None,
                    vehicle=route.vehicle if route else None,
                    distance=plan.distance,
                    cost=plan.cost,
                    assigned_students=plan.assigned_students,
                    ordered_stops=plan.ordered_stops,
                )
            )

    for route_plan in response_routes:
        db.add(
            OptimizedRoute(
                school_id=scoped_school_id,
                route_id=route_plan.route_id,
                distance=route_plan.distance,
                cost=route_plan.cost,
                route_payload={
                    "assigned_students": route_plan.assigned_students,
                    "ordered_stops": [stop.model_dump() for stop in route_plan.ordered_stops],
                },
            )
        )

    total_distance = round(sum(route.distance for route in response_routes), 2)
    total_cost = round(sum(route.cost for route in response_routes), 2)
    publish_realtime_event(
        db,
        school_id=scoped_school_id,
        event_type="transport.optimized",
        channel="analytics",
        payload={"routes": len(response_routes), "totalDistance": total_distance, "totalCost": total_cost},
        actor_user=current_user,
    )
    db.commit()
    logger.info("Optimized %s student stops into %s route plans", len(students), len(response_routes))
    return OptimizeTransportResponse(
        total_distance=total_distance,
        total_cost=total_cost,
        routes=response_routes,
        school_location={"lat": float(depot_lat), "lng": float(depot_lng)},
    )
