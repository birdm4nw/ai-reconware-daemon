import uuid
from datetime import datetime
from backend.extensions import db


class BinaryFile(db.Model):
    __tablename__ = "binary_files"

    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    filename = db.Column(db.String(255), nullable=False)
    sha256 = db.Column(db.String(64), nullable=False, index=True)
    file_size = db.Column(db.BigInteger, nullable=False)
    blob_url = db.Column(db.Text)
    provenance = db.Column(db.Text)
    analyst_notes = db.Column(db.Text)
    submitted_at = db.Column(db.DateTime, default=datetime.utcnow)

    analyses = db.relationship("Analysis", backref="binary_file", lazy=True)

    def to_dict(self):
        return {
            "id": self.id,
            "filename": self.filename,
            "sha256": self.sha256,
            "file_size": self.file_size,
            "blob_url": self.blob_url,
            "provenance": self.provenance,
            "analyst_notes": self.analyst_notes,
            "submitted_at": self.submitted_at.isoformat() if self.submitted_at else None,
        }
