"""Unit tests for backend/auth.py — JWT creation, decoding, and login_required."""
import time
import pytest
from unittest.mock import patch
from backend.auth import create_token, create_pre_auth_token, decode_token

pytestmark = pytest.mark.unit


class TestCreateToken:
    """create_token: generates a full-auth JWT."""

    def test_returns_string(self, app):
        with app.app_context():
            token = create_token("user-123", "analyst")
            assert isinstance(token, str)
            assert len(token) > 20

    def test_roundtrip(self, app):
        with app.app_context():
            token = create_token("user-123", "analyst")
            payload = decode_token(token)
            assert payload["sub"] == "user-123"
            assert payload["username"] == "analyst"

    def test_no_pre_auth_scope(self, app):
        with app.app_context():
            token = create_token("user-123", "analyst")
            payload = decode_token(token)
            assert "scope" not in payload


class TestCreatePreAuthToken:
    """create_pre_auth_token: short-lived token with pre_auth scope."""

    def test_has_pre_auth_scope(self, app):
        with app.app_context():
            token = create_pre_auth_token("user-123", "analyst")
            payload = decode_token(token)
            assert payload["scope"] == "pre_auth"

    def test_roundtrip(self, app):
        with app.app_context():
            token = create_pre_auth_token("user-123", "analyst")
            payload = decode_token(token)
            assert payload["sub"] == "user-123"


class TestDecodeToken:
    """decode_token: validates and decodes JWT."""

    def test_invalid_token(self, app):
        import jwt
        with app.app_context():
            with pytest.raises(jwt.InvalidTokenError):
                decode_token("not.a.valid.token")

    def test_expired_token(self, app):
        import jwt as pyjwt
        import datetime
        with app.app_context():
            payload = {
                "sub": "user-123",
                "username": "analyst",
                "exp": datetime.datetime.utcnow() - datetime.timedelta(hours=1),
            }
            token = pyjwt.encode(payload, app.config["SECRET_KEY"], algorithm="HS256")
            with pytest.raises(pyjwt.ExpiredSignatureError):
                decode_token(token)


class TestLoginRequired:
    """login_required: decorator rejects missing/invalid/pre_auth tokens."""

    def test_missing_token(self, client):
        resp = client.get("/api/reports")
        assert resp.status_code == 401

    def test_invalid_token(self, client):
        resp = client.get("/api/reports", headers={"Authorization": "Bearer garbage"})
        assert resp.status_code == 401

    def test_pre_auth_token_rejected(self, client, app, test_user):
        with app.app_context():
            token = create_pre_auth_token(test_user.id, test_user.username)
        resp = client.get("/api/reports", headers={"Authorization": f"Bearer {token}"})
        assert resp.status_code == 401
        assert "MFA" in resp.get_json()["error"]

    def test_valid_token_accepted(self, client, auth_headers, seed_file, seed_analysis):
        resp = client.get("/api/reports", headers=auth_headers)
        assert resp.status_code == 200
