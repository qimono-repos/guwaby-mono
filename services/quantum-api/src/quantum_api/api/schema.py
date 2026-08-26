"""Strawberry GraphQL schema — types, queries, mutations."""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Optional

import strawberry

from quantum_api.config import settings

# ---------------------------------------------------------------------------
# Lazy-loaded data store (JSON mock, MongoDB-ready interface)
# ---------------------------------------------------------------------------

_db: dict | None = None


def _load_db() -> dict:
    global _db
    if _db is None:
        p = settings.mock_pets_file
        if p.exists():
            _db = json.loads(p.read_text())
        else:
            _db = {"pets": [], "locations": []}
    return _db


# ---------------------------------------------------------------------------
# GraphQL types
# ---------------------------------------------------------------------------


@strawberry.type
class Waypoint:
    lat: float
    lng: float
    pet_id: str
    label: str
    priority: int = 1


@strawberry.type
class LocationRecord:
    pet_id: str
    lat: float
    lng: float
    timestamp: str  # ISO format
    zone: str


@strawberry.type
class Pet:
    id: str
    name: str
    species: str
    breed: str
    owner: str
    waypoints: str  # JSON string of {zone: {lat, lng}}

    @strawberry.field
    def locations(self) -> list[LocationRecord]:
        db = _load_db()
        return [
            LocationRecord(**loc)
            for loc in db.get("locations", [])
            if loc["pet_id"] == self.id
        ]


@strawberry.type
class PredictedLocation:
    pet_id: str
    predicted_lat: float
    predicted_lng: float
    confidence: float
    zone_prediction: str


@strawberry.type
class OptimizedRoute:
    ordered_waypoints: list[Waypoint]
    total_distance_km: float
    quantum_backend: str
    optimization_time_ms: float


@strawberry.type
class PredictionResult:
    predictions: list[PredictedLocation]


@strawberry.type
class RouteResult:
    route: OptimizedRoute


@strawberry.type
class HealthStatus:
    status: str
    quantum_backend: str


# ---------------------------------------------------------------------------
# Queries
# ---------------------------------------------------------------------------


@strawberry.type
class Query:
    @strawberry.field
    def pets(self) -> list[Pet]:
        db = _load_db()
        return [Pet(**p) for p in db.get("pets", [])]

    @strawberry.field
    def pet(self, id: str) -> Optional[Pet]:
        db = _load_db()
        for p in db.get("pets", []):
            if p["id"] == id:
                return Pet(**p)
        return None

    @strawberry.field
    def pet_locations(self, pet_id: str, days: int = 7) -> list[LocationRecord]:
        db = _load_db()
        return [
            LocationRecord(**loc)
            for loc in db.get("locations", [])
            if loc["pet_id"] == pet_id
        ]

    @strawberry.field
    def health(self) -> HealthStatus:
        return HealthStatus(
            status="ok", quantum_backend=settings.quantum_backend
        )


# ---------------------------------------------------------------------------
# Input types
# ---------------------------------------------------------------------------


@strawberry.input
class PredictionInput:
    pet_id: str
    hour: int
    day_of_week: int


@strawberry.input
class WaypointInput:
    lat: float
    lng: float
    pet_id: str
    label: str
    priority: int = 1


@strawberry.input
class RouteInput:
    waypoints: list[WaypointInput]
    optimize_for: str = "distance"


# ---------------------------------------------------------------------------
# Mutations (quantum-powered)
# ---------------------------------------------------------------------------


@strawberry.type
class Mutation:
    @strawberry.mutation
    def predict_movement(self, input: PredictionInput) -> PredictionResult:
        from quantum_api.quantum.predictor import predict

        result = predict(input.pet_id, input.hour, input.day_of_week)
        return PredictionResult(
            predictions=[
                PredictedLocation(
                    pet_id=r["pet_id"],
                    predicted_lat=r["predicted_lat"],
                    predicted_lng=r["predicted_lng"],
                    confidence=r["confidence"],
                    zone_prediction=r["zone_prediction"],
                )
                for r in result
            ]
        )

    @strawberry.mutation
    def optimize_route(self, input: RouteInput) -> RouteResult:
        from quantum_api.quantum.route_optimizer import optimize

        wps = [
            {"lat": w.lat, "lng": w.lng, "pet_id": w.pet_id, "label": w.label, "priority": w.priority}
            for w in input.waypoints
        ]
        result = optimize(wps, input.optimize_for)
        return RouteResult(
            route=OptimizedRoute(
                ordered_waypoints=[
                    Waypoint(**w) for w in result["ordered_waypoints"]
                ],
                total_distance_km=result["total_distance_km"],
                quantum_backend=result["quantum_backend"],
                optimization_time_ms=result["optimization_time_ms"],
            )
        )


# ---------------------------------------------------------------------------
# Schema
# ---------------------------------------------------------------------------

schema = strawberry.Schema(query=Query, mutation=Mutation)
