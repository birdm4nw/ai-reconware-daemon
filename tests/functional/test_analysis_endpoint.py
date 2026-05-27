"""Functional tests for POST /api/analyze and GET /api/analysis."""
import pytest
from unittest.mock import patch

pytestmark = pytest.mark.functional

MOCK_ML_RESULT = {
    "verdict": "malicious",
    "confidence": 0.94,
    "ensemble_score": 0.94,
    "model_scores": {
        "CustomCNN": 0.96,
        "ResNet50": 0.91,
        "EfficientNetB0": 0.95,
    },
}

MOCK_AGENT_RESULT = {
    "strings_found": ["cmd.exe", "http://evil.com"],
    "yara_matches": ["packed_binary"],
    "entropy": 7.3,
    "file_type": "PE/Windows Executable (MZ)",
    "imports_found": ["kernel32.dll"],
    "agent_summary": "Likely RAT with C2 communication.",
    "impact_assessment": "High risk — remote access trojan.",
}


class TestAnalyzeEndpoint:
    """POST /api/analyze/{file_id} — ML classification."""

    @patch("backend.routes.analysis.telegram_service.notify_analysis_complete")
    @patch("backend.routes.analysis.ml_service.analyze_binary_bytes", return_value=MOCK_ML_RESULT)
    @patch("backend.routes.analysis.blob_service.download_binary", return_value=b"MZ\x00" * 50)
    def test_analyze_success(self, mock_blob, mock_ml, mock_tg,
                             client, auth_headers, seed_file):
        resp = client.post(f"/api/analyze/{seed_file.id}", headers=auth_headers)
        assert resp.status_code == 201
        body = resp.get_json()
        assert body["analysis"]["verdict"] == "malicious"
        assert body["analysis"]["confidence"] == 0.94
        assert "analysis_id" in body

    @patch("backend.routes.analysis.telegram_service.notify_analysis_complete")
    @patch("backend.routes.analysis.ml_service.analyze_binary_bytes", return_value=MOCK_ML_RESULT)
    @patch("backend.routes.analysis.blob_service.download_binary", return_value=b"MZ\x00" * 50)
    def test_analyze_stores_model_scores(self, mock_blob, mock_ml, mock_tg,
                                         client, auth_headers, seed_file):
        resp = client.post(f"/api/analyze/{seed_file.id}", headers=auth_headers)
        scores = resp.get_json()["analysis"]["model_scores"]
        assert scores["CustomCNN"] == 0.96
        assert scores["ResNet50"] == 0.91
        assert scores["EfficientNetB0"] == 0.95

    def test_analyze_nonexistent_file(self, client, auth_headers):
        resp = client.post("/api/analyze/nonexistent-id", headers=auth_headers)
        assert resp.status_code == 404

    def test_analyze_requires_auth(self, client, seed_file):
        resp = client.post(f"/api/analyze/{seed_file.id}")
        assert resp.status_code == 401


class TestGetAnalysisEndpoint:
    """GET /api/analysis/{id} — retrieve analysis result."""

    def test_get_analysis(self, client, auth_headers, seed_analysis, seed_file):
        resp = client.get(f"/api/analysis/{seed_analysis.id}", headers=auth_headers)
        assert resp.status_code == 200
        body = resp.get_json()
        assert body["analysis"]["verdict"] == "malicious"
        assert body["file"]["filename"] == "sample.exe"

    def test_get_analysis_includes_deep_dives(self, client, auth_headers,
                                               seed_analysis, seed_deep_dive):
        resp = client.get(f"/api/analysis/{seed_analysis.id}", headers=auth_headers)
        body = resp.get_json()
        assert len(body["deep_dives"]) == 1
        assert body["deep_dives"][0]["entropy"] == 7.2

    def test_get_analysis_nonexistent(self, client, auth_headers):
        resp = client.get("/api/analysis/nonexistent-id", headers=auth_headers)
        assert resp.status_code == 404


class TestDeepDiveEndpoint:
    """POST /api/deepdive/{analysis_id} — agent deep-dive."""

    @patch("backend.routes.analysis.telegram_service.notify_deep_dive_complete")
    @patch("backend.routes.analysis.agent_service.run_deep_dive", return_value=MOCK_AGENT_RESULT)
    @patch("backend.routes.analysis.blob_service.download_binary", return_value=b"MZ\x00" * 50)
    def test_deepdive_success(self, mock_blob, mock_agent, mock_tg,
                              client, auth_headers, seed_analysis, seed_file):
        resp = client.post(f"/api/deepdive/{seed_analysis.id}", headers=auth_headers)
        assert resp.status_code == 201
        body = resp.get_json()
        assert body["deep_dive"]["entropy"] == 7.3
        assert "RAT" in body["deep_dive"]["agent_summary"]

    def test_deepdive_nonexistent_analysis(self, client, auth_headers):
        resp = client.post("/api/deepdive/nonexistent-id", headers=auth_headers)
        assert resp.status_code == 404
