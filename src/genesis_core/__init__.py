"""Genesis-Core package."""

from genesis_core.llm_agent import DroneMissionExtractionAgent
from genesis_core.models import DesignParameters, MissionSpec, PhysicalConstraint
from genesis_core.physics.drone_kernel import (
    PhysicsResult,
    evaluate_design,
    evaluate_from_constraints,
    evaluate_mission_spec,
)
from genesis_core.physics.table_kernel import TablePhysicsResult, evaluate_table_design
from genesis_core.solver.drone_solver import SolverConfig, solve_designs
from genesis_core.solver.table_solver import TableSolverConfig, solve_table_designs
from genesis_core.surrogate.model import (
    build_synthetic_dataset,
    generate_designs_with_surrogate,
    predict_with_artifact,
    train_surrogate,
)

__all__ = [
    "DesignParameters",
    "DroneMissionExtractionAgent",
    "MissionSpec",
    "PhysicalConstraint",
    "PhysicsResult",
    "TablePhysicsResult",
    "SolverConfig",
    "TableSolverConfig",
    "evaluate_design",
    "evaluate_from_constraints",
    "evaluate_mission_spec",
    "evaluate_table_design",
    "solve_designs",
    "solve_table_designs",
    "build_synthetic_dataset",
    "train_surrogate",
    "predict_with_artifact",
    "generate_designs_with_surrogate",
]
