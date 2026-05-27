"""Integration test: Upload → Analyze → Get result (end-to-end flow)."""
import io
import pytest
from unittest.mock import patch

pytestmark = pytest.mark.integration

MOCK_ML_RESULT = {
    "verdict": "malicious",
    "confidence": 0.93,
    "ensemble_score": 0.93,
    "model_scores": {
        "CustomCNN": 0.95,
        "ResNet50": 0.89,
        "EfficientNetB0": 0.94,
    },
}


class TestUploadAnalyzeFlow:
    """Full workflow: upload a binary → run ML analysis → retrieve results."""

    @patch("backend.routes.analysis.telegram_service.notify_analysis_complete")
    @patch("backend.routes.analysis.ml_service.analyze_binary_bytes", return_value=MOCK_ML_RESULT)
    @patch("backend.routes.analysis.blob_service.download_binary", return_value=b"MZ\x00" * 100)
    @patch("backend.routes.files.blob_service.upload_binary", return_value="/uploads/flow_test.exe")
    def test_upload_then_analyze_then_get(self, mock_up, mock_dl, mock_ml, mock_tg,
                                          client, auth_headers):
        # Step 1: Upload
        file_bytes = b"MZ" + b"\x00" * 200
        upload_resp = client.post("/api/upload", data={
            "file": (io.BytesIO(file_bytes), "flow_test.exe"),
            "provenance": "Integration test",
        }, content_type="multipart/form-data", headers=auth_headers)

        assert upload_resp.status_code == 201
        file_id = upload_resp.get_json()["file_id"]
        assert file_id is not None

        # Step 2: Analyze
        analyze_resp = client.post(f"/api/analyze/{file_id}", headers=auth_headers)
        assert analyze_resp.status_code == 201
        analysis_data = analyze_resp.get_json()
        analysis_id = analysis_data["analysis_id"]
        assert analysis_data["analysis"]["verdict"] == "malicious"
        assert analysis_data["analysis"]["confidence"] == 0.93

        # Step 3: Retrieve
        get_resp = client.get(f"/api/analysis/{analysis_id}", headers=auth_headers)
        assert get_resp.status_code == 200
        result = get_resp.get_json()
        assert result["analysis"]["verdict"] == "malicious"
        assert result["file"]["filename"] == "flow_test.exe"
        assert result["file"]["provenance"] == "Integration test"

    @patch("backend.routes.analysis.telegram_service.notify_analysis_complete")
    @patch("backend.routes.analysis.ml_service.analyze_binary_bytes", return_value={
        **MOCK_ML_RESULT, "verdict": "benign", "confidence": 0.88, "ensemble_score": 0.12,
    })
    @patch("backend.routes.analysis.blob_service.download_binary", return_value=b"\x00" * 100)
    @patch("backend.routes.files.blob_service.upload_binary", return_value="/uploads/benign.exe")
    def test_benign_flow(self, mock_up, mock_dl, mock_ml, mock_tg,
                         client, auth_headers):
        upload_resp = client.post("/api/upload", data={
            "file": (io.BytesIO(b"\x00" * 100), "benign.exe"),
        }, content_type="multipart/form-data", headers=auth_headers)
        file_id = upload_resp.get_json()["file_id"]

        analyze_resp = client.post(f"/api/analyze/{file_id}", headers=auth_headers)
        assert analyze_resp.get_json()["analysis"]["verdict"] == "benign"

    @patch("backend.routes.analysis.telegram_service.notify_analysis_complete")
    @patch("backend.routes.analysis.ml_service.analyze_binary_bytes", return_value=MOCK_ML_RESULT)
    @patch("backend.routes.analysis.blob_service.download_binary", return_value=b"MZ\x00" * 50)
    @patch("backend.routes.files.blob_service.upload_binary", return_value="/uploads/report.exe")
    def test_analysis_appears_in_reports(self, mock_up, mock_dl, mock_ml, mock_tg,
                                         client, auth_headers):
        # Upload and analyze
        upload_resp = client.post("/api/upload", data={
            "file": (io.BytesIO(b"MZ" + b"\x00" * 50), "report_test.exe"),
        }, content_type="multipart/form-data", headers=auth_headers)
        file_id = upload_resp.get_json()["file_id"]
        client.post(f"/api/analyze/{file_id}", headers=auth_headers)

        # Check reports
        reports_resp = client.get("/api/reports", headers=auth_headers)
        body = reports_resp.get_json()
        assert body["total"] >= 1
        filenames = [a["filename"] for a in body["analyses"]]
        assert "report_test.exe" in filenames

        # Check findings
        findings_resp = client.get("/api/findings", headers=auth_headers)
        findings = findings_resp.get_json()
        assert findings["total_analyses"] >= 1
        assert findings["malicious"] >= 1
