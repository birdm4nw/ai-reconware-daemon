import uuid
from datetime import datetime
from backend.extensions import db


class Analysis(db.Model):
    __tablename__ = "analyses"

    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    file_id = db.Column(db.String(36), db.ForeignKey("binary_files.id"), nullable=False)
    verdict = db.Column(db.String(20), nullable=False)  # 'malicious' | 'benign'
    confidence = db.Column(db.Float, nullable=False)
    ensemble_score = db.Column(db.Float)
    cnn_score = db.Column(db.Float)
    resnet_score = db.Column(db.Float)
    efficientnet_score = db.Column(db.Float)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, index=True)

    deep_dives = db.relationship("DeepDive", backref="analysis", lazy=True)

    def to_dict(self):
        return {
            "id": self.id,
            "file_id": self.file_id,
            "verdict": self.verdict,
            "confidence": self.confidence,
            "ensemble_score": self.ensemble_score,
            "model_scores": {
                "CustomCNN": self.cnn_score,
                "ResNet50": self.resnet_score,
                "EfficientNetB0": self.efficientnet_score,
            },
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
