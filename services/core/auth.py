import bcrypt
import requests
from flask import Blueprint, request, jsonify
from flask_jwt_extended import (
    create_access_token,
    create_refresh_token,
    get_jwt_identity,
    jwt_required,
)
import storage_client

auth_bp = Blueprint("auth", __name__, url_prefix="/api/auth")


def _token_response(access_token, refresh_token):
    return jsonify({
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "bearer",
        "expires_in": 3600,
    }), 200


@auth_bp.route("/login", methods=["POST"])
def login():
    data = request.get_json(silent=True)
    if not data:
        return jsonify({"error": "Request body must be JSON"}), 400

    username = (data.get("username") or "").strip()
    password = data.get("password") or ""

    if not username or not password:
        return jsonify({"error": "Username and password are required"}), 400

    if len(password) < 3:
        return jsonify({"error": "Password must be at least 3 characters"}), 400

    try:
        users = storage_client.get_users(username)
    except requests.RequestException:
        return jsonify({"error": "Storage service unavailable"}), 502

    if not users:
        return jsonify({"error": "Invalid username or password"}), 401

    user = users[0]

    if not bcrypt.checkpw(password.encode(), user["password_hash"].encode()):
        return jsonify({"error": "Invalid username or password"}), 401

    access_token = create_access_token(identity=user["id"])
    refresh_token = create_refresh_token(identity=user["id"])

    return _token_response(access_token, refresh_token)


@auth_bp.route("/me", methods=["GET"])
@jwt_required()
def me():
    user_id = get_jwt_identity()
    try:
        user = storage_client.get_user(user_id)
    except requests.RequestException:
        return jsonify({"error": "Storage service unavailable"}), 502

    user.pop("password_hash", None)

    return jsonify(user), 200


@auth_bp.route("/refresh", methods=["POST"])
@jwt_required(refresh=True)
def refresh():
    user_id = get_jwt_identity()
    access_token = create_access_token(identity=user_id)
    refresh_token = create_refresh_token(identity=user_id)

    return _token_response(access_token, refresh_token)
