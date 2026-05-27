"""Functional tests for GET /api/health."""
import pytest

pytestmark = pytest.mark.functional


class TestHealthEndpoint:
    """Health check returns system status without authentication."""

    def test_health_returns_200(self, client):
        resp = client.get("/api/health")
        assert resp.status_code == 200

    def test_health_response_structure(self, client):
        data = client.get("/api/health").get_json()
        assert "status" in data
        assert "database" in data
        assert "service" in data

    def test_health_service_name(self, client):
        data = client.get("/api/health").get_json()
        assert data["service"] == "reconware-backend"

    def test_health_database_ok(self, client):
        data = client.get("/api/health").get_json()
        assert data["database"] == "ok"
        assert data["status"] == "ok"

    def test_health_no_auth_required(self, client):
        # Should work without any Authorization header
        resp = client.get("/api/health")
        assert resp.status_code == 200
