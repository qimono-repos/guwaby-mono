# AGENTS.md — guwaby monorepo

This is the **GUWABY** fullstack monorepo: a quantum-powered pet tracking demo
that combines a Vega OS TV frontend with a Python quantum ML backend.

Human-oriented docs belong in sub-project READMEs. Agents start here.

## The TROVU group

This repository is the TROVU group monorepo ([Linear initiative](https://linear.app/qimono-workspace/initiative/trovu-fe6c37906ce7)).
Members live in their own folders: `guwaby/` (guwaby).
GitHub only runs workflows in the root `.github/workflows/`; a member's own
`.github/` folder is inert. No submodules, no subtrees.

## Qimono (TM) rules

This repository follows [FUNDAMENTO](https://github.com/qimono-repos/fundamento),
the policies of Qimono (TM). Read its `AGENTS.md` first.
If the human says "TS" or "troubleshooting", follow policy P10 at once.
Project knowledge: [wiki/index.md](wiki/index.md).
Work is tracked in Linear, team QIM, initiative TROVU (policy P13).

## Project overview

GUWABY (General Ultra Wide Band Yearly lifespan) is a pet tracking solution.
This monorepo contains:

| Path | What | Stack |
|------|------|-------|
| `apps/tv/` | Fire TV frontend | React Native for Vega, TypeScript, **Bun** |
| `services/quantum-api/` | Quantum ML backend | FastAPI, Strawberry GraphQL, PennyLane, Qiskit, **Jupyter** |
| `data/` | Mock dataset | JSON (MongoDB-ready schema) |
| `packages/shared-types/` | Shared TypeScript types | TypeScript |

The backend runs in a **podman** container. The TV app builds locally via
the Vega SDK. They communicate over GraphQL (HTTP).

## Architecture

```
┌─────────────────────┐       GraphQL         ┌──────────────────────┐
│   TV Frontend       │ ◄──── (HTTP) ───────► │  Quantum API         │
│   apps/tv/          │        :8008           │  services/quantum-api │
│   React Native/Vega │                        │  FastAPI + Strawberry │
│   Runtime: Bun      │                        │  PennyLane + Qiskit  │
└─────────────────────┘                        └──────────────────────┘
                                                        │
                                                        ▼
                                               ┌──────────────┐
                                               │ MongoDB       │
                                               │ (JSON mock)   │
                                               └──────────────┘

┌──────────────────────────────────────────────────────────────────────┐
│  Jupyter Lab (local dev) — port 8088                                │
│  For interactive quantum circuit exploration + notebook development  │
└──────────────────────────────────────────────────────────────────────┘
```

## Development

```bash
# Backend (containerized)
podman compose up --build

# Frontend (local Vega SDK — requires Bun)
cd apps/tv && bun install && bun run start

# Build for Fire TV
cd apps/tv && bun run build:debug

# Jupyter Lab (local, for quantum notebook development)
cd services/quantum-api && uv run jupyter lab --port=8088
```

## Ports

| Service | Port | URL |
|---------|------|-----|
| Quantum API (GraphQL) | **8008** | `http://localhost:8008/graphql` |
| Jupyter Lab | **8088** | `http://localhost:8088` |

## Python ↔ Jupyter notebook convention

Following the convention established in the `qu` repo, **every Python
file in the quantum modules must have a sibling Jupyter notebook** with
the same logic plus markdown explanations.

Rules:
- For every `.py` file in `services/quantum-api/src/quantum_api/quantum/`,
  create a matching `.ipynb` in `services/quantum-api/notebooks/`.
- The notebook must be **self-contained** — it does not import the `.py`
  file. Code is duplicated into notebook cells.
- Notebooks use markdown cells to explain the quantum concepts, circuit
  design, and results before each code block.
- Kernel name: `guwaby-quantum` (display name: `Guwaby Quantum`).
- Install the kernel:
  ```bash
  cd services/quantum-api
  uv run python -m ipykernel install --user \
      --name=guwaby-quantum --display-name="Guwaby Quantum"
  ```
- Test notebooks:
  ```bash
  cd services/quantum-api
  uv run jupyter nbconvert --to notebook --execute \
      --ExecutePreprocessor.kernel_name=guwaby-quantum \
      --ExecutePreprocessor.timeout=300 \
      notebooks/<name>.ipynb --output /dev/null
  ```

Current notebooks:

| Notebook | Source | What it demonstrates |
|----------|--------|---------------------|
| `predictor.ipynb` | `quantum/predictor.py` | PennyLane QML regressor for pet movement |
| `route_optimizer.ipynb` | `quantum/route_optimizer.py` | D-Wave simulated annealing TSP |

## Quantum stack

- **PennyLane** for ML predictions (movement prediction, zone classification)
- **Qiskit / D-Wave Ocean** for route optimization (TSP as QUBO)
- All examples run locally — no cloud credentials needed

## Git and commits

- **Always commit on `main`.** No feature branches unless the user asks.
- Conventional, present-tense subjects: `feat: …`, `docs: …`, `test: …`.
- Do not `git push` unless asked.
- Do not commit `.venv/`, `__pycache__/`, `node_modules/`, `.ipynb_checkpoints/`.

## Security

- No cloud credentials, API keys, or secrets in the tree.
- Use `~/.secrets/` or local env files for any tokens.
