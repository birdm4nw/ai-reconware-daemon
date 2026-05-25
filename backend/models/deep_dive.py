import uuid
from datetime import datetime
from backend.extensions import db


class DeepDive(db.Model):
    __tablename__ = "deep_dives"

    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    analysis_id = db.Column(db.String(36), db.ForeignKey("analyses.id"), nullable=False)
    strings_found = db.Column(db.JSON)       # List of notable strings
    yara_matches = db.Column(db.JSON)         # List of matched YARA rules
    entropy = db.Column(db.Float)
    file_type = db.Column(db.String(128))
    imports_found = db.Column(db.JSON)        # Suspicious imports/APIs
    virustotal_data = db.Column(db.JSON)      # VT lookup result (verdict, detection ratio, etc.)
    agent_summary = db.Column(db.Text)        # LLM-generated analysis summary
    impact_assessment = db.Column(db.Text)    # LLM severity/impact text
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            "id": self.id,
            "analysis_id": self.analysis_id,
            "strings_found": self.strings_found,
            "yara_matches": self.yara_matches,
            "entropy": self.entropy,
            "file_type": self.file_type,
            "imports_found": self.imports_found,
            "virustotal_data": self.virustotal_data,
            "agent_summary": self.agent_summary,
            "impact_assessment": self.impact_assessment,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
