"""Table structural physics kernel (simplified static model for MVP scalability proof)."""

from __future__ import annotations

import math
from typing import NamedTuple, Sequence

from genesis_core.models import MissionSpec, PhysicalConstraint

GRAVITY = 9.80665
WOOD_DENSITY = 650.0  # kg/m^3
WOOD_COST_EUR_PER_KG = 2.8
WOOD_ELASTIC_MODULUS = 9.5e9  # Pa
WOOD_COMPRESSIVE_STRENGTH = 4.0e7  # Pa
SAFETY_FACTOR = 1.8


class TablePhysicsResult(NamedTuple):
    feasible: bool
    max_load_kg: float
    total_mass_kg: float
    estimated_cost_eur: float
    stability_index: float
    reason: str = "OK"


def _find_constraint_target(constraints: Sequence[PhysicalConstraint], *names: str, default: float = 0.0) -> float:
    names_lower = {name.lower() for name in names}
    for constraint in constraints:
        if constraint.name.lower() in names_lower:
            return constraint.target
    return default


def evaluate_table_design(
    table_length_m: float,
    table_width_m: float,
    table_height_m: float,
    top_thickness_m: float,
    leg_diameter_m: float,
    n_legs: int,
    target_load_kg: float = 0.0,
    target_stability_index: float = 1.0,
) -> TablePhysicsResult:
    if table_length_m <= 0 or table_width_m <= 0 or table_height_m <= 0:
        return TablePhysicsResult(False, 0.0, 0.0, 0.0, 0.0, "Dimensions invalides")
    if top_thickness_m <= 0 or leg_diameter_m <= 0 or n_legs < 3:
        return TablePhysicsResult(False, 0.0, 0.0, 0.0, 0.0, "Paramètres structurels invalides")

    top_volume = table_length_m * table_width_m * top_thickness_m
    leg_radius = leg_diameter_m / 2.0
    leg_area = math.pi * (leg_radius**2)
    leg_length = max(0.05, table_height_m - top_thickness_m)
    legs_volume = leg_area * leg_length * n_legs

    total_volume = top_volume + legs_volume
    total_mass_kg = total_volume * WOOD_DENSITY

    # Euler buckling + compressive limit
    moment_inertia = math.pi * (leg_radius**4) / 4.0
    euler_per_leg_n = (math.pi**2 * WOOD_ELASTIC_MODULUS * moment_inertia) / (leg_length**2)
    compressive_per_leg_n = WOOD_COMPRESSIVE_STRENGTH * leg_area
    leg_capacity_n = min(euler_per_leg_n, compressive_per_leg_n)

    max_load_kg = (n_legs * leg_capacity_n) / (GRAVITY * SAFETY_FACTOR)

    support_radius = min(table_length_m, table_width_m) / 2.0
    stability_index = support_radius / max(0.05, table_height_m * 0.5)

    estimated_cost_eur = total_mass_kg * WOOD_COST_EUR_PER_KG

    feasible = max_load_kg >= target_load_kg and stability_index >= target_stability_index
    reason = "OK" if feasible else "Charge/stabilité insuffisante"
    return TablePhysicsResult(feasible, max_load_kg, total_mass_kg, estimated_cost_eur, stability_index, reason)


def evaluate_table_from_constraints(
    constraints: Sequence[PhysicalConstraint],
    table_length_m: float,
    table_width_m: float,
    table_height_m: float,
    top_thickness_m: float,
    leg_diameter_m: float,
    n_legs: int,
) -> TablePhysicsResult:
    target_load_kg = _find_constraint_target(constraints, "max_load_kg", "payload_kg", default=100.0)
    target_stability = _find_constraint_target(constraints, "stability_index", default=1.0)
    return evaluate_table_design(
        table_length_m=table_length_m,
        table_width_m=table_width_m,
        table_height_m=table_height_m,
        top_thickness_m=top_thickness_m,
        leg_diameter_m=leg_diameter_m,
        n_legs=n_legs,
        target_load_kg=target_load_kg,
        target_stability_index=target_stability,
    )


def evaluate_table_mission_spec(
    mission: MissionSpec,
    table_length_m: float,
    table_width_m: float,
    table_height_m: float,
    top_thickness_m: float,
    leg_diameter_m: float,
    n_legs: int,
) -> TablePhysicsResult:
    return evaluate_table_from_constraints(
        constraints=mission.constraints,
        table_length_m=table_length_m,
        table_width_m=table_width_m,
        table_height_m=table_height_m,
        top_thickness_m=top_thickness_m,
        leg_diameter_m=leg_diameter_m,
        n_legs=n_legs,
    )
