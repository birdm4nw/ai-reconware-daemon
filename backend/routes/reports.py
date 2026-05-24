"""Reports and aggregated findings endpoints."""
from datetime import datetime, timedelta
from flask import Blueprint, request, jsonify
from backend.extensions import db
from backend.models import BinaryFile, Analysis, DeepDive
from sqlalchemy import func
from backend.auth import login_required

reports_bp = Blueprint("reports", __name__)


@reports_bp.route("/reports", methods=["GET"])
@login_required
def list_reports():
    page = request.args.get("page", 1, type=int)
    per_page = request.args.get("per_page", 20, type=int)
    verdict = request.args.get("verdict")
    since_days = request.args.get("since_days", type=int)

    query = Analysis.query.order_by(Analysis.created_at.desc())

    if verdict:
        query = query.filter(Analysis.verdict == verdict)
    if since_days:
        cutoff = datetime.utcnow() - timedelta(days=since_days)
        query = query.filter(Analysis.created_at >= cutoff)

    pagination = query.paginate(page=page, per_page=per_page, error_out=False)
    items = []
    for a in pagination.items:
        binary = BinaryFile.query.get(a.file_id)
        items.append({
            **a.to_dict(),
            "filename": binary.filename if binary else "unknown",
        })

    return jsonify({
        "analyses": items,
        "total": pagination.total,
        "page": page,
        "pages": pagination.pages,
    })


@reports_bp.route("/findings", methods=["GET"])
@login_required
def findings():
    total = Analysis.query.count()
    malicious = Analysis.query.filter_by(verdict="malicious").count()
    benign = total - malicious

    week_cutoff = datetime.utcnow() - timedelta(days=7)
    week_total = Analysis.query.filter(Analysis.created_at >= week_cutoff).count()
    week_malicious = Analysis.query.filter(
        Analysis.verdict == "malicious",
        Analysis.created_at >= week_cutoff
    ).count()

    avg_confidence = db.session.query(func.avg(Analysis.confidence)).scalar() or 0

    return jsonify({
        "total_analyses": total,
        "malicious": malicious,
        "benign": benign,
        "malicious_rate": round(malicious / total, 4) if total else 0,
        "week_total": week_total,
        "week_malicious": week_malicious,
        "avg_confidence": round(float(avg_confidence), 4),
        "deep_dives_count": DeepDive.query.count(),
    })


@reports_bp.route("/reports/week", methods=["GET"])
@login_required
def week_summary():
    cutoff = datetime.utcnow() - timedelta(days=7)
    analyses = (
        Analysis.query
        .filter(Analysis.created_at >= cutoff)
        .order_by(Analysis.created_at.desc())
        .all()
    )
    result = []
    for a in analyses:
        binary = BinaryFile.query.get(a.file_id)
        result.append({
            **a.to_dict(),
            "filename": binary.filename if binary else "unknown",
        })
    return jsonify({"week_analyses": result, "count": len(result)})
