"""Integration test: Upload → Analyze → Deep Dive → Reports (complete pipeline)."""
import io
import pytest
from unittest.mock import patch

pytestmark = pytest.mark.integration

MOCK_ML_RESULT = {
    "verdict": "malicious",
    "confidence": 0.96,
    "ensemble_score": 0.96,
    "model_scores": {
        "CustomCNN": 0.98,
        "ResNet50": 0.93,
        "EfficientNetB0": 0.97,
    },
}

MOCK_AGENT_RESULT = {
    "strings_found": ["cmd.exe", "powershell.exe", "https://c2.evil.com/beacon"],
    "yara_matches": ["trojan_generic", "packed_upx"],
    "entropy": 7.5,
    "file_type": "PE/Windows Executable (MZ)",
    "imports_found": ["kernel32.dll", "ws2_32.dll", "wininet.dll"],
    "virustotal_data": {"positives": 45, "total": 72},
    "agent_summary": "Highly suspicious PE binary with network capabilities and packing.",
    "impact_assessment": "Critical — trojan with C2 communication and evasion techniques.",
}


class TestFullPipeline:
    """End-to-end: upload → ML classify → agent deep dive → verify reports."""

    @patch("backend.routes.analysis.telegram_service.notify_deep_dive_complete")
    @patch("backend.routes.analysis.telegram_service.notify_analysis_complete")
    @patch("backend.routes.analysis.agent_service.run_deep_dive", return_value=MOCK_AGENT_RESULT)
    @patch("backend.routes.analysis.ml_service.analyze_binary_bytes", return_value=MOCK_ML_RESULT)
    @patch("backend.routes.analysis.blob_service.download_binary", return_value=b"MZ\x00" * 100)
    @patch("backend.routes.files.blob_service.upload_binary", return_value="/uploads/full.exe")
    def test_complete_pipeline(self, mock_up, mock_dl, mock_ml, mock_agent,
                                mock_tg1, mock_tg2, client, auth_headers):
        # Step 1: Upload binary
        file_bytes = b"MZ" + b"\x00" * 500 + b"kernel32.dll\x00cmd.exe"
        upload_resp = client.post("/api/upload", data={
            "file": (io.BytesIO(file_bytes), "trojan.exe"),
            "provenance": "Malware lab — honeypot capture",
            "analyst_notes": "Full pipeline integration test",
        }, content_type="multipart/form-data", headers=auth_headers)

        assert upload_resp.status_code == 201
        file_id = upload_resp.get_json()["file_id"]

        # Step 2: ML Analysis
        analyze_resp = client.post(f"/api/analyze/{file_id}", headers=auth_headers)
        assert analyze_resp.status_code == 201
        analysis_id = analyze_resp.get_json()["analysis_id"]
        assert analyze_resp.get_json()["analysis"]["verdict"] == "malicious"
        assert analyze_resp.get_json()["analysis"]["confidence"] == 0.96

        # Step 3: Agent Deep Dive
        deepdive_resp = client.post(f"/api/deepdive/{analysis_id}", headers=auth_headers)
        assert deepdive_resp.status_code == 201
        dd = deepdive_resp.get_json()["deep_dive"]
        assert dd["entropy"] == 7.5
        assert "trojan" in dd["agent_summary"].lower() or "suspicious" in dd["agent_summary"].lower()
        assert len(dd["yara_matches"]) == 2
        assert dd["virustotal_data"]["positives"] == 45

        # Step 4: Verify full analysis retrieval includes deep dive
        get_resp = client.get(f"/api/analysis/{analysis_id}", headers=auth_headers)
        assert get_resp.status_code == 200
        full = get_resp.get_json()
        assert full["analysis"]["verdict"] == "malicious"
        assert len(full["deep_dives"]) == 1
        assert full["deep_dives"][0]["entropy"] == 7.5

        # Step 5: Verify it appears in reports and findings
        reports_resp = client.get("/api/reports", headers=auth_headers)
        assert reports_resp.get_json()["total"] >= 1

        findings_resp = client.get("/api/findings", headers=auth_headers)
        findings = findings_resp.get_json()
        assert findings["deep_dives_count"] >= 1
        assert findings["malicious"] >= 1

    @patch("backend.routes.analysis.telegram_service.notify_analysis_complete")
    @patch("backend.routes.analysis.ml_service.analyze_binary_bytes")
    @patch("backend.routes.analysis.blob_service.download_binary", return_value=b"MZ\x00" * 50)
    @patch("backend.routes.files.blob_service.upload_binary", return_value="/uploads/multi.exe")
    def test_multiple_analyses_same_file(self, mock_up, mock_dl, mock_ml, mock_tg,
                                         client, auth_headers):
        """Same file analyzed twice produces two distinct Analysis records."""
        mock_ml.side_effect = [
            {**MOCK_ML_RESULT, "confidence": 0.91, "ensemble_score": 0.91},
            {**MOCK_ML_RESULT, "confidence": 0.93, "ensemble_score": 0.93},
        ]

        # Upload once
        upload_resp = client.post("/api/upload", data={
            "file": (io.BytesIO(b"MZ\x00" * 50), "multi.exe"),
        }, content_type="multipart/form-data", headers=auth_headers)
        file_id = upload_resp.get_json()["file_id"]

        # Analyze twice
        resp1 = client.post(f"/api/analyze/{file_id}", headers=auth_headers)
        resp2 = client.post(f"/api/analyze/{file_id}", headers=auth_headers)
        assert resp1.status_code == 201
        assert resp2.status_code == 201

        id1 = resp1.get_json()["analysis_id"]
        id2 = resp2.get_json()["analysis_id"]
        assert id1 != id2

        # Reports should show 2
        reports = client.get("/api/reports", headers=auth_headers).get_json()
        assert reports["total"] == 2


class TestAuthIntegration:
    """Auth flow integration: credentials → TOTP → use token for protected routes."""

    def test_full_auth_then_upload(self, client, app, test_user):
        import pyotp

        # Step 1: Credentials
        cred_resp = client.post("/api/auth/credentials", json={
            "username": "testanalyst",
            "password": "SecurePass123!",
        })
        assert cred_resp.status_code == 200
        pre_token = cred_resp.get_json()["pre_auth_token"]

        # Step 2: TOTP
        with app.app_context():
            totp = pyotp.TOTP(test_user.totp_secret)
            code = totp.now()

        totp_resp = client.post("/api/auth/totp", json={
            "pre_auth_token": pre_token,
            "totp_code": code,
        })
        assert totp_resp.status_code == 200
        token = totp_resp.get_json()["token"]

        # Step 3: Use token to access protected endpoint
        headers = {"Authorization": f"Bearer {token}"}
        me_resp = client.get("/api/me", headers=headers)
        assert me_resp.status_code == 200
        assert me_resp.get_json()["user"]["username"] == "testanalyst"
