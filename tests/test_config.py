"""Unit tests for core/config.py."""

import pytest

from core.config import load_settings, settings


def test_missing_env_vars_raise_clear_error(monkeypatch, tmp_path):
    """Missing required variables should raise ValueError naming the missing keys."""
    for key in ("GEMINI_API_KEY", "DATABASE_URL", "EMBED_MODEL", "LLM_MODEL", "EMBED_DIM"):
        monkeypatch.delenv(key, raising=False)

    # Set only a subset so we can verify the missing ones are named.
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    monkeypatch.setenv("EMBED_MODEL", "gemini-embedding-001")

    with pytest.raises(ValueError) as exc_info:
        load_settings(dotenv_path=tmp_path / ".env", load_env=False)

    message = str(exc_info.value)
    assert "DATABASE_URL" in message
    assert "LLM_MODEL" in message
    assert "EMBED_DIM" in message
    # Ensure secret values are never echoed in error messages.
    assert "test-key" not in message


def test_valid_env_vars_load(monkeypatch, tmp_path):
    """Valid environment variables should load into the settings object."""
    monkeypatch.setenv("GEMINI_API_KEY", "test-gemini-key")
    monkeypatch.setenv("DATABASE_URL", "postgresql://user:pass@localhost:5432/db")
    monkeypatch.setenv("EMBED_MODEL", "gemini-embedding-001")
    monkeypatch.setenv("LLM_MODEL", "gemini-2.5-flash")
    monkeypatch.setenv("EMBED_DIM", "768")

    loaded = settings.reload(dotenv_path=tmp_path / ".env", load_env=False)

    assert loaded.GEMINI_API_KEY == "test-gemini-key"
    assert loaded.DATABASE_URL == "postgresql://user:pass@localhost:5432/db"
    assert loaded.EMBED_MODEL == "gemini-embedding-001"
    assert loaded.LLM_MODEL == "gemini-2.5-flash"
    assert loaded.EMBED_DIM == 768
    # Accessing via the shared `settings` proxy also works.
    assert settings.EMBED_DIM == 768
