"""Tests for SECRET_KEY handling (backend/config.py has no Flask imports)."""
import pytest

from backend.config import InsecureConfigError, resolve_secret_key


@pytest.mark.parametrize("value", [None, "", "   "])
def test_production_requires_secret_key(value):
    with pytest.raises(InsecureConfigError):
        resolve_secret_key("production", value)


@pytest.mark.parametrize("value", ["dev-secret-change-me", "change-me-in-production"])
def test_production_rejects_known_placeholders(value):
    with pytest.raises(InsecureConfigError):
        resolve_secret_key("production", value)


def test_production_rejects_short_key():
    with pytest.raises(InsecureConfigError):
        resolve_secret_key("production", "short-key")


def test_production_accepts_strong_key():
    key = "x" * 48
    assert resolve_secret_key("production", key) == key


def test_development_generates_random_key_when_missing():
    with pytest.warns(UserWarning):
        a = resolve_secret_key("development", None)
    with pytest.warns(UserWarning):
        b = resolve_secret_key("development", "dev-secret-change-me")
    assert a != b and len(a) >= 32 and a != "dev-secret-change-me"


def test_development_keeps_explicit_key():
    assert resolve_secret_key("development", "my-local-key") == "my-local-key"
