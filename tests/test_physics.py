from __future__ import annotations

import time

from genesis_core.models import MissionSpec
from genesis_core.physics.drone_kernel import evaluate_design, evaluate_from_constraints, evaluate_mission_spec


def test_realistic_quadcopter_feasible_autonomy() -> None:
    result = evaluate_design(
        num_rotors=4,
        prop_diameter_inch=10.0,
        battery_wh=150.0,
        frame_mass_kg=1.0,
        payload_mass_kg=1.0,
        target_autonomy_min=20.0,
    )
    assert result.feasible
    assert 20.0 <= result.flight_time_min <= 30.0


def test_heavy_payload_failure() -> None:
    result = evaluate_design(
        num_rotors=4,
        prop_diameter_inch=10.0,
        battery_wh=100.0,
        frame_mass_kg=1.0,
        payload_mass_kg=5.0,
        target_autonomy_min=10.0,
    )
    assert not result.feasible


def test_from_constraints_supports_autonomy_aliases() -> None:
    spec = MissionSpec.model_validate(
        {
            "object_type": "drone",
            "description": "Mission livraison légère.",
            "constraints": [
                {"name": "payload_kg", "target": 2.0},
                {"name": "flight_time_min", "target": 30.0},
            ],
            "priorities": ["autonomy", "cost"],
        }
    )

    from_constraints = evaluate_from_constraints(
        constraints=spec.constraints,
        num_rotors=6,
        prop_diameter_inch=12.0,
        battery_wh=300.0,
    )
    from_mission = evaluate_mission_spec(
        mission=spec,
        num_rotors=6,
        prop_diameter_inch=12.0,
        battery_wh=300.0,
    )

    assert from_constraints.flight_time_min > 25.0
    assert from_mission.flight_time_min == from_constraints.flight_time_min


def test_benchmark_target_evaluations_per_second() -> None:
    iterations = 120_000

    # warmup (including potential JIT compile)
    for _ in range(1_000):
        evaluate_design(6, 12.0, 300.0, 1.2, 2.0, 30.0)

    start = time.perf_counter()
    for _ in range(iterations):
        evaluate_design(6, 12.0, 300.0, 1.2, 2.0, 30.0)
    duration = time.perf_counter() - start

    throughput = iterations / duration if duration > 0 else 0.0
    assert throughput >= 50_000


def test_forward_flight_penalizes_endurance_but_creates_range() -> None:
    hover = evaluate_design(
        num_rotors=6,
        prop_diameter_inch=12.0,
        battery_wh=300.0,
        frame_mass_kg=1.2,
        payload_mass_kg=2.0,
        target_autonomy_min=0.0,
        forward_speed_kmh=0.0,
    )
    cruise = evaluate_design(
        num_rotors=6,
        prop_diameter_inch=12.0,
        battery_wh=300.0,
        frame_mass_kg=1.2,
        payload_mass_kg=2.0,
        target_autonomy_min=0.0,
        forward_speed_kmh=60.0,
    )

    assert cruise.power_required_w > hover.power_required_w
    assert cruise.flight_time_min < hover.flight_time_min
    assert cruise.range_km > 0.0


def test_constraints_support_cruise_and_wind_aliases() -> None:
    spec = MissionSpec.model_validate(
        {
            "object_type": "drone",
            "description": "Mission de surveillance avec cruise et vent.",
            "constraints": [
                {"name": "payload_kg", "target": 1.5},
                {"name": "autonomy_min", "target": 15.0},
                {"name": "cruise_speed_kmh", "target": 50.0},
                {"name": "max_wind_kmh", "target": 20.0},
            ],
            "priorities": ["autonomy", "range"],
        }
    )

    result = evaluate_mission_spec(spec, num_rotors=6, prop_diameter_inch=12.0, battery_wh=320.0)
    assert result.power_required_w > 0.0
    assert result.range_km > 0.0
