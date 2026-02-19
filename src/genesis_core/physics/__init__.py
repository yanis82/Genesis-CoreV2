"""Physics kernels package."""

from genesis_core.physics.drone_kernel import (
    AIR_DENSITY,
    BATTERY_ENERGY_DENSITY,
    GRAVITY,
    SYSTEM_EFFICIENCY,
    USABLE_BATTERY_FRACTION,
    PhysicsResult,
    evaluate_design,
    evaluate_from_constraints,
    evaluate_mission_spec,
)
from genesis_core.physics.table_kernel import (
    TablePhysicsResult,
    evaluate_table_design,
    evaluate_table_from_constraints,
    evaluate_table_mission_spec,
)

__all__ = [
    "AIR_DENSITY",
    "BATTERY_ENERGY_DENSITY",
    "GRAVITY",
    "SYSTEM_EFFICIENCY",
    "USABLE_BATTERY_FRACTION",
    "PhysicsResult",
    "evaluate_design",
    "evaluate_from_constraints",
    "evaluate_mission_spec",
    "TablePhysicsResult",
    "evaluate_table_design",
    "evaluate_table_from_constraints",
    "evaluate_table_mission_spec",
]
