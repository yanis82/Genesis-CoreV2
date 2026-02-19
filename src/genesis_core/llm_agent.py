"""Agent LLM de parsing sémantique strict vers MissionSpec."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Protocol

from genesis_core.models import MissionSpec


SYSTEM_PROMPT = """You are Genesis Architect Parser.
Your only job is to extract a strict MissionSpec for physical object design from user text.
Supported object_type values: 'drone' or 'table'.
Rules:
- Never perform numerical physics calculations.
- Extract only explicit user requirements or safe defaults.
- Constraints must be measurable with numeric targets.
- Priorities must be short machine-friendly tokens.
"""


class CompletionClient(Protocol):
    """Protocole minimal pour permettre le mock en tests."""

    class chat:  # noqa: N801 - mimic provider shape
        class completions:  # noqa: N801
            @staticmethod
            def create(*args: Any, **kwargs: Any) -> MissionSpec: ...


@dataclass(slots=True)
class DroneMissionExtractionAgent:
    """Extraction structurée garantie via Instructor + Pydantic."""

    model: str = "gpt-4.1-mini"
    client: CompletionClient | None = None

    def __post_init__(self) -> None:
        if self.client is None:
            import instructor
            from openai import OpenAI

            openai_client = OpenAI()
            self.client = instructor.from_openai(openai_client)

    def parse(self, user_request: str) -> MissionSpec:
        """Transforme une demande naturelle en `MissionSpec` validé."""
        assert self.client is not None
        response = self.client.chat.completions.create(
            model=self.model,
            temperature=0,
            response_model=MissionSpec,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_request},
            ],
        )
        return response
