"""Unit tests for environment configuration loading."""

import pytest

from src.config import ConfigError, load_config, public_status


def test_load_config_reads_environment(monkeypatch):
    monkeypatch.setenv("API_KEY", "secret-value")
    monkeypatch.setenv("BASE_URL", "https://example.com/v1/")
    monkeypatch.setenv("MODEL", "test-model")
    monkeypatch.delenv("CONTEXT_LIMIT", raising=False)

    connection = load_config()
    assert connection.base_url == "https://example.com/v1"
    assert connection.supports_stream is True
    assert public_status(connection) == {
        "configured": True,
        "model": "test-model",
        "supports_stream": True,
    }


def test_load_config_rejects_missing_values(monkeypatch, tmp_path):
    for key in ("API_KEY", "BASE_URL", "MODEL"):
        monkeypatch.delenv(key, raising=False)
    with pytest.raises(ConfigError, match="API_KEY"):
        load_config(tmp_path / "missing.env")
