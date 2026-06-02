from __future__ import annotations

from dataclasses import dataclass
from math import atan2, cos, radians, sin, sqrt


@dataclass
class Location:
    user_id: int
    lat: float
    lng: float


def haversine_km(a_lat: float, a_lng: float, b_lat: float, b_lng: float) -> float:
    radius = 6371.0
    dlat = radians(b_lat - a_lat)
    dlng = radians(b_lng - a_lng)
    lat1 = radians(a_lat)
    lat2 = radians(b_lat)
    value = sin(dlat / 2) ** 2 + cos(lat1) * cos(lat2) * sin(dlng / 2) ** 2
    return 2 * radius * atan2(sqrt(value), sqrt(1 - value))


def _centroid(points: list[Location]) -> tuple[float, float]:
    return (
        sum(point.lat for point in points) / len(points),
        sum(point.lng for point in points) / len(points),
    )


def kmeans_capacity_clusters(students: list[Location], capacity: int) -> list[list[Location]]:
    if not students:
        return []
    cluster_count = max(1, (len(students) + capacity - 1) // capacity)
    ordered = sorted(students, key=lambda item: (item.lat, item.lng, item.user_id))
    stride = max(1, len(ordered) // cluster_count)
    centroids = [(item.lat, item.lng) for item in ordered[::stride][:cluster_count]]

    clusters: list[list[Location]] = [[] for _ in centroids]
    for _ in range(12):
        clusters = [[] for _ in centroids]
        for student in ordered:
            choices = sorted(
                range(len(centroids)),
                key=lambda idx: haversine_km(student.lat, student.lng, centroids[idx][0], centroids[idx][1]),
            )
            target = next((idx for idx in choices if len(clusters[idx]) < capacity), choices[0])
            clusters[target].append(student)
        centroids = [
            _centroid(cluster) if cluster else centroids[idx]
            for idx, cluster in enumerate(clusters)
        ]

    return [cluster for cluster in clusters if cluster]


def shortest_stop_order(cluster: list[Location], depot_lat: float, depot_lng: float) -> tuple[float, list[Location]]:
    remaining = cluster[:]
    ordered: list[Location] = []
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
    return round(distance, 2), ordered


def optimize_transport(
    students: list[Location],
    capacity: int,
    depot_lat: float,
    depot_lng: float,
    fuel_cost_per_km: float,
    load_efficiency_weight: float,
) -> list[dict]:
    routes = []
    for cluster in kmeans_capacity_clusters(students, capacity):
        distance, ordered = shortest_stop_order(cluster, depot_lat, depot_lng)
        load_ratio = min(1.0, len(cluster) / capacity)
        cost = distance * fuel_cost_per_km + (1.0 - load_ratio) * load_efficiency_weight
        routes.append(
            {
                "distance": distance,
                "cost": round(cost, 2),
                "assigned_students": [student.user_id for student in ordered],
                "ordered_stops": [
                    {"user_id": student.user_id, "lat": student.lat, "lng": student.lng}
                    for student in ordered
                ],
            }
        )
    return sorted(routes, key=lambda item: item["cost"])
