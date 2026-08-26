"""GUWABY Quantum API — configuration."""

import os
from pathlib import Path


def _find_data_dir() -> Path:
    """Find the data directory, checking env var, then common locations."""
    env = os.getenv("DATA_DIR")
    if env:
        return Path(env).resolve()

    # Search relative to this file (services/quantum-api/src/quantum_api/config.py)
    here = Path(__file__).resolve().parent
    candidates = [
        here.parent.parent.parent.parent / "data",  # monorepo root / data
        here.parent.parent / "data",                  # services/quantum-api/data
        Path("/app/data"),                            # container default
        Path.cwd() / "data",                          # CWD fallback
    ]
    for c in candidates:
        if (c / "mock_pets.json").exists():
            return c
    return candidates[0]


class Settings:
    app_name: str = "GUWABY Quantum API"
    debug: bool = os.getenv("DEBUG", "false").lower() == "true"
    host: str = os.getenv("HOST", "0.0.0.0")
    port: int = int(os.getenv("PORT", "8000"))

    quantum_backend: str = os.getenv("QUANTUM_BACKEND", "pennylane")

    data_dir: Path = _find_data_dir()
    mock_pets_file: Path = _find_data_dir() / "mock_pets.json"

    cors_origins: list[str] = ["*"]


settings = Settings()
