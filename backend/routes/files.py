"""File upload endpoint."""
import hashlib
from flask import Blueprint, request, jsonify, current_app
from backend.extensions import db
from backend.models import BinaryFile
from backend.services import blob_service, ml_service
from backend.auth import login_required

files_bp = Blueprint("files", __name__)

# Models are trained on Windows PE only (MalDeb dataset).
# Other formats (ELF, Mach-O, scripts, installers) are not in distribution
# and the classifier should not be invoked on them.
ALLOWED_EXTENSIONS = {
    ".exe", ".dll", ".sys", ".scr", ".cpl", ".drv", ".ocx",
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


@files_bp.route("/upload-image", methods=["POST"])
@login_required
def upload_image_diagnostic():
    """
    Diagnostic endpoint — accepts a pre-rendered PNG/JPEG and runs the
    3-model ensemble on it directly (skips the binary→image conversion).

    Use this to validate the models against in-distribution samples (e.g. the
    original MalDeb dataset PNGs) without going through Blob Storage or DB.
    Nothing is persisted.

    Form fields:
      file: the image (PNG/JPEG)

    Returns: same shape as /api/analyze (verdict, confidence, ensemble_score,
    model_scores) plus filename + sha256 of the uploaded image.
    """
    if "file" not in request.files:
        return jsonify({"error": "No file provided"}), 400

    image_file = request.files["file"]
    image_bytes = image_file.read()
    if len(image_bytes) == 0:
        return jsonify({"error": "Empty file"}), 400

    sha = hashlib.sha256(image_bytes).hexdigest()

    try:
        result = ml_service.analyze_image_bytes(image_bytes)
    except Exception as exc:  # noqa: BLE001 — diagnostic endpoint, surface any error
        return jsonify({"error": f"Inference failed: {exc}"}), 500

    result["filename"] = image_file.filename or "image.png"
    result["sha256"] = sha
    result["mode"] = "image-direct"
    return jsonify(result), 200
