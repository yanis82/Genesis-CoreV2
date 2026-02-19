"""Multi-objective drone design solver for Genesis-Core MVP.

Uses Optuna NSGA-II to produce a Pareto front over feasible physical designs.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import optuna
from optuna.samplers import NSGAIISampler

from genesis_core.models import MissionSpec
from genesis_core.physics.drone_kernel import evaluate_design

ROTORS_OPTIONS = [4, 6, 8]
PROP_DIAMETERS_INCH = [8.0, 9.0, 10.0, 11.0, 12.0, 13.0, 14.0, 15.0, 16.0, 17.0, 18.0]
BATTERY_WH_MIN = 100.0
BATTERY_WH_MAX = 1200.0
BATTERY_WH_STEP = 10.0
FRAME_MASS_KG_MIN = 0.8
FRAME_MASS_KG_MAX = 2.5
FRAME_MASS_KG_STEP = 0.1

FORWARD_SPEED_KMH_MIN = 0.0
FORWARD_SPEED_KMH_MAX = 140.0
FORWARD_SPEED_KMH_STEP = 2.0
DRAG_COEFFICIENT_MIN = 0.8
DRAG_COEFFICIENT_MAX = 1.5
DRAG_COEFFICIENT_STEP = 0.05
FRONTAL_AREA_M2_MIN = 0.03
FRONTAL_AREA_M2_MAX = 0.50
FRONTAL_AREA_M2_STEP = 0.01
PROFILE_POWER_FACTOR_MIN = 0.05
PROFILE_POWER_FACTOR_MAX = 0.25
PROFILE_POWER_FACTOR_STEP = 0.01

INFEASIBLE_SCORE = 1e9


@dataclass(slots=True)
class SolverConfig:
    """Configuration for NSGA-II multi-objective optimization."""

    n_trials: int = 1000
    pareto_size: int = 5
    seed: int = 42


def _extract_constraint_targets(spec: MissionSpec) -> dict[str, float]:
    payload_kg = 1.0
    autonomy_min = 20.0
    cruise_speed_kmh = 0.0
    max_wind_kmh = 0.0

    for constraint in spec.constraints:
        name = constraint.name.lower()
        if name == "payload_kg":
            payload_kg = constraint.target
        if name in {"autonomy_min", "flight_time_min"}:
            autonomy_min = constraint.target
        if name in {"cruise_speed_kmh", "forward_speed_kmh"}:
            cruise_speed_kmh = constraint.target
        if name in {"max_wind_kmh", "wind_speed_kmh"}:
            max_wind_kmh = constraint.target

    return {
        "payload_kg": payload_kg,
        "autonomy_min": autonomy_min,
        "cruise_speed_kmh": cruise_speed_kmh,
        "max_wind_kmh": max_wind_kmh,
    }


def _build_objective(spec: MissionSpec):
    targets = _extract_constraint_targets(spec)
    payload_kg = targets["payload_kg"]
    autonomy_min = targets["autonomy_min"]
    mission_cruise_target = targets["cruise_speed_kmh"]
    max_wind_kmh = targets["max_wind_kmh"]

    def objective(trial: optuna.Trial) -> tuple[float, float, float, float]:
        num_rotors = trial.suggest_categorical("num_rotors", ROTORS_OPTIONS)
        prop_diameter_inch = trial.suggest_categorical("prop_diameter_inch", PROP_DIAMETERS_INCH)
        battery_wh = trial.suggest_float("battery_wh", BATTERY_WH_MIN, BATTERY_WH_MAX, step=BATTERY_WH_STEP)
        frame_mass_kg = trial.suggest_float(
            "frame_mass_kg", FRAME_MASS_KG_MIN, FRAME_MASS_KG_MAX, step=FRAME_MASS_KG_STEP
        )

        if mission_cruise_target > 0.0:
            low = max(FORWARD_SPEED_KMH_MIN, mission_cruise_target - 10.0)
            high = min(FORWARD_SPEED_KMH_MAX, mission_cruise_target + 10.0)
            forward_speed_kmh = trial.suggest_float("forward_speed_kmh", low, high, step=FORWARD_SPEED_KMH_STEP)
        else:
            forward_speed_kmh = trial.suggest_float(
                "forward_speed_kmh", FORWARD_SPEED_KMH_MIN, FORWARD_SPEED_KMH_MAX, step=FORWARD_SPEED_KMH_STEP
            )

        drag_coefficient = trial.suggest_float(
            "drag_coefficient", DRAG_COEFFICIENT_MIN, DRAG_COEFFICIENT_MAX, step=DRAG_COEFFICIENT_STEP
        )
        frontal_area_m2 = trial.suggest_float(
            "frontal_area_m2", FRONTAL_AREA_M2_MIN, FRONTAL_AREA_M2_MAX, step=FRONTAL_AREA_M2_STEP
        )
        profile_power_factor = trial.suggest_float(
            "profile_power_factor", PROFILE_POWER_FACTOR_MIN, PROFILE_POWER_FACTOR_MAX, step=PROFILE_POWER_FACTOR_STEP
        )

        result = evaluate_design(
            num_rotors=num_rotors,
            prop_diameter_inch=prop_diameter_inch,
            battery_wh=battery_wh,
            frame_mass_kg=frame_mass_kg,
            payload_mass_kg=payload_kg,
            target_autonomy_min=0.0,
            forward_speed_kmh=forward_speed_kmh,
            drag_coefficient=drag_coefficient,
            frontal_area_m2=frontal_area_m2,
            profile_power_factor=profile_power_factor,
            wind_speed_kmh=max_wind_kmh,
        )

        if (not result.feasible) or (result.flight_time_min < autonomy_min):
            return (INFEASIBLE_SCORE, INFEASIBLE_SCORE, INFEASIBLE_SCORE, INFEASIBLE_SCORE)

        # Minimize: mass, negative endurance, negative range, power.
        return (result.total_mass_kg, -result.flight_time_min, -result.range_km, result.power_required_w)

    return objective


def solve_designs(spec: MissionSpec, config: SolverConfig | None = None) -> list[dict[str, Any]]:
    """Run multi-objective optimization and return Pareto-optimal candidate designs."""

    run_config = config or SolverConfig()
    objective = _build_objective(spec)

    study = optuna.create_study(
        directions=["minimize", "minimize", "minimize", "minimize"],
        sampler=NSGAIISampler(seed=run_config.seed),
    )
    study.optimize(objective, n_trials=run_config.n_trials)

    targets = _extract_constraint_targets(spec)
    payload_kg = targets["payload_kg"]
    autonomy_min = targets["autonomy_min"]
    max_wind_kmh = targets["max_wind_kmh"]

    pareto: list[dict[str, Any]] = []
    for trial in study.best_trials:
        params = trial.params
        result = evaluate_design(
            num_rotors=int(params["num_rotors"]),
            prop_diameter_inch=float(params["prop_diameter_inch"]),
            battery_wh=float(params["battery_wh"]),
            frame_mass_kg=float(params["frame_mass_kg"]),
            payload_mass_kg=payload_kg,
            target_autonomy_min=autonomy_min,
            forward_speed_kmh=float(params["forward_speed_kmh"]),
            drag_coefficient=float(params["drag_coefficient"]),
            frontal_area_m2=float(params["frontal_area_m2"]),
            profile_power_factor=float(params["profile_power_factor"]),
            wind_speed_kmh=max_wind_kmh,
        )

        if not result.feasible:
            continue

        pareto.append(
            {
                "parameters": {
                    "num_rotors": int(params["num_rotors"]),
                    "prop_diameter_inch": float(params["prop_diameter_inch"]),
                    "battery_wh": float(params["battery_wh"]),
                    "frame_mass_kg": float(params["frame_mass_kg"]),
                    "forward_speed_kmh": float(params["forward_speed_kmh"]),
                    "drag_coefficient": float(params["drag_coefficient"]),
                    "frontal_area_m2": float(params["frontal_area_m2"]),
                    "profile_power_factor": float(params["profile_power_factor"]),
                },
                "performance": {
                    "feasible": result.feasible,
                    "flight_time_min": result.flight_time_min,
                    "range_km": result.range_km,
                    "energy_per_km_wh": result.energy_per_km_wh,
                    "total_mass_kg": result.total_mass_kg,
                    "power_required_w": result.power_required_w,
                    "thrust_required_n": result.thrust_required_n,
                    "reason": result.reason,
                },
                "scores": {
                    "mass_score": float(trial.values[0]),
                    "autonomy_score": float(-trial.values[1]),
                    "range_score": float(-trial.values[2]),
                    "power_score": float(trial.values[3]),
                },
            }
        )

        if len(pareto) >= run_config.pareto_size:
            break

    return pareto
