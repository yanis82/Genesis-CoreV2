"""Drone physics kernel for hover and forward-flight autonomy/range estimation.

This module intentionally contains deterministic numeric physics only.
No natural-language parsing and no LLM interaction are allowed here.
"""

from __future__ import annotations

import math
from typing import NamedTuple, Sequence

from numba import njit

from genesis_core.models import MissionSpec, PhysicalConstraint

# Physical constants (sea level ISA)
GRAVITY = 9.80665  # m/s²
AIR_DENSITY = 1.225  # kg/m³
BATTERY_ENERGY_DENSITY = 270.0  # Wh/kg, high-performance Li-ion reference (2026)
SYSTEM_EFFICIENCY = 0.78  # eta_prop * eta_motor * eta_esc
USABLE_BATTERY_FRACTION = 0.85  # reserve margin = 15%
DEFAULT_WIND_RESISTANCE_KMH = 35.0


class PhysicsResult(NamedTuple):
    """Output of a single drone design physics evaluation."""

    feasible: bool
    flight_time_min: float
    total_mass_kg: float
    power_required_w: float
    thrust_required_n: float
    range_km: float
    energy_per_km_wh: float
    reason: str = "OK"


@njit(cache=True)
def _induced_power(thrust_n: float, disk_area_m2: float) -> float:
    """Ideal induced power from momentum theory (actuator disk)."""

    return math.sqrt((thrust_n**3) / (2.0 * AIR_DENSITY * disk_area_m2))


@njit(cache=True)
def _wind_power_multiplier(wind_speed_kmh: float, wind_resistance_kmh: float) -> float:
    if wind_speed_kmh <= 0.0:
        return 1.0

    ratio = max(wind_speed_kmh / max(wind_resistance_kmh, 1.0), 0.0)
    penalty = 1.0 + 0.20 * (ratio**1.2)
    return min(max(penalty, 1.0), 1.8)


@njit(cache=True)
def _forward_drag_power(
    drag_coefficient: float,
    frontal_area_m2: float,
    forward_speed_kmh: float,
) -> float:
    if forward_speed_kmh <= 0.0:
        return 0.0

    speed_m_s = forward_speed_kmh / 3.6
    return 0.5 * AIR_DENSITY * drag_coefficient * frontal_area_m2 * (speed_m_s**3)


@njit(cache=True)
def _evaluate_design_core(
    num_rotors: int,
    prop_diameter_inch: float,
    battery_wh: float,
    frame_mass_kg: float,
    payload_mass_kg: float,
    target_autonomy_min: float,
    forward_speed_kmh: float,
    drag_coefficient: float,
    frontal_area_m2: float,
    profile_power_factor: float,
    wind_speed_kmh: float,
    wind_resistance_kmh: float,
) -> tuple[bool, float, float, float, float, float, float, str]:
    if num_rotors <= 0:
        return (False, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, "Nombre de rotors invalide")
    if prop_diameter_inch <= 0.0:
        return (False, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, "Diamètre d'hélice invalide")
    if battery_wh <= 0.0:
        return (False, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, "Capacité batterie invalide")
    if frame_mass_kg < 0.0 or payload_mass_kg < 0.0:
        return (False, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, "Masses négatives non physiques")
    if forward_speed_kmh < 0.0:
        return (False, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, "Vitesse cruise invalide")
    if drag_coefficient <= 0.0:
        return (False, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, "Coefficient de trainée invalide")
    if frontal_area_m2 <= 0.0:
        return (False, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, "Surface frontale invalide")
    if profile_power_factor < 0.0:
        return (False, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, "Facteur profile invalide")

    prop_radius_m = (prop_diameter_inch * 0.0254) / 2.0
    disk_area_m2 = num_rotors * math.pi * (prop_radius_m**2)
    if disk_area_m2 <= 0.0:
        return (False, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, "Surface disque nulle")

    battery_mass_kg = battery_wh / BATTERY_ENERGY_DENSITY
    total_mass_kg = frame_mass_kg + payload_mass_kg + battery_mass_kg
    if total_mass_kg <= 0.0:
        return (False, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, "Masse totale non physique")

    thrust_required_n = total_mass_kg * GRAVITY
    power_induced_w = _induced_power(thrust_required_n, disk_area_m2)
    if power_induced_w <= 0.0:
        return (False, 0.0, total_mass_kg, 0.0, thrust_required_n, 0.0, 0.0, "Puissance induite nulle")

    wind_multiplier = _wind_power_multiplier(wind_speed_kmh, wind_resistance_kmh)
    induced_with_wind_w = (power_induced_w / SYSTEM_EFFICIENCY) * wind_multiplier
    drag_power_w = _forward_drag_power(drag_coefficient, frontal_area_m2, forward_speed_kmh)
    profile_power_w = induced_with_wind_w * profile_power_factor

    power_real_w = induced_with_wind_w + drag_power_w + profile_power_w

    usable_energy_wh = battery_wh * USABLE_BATTERY_FRACTION
    flight_time_min = (usable_energy_wh * 60.0) / power_real_w
    range_km = (forward_speed_kmh * flight_time_min) / 60.0
    energy_per_km_wh = usable_energy_wh / max(range_km, 1e-9)

    feasible = (
        flight_time_min > 0.0
        and flight_time_min >= target_autonomy_min
        and wind_speed_kmh <= wind_resistance_kmh * 1.25
    )
    if feasible:
        reason = "OK"
    elif wind_speed_kmh > wind_resistance_kmh * 1.25:
        reason = "Vent hors enveloppe"
    else:
        reason = "Autonomie insuffisante"

    return (feasible, flight_time_min, total_mass_kg, power_real_w, thrust_required_n, range_km, energy_per_km_wh, reason)


