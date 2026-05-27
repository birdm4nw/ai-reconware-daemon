"""Functional tests for /api/auth/* — two-step authentication flow."""
import pytest
import pyotp
from unittest.mock import patch
from backend.auth import create_pre_auth_token

pytestmark = pytest.mark.functional


class TestCredentialsEndpoint:
    """POST /api/auth/credentials — step 1: username + password."""

    def test_valid_credentials(self, client, test_user):
        resp = client.post("/api/auth/credentials", json={
            "username": "testanalyst",
            "password": "SecurePass123!",
        })
        assert resp.status_code == 200
        body = resp.get_json()
        assert "pre_auth_token" in body
        assert body["username"] == "testanalyst"

    def test_wrong_password(self, client, test_user):
        resp = client.post("/api/auth/credentials", json={
            "username": "testanalyst",
            "password": "wrongpass",
        })
        assert resp.status_code == 401

    def test_nonexistent_user(self, client, db):
        resp = client.post("/api/auth/credentials", json={
            "username": "nobody",
            "password": "anything",
        })
        assert resp.status_code == 401

    def test_missing_fields(self, client, db):
        resp = client.post("/api/auth/credentials", json={})
        assert resp.status_code == 400

    def test_empty_username(self, client, db):
        resp = client.post("/api/auth/credentials", json={
            "username": "  ",
            "password": "pass",
        })
        assert resp.status_code == 400


class TestTotpEndpoint:
    """POST /api/auth/totp — step 2: TOTP verification."""

    def test_valid_totp(self, client, app, test_user):
        with app.app_context():
            pre_token = create_pre_auth_token(test_user.id, test_user.username)
            totp = pyotp.TOTP(test_user.totp_secret)
            code = totp.now()

        resp = client.post("/api/auth/totp", json={
            "pre_auth_token": pre_token,
            "totp_code": code,
        })
        assert resp.status_code == 200
        body = resp.get_json()
        assert "token" in body
        assert body["user"]["username"] == "testanalyst"

    def test_invalid_totp_code(self, client, app, test_user):
        with app.app_context():
            pre_token = create_pre_auth_token(test_user.id, test_user.username)

        resp = client.post("/api/auth/totp", json={
            "pre_auth_token": pre_token,
            "totp_code": "000000",
        })
        assert resp.status_code == 401
        assert "Invalid authenticator" in resp.get_json()["error"]

    def test_missing_fields(self, client, db):
        resp = client.post("/api/auth/totp", json={})
        assert resp.status_code == 400

    def test_invalid_pre_auth_token(self, client, db):
        resp = client.post("/api/auth/totp", json={
            "pre_auth_token": "garbage-token",
            "totp_code": "123456",
        })
        assert resp.status_code == 401


class TestMeEndpoint:
    """GET /api/me — current user info."""

    def test_me_authenticated(self, client, auth_headers, test_user):
        resp = client.get("/api/me", headers=auth_headers)
        assert resp.status_code == 200
        body = resp.get_json()
        assert body["user"]["username"] == "testanalyst"

    def test_me_unauthenticated(self, client):
        resp = client.get("/api/me")
        assert resp.status_code == 401
