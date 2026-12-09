"""Unit tests for redaction guarantees."""

from src.api import filter_output
from src.logging import redact


def test_redact_removes_api_keys_and_bearer_tokens():
    assert "[REDACTED]" in redact("api_key=supersecret")
    assert "[REDACTED]" in redact("Authorization: Bearer abc.def")
    assert "supersecret" not in redact("api_key=supersecret")


def test_filter_output_sanitizes_model_text():
    result = filter_output("你的 api_key=leaked 已记录")
    assert "leaked" not in result
    assert "[REDACTED]" in result
