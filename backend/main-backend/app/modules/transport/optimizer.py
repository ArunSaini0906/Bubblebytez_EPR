from __future__ import annotations

from dataclasses import dataclass
from math import atan2, cos, radians, sin, sqrt

from app.schemas.transport import StudentLocationInput


@dataclass
class RoutePlan:
    distance: float
    cost: float
    assigned_students: list[int]
    ordered_stops: list[StudentLocationInput]


def haversine_km(a_lat: float, a_lng: float, b_lat: float, b_lng: float) -> float:
    radius = 6371.0
    dlat = radians(b_lat - a_lat)
    dlng = radians(b_lng - a_lng)
    lat1 = radians(a_lat)
    lat2 = radians(b_lat)
    value = sin(dlat / 2) ** 2 + cos(lat1) * cos(lat2) * sin(dlng / 2) ** 2
    return 2 * radius * atan2(sqrt(value), sqrt(1 - value))


def _centroid(points: list[StudentLocationInput]) -> tuple[float, float]:
    return (
        sum(point.lat for point in points) / len(points),
        sum(point.lng for point in points) / len(points),
    )


def _cluster_students(students: list[StudentLocationInput], capacity: int) -> list[list[StudentLocationInput]]:
    if not students:
        return []
    cluster_count = max(1, (len(students) + capacity - 1) // capacity)
    sorted_students = sorted(students, key=lambda point: (point.lat, point.lng, point.user_id))
    centroids = [
        (student.lat, student.lng)
        for student in sorted_students[:: max(1, len(sorted_students) // cluster_count)][:cluster_count]
    ]

    clusters: list[list[StudentLocationInput]] = [[] for _ in centroids]
    for _ in range(12):
        clusters = [[] for _ in centroids]
        for student in sorted_students:
            ranked = sorted(
                range(len(centroids)),
                key=lambda idx: haversine_km(student.lat, student.lng, centroids[idx][0], centroids[idx][1]),
            )
            target = next((idx for idx in ranked if len(clusters[idx]) < capacity), ranked[0])
            clusters[target].append(student)
        centroids = [
            _centroid(cluster) if cluster else centroids[idx]
            for idx, cluster in enumerate(clusters)
        ]

    return [cluster for cluster in clusters if cluster]


def _nearest_route(
    stops: list[StudentLocationInput],
    depot_lat: float,
    depot_lng: float,
) -> tuple[float, list[StudentLocationInput]]:
    remaining = stops[:]
    ordered: list[StudentLocationInput] = []
    current_lat, current_lng = depot_lat, depot_lng
    distance = 0.0

    while remaining:
        nearest = min(
            remaining,
            key=lambda stop: haversine_km(current_lat, current_lng, stop.lat, stop.lng),
        )
        distance += haversine_km(current_lat, current_lng, nearest.lat, nearest.lng)
        ordered.append(nearest)
        remaining.remove(nearest)
        current_lat, current_lng = nearest.lat, nearest.lng

    distance += haversine_km(current_lat, current_lng, depot_lat, depot_lng)
    return distance, ordered


def optimize_routes(
    students: list[StudentLocationInput],
    capacity: int,
    depot_lat: float,
    depot_lng: float,
    fuel_cost_per_km: float,
    load_efficiency_weight: float,
    route_base_costs: list[float] | None = None,
) -> list[RoutePlan]:
    clusters = _cluster_students(students, capacity)
    plans: list[RoutePlan] = []

    for idx, cluster in enumerate(clusters):
        distance, ordered = _nearest_route(cluster, depot_lat, depot_lng)
        load_ratio = min(1.0, len(cluster) / capacity)
        efficiency_penalty = (1.0 - load_ratio) * load_efficiency_weight
        base_cost = (route_base_costs or [0.0])[idx] if route_base_costs and idx < len(route_base_costs) else 0.0
        cost = base_cost + distance * fuel_cost_per_km + efficiency_penalty
        plans.append(
            RoutePlan(
                distance=round(distance, 2),
                cost=round(cost, 2),
                assigned_students=[student.user_id for student in ordered],
                ordered_stops=ordered,
            )
        )

    return sorted(plans, key=lambda route: route.cost)
