from __future__ import annotations

from unittest.mock import patch

import pytest
from httpx import ASGITransport, AsyncClient

from genesis_core.api.main import MISSION_STORE, SURROGATE_STORE, app
from genesis_core.models import MissionSpec


def _mission() -> MissionSpec:
    return MissionSpec.model_validate(
        {
            "object_type": "drone",
            "description": "Drone de surveillance avec 2kg payload et 30 min autonomie.",
            "constraints": [
                {"name": "payload_kg", "target": 2.0},
                {"name": "autonomy_min", "target": 30.0},
            ],
            "priorities": ["autonomy", "mass", "power"],
        }
    )


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "prompt",
    [
        "Je veux un drone surveillance 2kg avec 30 min d'autonomie minimum.",
        "Conçois un drone inspection avec payload 2kg et objectif 30 minutes.",
        "Drone urbain stabilisé: charge utile 2kg, autonomie cible 30 min.",
    ],
)
async def test_generate_endpoint_three_realistic_prompts(prompt: str) -> None:
    fake_designs = [
        {
            "parameters": {"num_rotors": 6, "prop_diameter_inch": 12.0, "battery_wh": 350.0, "frame_mass_kg": 1.2},
            "performance": {
                "feasible": True,
                "flight_time_min": 31.5,
                "total_mass_kg": 4.3,
                "power_required_w": 500.0,
                "thrust_required_n": 42.2,
            },
            "scores": {"mass_score": 4.3, "autonomy_score": 31.5, "power_score": 500.0},
        }
    ]

    with patch("genesis_core.api.main.DroneMissionExtractionAgent.parse", return_value=_mission()):
        with patch("genesis_core.api.main.solve_designs", return_value=fake_designs):
            async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
                response = await client.post(
                    "/generate",
                    json={"user_prompt": prompt, "n_trials": 100, "pareto_size": 3},
                )

    assert response.status_code == 200
    payload = response.json()
    assert payload["mission"]["object_type"] == "drone"
    assert len(payload["designs"]) == 1
    assert payload["mission_id"]
    assert payload["latency_sec"] >= 0


@pytest.mark.asyncio
async def test_list_missions_and_export_stl() -> None:
    MISSION_STORE.clear()
    mission_id = "mission-123"
    MISSION_STORE[mission_id] = {
        "mission": _mission(),
        "prompt": "prompt test",
        "created_at": 1700000000.0,
        "designs": [{"parameters": {"num_rotors": 4, "prop_diameter_inch": 10.0, "battery_wh": 320.0, "frame_mass_kg": 1.0}}],
    }

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        missions = await client.get("/missions")
        assert missions.status_code == 200
        assert missions.json()[0]["mission_id"] == mission_id

        with patch("genesis_core.export.generate_drone_stl_bytes", return_value=b"stl-binary"):
            exported = await client.get(f"/export/stl/{mission_id}/1")

    assert exported.status_code == 200
    assert exported.content == b"stl-binary"
    assert "attachment" in exported.headers["content-disposition"]


@pytest.mark.asyncio
async def test_generate_endpoint_returns_500_on_parse_error() -> None:
    with patch("genesis_core.api.main.DroneMissionExtractionAgent.parse", side_effect=ValueError("Parse failed")):
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.post(
                "/generate",
                json={"user_prompt": "Prompt invalide mais assez long.", "n_trials": 100, "pareto_size": 3},
            )

    assert response.status_code == 500
    assert "Erreur pipeline" in response.json()["detail"]


@pytest.mark.asyncio
async def test_generate_endpoint_timeout_returns_504() -> None:
    def _slow_solver(*args, **kwargs):
        import time

        time.sleep(0.15)
        return []

    with patch("genesis_core.api.main.DEFAULT_SOLVER_TIMEOUT_SEC", 0.05):
        with patch("genesis_core.api.main.DroneMissionExtractionAgent.parse", return_value=_mission()):
            with patch("genesis_core.api.main.solve_designs", side_effect=_slow_solver):
                async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
                    response = await client.post(
                        "/generate",
                        json={"user_prompt": "Drone 2kg 30min pour test timeout.", "n_trials": 100, "pareto_size": 3},
                    )

    assert response.status_code == 504
    assert "Timeout solver" in response.json()["detail"]



