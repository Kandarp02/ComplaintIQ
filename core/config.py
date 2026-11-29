"""Application configuration loaded from environment variables and `.env`."""

from dataclasses import dataclass
import os
from pathlib import Path
from typing import Optional

from dotenv import load_dotenv

# All environment variables required for ComplaintIQ to run.
REQUIRED_ENV_VARS = (
    "GEMINI_API_KEY",
    "DATABASE_URL",
    "EMBED_MODEL",
    "LLM_MODEL",
    "EMBED_DIM",
)


@dataclass(frozen=True)
class Settings:
    """Validated runtime settings for ComplaintIQ."""

    GEMINI_API_KEY: str
    DATABASE_URL: str
    EMBED_MODEL: str
    LLM_MODEL: str
    EMBED_DIM: int


def _require_env(name: str) -> str:
    """Read a required environment variable or raise a clear error naming it."""
    value = os.getenv(name, "").strip()
    if not value:
        # Only include the variable name in the error, never any secret values.
        raise ValueError(f"Missing required environment variable: {name}")
    return value


def load_settings(dotenv_path: Optional[Path] = None, load_env: bool = True) -> Settings:
    """Load `.env` (if requested) and validate all required settings."""
    if load_env:
        load_dotenv(dotenv_path=dotenv_path)

    # Check every required variable so the error names what is missing.
    missing = [name for name in REQUIRED_ENV_VARS if not os.getenv(name, "").strip()]
    if missing:
        raise ValueError(
            "Missing required environment variable(s): " + ", ".join(missing)
        )

    raw_dim = _require_env("EMBED_DIM")
    try:
        embed_dim = int(raw_dim)
    except ValueError as exc:
        raise ValueError("Environment variable EMBED_DIM must be an integer.") from exc

    if embed_dim <= 0:
        raise ValueError("Environment variable EMBED_DIM must be a positive integer.")

    return Settings(
        GEMINI_API_KEY=_require_env("GEMINI_API_KEY"),
        DATABASE_URL=_require_env("DATABASE_URL"),
        EMBED_MODEL=_require_env("EMBED_MODEL"),
        LLM_MODEL=_require_env("LLM_MODEL"),
        EMBED_DIM=embed_dim,
    )


class _LazySettings:
    """Delays loading `.env` until a setting is actually accessed.

    This lets modules and tests import `settings` without crashing if `.env`
    is not configured yet.
    """

    def __init__(self) -> None:
        self._cached: Optional[Settings] = None

    def reload(self, dotenv_path: Optional[Path] = None, load_env: bool = True) -> Settings:
        """Force-reload settings from the current environment."""
        self._cached = load_settings(dotenv_path=dotenv_path, load_env=load_env)
        return self._cached

    def _get(self) -> Settings:
        if self._cached is None:
            self._cached = load_settings()
        return self._cached

    def __getattr__(self, name: str):
        return getattr(self._get(), name)


# Shared settings object imported across the app: `from core.config import settings`
settings = _LazySettings()
