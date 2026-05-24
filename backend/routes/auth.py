"""Authentication endpoints — two-step login: credentials → TOTP."""
from flask import Blueprint, request, jsonify
from backend.models import User
from backend.auth import create_token, create_pre_auth_token, decode_token, login_required
import jwt

auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/auth/credentials", methods=["POST"])
def verify_credentials():
    """Step 1: Verify username + password. Returns a short-lived pre-auth token."""
    data = request.get_json() or {}
    username = data.get("username", "").strip()
    password = data.get("password", "")

    if not username or not password:
        return jsonify({"error": "Username and password are required"}), 400

    user = User.query.filter_by(username=username).first()
    if not user or not user.check_password(password):
        return jsonify({"error": "Invalid credentials"}), 401

    pre_token = create_pre_auth_token(user.id, user.username)
    return jsonify({"pre_auth_token": pre_token, "username": user.username})


@auth_bp.route("/auth/totp", methods=["POST"])
def verify_totp():
    """Step 2: Verify TOTP code with pre-auth token. Returns full JWT."""
    data = request.get_json() or {}
    pre_token = data.get("pre_auth_token", "")
    totp_code = data.get("totp_code", "").strip()

    if not pre_token or not totp_code:
        return jsonify({"error": "Pre-auth token and authenticator code are required"}), 400

    try:
        payload = decode_token(pre_token)
    except jwt.ExpiredSignatureError:
        return jsonify({"error": "Session expired, please log in again"}), 401
    except jwt.InvalidTokenError:
        return jsonify({"error": "Invalid session"}), 401

    if payload.get("scope") != "pre_auth":
        return jsonify({"error": "Invalid token type"}), 401

    user = User.query.get(payload["sub"])
    if not user:
        return jsonify({"error": "User not found"}), 401

    if not user.verify_totp(totp_code):
        return jsonify({"error": "Invalid authenticator code"}), 401

    token = create_token(user.id, user.username)
    return jsonify({"token": token, "user": user.to_dict()})


@auth_bp.route("/me", methods=["GET"])
@login_required
def me():
    user = User.query.get(request.current_user["sub"])
    if not user:
        return jsonify({"error": "User not found"}), 404
    return jsonify({"user": user.to_dict()})
