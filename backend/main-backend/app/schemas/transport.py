from pydantic import BaseModel, ConfigDict, Field


class TransportRouteCreate(BaseModel):
    school_id: int | None = None
    vehicle: str = Field(min_length=2, max_length=80)
    capacity: int = Field(gt=0, le=120)
    cost: float = Field(ge=0)


class TransportRouteRead(BaseModel):
    id: int
    school_id: int
    vehicle: str
    capacity: int
    cost: float | None = None

    model_config = ConfigDict(from_attributes=True)


class StudentLocationInput(BaseModel):
    user_id: int
    lat: float = Field(ge=-90, le=90)
    lng: float = Field(ge=-180, le=180)


class StudentLocationRead(StudentLocationInput):
    name: str | None = None


class OptimizeTransportRequest(BaseModel):
    school_id: int | None = None
    bus_capacity: int | None = Field(default=None, gt=0, le=120)
    route_ids: list[int] | None = None
    student_locations: list[StudentLocationInput] | None = None
    depot_lat: float = Field(default=28.6139, ge=-90, le=90)
    depot_lng: float = Field(default=77.2090, ge=-180, le=180)
    fuel_cost_per_km: float = Field(default=1.2, ge=0)
    load_efficiency_weight: float = Field(default=8.0, ge=0)


class OptimizedRouteRead(BaseModel):
    route_id: int | None
    vehicle: str | None = None
    distance: float
    cost: float
    assigned_students: list[int]
    ordered_stops: list[StudentLocationInput]


class OptimizeTransportResponse(BaseModel):
    total_distance: float
    total_cost: float
    routes: list[OptimizedRouteRead]
    map_provider: str = "OpenStreetMap"
    school_location: dict[str, float] | None = None