def evaluate_design(
    num_rotors: int,
    prop_diameter_inch: float,
    battery_wh: float,
    frame_mass_kg: float,
    payload_mass_kg: float,
    target_autonomy_min: float = 0.0,
    forward_speed_kmh: float = 0.0,
    drag_coefficient: float = 1.05,
    frontal_area_m2: float = 0.04,
    profile_power_factor: float = 0.10,
    wind_speed_kmh: float = 0.0,
    wind_resistance_kmh: float = DEFAULT_WIND_RESISTANCE_KMH,
) -> PhysicsResult:
    """Evaluate a drone design against advanced hover + forward-flight model."""

    return PhysicsResult(
        *_evaluate_design_core(
            num_rotors=num_rotors,
            prop_diameter_inch=prop_diameter_inch,
            battery_wh=battery_wh,
            frame_mass_kg=frame_mass_kg,
            payload_mass_kg=payload_mass_kg,
            target_autonomy_min=target_autonomy_min,
            forward_speed_kmh=forward_speed_kmh,
            drag_coefficient=drag_coefficient,
            frontal_area_m2=frontal_area_m2,
            profile_power_factor=profile_power_factor,
            wind_speed_kmh=wind_speed_kmh,
            wind_resistance_kmh=wind_resistance_kmh,
        )
    )


def _find_constraint_target(constraints: Sequence[PhysicalConstraint], *names: str, default: float = 0.0) -> float:
    lower_names = {name.lower() for name in names}
    for constraint in constraints:
        if constraint.name.lower() in lower_names:
            return constraint.target
    return default


def evaluate_from_constraints(
    constraints: Sequence[PhysicalConstraint],
    num_rotors: int,
    prop_diameter_inch: float,
    battery_wh: float,
    frame_mass_kg: float = 1.0,
) -> PhysicsResult:
    """Evaluate a candidate design using normalized LLM constraints."""

    payload = _find_constraint_target(constraints, "payload_kg", default=0.0)
    autonomy = _find_constraint_target(constraints, "autonomy_min", "flight_time_min", default=0.0)
    cruise_speed_kmh = _find_constraint_target(constraints, "cruise_speed_kmh", "forward_speed_kmh", default=0.0)
    wind_speed_kmh = _find_constraint_target(constraints, "max_wind_kmh", "wind_speed_kmh", default=0.0)
    drag_coefficient = _find_constraint_target(constraints, "drag_coefficient", "cd", default=1.05)
    frontal_area_m2 = _find_constraint_target(constraints, "frontal_area_m2", "frontal_area", default=0.04)
    profile_power_factor = _find_constraint_target(constraints, "profile_power_factor", default=0.10)

    return evaluate_design(
        num_rotors=num_rotors,
        prop_diameter_inch=prop_diameter_inch,
        battery_wh=battery_wh,
        frame_mass_kg=frame_mass_kg,
        payload_mass_kg=payload,
        target_autonomy_min=autonomy,
        forward_speed_kmh=cruise_speed_kmh,
        drag_coefficient=drag_coefficient,
        frontal_area_m2=frontal_area_m2,
        profile_power_factor=profile_power_factor,
        wind_speed_kmh=wind_speed_kmh,
    )


def evaluate_mission_spec(
    mission: MissionSpec,
    num_rotors: int,
    prop_diameter_inch: float,
    battery_wh: float,
    frame_mass_kg: float = 1.0,
) -> PhysicsResult:
    """Public integration helper from MissionSpec to physics kernel input."""

    return evaluate_from_constraints(
        constraints=mission.constraints,
        num_rotors=num_rotors,
        prop_diameter_inch=prop_diameter_inch,
        battery_wh=battery_wh,
        frame_mass_kg=frame_mass_kg,
    )
