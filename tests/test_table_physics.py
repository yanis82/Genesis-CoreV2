from __future__ import annotations

from genesis_core.physics.table_kernel import evaluate_table_design


def test_table_physics_feasible_case() -> None:
    result = evaluate_table_design(
        table_length_m=1.6,
        table_width_m=0.8,
        table_height_m=0.75,
        top_thickness_m=0.035,
        leg_diameter_m=0.06,
        n_legs=4,
        target_load_kg=150.0,
        target_stability_index=1.0,
    )
    assert result.feasible
    assert result.max_load_kg > 150.0


def test_table_physics_invalid_dimensions() -> None:
    result = evaluate_table_design(
        table_length_m=0.0,
        table_width_m=0.8,
        table_height_m=0.75,
        top_thickness_m=0.035,
        leg_diameter_m=0.06,
        n_legs=4,
    )
    assert not result.feasible
