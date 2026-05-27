"""Functional tests for POST /api/upload."""
import io
import hashlib
import pytest
from unittest.mock import patch

pytestmark = pytest.mark.functional


class TestUploadEndpoint:
    """File upload validation and duplicate detection."""

    @patch("backend.routes.files.blob_service.upload_binary", return_value="/uploads/test.exe")
    def test_upload_valid_file(self, mock_blob, client, auth_headers):
        data = {
            "file": (io.BytesIO(b"MZ" + b"\x00" * 100), "test.exe"),
            "provenance": "Test lab",
            "analyst_notes": "Functional test sample",
        }
        resp = client.post("/api/upload", data=data,
                           content_type="multipart/form-data",
                           headers=auth_headers)
        assert resp.status_code == 201
        body = resp.get_json()
        assert "file_id" in body
        assert body["file"]["filename"] == "test.exe"
        assert body["file"]["provenance"] == "Test lab"

    def test_upload_no_file(self, client, auth_headers):
        resp = client.post("/api/upload", data={},
                           content_type="multipart/form-data",
                           headers=auth_headers)
        assert resp.status_code == 400
        assert "No file" in resp.get_json()["error"]

    def test_upload_empty_file(self, client, auth_headers):
        data = {"file": (io.BytesIO(b""), "empty.exe")}
        resp = client.post("/api/upload", data=data,
                           content_type="multipart/form-data",
                           headers=auth_headers)
        assert resp.status_code == 400
        assert "Empty" in resp.get_json()["error"]

    @patch("backend.routes.files.blob_service.upload_binary", return_value="/uploads/dup.exe")
    def test_upload_duplicate_detected(self, mock_blob, client, auth_headers):
        file_bytes = b"MZ" + b"\x00" * 200
        data = {"file": (io.BytesIO(file_bytes), "first.exe")}
        resp1 = client.post("/api/upload", data=data,
                            content_type="multipart/form-data",
                            headers=auth_headers)
        assert resp1.status_code == 201

        # Same bytes, different filename => duplicate by SHA256
        data2 = {"file": (io.BytesIO(file_bytes), "second.exe")}
        resp2 = client.post("/api/upload", data=data2,
                            content_type="multipart/form-data",
                            headers=auth_headers)
        assert resp2.status_code == 200
        assert "already uploaded" in resp2.get_json()["message"]

    def test_upload_requires_auth(self, client):
        data = {"file": (io.BytesIO(b"MZ\x00"), "test.exe")}
        resp = client.post("/api/upload", data=data,
                           content_type="multipart/form-data")
        assert resp.status_code == 401

    @patch("backend.routes.files.blob_service.upload_binary", return_value="/uploads/hash.exe")
    def test_upload_computes_sha256(self, mock_blob, client, auth_headers):
        file_bytes = b"MZ" + b"\x00" * 50
        expected_sha = hashlib.sha256(file_bytes).hexdigest()
        data = {"file": (io.BytesIO(file_bytes), "hash_test.exe")}
        resp = client.post("/api/upload", data=data,
                           content_type="multipart/form-data",
                           headers=auth_headers)
        assert resp.status_code == 201
        assert resp.get_json()["file"]["sha256"] == expected_sha
