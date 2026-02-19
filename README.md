# Genesis-Core: Generative Engineering Platform (v1.0)

Plateforme complète de conception générative universelle :

- Prompt naturel → MissionSpec strict (LLM structuré)
- Optimisation multi-objectifs (Pareto)
- Kernels physiques déterministes (drone + table)
- Accélération **Surrogate Neural Model** (PyTorch)
- Visualisation 3D procédurale (Next.js + R3F)
- Export CAO STL (drone + table)

## Features clés

- Multi-objets : `drone` (aéro) + `table` (structure)
- `POST /generate` avec `use_surrogate=true` (fallback automatique vers physique)
- `POST /surrogate/train` + `POST /surrogate/predict`
- `GET /missions` + `GET /export/stl/{mission_id}/{rank}`

## Stack

- Python/FastAPI + Optuna NSGA-II
- Numba physics kernels
- PyTorch surrogate MLP
- Next.js 14 + React Three Fiber
- Docker Compose full stack

## Run (full stack)

```bash
docker compose up --build
```

- Backend: http://127.0.0.1:8000/docs
- Frontend: http://127.0.0.1:3000

## Run (local dev)

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e .[dev,api,surrogate]
uvicorn genesis_core.api.main:app --reload
```

```bash
cd genesis-frontend
npm install
export NEXT_PUBLIC_API_URL=http://127.0.0.1:8000
npm run dev
```

## Exemple surrogate

```bash
curl -X POST http://127.0.0.1:8000/surrogate/train \
  -H "Content-Type: application/json" \
  -d '{"object_type":"drone","n_samples":100000,"epochs":80}'

curl -X POST http://127.0.0.1:8000/generate \
  -H "Content-Type: application/json" \
  -d '{"user_prompt":"Drone surveillance 2kg, 30 min", "use_surrogate":true, "n_trials":1000, "pareto_size":5}'
```

## Performance cible

- Kernel physique : très haut débit CPU (évaluations massives)
- Surrogate : accélération temps réel des évaluations pour Pareto <1s (selon machine/modèle)

## Communication kit

- Post LinkedIn prêt à publier : `docs/LINKEDIN_POST_FR.md`
- Checklist assets portfolio : `docs/PORTFOLIO_ASSETS_CHECKLIST.md`
- Évaluation physique forward-flight : `docs/FORWARD_FLIGHT_PHYSICS_EVALUATION_FR.md`

## Rust Physics Kernel (Genesis-RS)

Un kernel Rust dédié est ajouté dans `genesis-rs/` pour une base industrielle haute performance (f64 strict, serde, WASM-ready):

```bash
cd genesis-rs
cargo test
```

Ce module implémente le hover multicoptère via Momentum Theory avec correction vent (enveloppe `wind_resistance_kmh`) et une extension aérodynamique avancée (traînée en vol avant + terme de profil), avec sortie faisabilité explicite.
