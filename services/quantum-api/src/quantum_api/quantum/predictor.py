"""Quantum movement predictor — PennyLane QML regressor.

Adapted from qu/pennylane/machinelearning/qml-regression/qml_regression.py.
Learns pet lat/lng as a function of (hour_of_day, day_of_week) using a
2-qubit data re-uploading circuit with backpropagation gradients.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pennylane as qml

from quantum_api.config import settings

N_QUBITS = 2
N_LAYERS = 4
WEIGHTS_PATH = settings.data_dir / "predictor_weights.json"

dev = qml.device("default.qubit", wires=N_QUBITS)


@qml.qnode(dev, diff_method="backprop")
def circuit(weights: np.ndarray, x: np.ndarray) -> float:
    """Data re-uploading circuit: embed features, apply parameterized layers."""
    qml.AngleEmbedding(x, wires=range(N_QUBITS), rotation="Y")
    for layer in range(N_LAYERS):
        for w in range(N_QUBITS):
            qml.RY(weights[layer, w, 0], wires=w)
            qml.RZ(weights[layer, w, 1], wires=w)
        if N_QUBITS > 1:
            qml.CNOT(wires=[0, 1])
    return qml.expval(qml.Z(0))


def _load_locations(pet_id: str) -> list[dict]:
    """Load location records from mock data for training."""
    from quantum_api.config import settings
    data_path = settings.mock_pets_file
    if not data_path.exists():
        return []
    db = json.loads(data_path.read_text())
    return [loc for loc in db.get("locations", []) if loc["pet_id"] == pet_id]


def _encode_features(hour: int, day_of_week: int) -> np.ndarray:
    """Encode time features as angles in [0, 2pi]."""
    hour_angle = (hour / 24.0) * 2 * np.pi
    day_angle = (day_of_week / 7.0) * 2 * np.pi
    return np.array([hour_angle, day_angle])


def _normalize_coords(
    locations: list[dict],
) -> tuple[np.ndarray, float, float, float, float]:
    """Normalize lat/lng to [0, 2pi] range. Returns (features, min_lat, max_lat, min_lng, max_lng)."""
    if not locations:
        return np.array([]), 0, 1, 0, 1

    lats = [loc["lat"] for loc in locations]
    lngs = [loc["lng"] for loc in locations]
    min_lat, max_lat = min(lats), max(lats)
    min_lng, max_lng = min(lngs), max(lngs)

    # Avoid division by zero
    lat_range = max(max_lat - min_lat, 1e-6)
    lng_range = max(max_lng - min_lng, 1e-6)

    normalized = []
    for loc in locations:
        norm_lat = ((loc["lat"] - min_lat) / lat_range) * 2 * np.pi
        norm_lng = ((loc["lng"] - min_lng) / lng_range) * 2 * np.pi
        normalized.append([norm_lat, norm_lng])

    return np.array(normalized), min_lat, max_lat, min_lng, max_lng


def train(pet_id: str, epochs: int = 80) -> dict:
    """Train the predictor on historical location data for a pet."""
    locations = _load_locations(pet_id)
    if len(locations) < 10:
        return {"error": "insufficient data", "min_required": 10, "got": len(locations)}

    # Build training pairs: (time_features -> normalized_lat_lng)
    X_raw = []
    Y_raw = []
    for loc in locations:
        from datetime import datetime

        ts = datetime.fromisoformat(loc["timestamp"].replace("Z", "+00:00"))
        features = _encode_features(ts.hour, ts.weekday())
        X_raw.append(features)
        Y_raw.append([loc["lat"], loc["lng"]])

    X = np.array(X_raw, requires_grad=False)
    Y_lat = np.array([y[0] for y in Y_raw], requires_grad=False)
    Y_lng = np.array([y[1] for y in Y_raw], requires_grad=False)

    # Normalize targets to [0, 1] for circuit output
    lat_min, lat_max = float(Y_lat.min()), float(Y_lat.max())
    lng_min, lng_max = float(Y_lng.min()), float(Y_lng.max())
    lat_range = max(lat_max - lat_min, 1e-6)
    lng_range = max(lng_max - lng_min, 1e-6)

    Y_lat_norm = (Y_lat - lat_min) / lat_range
    Y_lng_norm = (Y_lng - lng_min) / lng_range

    # Train two separate circuits: one for lat, one for lng
    rng = qml.numpy.random.default_rng(42)
    results = {}

    for coord_name, Y_norm in [("lat", Y_lat_norm), ("lng", Y_lng_norm)]:
        weights = qml.numpy.array(
            rng.normal(0, 0.5, size=(N_LAYERS, N_QUBITS, 2)),
            requires_grad=True,
        )

        @qml.qnode(dev, diff_method="backprop")
        def cost_fn(w, X_data=Y_norm, X_feat=X):
            preds = qml.math.stack([circuit(w, x) for x in X_feat])
            return qml.math.mean((preds - X_data) ** 2)

        opt = qml.AdamOptimizer(stepsize=0.05)
        for step in range(1, epochs + 1):
            weights = opt.step(cost_fn, weights)

        final_mse = float(cost_fn(weights))
        results[coord_name] = {
            "weights": weights.tolist(),
            "mse": final_mse,
            "min": lat_min if coord_name == "lat" else lng_min,
            "max": lat_max if coord_name == "lat" else lng_max,
        }

    # Save trained weights
    model = {"pet_id": pet_id, "lat_model": results["lat"], "lng_model": results["lng"]}
    WEIGHTS_PATH.parent.mkdir(parents=True, exist_ok=True)

    # Load existing models or create new dict
    all_models = {}
    if WEIGHTS_PATH.exists():
        all_models = json.loads(WEIGHTS_PATH.read_text())
    all_models[pet_id] = model
    WEIGHTS_PATH.write_text(json.dumps(all_models, indent=2))

    return {"status": "trained", "pet_id": pet_id, "mse_lat": results["lat"]["mse"], "mse_lng": results["lng"]["mse"]}


def predict(pet_id: str, hour: int, day_of_week: int) -> list[dict]:
    """Predict pet location for a given time.

    Uses the trained QML model if available, otherwise returns mock predictions
    based on the pet's waypoint data.
    """
    if not WEIGHTS_PATH.exists():
        return _mock_predict(pet_id, hour)

    all_models = json.loads(WEIGHTS_PATH.read_text())
    if pet_id not in all_models:
        if all_models:
            pet_id = next(iter(all_models))
        else:
            return _mock_predict(pet_id, hour)

    model = all_models[pet_id]
    lat_weights = np.array(model["lat_model"]["weights"])
    lng_weights = np.array(model["lng_model"]["weights"])

    x = _encode_features(hour, day_of_week)

    lat_pred = float(circuit(lat_weights, x))
    lng_pred = float(circuit(lng_weights, x))

    # Denormalize
    lat_min = model["lat_model"]["min"]
    lat_max = model["lat_model"]["max"]
    lng_min = model["lng_model"]["min"]
    lng_max = model["lng_model"]["max"]

    predicted_lat = lat_pred * (lat_max - lat_min) + lat_min
    predicted_lng = lng_pred * (lng_max - lng_min) + lng_min

    # Simple zone classification based on nearest waypoint
    zone = _classify_zone(predicted_lat, predicted_lng, pet_id)

    return [
        {
            "pet_id": pet_id,
            "predicted_lat": round(predicted_lat, 6),
            "predicted_lng": round(predicted_lng, 6),
            "confidence": round(max(0.0, 1.0 - abs(lat_pred - 0.5) - abs(lng_pred - 0.5)), 3),
            "zone_prediction": zone,
        }
    ]


def _classify_zone(lat: float, lng: float, pet_id: str) -> str:
    """Classify which zone a predicted location falls in."""
    from quantum_api.config import settings
    data_path = settings.mock_pets_file
    if not data_path.exists():
        return "unknown"

    db = json.loads(data_path.read_text())
    for pet in db.get("pets", []):
        if pet["id"] == pet_id:
            waypoints = pet.get("waypoints", {})
            best_zone = "unknown"
            best_dist = float("inf")
            for zone_name, coords in waypoints.items():
                dist = ((lat - coords["lat"]) ** 2 + (lng - coords["lng"]) ** 2) ** 0.5
                if dist < best_dist:
                    best_dist = dist
                    best_zone = zone_name
            return best_zone
    return "unknown"


def _mock_predict(pet_id: str, hour: int) -> list[dict]:
    """Generate mock predictions based on pet waypoint data and time of day.

    Used when no trained QML model is available (demo fallback).
    """
    import random

    from quantum_api.config import settings
    data_path = settings.mock_pets_file
    if not data_path.exists():
        return [{"pet_id": pet_id, "predicted_lat": 0, "predicted_lng": 0,
                 "confidence": 0, "zone_prediction": "unknown"}]

    db = json.loads(data_path.read_text())
    for pet in db.get("pets", []):
        if pet["id"] == pet_id:
            waypoints = pet.get("waypoints", {})
            # Predict zone based on time (simple heuristic)
            if 0 <= hour <= 6:
                zone = "home"
            elif 7 <= hour <= 9:
                zone = "park" if random.random() > 0.3 else "home"
            elif 10 <= hour <= 16:
                zone = "park" if random.random() > 0.4 else "home"
            elif 17 <= hour <= 21:
                zone = "home" if random.random() > 0.2 else "park"
            else:
                zone = "home"

            coords = waypoints.get(zone, waypoints.get("home", {"lat": 0, "lng": 0}))
            noise_lat = random.gauss(0, 0.0002)
            noise_lng = random.gauss(0, 0.0002)

            return [{
                "pet_id": pet_id,
                "predicted_lat": round(coords["lat"] + noise_lat, 6),
                "predicted_lng": round(coords["lng"] + noise_lng, 6),
                "confidence": round(random.uniform(0.7, 0.95), 3),
                "zone_prediction": zone,
            }]

    return [{"pet_id": pet_id, "predicted_lat": 30.2672, "predicted_lng": -97.7431,
             "confidence": 0.5, "zone_prediction": "unknown"}]
