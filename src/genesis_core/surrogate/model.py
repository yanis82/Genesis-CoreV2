"""Surrogate neural models for ultra-fast approximate evaluation.

This module is intentionally optional and uses lazy torch imports so the core
package stays usable without ML dependencies.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Iterable, Literal

import random

from genesis_core.models import PhysicalConstraint
from genesis_core.physics.drone_kernel import evaluate_design
from genesis_core.physics.table_kernel import evaluate_table_design


ObjectKind = Literal["drone", "table"]


@dataclass(slots=True)
class SurrogateDataset:
    object_type: ObjectKind
    x: list[list[float]]
    y: list[list[float]]


@dataclass(slots=True)
class SurrogateArtifact:
    object_type: ObjectKind
    input_features: list[str]
    output_features: list[str]
    state_dict: dict[str, Any]


def build_synthetic_dataset(object_type: ObjectKind, n_samples: int, seed: int = 42) -> SurrogateDataset:
    """Generate offline supervised data from deterministic physics kernels."""

    random.seed(seed)
    x: list[list[float]] = []
    y: list[list[float]] = []

    if object_type == "drone":
        for _ in range(n_samples):
            num_rotors = random.choice([4, 6, 8])
            prop = random.uniform(8.0, 18.0)
            battery = random.uniform(100.0, 1200.0)
            frame_mass = random.uniform(0.8, 2.5)
            payload_mass = random.uniform(0.2, 4.0)
            forward_speed_kmh = random.uniform(0.0, 140.0)
            drag_coefficient = random.uniform(0.8, 1.5)
            frontal_area_m2 = random.uniform(0.03, 0.5)
            profile_power_factor = random.uniform(0.05, 0.25)

            result = evaluate_design(
                num_rotors=num_rotors,
                prop_diameter_inch=prop,
                battery_wh=battery,
                frame_mass_kg=frame_mass,
                payload_mass_kg=payload_mass,
                target_autonomy_min=0.0,
                forward_speed_kmh=forward_speed_kmh,
                drag_coefficient=drag_coefficient,
                frontal_area_m2=frontal_area_m2,
                profile_power_factor=profile_power_factor,
            )
            x.append(
                [
                    float(num_rotors),
                    prop,
                    battery,
                    frame_mass,
                    payload_mass,
                    forward_speed_kmh,
                    drag_coefficient,
                    frontal_area_m2,
                    profile_power_factor,
                ]
            )
            y.append([result.flight_time_min, result.total_mass_kg, result.power_required_w, result.range_km])

    else:
        for _ in range(n_samples):
            length = random.uniform(1.2, 2.2)
            width = random.uniform(0.6, 1.0)
            height = random.uniform(0.7, 0.85)
            top_t = random.uniform(0.02, 0.06)
            leg_d = random.uniform(0.03, 0.08)
            n_legs = random.choice([3, 4, 6])

            result = evaluate_table_design(
                table_length_m=length,
                table_width_m=width,
                table_height_m=height,
                top_thickness_m=top_t,
                leg_diameter_m=leg_d,
                n_legs=n_legs,
            )
            x.append([length, width, height, top_t, leg_d, float(n_legs)])
            y.append([result.max_load_kg, result.total_mass_kg, result.estimated_cost_eur])

    return SurrogateDataset(object_type=object_type, x=x, y=y)


def _torch_imports():
    import torch
    import torch.nn as nn

    return torch, nn


class _MLPWrapper:
    def __init__(self, in_dim: int, out_dim: int) -> None:
        torch, nn = _torch_imports()
        self.torch = torch
        self.nn = nn
        self.model = nn.Sequential(
            nn.Linear(in_dim, 128),
            nn.ReLU(),
            nn.Linear(128, 128),
            nn.ReLU(),
            nn.Linear(128, out_dim),
        )

    def train(self, x_rows: Iterable[list[float]], y_rows: Iterable[list[float]], epochs: int = 50, lr: float = 1e-3) -> None:
        torch = self.torch
        x = torch.tensor(list(x_rows), dtype=torch.float32)
        y = torch.tensor(list(y_rows), dtype=torch.float32)

        optimizer = torch.optim.Adam(self.model.parameters(), lr=lr)
        criterion = self.nn.MSELoss()

        self.model.train()
        for _ in range(epochs):
            optimizer.zero_grad()
            pred = self.model(x)
            loss = criterion(pred, y)
            loss.backward()
            optimizer.step()

    def predict(self, x_row: list[float]) -> list[float]:
        torch = self.torch
        self.model.eval()
        with torch.no_grad():
            pred = self.model(torch.tensor([x_row], dtype=torch.float32))
        return [float(v) for v in pred[0].tolist()]


def train_surrogate(dataset: SurrogateDataset, epochs: int = 50, lr: float = 1e-3) -> SurrogateArtifact:
    """Train an MLP surrogate and return a serializable artifact."""

    feature_map = {
        "drone": ["num_rotors", "prop_diameter_inch", "battery_wh", "frame_mass_kg", "payload_kg", "forward_speed_kmh", "drag_coefficient", "frontal_area_m2", "profile_power_factor"],
        "table": ["table_length_m", "table_width_m", "table_height_m", "top_thickness_m", "leg_diameter_m", "n_legs"],
    }
    target_map = {
        "drone": ["flight_time_min", "total_mass_kg", "power_required_w", "range_km"],
        "table": ["max_load_kg", "total_mass_kg", "estimated_cost_eur"],
    }

    model = _MLPWrapper(in_dim=len(dataset.x[0]), out_dim=len(dataset.y[0]))
    model.train(dataset.x, dataset.y, epochs=epochs, lr=lr)

    state = {k: v.detach().cpu().tolist() for k, v in model.model.state_dict().items()}
    return SurrogateArtifact(
        object_type=dataset.object_type,
        input_features=feature_map[dataset.object_type],
        output_features=target_map[dataset.object_type],
        state_dict=state,
    )


def predict_with_artifact(artifact: SurrogateArtifact, x_row: list[float]) -> dict[str, float]:
    """Run one inference from an in-memory artifact."""

    model = _MLPWrapper(in_dim=len(artifact.input_features), out_dim=len(artifact.output_features))
    torch, _ = _torch_imports()
    state = {k: torch.tensor(v, dtype=torch.float32) for k, v in artifact.state_dict.items()}
    model.model.load_state_dict(state)

    y = model.predict(x_row)
    return {name: value for name, value in zip(artifact.output_features, y)}


def serialize_artifact(artifact: SurrogateArtifact) -> dict[str, Any]:
    return {
        "object_type": artifact.object_type,
        "input_features": artifact.input_features,
        "output_features": artifact.output_features,
        "state_dict": artifact.state_dict,
    }


def deserialize_artifact(payload: dict[str, Any]) -> SurrogateArtifact:
    return SurrogateArtifact(
        object_type=payload["object_type"],
        input_features=payload["input_features"],
        output_features=payload["output_features"],
        state_dict=payload["state_dict"],
    )


def _target_from_constraints(constraints: list[PhysicalConstraint], names: list[str], default: float) -> float:
    name_set = {name.lower() for name in names}
    for constraint in constraints:
        if constraint.name.lower() in name_set:
            return constraint.target
    return default


def generate_designs_with_surrogate(
    artifact: SurrogateArtifact,
    constraints: list[PhysicalConstraint],
    n_trials: int,
    pareto_size: int,
    seed: int = 42,
) -> list[dict[str, Any]]:
    """Fast random-search design generation scored by surrogate predictions."""

    random.seed(seed)
    results: list[dict[str, Any]] = []

    if artifact.object_type == "drone":
        min_autonomy = _target_from_constraints(constraints, ["autonomy_min", "flight_time_min"], 20.0)
        payload = _target_from_constraints(constraints, ["payload_kg"], 1.0)
        cruise_target = _target_from_constraints(constraints, ["cruise_speed_kmh", "forward_speed_kmh"], 0.0)

        for _ in range(n_trials):
            if cruise_target > 0:
                speed = round(random.uniform(max(0.0, cruise_target - 10.0), cruise_target + 10.0), 1)
            else:
                speed = round(random.uniform(0.0, 140.0), 1)
            params = {
                "num_rotors": random.choice([4, 6, 8]),
                "prop_diameter_inch": round(random.uniform(8.0, 18.0), 2),
                "battery_wh": round(random.uniform(120.0, 1200.0), 1),
                "frame_mass_kg": round(random.uniform(0.8, 2.5), 2),
                "forward_speed_kmh": speed,
                "drag_coefficient": round(random.uniform(0.8, 1.5), 2),
                "frontal_area_m2": round(random.uniform(0.03, 0.5), 3),
                "profile_power_factor": round(random.uniform(0.05, 0.25), 2),
            }
            pred = predict_with_artifact(
                artifact,
                [
                    float(params["num_rotors"]),
                    params["prop_diameter_inch"],
                    params["battery_wh"],
                    params["frame_mass_kg"],
                    payload,
                    params["forward_speed_kmh"],
                    params["drag_coefficient"],
                    params["frontal_area_m2"],
                    params["profile_power_factor"],
                ],
            )
            feasible = pred["flight_time_min"] >= min_autonomy and pred["power_required_w"] > 0 and pred["range_km"] >= 0
            if not feasible:
                continue
            results.append(
                {
                    "parameters": params,
                    "performance": {
                        "feasible": True,
                        "flight_time_min": pred["flight_time_min"],
                        "range_km": pred["range_km"],
                        "total_mass_kg": pred["total_mass_kg"],
                        "power_required_w": pred["power_required_w"],
                        "reason": "surrogate",
                    },
                    "scores": {
                        "mass_score": pred["total_mass_kg"],
                        "autonomy_score": pred["flight_time_min"],
                        "range_score": pred["range_km"],
                        "power_score": pred["power_required_w"],
                    },
                }
            )
    else:
        min_load = _target_from_constraints(constraints, ["max_load_kg", "payload_kg"], 100.0)
        for _ in range(n_trials):
            params = {
                "table_length_m": round(random.uniform(1.2, 2.0), 2),
                "table_width_m": round(random.uniform(0.6, 0.95), 2),
                "table_height_m": round(random.uniform(0.72, 0.82), 2),
                "top_thickness_m": round(random.uniform(0.02, 0.06), 3),
                "leg_diameter_m": round(random.uniform(0.03, 0.08), 3),
                "n_legs": random.choice([3, 4, 6]),
            }
            pred = predict_with_artifact(
                artifact,
                [
                    params["table_length_m"],
                    params["table_width_m"],
                    params["table_height_m"],
                    params["top_thickness_m"],
                    params["leg_diameter_m"],
                    float(params["n_legs"]),
                ],
            )
            feasible = pred["max_load_kg"] >= min_load
            if not feasible:
                continue
            results.append(
                {
                    "parameters": params,
                    "performance": {
                        "feasible": True,
                        "max_load_kg": pred["max_load_kg"],
                        "total_mass_kg": pred["total_mass_kg"],
                        "estimated_cost_eur": pred["estimated_cost_eur"],
                        "reason": "surrogate",
                    },
                    "scores": {
                        "mass_score": pred["total_mass_kg"],
                        "cost_score": pred["estimated_cost_eur"],
                        "load_score": pred["max_load_kg"],
                    },
                }
            )

    # simple Pareto-ish sort by first objective then keep top-k
    results.sort(key=lambda d: d["scores"][next(iter(d["scores"]))])
    return results[:pareto_size]
