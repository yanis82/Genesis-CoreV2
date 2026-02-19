from __future__ import annotations

from genesis_core.models import MissionSpec
from genesis_core.solver.table_solver import TableSolverConfig, solve_table_designs


def _table_spec() -> MissionSpec:
    return MissionSpec.model_validate(
        {
            "object_type": "table",
            "description": "Table salle à manger stable, charge 180kg, coût réduit.",
            "constraints": [
                {"name": "max_load_kg", "target": 180.0},
                {"name": "stability_index", "target": 1.0},
            ],
            "priorities": ["stability", "cost", "mass"],
        }
    )


def test_table_solver_returns_designs() -> None:
    designs = solve_table_designs(_table_spec(), TableSolverConfig(n_trials=80, pareto_size=3, seed=3))
    assert designs
    assert len(designs) <= 3
    for design in designs:
        assert design["performance"]["feasible"]
        assert design["performance"]["max_load_kg"] >= 180.0
