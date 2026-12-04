"""Authentication & profile REST API routes."""

import hashlib
import secrets
from datetime import datetime, timedelta, timezone
from flask import Blueprint, jsonify, request
from flask_jwt_extended import (
    create_access_token,
    get_jwt,
    jwt_required,
)
from app.auth.decorators import get_current_user
from app.extensions import db
from app.models import Role, SystemSetting, TokenBlocklist, User

auth_bp = Blueprint("auth", __name__, url_prefix="/api/auth")


@auth_bp.post("/login")
def login():
    data = request.get_json(silent=True) or {}
    identifier = (data.get("email") or data.get("username") or "").strip()
    password = data.get("password") or ""

    if not identifier or not password:
        return jsonify({"error": "Email/username and password are required"}), 400

    user = User.query.filter(
        (User.email == identifier.lower()) | (User.username == identifier)
    ).first()
    if not user or not user.check_password(password):
        return jsonify({"error": "Invalid credentials"}), 401

    if not user.is_active:
        return jsonify({"error": "Account is disabled. Contact an administrator."}), 403

    user.last_login_at = datetime.now(timezone.utc)
    db.session.commit()

    access_token = create_access_token(
        identity=str(user.id),
        additional_claims={"role": user.role_name, "username": user.username},
    )
    return jsonify({"access_token": access_token, "user": user.to_dict()}), 200


@auth_bp.post("/register")
def register():
    """Public registration restricted to VIEWER role (unless disabled by admin settings)."""
    setting = SystemSetting.query.filter_by(key="allow_public_registration").first()
    if setting and setting.value.strip().lower() not in {"true", "1", "yes"}:
        return jsonify({"error": "Public registration is currently disabled by administrator"}), 403

    data = request.get_json(silent=True) or {}
    email = (data.get("email") or "").strip().lower()
    username = (data.get("username") or "").strip()
    full_name = (data.get("full_name") or "").strip()
    password = data.get("password") or ""

    if not email or "@" not in email:
        return jsonify({"error": "A valid email address is required"}), 400
    if not username or len(username) < 3:
        return jsonify({"error": "Username must be at least 3 characters"}), 400
    if not full_name:
        return jsonify({"error": "Full name is required"}), 400
    if len(password) < 8:
        return jsonify({"error": "Password must be at least 8 characters"}), 400

    if User.query.filter((User.email == email) | (User.username == username)).first():
        return jsonify({"error": "Email or username already registered"}), 409

    # Security: Public registration is strictly assigned VIEWER role regardless of request payload
    viewer_role = Role.query.filter_by(name="VIEWER").first()
    if not viewer_role:
        return jsonify({"error": "System roles not initialized"}), 500

    user = User(
        email=email,
        username=username,
        full_name=full_name,
        role_id=viewer_role.id,
        department=(data.get("department") or "General").strip(),
        phone=(data.get("phone") or "").strip() or None,
        is_active=True,
    )
    user.set_password(password)
    db.session.add(user)
    db.session.commit()

    return (
        jsonify(
            {
                "message": "Registration successful. Account created with VIEWER access.",
                "user": user.to_dict(),
            }
        ),
        201,
    )


@auth_bp.post("/logout")
@jwt_required()
def logout():
    jwt_data = get_jwt()
    jti = jwt_data.get("jti")
    user = get_current_user()
    if jti and not TokenBlocklist.query.filter_by(jti=jti).first():
        db.session.add(
            TokenBlocklist(
                jti=jti,
                token_type=jwt_data.get("type", "access"),
                user_id=user.id if user else None,
            )
        )
        db.session.commit()
    return jsonify({"message": "Logged out successfully"}), 200


@auth_bp.post("/forgot-password")
def forgot_password():
    data = request.get_json(silent=True) or {}
    email = (data.get("email") or "").strip().lower()
    if not email:
        return jsonify({"error": "Email is required"}), 400

    user = User.query.filter_by(email=email).first()
    demo_token = None
    if user and user.is_active:
        raw_token = secrets.token_urlsafe(24)
        user.reset_token_hash = hashlib.sha256(raw_token.encode()).hexdigest()
        user.reset_token_expires_at = datetime.now(timezone.utc) + timedelta(minutes=30)
        db.session.commit()
        demo_token = raw_token

    # Note: In production with SMTP configured, send raw_token via email instead of returning demo_reset_token
    response = {
        "message": "If an account with that email exists, a password reset token has been generated.",
        "email_delivery": "DEMO_LOCAL_MODE",
    }
    if demo_token:
        response["demo_reset_token"] = demo_token
    return jsonify(response), 200


@auth_bp.post("/reset-password")
def reset_password():
    data = request.get_json(silent=True) or {}
    token = (data.get("token") or "").strip()
    new_password = data.get("new_password") or ""

    if not token or len(new_password) < 8:
        return jsonify({"error": "Valid reset token and password (min 8 chars) required"}), 400

    token_hash = hashlib.sha256(token.encode()).hexdigest()
    user = User.query.filter_by(reset_token_hash=token_hash).first()
    if (
        not user
        or not user.reset_token_expires_at
        or user.reset_token_expires_at < datetime.now(timezone.utc)
    ):
        return jsonify({"error": "Invalid or expired reset token"}), 400

    user.set_password(new_password)
    user.reset_token_hash = None
    user.reset_token_expires_at = None
    db.session.commit()
    return jsonify({"message": "Password reset successful. You can now log in."}), 200


@auth_bp.get("/me")
@jwt_required()
def get_me():
    user = get_current_user()
    if not user or not user.is_active:
        return jsonify({"error": "User not found or inactive"}), 401
    return jsonify({"user": user.to_dict()}), 200


@auth_bp.put("/me")
@jwt_required()
def update_me():
    user = get_current_user()
    if not user or not user.is_active:
        return jsonify({"error": "User not found or inactive"}), 401
    data = request.get_json(silent=True) or {}
    if "full_name" in data and data["full_name"].strip():
        user.full_name = data["full_name"].strip()
    if "phone" in data:
        user.phone = (data["phone"] or "").strip() or None
    if "department" in data:
        user.department = (data["department"] or "").strip() or None
    if "email_notifications" in data:
        user.email_notifications = bool(data["email_notifications"])
    db.session.commit()
    return jsonify({"user": user.to_dict()}), 200


@auth_bp.post("/change-password")
@jwt_required()
def change_password():
    user = get_current_user()
    if not user or not user.is_active:
        return jsonify({"error": "User not found or inactive"}), 401
    data = request.get_json(silent=True) or {}
    current_pw = data.get("current_password") or ""
    new_pw = data.get("new_password") or ""
    if not user.check_password(current_pw):
        return jsonify({"error": "Current password is incorrect"}), 400
    if len(new_pw) < 8:
        return jsonify({"error": "New password must be at least 8 characters"}), 400
    user.set_password(new_pw)
    db.session.commit()
    return jsonify({"message": "Password updated successfully"}), 200
