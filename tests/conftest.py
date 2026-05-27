"""
Shared fixtures for ReconWare test suite.

- app / client:  Flask test client with SQLite in-memory DB
- auth_token:    Valid JWT for authenticated endpoints
- seed_file:     A BinaryFile row pre-inserted into the DB
- seed_analysis: An Analysis row linked to seed_file
"""
import os
import uuid
import pytest
import pyotp
from unittest.mock import patch, MagicMock

# Force testing config before any Flask import
os.environ["FLASK_ENV"] = "testing"

from backend.app import create_app
from backend.extensions import db as _db
from backend.models import BinaryFile, Analysis, DeepDive, User
from backend.auth import create_token


# ---------------------------------------------------------------------------
# App & DB fixtures
# ---------------------------------------------------------------------------

@pytest.fixture(scope="session")
def app():
    """Create the Flask app once per test session."""
    application = create_app("testing")
    yield application


@pytest.fixture(autouse=True)
def _setup_db(app):
    """Create tables before each test, drop after. Single app context."""
    ctx = app.app_context()
    ctx.push()
    _db.create_all()
    yield
    _db.session.remove()
    _db.drop_all()
    ctx.pop()


@pytest.fixture()
def db():
    """Expose the db object for tests that need direct access."""
    return _db


@pytest.fixture()
def client(app):
    """Flask test client — app context already pushed by _setup_db."""
    return app.test_client()


# ---------------------------------------------------------------------------
# Auth fixtures
# ---------------------------------------------------------------------------

@pytest.fixture()
def test_user():
    """Create a test user in the DB and return it."""
    user = User(
        id=str(uuid.uuid4()),
        username="testanalyst",
        totp_secret=pyotp.random_base32(),
    )
    user.set_password("SecurePass123!")
    _db.session.add(user)
    _db.session.commit()
    return User.query.filter_by(username="testanalyst").first()


@pytest.fixture()
def auth_token(app, test_user):
    """Valid JWT token for test requests."""
    return create_token(test_user.id, test_user.username)


@pytest.fixture()
def auth_headers(auth_token):
    """Authorization header dict ready to pass to client calls."""
    return {"Authorization": f"Bearer {auth_token}"}


# ---------------------------------------------------------------------------
# Seed data fixtures
# ---------------------------------------------------------------------------

SAMPLE_BYTES = b"MZ" + b"\x00" * 100 + b"This program" + b"\x00" * 50
SAMPLE_SHA256 = "a" * 64  # Deterministic placeholder


@pytest.fixture()
def seed_file():
    """Insert a BinaryFile row and return it."""
    bf = BinaryFile(
        id=str(uuid.uuid4()),
        filename="sample.exe",
        sha256=SAMPLE_SHA256,
        file_size=len(SAMPLE_BYTES),
        blob_url="/uploads/sample.exe",
        provenance="Unit test fixture",
        analyst_notes="Test sample",
    )
    _db.session.add(bf)
    _db.session.commit()
    return BinaryFile.query.get(bf.id)


@pytest.fixture()
def seed_analysis(seed_file):
    """Insert an Analysis row linked to seed_file."""
    analysis = Analysis(
        id=str(uuid.uuid4()),
        file_id=seed_file.id,
        verdict="malicious",
        confidence=0.92,
        ensemble_score=0.92,
        cnn_score=0.95,
        resnet_score=0.88,
        efficientnet_score=0.93,
    )
    _db.session.add(analysis)
    _db.session.commit()
    return Analysis.query.get(analysis.id)


@pytest.fixture()
def seed_deep_dive(seed_analysis):
    """Insert a DeepDive row linked to seed_analysis."""
    dd = DeepDive(
        id=str(uuid.uuid4()),
        analysis_id=seed_analysis.id,
        strings_found=["cmd.exe", "powershell"],
        yara_matches=["suspicious_packer"],
        entropy=7.2,
        file_type="PE/Windows Executable (MZ)",
        imports_found=["kernel32.dll", "ws2_32.dll"],
        agent_summary="High-risk binary with network capabilities.",
        impact_assessment="Critical — likely RAT or downloader.",
    )
    _db.session.add(dd)
    _db.session.commit()
    return DeepDive.query.get(dd.id)
