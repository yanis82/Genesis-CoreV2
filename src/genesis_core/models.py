"""Modèles de données universels du MVP Genesis-Core."""

from __future__ import annotations

from typing import Any, Dict, List, Literal

from pydantic import BaseModel, Field, field_validator


class PhysicalConstraint(BaseModel):
    """Contrainte physique exprimée par l'utilisateur."""

    name: str = Field(min_length=2, description="Nom canonique de la contrainte")
    target: float = Field(description="Cible numérique")
    weight: float = Field(default=1.0, gt=0.0, le=5.0)
    tolerance: float = Field(default=0.05, ge=0.0, le=0.5)


class MissionSpec(BaseModel):
    """Spécification de mission normalisée, indépendante du moteur physique."""

    object_type: Literal["drone", "table"] = "drone"
    description: str = Field(min_length=12)
    constraints: List[PhysicalConstraint] = Field(min_length=1)
    priorities: List[str] = Field(min_length=1)

    @field_validator("priorities")
    @classmethod
    def normalize_priorities(cls, value: List[str]) -> List[str]:
        normalized = [item.strip().lower().replace(" ", "_") for item in value]
        unique = list(dict.fromkeys(normalized))
        if len(unique) != len(normalized):
            return unique
        return normalized


class DesignParameters(BaseModel):
    """Place-holder pour la prochaine brique (physics kernel)."""

    parameters: Dict[str, float]
    metadata: Dict[str, Any] = Field(default_factory=dict)
