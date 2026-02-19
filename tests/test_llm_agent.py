from __future__ import annotations

from typing import Any

from genesis_core.llm_agent import DroneMissionExtractionAgent
from genesis_core.models import MissionSpec


class _FakeCompletions:
    def __init__(self, payloads: list[dict[str, Any]]) -> None:
        self._payloads = payloads
        self.calls: list[dict[str, Any]] = []

    def create(self, **kwargs: Any) -> MissionSpec:
        self.calls.append(kwargs)
        payload = self._payloads.pop(0)
        return MissionSpec.model_validate(payload)


class _FakeChat:
    def __init__(self, payloads: list[dict[str, Any]]) -> None:
        self.completions = _FakeCompletions(payloads)


class FakeInstructorClient:
    def __init__(self, payloads: list[dict[str, Any]]) -> None:
        self.chat = _FakeChat(payloads)


def test_structured_extraction_three_realistic_queries() -> None:
    payloads = [
        {
            "object_type": "drone",
            "description": "Drone immobilier stable au vent avec caméra de 1.2 kg et budget 2200 EUR.",
            "constraints": [
                {"name": "flight_time_min", "target": 28},
                {"name": "payload_kg", "target": 1.2},
                {"name": "budget_eur", "target": 2200},
            ],
            "priorities": ["stability", "autonomy", "cost"],
        },
        {
            "object_type": "drone",
            "description": "Drone livraison urbaine silencieux pour 2 kg de charge utile.",
            "constraints": [
                {"name": "payload_kg", "target": 2},
                {"name": "flight_time_min", "target": 18},
            ],
            "priorities": ["cost", "noise", "autonomy"],
        },
        {
            "object_type": "drone",
            "description": "Drone d'inspection intérieure, maniable, sécurisé et léger.",
            "constraints": [
                {"name": "flight_time_min", "target": 15},
            ],
            "priorities": ["safety", "maneuverability", "mass"],
        },
    ]

    client = FakeInstructorClient(payloads)
    agent = DroneMissionExtractionAgent(client=client)

    prompts = [
        "drone immobilier 28 min, caméra 1.2kg, budget 2200, stable vent",
        "drone livraison 2kg, 18 min, silencieux, coût min",
        "drone inspection indoor, 15 min mini, très maniable, sécurité d'abord",
    ]

    outputs = [agent.parse(prompt) for prompt in prompts]

    assert len(outputs) == 3
    assert outputs[0].constraints[0].name == "flight_time_min"
    assert outputs[1].priorities[0] == "cost"
    assert "safety" in outputs[2].priorities
    assert len(client.chat.completions.calls) == 3


def test_priority_normalization_and_dedup() -> None:
    spec = MissionSpec.model_validate(
        {
            "object_type": "drone",
            "description": "Mission avec priorités répétées.",
            "constraints": [{"name": "flight_time_min", "target": 20}],
            "priorities": ["Low Cost", "stability", "low cost"],
        }
    )

    assert spec.priorities == ["low_cost", "stability"]
