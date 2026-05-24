"""File upload endpoint."""
import hashlib
from flask import Blueprint, request, jsonify, current_app
from backend.extensions import db
from backend.models import BinaryFile
from backend.services import blob_service
from backend.auth import login_required

files_bp = Blueprint("files", __name__)

ALLOWED_EXTENSIONS = {
    ".exe", ".dll", ".sys", ".bin", ".elf", ".so", ".bat", ".ps1",
    ".vbs", ".js", ".jar", ".apk", ".pdf", ".doc", ".docx", ".zip"
}


@files_bp.route("/upload", methods=["POST"])
@login_required
def upload_file():
    if "file" not in request.files:
        return jsonify({"error": "No file provided"}), 400

    file = request.files["file"]
    if not file.filename:
        return jsonify({"error": "Empty filename"}), 400

    provenance = request.form.get("provenance", "")
    analyst_notes = request.form.get("analyst_notes", "")

    file_bytes = file.read()
    if len(file_bytes) == 0:
        return jsonify({"error": "Empty file"}), 400

    sha256 = hashlib.sha256(file_bytes).hexdigest()

    # Check for duplicate
    existing = BinaryFile.query.filter_by(sha256=sha256).first()
    if existing:
        return jsonify({
            "message": "File already uploaded",
            "file_id": existing.id,
            "file": existing.to_dict(),
        }), 200

    blob_url = blob_service.upload_binary(file_bytes, sha256)

    binary = BinaryFile(
        filename=file.filename,
        sha256=sha256,
        file_size=len(file_bytes),
        blob_url=blob_url,
        provenance=provenance,
        analyst_notes=analyst_notes,
    )
    db.session.add(binary)
    db.session.commit()

    return jsonify({
        "message": "File uploaded successfully",
        "file_id": binary.id,
        "file": binary.to_dict(),
    }), 201
