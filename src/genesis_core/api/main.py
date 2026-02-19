"""Genesis-Core FastAPI orchestrator for end-to-end physical object MVP."""

from __future__ import annotations

import asyncio
import os
import time
import uuid
from typing import Any

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Response
from pydantic import BaseModel, Field

from genesis_core.llm_agent import DroneMissionExtractionAgent
from genesis_core.models import MissionSpec
from genesis_core.solver.drone_solver import SolverConfig, solve_designs
from genesis_core.solver.table_solver import TableSolverConfig, solve_table_designs
from genesis_core.surrogate import (
    SurrogateArtifact,
    build_synthetic_dataset,
    deserialize_artifact,
    generate_designs_with_surrogate,
    predict_with_artifact,
    serialize_artifact,
    train_surrogate,
)

load_dotenv()

DEFAULT_MODEL = os.getenv("GENESIS_LLM_MODEL", "gpt-4o")
DEFAULT_SOLVER_TIMEOUT_SEC = float(os.getenv("GENESIS_SOLVER_TIMEOUT_SEC", "8.0"))

app = FastAPI(
    title="Genesis-Core API",
    description="Generative Engineering Platform - Drone/Table MVP",
    version="1.0.0",
)

MISSION_STORE: dict[str, dict[str, Any]] = {}
SURROGATE_STORE: dict[str, dict[str, Any]] = {}


class GenerateRequest(BaseModel):
    """Input for end-to-end generation."""

    user_prompt: str = Field(min_length=10, max_length=4000)
    n_trials: int = Field(default=1000, ge=10, le=5000)
    pareto_size: int = Field(default=5, ge=1, le=10)
    model: str = Field(default=DEFAULT_MODEL, min_length=2)
    use_surrogate: bool = True


class GenerateResponse(BaseModel):
    """Output payload of parsed mission and Pareto-optimal designs."""

    mission_id: str
    mission: MissionSpec
    designs: list[dict[str, Any]]
    latency_sec: float
    used_surrogate: bool
    engine: str


class MissionSummary(BaseModel):
    mission_id: str
    created_at: float
    prompt: str
    object_type: str
    design_count: int


class SurrogateTrainRequest(BaseModel):
    object_type: str = Field(pattern="^(drone|table)$")
    n_samples: int = Field(default=5000, ge=500, le=200000)
    epochs: int = Field(default=60, ge=1, le=500)


class SurrogatePredictRequest(BaseModel):
    object_type: str = Field(pattern="^(drone|table)$")
    features: list[float] = Field(min_length=3, max_length=8)


class SurrogatePredictResponse(BaseModel):
    object_type: str
    predictions: dict[str, float]


@app.get("/")
async def root() -> dict[str, str]:
    return {"message": "Genesis-Core API - MVP ready"}


@app.get("/missions", response_model=list[MissionSummary])
async def list_missions() -> list[MissionSummary]:
    return [
        MissionSummary(
            mission_id=mission_id,
            created_at=payload["created_at"],
            prompt=payload["prompt"],
            object_type=payload["mission"].object_type,
            design_count=len(payload["designs"]),
        )
        for mission_id, payload in sorted(MISSION_STORE.items(), key=lambda item: item[1]["created_at"], reverse=True)
    ]


async def _run_physics_solver(mission: MissionSpec, request: GenerateRequest) -> list[dict[str, Any]]:
    if mission.object_type == "drone":
        solver_config = SolverConfig(n_trials=request.n_trials, pareto_size=request.pareto_size)
        return await asyncio.wait_for(
            asyncio.to_thread(solve_designs, mission, solver_config), timeout=DEFAULT_SOLVER_TIMEOUT_SEC
        )
    if mission.object_type == "table":
        solver_config = TableSolverConfig(n_trials=request.n_trials, pareto_size=request.pareto_size)
        return await asyncio.wait_for(
            asyncio.to_thread(solve_table_designs, mission, solver_config), timeout=DEFAULT_SOLVER_TIMEOUT_SEC
        )
    raise HTTPException(status_code=400, detail="object_type non supporté")


