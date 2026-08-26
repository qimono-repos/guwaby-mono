# GUWABY

**by Qimono**

Quantum-powered pet tracking — fullstack monorepo.

## What is this?

GUWABY combines a **React Native TV app** (Amazon Fire TV / Vega OS) with a
**quantum machine learning backend** to demonstrate geospatial optimization
for pet tracking. The backend uses PennyLane and Qiskit to predict pet
movement patterns and optimize multi-stop routes.

## Structure

```
guwaby/
├── apps/tv/                    # Fire TV frontend (React Native for Vega, Bun)
├── services/quantum-api/       # Quantum ML API (FastAPI + Strawberry GraphQL)
├── data/                       # Mock pet location dataset
├── packages/shared-types/      # Shared TypeScript types
└── podman-compose.yml          # Backend container orchestration
```

## Runtimes

| Layer | Runtime | Why |
|-------|---------|-----|
| **TV frontend** | **Bun** | Default JS runtime + package manager. Faster installs, faster scripts, native TypeScript. Lockfile: `bun.lock`. |
| **Quantum API** | **Python 3.11** (Guix) | PennyLane + Qiskit + D-Wave. Containerized via podman. |

## Quick start

```bash
# Install Bun (if not already)
curl -fsSL https://bun.sh/install | bash

# Start the quantum API backend
podman compose up --build

# In another terminal — develop the TV app
cd apps/tv
bun install
bun run start

# Build for Fire TV
cd apps/tv
bun run build:debug
```

The GraphQL playground is available at `http://localhost:8000/graphql` when
the backend is running.

## Frontend commands (Bun)

All frontend scripts use **Bun** as the default runtime:

```bash
bun install             # Install dependencies
bun test                # Run tests
bun run lint            # Lint source
bun run lint:fix        # Auto-fix lint
bun run build:debug     # Vega Debug build
bun run build:release   # Vega Release build
bun run release         # lint → test → build (full pipeline)
```

Do not use `npm` — the project uses `bun.lock` as its canonical lockfile.