def _table_mission() -> MissionSpec:
    return MissionSpec.model_validate(
        {
            "object_type": "table",
            "description": "Table robuste 180kg et stable.",
            "constraints": [
                {"name": "max_load_kg", "target": 180.0},
                {"name": "stability_index", "target": 1.0},
            ],
            "priorities": ["stability", "cost"],
        }
    )


@pytest.mark.asyncio
async def test_generate_table_route_uses_table_solver() -> None:
    fake_designs = [
        {
            "parameters": {
                "table_length_m": 1.6,
                "table_width_m": 0.8,
                "table_height_m": 0.75,
                "top_thickness_m": 0.03,
                "leg_diameter_m": 0.05,
                "n_legs": 4,
            },
            "performance": {"feasible": True, "max_load_kg": 220.0, "total_mass_kg": 20.0, "estimated_cost_eur": 55.0, "stability_index": 1.1},
        }
    ]

    with patch("genesis_core.api.main.DroneMissionExtractionAgent.parse", return_value=_table_mission()):
        with patch("genesis_core.api.main.solve_table_designs", return_value=fake_designs):
            async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
                response = await client.post(
                    "/generate",
                    json={"user_prompt": "Table 180kg stable.", "n_trials": 100, "pareto_size": 3},
                )

    assert response.status_code == 200
    payload = response.json()
    assert payload["mission"]["object_type"] == "table"
    assert payload["designs"][0]["performance"]["max_load_kg"] >= 180.0



@pytest.mark.asyncio
async def test_surrogate_train_and_predict_routes() -> None:
    fake_artifact = type(
        "FakeArtifact",
        (),
        {
            "object_type": "drone",
            "input_features": ["f1", "f2", "f3"],
            "output_features": ["o1", "o2", "o3"],
            "state_dict": {},
        },
    )()

    with patch("genesis_core.api.main.build_synthetic_dataset", return_value=object()):
        with patch("genesis_core.api.main.train_surrogate", return_value=fake_artifact):
            with patch("genesis_core.api.main.serialize_artifact", return_value={"object_type":"drone","input_features":["f1","f2","f3"],"output_features":["o1","o2","o3"],"state_dict":{}}):
                async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
                    trained = await client.post("/surrogate/train", json={"object_type": "drone", "n_samples": 1000, "epochs": 2})

    assert trained.status_code == 200
    assert trained.json()["status"] == "ok"

    with patch("genesis_core.api.main.deserialize_artifact", return_value=fake_artifact):
        with patch("genesis_core.api.main.predict_with_artifact", return_value={"o1": 1.0, "o2": 2.0, "o3": 3.0}):
            async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
                predicted = await client.post("/surrogate/predict", json={"object_type": "drone", "features": [1.0, 2.0, 3.0]})

    assert predicted.status_code == 200
    assert predicted.json()["predictions"]["o1"] == 1.0



@pytest.mark.asyncio
async def test_generate_uses_surrogate_when_available() -> None:
    SURROGATE_STORE.clear()
    SURROGATE_STORE["drone"] = {
        "object_type": "drone",
        "input_features": ["num_rotors", "prop_diameter_inch", "battery_wh", "frame_mass_kg", "payload_kg"],
        "output_features": ["flight_time_min", "total_mass_kg", "power_required_w"],
        "state_dict": {},
    }

    fake_designs = [{"parameters": {"num_rotors": 4}, "performance": {"feasible": True, "flight_time_min": 30.0}}]

    with patch("genesis_core.api.main.DroneMissionExtractionAgent.parse", return_value=_mission()):
        with patch("genesis_core.api.main.generate_designs_with_surrogate", return_value=fake_designs):
            async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
                response = await client.post(
                    "/generate",
                    json={"user_prompt": "Drone mission surrogate.", "n_trials": 50, "pareto_size": 2, "use_surrogate": True},
                )

    assert response.status_code == 200
    payload = response.json()
    assert payload["used_surrogate"] is True
    assert payload["engine"] == "surrogate"
