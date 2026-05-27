"""Functional tests for GET /api/reports and GET /api/findings."""
import uuid
import pytest
from backend.models import Analysis, BinaryFile
from backend.extensions import db as _db

pytestmark = pytest.mark.functional


def _insert_analyses(app, db, count=5, verdict="malicious"):
    """Helper: insert N analyses with associated files."""
    with app.app_context():
        for i in range(count):
            bf = BinaryFile(
                id=str(uuid.uuid4()),
                filename=f"sample_{i}.exe",
                sha256=f"{i:064d}",
                file_size=1024 + i,
                blob_url=f"/uploads/sample_{i}.exe",
            )
            db.session.add(bf)
            db.session.flush()

            analysis = Analysis(
                id=str(uuid.uuid4()),
                file_id=bf.id,
                verdict=verdict,
                confidence=0.85 + (i * 0.02),
                ensemble_score=0.85 + (i * 0.02),
                cnn_score=0.90,
                resnet_score=0.80,
                efficientnet_score=0.85,
            )
            db.session.add(analysis)
        db.session.commit()


class TestReportsEndpoint:
    """GET /api/reports — paginated analysis listing."""

    def test_reports_empty(self, client, auth_headers):
        resp = client.get("/api/reports", headers=auth_headers)
        assert resp.status_code == 200
        body = resp.get_json()
        assert body["total"] == 0
        assert body["analyses"] == []

    def test_reports_lists_analyses(self, client, auth_headers, app, db):
        _insert_analyses(app, db, count=3)
        resp = client.get("/api/reports", headers=auth_headers)
        body = resp.get_json()
        assert body["total"] == 3
        assert len(body["analyses"]) == 3

    def test_reports_pagination(self, client, auth_headers, app, db):
        _insert_analyses(app, db, count=5)
        resp = client.get("/api/reports?page=1&per_page=2", headers=auth_headers)
        body = resp.get_json()
        assert len(body["analyses"]) == 2
        assert body["total"] == 5
        assert body["pages"] == 3

    def test_reports_filter_by_verdict(self, client, auth_headers, app, db):
        _insert_analyses(app, db, count=3, verdict="malicious")
        _insert_analyses(app, db, count=2, verdict="benign")
        resp = client.get("/api/reports?verdict=benign", headers=auth_headers)
        body = resp.get_json()
        assert body["total"] == 2
        for a in body["analyses"]:
            assert a["verdict"] == "benign"

    def test_reports_include_filename(self, client, auth_headers, app, db):
        _insert_analyses(app, db, count=1)
        resp = client.get("/api/reports", headers=auth_headers)
        body = resp.get_json()
        assert "filename" in body["analyses"][0]


class TestFindingsEndpoint:
    """GET /api/findings — aggregated statistics."""

    def test_findings_empty_db(self, client, auth_headers):
        resp = client.get("/api/findings", headers=auth_headers)
        assert resp.status_code == 200
        body = resp.get_json()
        assert body["total_analyses"] == 0
        assert body["malicious_rate"] == 0

    def test_findings_counts(self, client, auth_headers, app, db):
        _insert_analyses(app, db, count=3, verdict="malicious")
        _insert_analyses(app, db, count=2, verdict="benign")
        resp = client.get("/api/findings", headers=auth_headers)
        body = resp.get_json()
        assert body["total_analyses"] == 5
        assert body["malicious"] == 3
        assert body["benign"] == 2
        assert 0.59 <= body["malicious_rate"] <= 0.61  # 3/5 = 0.6

    def test_findings_avg_confidence(self, client, auth_headers, app, db):
        _insert_analyses(app, db, count=2)
        resp = client.get("/api/findings", headers=auth_headers)
        body = resp.get_json()
        assert body["avg_confidence"] > 0

    def test_findings_requires_auth(self, client):
        resp = client.get("/api/findings")
        assert resp.status_code == 401


class TestWeekSummaryEndpoint:
    """GET /api/reports/week — this week's analyses."""

    def test_week_summary(self, client, auth_headers, app, db):
        _insert_analyses(app, db, count=2)
        resp = client.get("/api/reports/week", headers=auth_headers)
        assert resp.status_code == 200
        body = resp.get_json()
        assert body["count"] == 2
        assert len(body["week_analyses"]) == 2
