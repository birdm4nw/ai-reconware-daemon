"""Analysis endpoints — ML classification and deep-dive agent."""
from flask import Blueprint, request, jsonify
from backend.extensions import db
from backend.models import BinaryFile, Analysis, DeepDive
from backend.services import ml_service, agent_service, blob_service, telegram_service
from backend.auth import login_required

analysis_bp = Blueprint("analysis", __name__)


@analysis_bp.route("/analyze/<file_id>", methods=["POST"])
@login_required
def analyze(file_id):
    binary = BinaryFile.query.get_or_404(file_id)

    file_bytes = blob_service.download_binary(binary.blob_url)
    result = ml_service.analyze_binary_bytes(file_bytes, sha256=binary.sha256)

    scores = result.get("model_scores", {})
    analysis = Analysis(
        file_id=file_id,
        verdict=result["verdict"],
        confidence=result["confidence"],
        ensemble_score=result["ensemble_score"],
        cnn_score=scores.get("CustomCNN"),
        resnet_score=scores.get("ResNet50"),
        efficientnet_score=scores.get("EfficientNetB0"),
    )
    db.session.add(analysis)
    db.session.commit()

    telegram_service.notify_analysis_complete(
        binary.filename, analysis.verdict, analysis.confidence, analysis.id,
        sha256=binary.sha256,
    )

    return jsonify({
        "analysis_id": analysis.id,
        "analysis": analysis.to_dict(),
        "file": binary.to_dict(),
    }), 201


@analysis_bp.route("/analysis/<analysis_id>", methods=["GET"])
@login_required
def get_analysis(analysis_id):
    analysis = Analysis.query.get_or_404(analysis_id)
    binary = BinaryFile.query.get(analysis.file_id)
    deep_dives = [dd.to_dict() for dd in analysis.deep_dives]
    return jsonify({
        "analysis": analysis.to_dict(),
        "file": binary.to_dict() if binary else None,
        "deep_dives": deep_dives,
    })


@analysis_bp.route("/deepdive/<analysis_id>", methods=["POST"])
@login_required
def deep_dive(analysis_id):
    analysis = Analysis.query.get_or_404(analysis_id)
    binary = BinaryFile.query.get_or_404(analysis.file_id)

    file_bytes = blob_service.download_binary(binary.blob_url)
    agent_result = agent_service.run_deep_dive(file_bytes, binary.filename)

    dive = DeepDive(
        analysis_id=analysis_id,
        strings_found=agent_result.get("strings_found", []),
        yara_matches=agent_result.get("yara_matches", []),
        entropy=agent_result.get("entropy"),
        file_type=agent_result.get("file_type"),
        imports_found=agent_result.get("imports_found", []),
        virustotal_data=agent_result.get("virustotal_data") or None,
        agent_summary=agent_result.get("agent_summary", ""),
        impact_assessment=agent_result.get("impact_assessment", ""),
    )
    db.session.add(dive)
    db.session.commit()

    telegram_service.notify_deep_dive_complete(
        binary.filename, dive.agent_summary, analysis_id
    )

    return jsonify({
        "deep_dive_id": dive.id,
        "deep_dive": dive.to_dict(),
    }), 201
