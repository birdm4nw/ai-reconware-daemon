"""Unit tests for backend/models — to_dict() serialization of ORM models."""
import pytest
from backend.models import BinaryFile, Analysis, DeepDive

pytestmark = pytest.mark.unit


class TestBinaryFileModel:
    """BinaryFile.to_dict(): all expected fields present and correct."""

    def test_to_dict_keys(self, seed_file):
        d = seed_file.to_dict()
        expected = {"id", "filename", "sha256", "file_size", "blob_url",
                    "provenance", "analyst_notes", "submitted_at"}
        assert set(d.keys()) == expected

    def test_to_dict_values(self, seed_file):
        d = seed_file.to_dict()
        assert d["filename"] == "sample.exe"
        assert d["file_size"] == len(b"MZ" + b"\x00" * 100 + b"This program" + b"\x00" * 50)
        assert d["provenance"] == "Unit test fixture"

    def test_sha256_format(self, seed_file):
        d = seed_file.to_dict()
        assert len(d["sha256"]) == 64


class TestAnalysisModel:
    """Analysis.to_dict(): includes nested model_scores."""

    def test_to_dict_keys(self, seed_analysis):
        d = seed_analysis.to_dict()
        expected = {"id", "file_id", "verdict", "confidence",
                    "ensemble_score", "model_scores", "created_at"}
        assert set(d.keys()) == expected

    def test_model_scores_structure(self, seed_analysis):
        d = seed_analysis.to_dict()
        scores = d["model_scores"]
        assert set(scores.keys()) == {"CustomCNN", "ResNet50", "EfficientNetB0"}

    def test_verdict_value(self, seed_analysis):
        d = seed_analysis.to_dict()
        assert d["verdict"] in ("malicious", "benign")

    def test_confidence_range(self, seed_analysis):
        d = seed_analysis.to_dict()
        assert 0 <= d["confidence"] <= 1


class TestDeepDiveModel:
    """DeepDive.to_dict(): all agent output fields serialized."""

    def test_to_dict_keys(self, seed_deep_dive):
        d = seed_deep_dive.to_dict()
        expected = {"id", "analysis_id", "strings_found", "yara_matches",
                    "entropy", "file_type", "imports_found", "virustotal_data",
                    "agent_summary", "impact_assessment", "created_at"}
        assert set(d.keys()) == expected

    def test_json_fields_are_lists(self, seed_deep_dive):
        d = seed_deep_dive.to_dict()
        assert isinstance(d["strings_found"], list)
        assert isinstance(d["yara_matches"], list)

    def test_agent_summary_present(self, seed_deep_dive):
        d = seed_deep_dive.to_dict()
        assert len(d["agent_summary"]) > 0
        assert len(d["impact_assessment"]) > 0
