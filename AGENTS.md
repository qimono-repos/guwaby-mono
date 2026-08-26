# AGENTS.md — guwaby monorepo

This is the **GUWABY** fullstack monorepo: a quantum-powered pet tracking demo
that combines a Vega OS TV frontend with a Python quantum ML backend.

Human-oriented docs belong in sub-project READMEs. Agents start here.

## Project overview

GUWABY (General Ultra Wide Band Yearly lifespan) is a pet tracking solution.
This monorepo contains:

| Path | What | Stack |
|------|------|-------|
| `apps/tv/` | Fire TV frontend | React Native for Vega, TypeScript, **Bun** |
| `services/quantum-api/` | Quantum ML backend | FastAPI, Strawberry GraphQL, PennyLane, Qiskit |
| `data/` | Mock dataset | JSON (MongoDB-ready schema) |
| `packages/shared-types/` | Shared TypeScript types | TypeScript |

The backend runs in a **podman** container. The TV app builds locally via
the Vega SDK. They communicate over GraphQL (HTTP).

## Architecture

```
┌─────────────────────┐       GraphQL        ┌──────────────────────┐
│   TV Frontend       │ ◄──── (HTTP) ──────► │  Quantum API         │
│   apps/tv/          │                       │  services/quantum-api │
│   React Native/Vega │                       │  FastAPI + Strawberry │
│                     │                       │  PennyLane + Qiskit  │
└─────────────────────┘                       └──────────────────────┘
                                                        │
                                                        ▼
                                               ┌──────────────┐
                                               │ MongoDB       │
                                               │ (JSON mock)   │
                                               └──────────────┘
```

## Development

```bash
# Backend (containerized)
podman compose up --build

# Frontend (local Vega SDK — requires Bun)
cd apps/tv && bun install && bun run start

# Build for Fire TV
cd apps/tv && bun run build:debug
```

## Quantum stack

- **PennyLane** for ML predictions (movement prediction, zone classification)
- **Qiskit / D-Wave Ocean** for route optimization (TSP as QUBO)
- All examples run locally — no cloud credentials needed

## Git and commits

- Commit directly on `main`. No feature branches unless the user asks.
- Conventional, present-tense subjects: `feat: …`, `docs: …`, `test: …`.
- Do not `git push` unless asked.
- Do not commit `.venv/`, `__pycache__/`, `node_modules/`, `.ipynb_checkpoints/`.

## Security

- No cloud credentials, API keys, or secrets in the tree.
- Use `~/.secrets/` or local env files for any tokens.
