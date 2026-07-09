"""
API Controller routes: /api/auth/*
Maps to UserAuthentication in the class diagram.
"""
from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity

from app.services.auth_service import AuthService, AuthError
from app.models.user import User

auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/register", methods=["POST"])
def register():
    data = request.get_json(silent=True) or {}
    try:
        user = AuthService.register(
            name=data.get("name", "").strip(),
            email=data.get("email", "").strip().lower(),
            password=data.get("password", ""),
        )
        return jsonify({"message": "Registered successfully.", "user": user.to_dict()}), 201
    except AuthError as e:
        return jsonify({"error": str(e)}), 400


@auth_bp.route("/login", methods=["POST"])
def login():
    data = request.get_json(silent=True) or {}
    try:
        user, token = AuthService.login(
            email=data.get("email", "").strip().lower(),
            password=data.get("password", ""),
        )
        return jsonify({"access_token": token, "user": user.to_dict()}), 200
    except AuthError as e:
        return jsonify({"error": str(e)}), 401


@auth_bp.route("/me", methods=["GET"])
@jwt_required()
def me():
    user_id = int(get_jwt_identity())
    user = User.query.get(user_id)
    if not user:
        return jsonify({"error": "User not found."}), 404
    return jsonify({"user": user.to_dict()}), 200


@auth_bp.route("/notification-settings", methods=["PUT"])
@jwt_required()
def update_notification_settings():
    user_id = int(get_jwt_identity())
    user = User.query.get(user_id)
    if not user:
        return jsonify({"error": "User not found."}), 404

    data = request.get_json(silent=True) or {}
    if "notify_email" in data:
        user.notify_email = bool(data["notify_email"])
    if "notify_push" in data:
        user.notify_push = bool(data["notify_push"])
    if "push_token" in data:
        user.push_token = data["push_token"]

    from app import db
    db.session.commit()
    return jsonify({"user": user.to_dict()}), 200
