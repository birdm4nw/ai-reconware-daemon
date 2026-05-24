from pathlib import Path
from flask import Blueprint, jsonify, send_from_directory
from backend.extensions import db

health_bp = Blueprint("health", __name__)

UPLOADS_DIR = Path(__file__).parent.parent.parent / "uploads"


@health_bp.route("/health", methods=["GET"])
def health():
    try:
        db.session.execute(db.text("SELECT 1"))
        db_status = "ok"
    except Exception as e:
        db_status = f"error: {e}"

    return jsonify({
        "status": "ok" if db_status == "ok" else "degraded",
        "database": db_status,
        "service": "reconware-backend",
    })


@health_bp.route("/visualization/<sha256>", methods=["GET"])
def get_visualization(sha256):
    """Serve the binary visualization PNG for a given file hash."""
    viz_dir = UPLOADS_DIR / "visualizations"
    return send_from_directory(str(viz_dir), f"{sha256}.png", mimetype="image/png")
