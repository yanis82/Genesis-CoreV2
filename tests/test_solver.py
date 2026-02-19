from __future__ import annotations

import time

from genesis_core.models import MissionSpec, PhysicalConstraint
from genesis_core.solver.drone_solver import SolverConfig, solve_designs


def _sample_spec() -> MissionSpec:
    return MissionSpec.model_validate(
        {
            "object_type": "drone",
            "description": "Drone surveillance 2kg, autonomie cible 30 minutes.",
            "constraints": [
                {"name": "payload_kg", "target": 2.0},
                {"name": "autonomy_min", "target": 30.0},
                {"name": "cruise_speed_kmh", "target": 60.0},
            ],
            "priorities": ["autonomy", "range", "mass", "power"],
        }
    )


def test_solver_returns_pareto_designs() -> None:
    spec = _sample_spec()
    designs = solve_designs(spec, SolverConfig(n_trials=80, pareto_size=3, seed=7))

    assert len(designs) >= 1
    assert len(designs) <= 3

    for design in designs:
        assert design["performance"]["feasible"]
        assert design["performance"]["flight_time_min"] >= 30.0
        assert design["parameters"]["num_rotors"] in {4, 6, 8}

        assert design["performance"]["range_km"] >= 0.0
        assert design["scores"]["range_score"] >= 0.0


def test_solver_scores_are_consistent() -> None:
    spec = _sample_spec()
    designs = solve_designs(spec, SolverConfig(n_trials=60, pareto_size=2, seed=1))
    assert designs

    for design in designs:
        perf = design["performance"]
        scores = design["scores"]
        assert abs(scores["autonomy_score"] - perf["flight_time_min"]) < 1e-9
        assert abs(scores["mass_score"] - perf["total_mass_kg"]) < 1e-9
        assert abs(scores["power_score"] - perf["power_required_w"]) < 1e-9
        assert abs(scores["range_score"] - perf["range_km"]) < 1e-9


def test_solver_benchmark_under_four_seconds_for_1000_trials() -> None:
    spec = _sample_spec()
    start = time.perf_counter()
    designs = solve_designs(spec, SolverConfig(n_trials=1000, pareto_size=5, seed=123))
    elapsed = time.perf_counter() - start

    assert designs
    assert elapsed < 4.0
