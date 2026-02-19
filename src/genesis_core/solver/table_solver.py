"""Multi-objective table design solver (scalability proof beyond drone)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import optuna
from optuna.samplers import NSGAIISampler

from genesis_core.models import MissionSpec
from genesis_core.physics.table_kernel import evaluate_table_design

TABLE_LENGTH_OPTIONS = [1.2, 1.4, 1.6, 1.8, 2.0]
TABLE_WIDTH_OPTIONS = [0.6, 0.7, 0.8, 0.9]
TABLE_HEIGHT_OPTIONS = [0.72, 0.75, 0.78, 0.82]
N_LEGS_OPTIONS = [3, 4, 6]
INFEASIBLE_SCORE = 1e9


@dataclass(slots=True)
class TableSolverConfig:
    n_trials: int = 800
    pareto_size: int = 5
    seed: int = 42


def _extract_targets(spec: MissionSpec) -> dict[str, float]:
    target_load_kg = 100.0
    target_stability = 1.0
    for constraint in spec.constraints:
        name = constraint.name.lower()
        if name in {"max_load_kg", "payload_kg"}:
            target_load_kg = constraint.target
        if name == "stability_index":
            target_stability = constraint.target
    return {"max_load_kg": target_load_kg, "stability_index": target_stability}


def _build_objective(spec: MissionSpec):
    targets = _extract_targets(spec)
    target_load_kg = targets["max_load_kg"]
    target_stability = targets["stability_index"]

    def objective(trial: optuna.Trial) -> tuple[float, float, float]:
        length_m = trial.suggest_categorical("table_length_m", TABLE_LENGTH_OPTIONS)
        width_m = trial.suggest_categorical("table_width_m", TABLE_WIDTH_OPTIONS)
        height_m = trial.suggest_categorical("table_height_m", TABLE_HEIGHT_OPTIONS)
        top_thickness_m = trial.suggest_float("top_thickness_m", 0.02, 0.06, step=0.005)
        leg_diameter_m = trial.suggest_float("leg_diameter_m", 0.03, 0.08, step=0.005)
        n_legs = trial.suggest_categorical("n_legs", N_LEGS_OPTIONS)

        result = evaluate_table_design(
            table_length_m=length_m,
            table_width_m=width_m,
            table_height_m=height_m,
            top_thickness_m=top_thickness_m,
            leg_diameter_m=leg_diameter_m,
            n_legs=n_legs,
            target_load_kg=target_load_kg,
            target_stability_index=target_stability,
        )

        if not result.feasible:
            return (INFEASIBLE_SCORE, INFEASIBLE_SCORE, INFEASIBLE_SCORE)

        return (result.total_mass_kg, result.estimated_cost_eur, -result.max_load_kg)

    return objective


def solve_table_designs(spec: MissionSpec, config: TableSolverConfig | None = None) -> list[dict[str, Any]]:
    run_config = config or TableSolverConfig()
    objective = _build_objective(spec)

    study = optuna.create_study(
        directions=["minimize", "minimize", "minimize"],
        sampler=NSGAIISampler(seed=run_config.seed),
    )
    study.optimize(objective, n_trials=run_config.n_trials)

    targets = _extract_targets(spec)
    pareto: list[dict[str, Any]] = []
    for trial in study.best_trials:
        params = trial.params
        result = evaluate_table_design(
            table_length_m=float(params["table_length_m"]),
            table_width_m=float(params["table_width_m"]),
            table_height_m=float(params["table_height_m"]),
            top_thickness_m=float(params["top_thickness_m"]),
            leg_diameter_m=float(params["leg_diameter_m"]),
            n_legs=int(params["n_legs"]),
            target_load_kg=targets["max_load_kg"],
            target_stability_index=targets["stability_index"],
        )
        if not result.feasible:
            continue

        pareto.append(
            {
                "parameters": {
                    "table_length_m": float(params["table_length_m"]),
                    "table_width_m": float(params["table_width_m"]),
                    "table_height_m": float(params["table_height_m"]),
                    "top_thickness_m": float(params["top_thickness_m"]),
                    "leg_diameter_m": float(params["leg_diameter_m"]),
                    "n_legs": int(params["n_legs"]),
                },
                "performance": {
                    "feasible": result.feasible,
                    "max_load_kg": result.max_load_kg,
                    "total_mass_kg": result.total_mass_kg,
                    "estimated_cost_eur": result.estimated_cost_eur,
                    "stability_index": result.stability_index,
                    "reason": result.reason,
                },
                "scores": {
                    "mass_score": float(trial.values[0]),
                    "cost_score": float(trial.values[1]),
                    "load_score": float(-trial.values[2]),
                },
            }
        )

        if len(pareto) >= run_config.pareto_size:
            break

    return pareto
