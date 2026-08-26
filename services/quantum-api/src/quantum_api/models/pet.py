"""Data models — MongoDB-ready schemas (mocked with JSON for now)."""

from datetime import datetime
from pydantic import BaseModel


class LocationRecord(BaseModel):
    pet_id: str
    lat: float
    lng: float
    timestamp: datetime
    zone: str  # "home" | "park" | "vet" | "transit"


class Pet(BaseModel):
    id: str
    name: str
    species: str  # "cat" | "dog"
    breed: str
    owner: str
    waypoints: dict[str, dict[str, float]]  # zone_name -> {lat, lng}


class PredictionInput(BaseModel):
    pet_id: str
    hour: int  # 0-23
    day_of_week: int  # 0-6


class PredictedLocation(BaseModel):
    pet_id: str
    predicted_lat: float
    predicted_lng: float
    confidence: float
    zone_prediction: str


class Waypoint(BaseModel):
    lat: float
    lng: float
    pet_id: str
    label: str
    priority: int = 1


class RouteRequest(BaseModel):
    waypoints: list[Waypoint]
    optimize_for: str = "distance"  # "distance" | "time" | "priority"


class OptimizedRoute(BaseModel):
    ordered_waypoints: list[Waypoint]
    total_distance_km: float
    quantum_backend: str
    optimization_time_ms: float