@app.post("/generate", response_model=GenerateResponse)
async def generate_design(request: GenerateRequest) -> GenerateResponse:
    """Run parsing + surrogate/physics solver and return structured output."""

    started_at = time.perf_counter()

    try:
        agent = DroneMissionExtractionAgent(model=request.model)
        mission = await asyncio.to_thread(agent.parse, request.user_prompt)

        used_surrogate = False
        engine = "physics"

        try:
            if request.use_surrogate and mission.object_type in SURROGATE_STORE:
                artifact = deserialize_artifact(SURROGATE_STORE[mission.object_type])
                designs = await asyncio.wait_for(
                    asyncio.to_thread(
                        generate_designs_with_surrogate,
                        artifact,
                        mission.constraints,
                        request.n_trials,
                        request.pareto_size,
                        42,
                    ),
                    timeout=DEFAULT_SOLVER_TIMEOUT_SEC,
                )
                if designs:
                    used_surrogate = True
                    engine = "surrogate"
                else:
                    designs = await _run_physics_solver(mission, request)
            else:
                designs = await _run_physics_solver(mission, request)
        except Exception:
            # hard fallback to deterministic solver
            designs = await _run_physics_solver(mission, request)
            used_surrogate = False
            engine = "physics_fallback"

        mission_id = str(uuid.uuid4())
        MISSION_STORE[mission_id] = {
            "mission": mission,
            "designs": designs,
            "prompt": request.user_prompt,
            "created_at": time.time(),
        }

        latency = round(time.perf_counter() - started_at, 3)
        return GenerateResponse(
            mission_id=mission_id,
            mission=mission,
            designs=designs,
            latency_sec=latency,
            used_surrogate=used_surrogate,
            engine=engine,
        )

    except HTTPException:
        raise
    except asyncio.TimeoutError as exc:
        raise HTTPException(status_code=504, detail="Timeout solver: réduire n_trials") from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Erreur pipeline: {exc}") from exc


@app.get("/export/stl/{mission_id}/{rank}")
async def export_stl(mission_id: str, rank: int) -> Response:
    payload = MISSION_STORE.get(mission_id)
    if payload is None:
        raise HTTPException(status_code=404, detail="Mission introuvable")
    if rank < 1 or rank > len(payload["designs"]):
        raise HTTPException(status_code=404, detail="Rank de design invalide")

    mission = payload["mission"]
    design = payload["designs"][rank - 1]

    from genesis_core.export import generate_drone_stl_bytes, generate_table_stl_bytes

    if mission.object_type == "drone":
        stl_data = generate_drone_stl_bytes(design["parameters"])
    elif mission.object_type == "table":
        stl_data = generate_table_stl_bytes(design["parameters"])
    else:
        raise HTTPException(status_code=400, detail="Export STL non supporté pour cet objet")

    return Response(
        content=stl_data,
        media_type="model/stl",
        headers={"Content-Disposition": f'attachment; filename="{mission.object_type}_design_{mission_id}_{rank}.stl"'},
    )


@app.post("/surrogate/train")
async def train_surrogate_endpoint(request: SurrogateTrainRequest) -> dict[str, object]:
    start = time.perf_counter()
    try:
        dataset = await asyncio.to_thread(build_synthetic_dataset, request.object_type, request.n_samples, 42)
        artifact: SurrogateArtifact = await asyncio.to_thread(train_surrogate, dataset, request.epochs, 1e-3)
        SURROGATE_STORE[request.object_type] = serialize_artifact(artifact)
        return {
            "status": "ok",
            "object_type": request.object_type,
            "samples": request.n_samples,
            "epochs": request.epochs,
            "latency_sec": round(time.perf_counter() - start, 3),
            "outputs": artifact.output_features,
        }
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Erreur entrainement surrogate: {exc}") from exc


@app.post("/surrogate/predict", response_model=SurrogatePredictResponse)
async def surrogate_predict_endpoint(request: SurrogatePredictRequest) -> SurrogatePredictResponse:
    payload = SURROGATE_STORE.get(request.object_type)
    if payload is None:
        raise HTTPException(status_code=404, detail="Surrogate non entraîné pour cet objet")

    artifact = deserialize_artifact(payload)

    if len(request.features) != len(artifact.input_features):
        raise HTTPException(
            status_code=400,
            detail=f"Nombre de features invalide: attendu {len(artifact.input_features)}, reçu {len(request.features)}",
        )

    try:
        predictions = await asyncio.to_thread(predict_with_artifact, artifact, request.features)
        return SurrogatePredictResponse(object_type=request.object_type, predictions=predictions)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Erreur inference surrogate: {exc}") from exc
