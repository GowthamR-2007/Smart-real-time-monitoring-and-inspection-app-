"""User and Role management REST API routes."""

from flask import Blueprint, jsonify, request
from app.auth.decorators import get_current_user, role_required
from app.extensions import db
from app.models import Role, User

users_bp = Blueprint("users", __name__, url_prefix="/api")


@users_bp.get("/roles")
@role_required("ADMIN", "INSPECTOR", "VIEWER")
def list_roles():
    roles = Role.query.order_by(Role.id.asc()).all()
    return jsonify({"roles": [r.to_dict() for r in roles]}), 200


@users_bp.get("/users")
@role_required("ADMIN", "INSPECTOR", "VIEWER")
def list_users():
    role_filter = request.args.get("role")
    search = (request.args.get("search") or "").strip().lower()
    query = User.query.join(Role)
    if role_filter:
        query = query.filter(Role.name == role_filter.upper())
    if search:
        query = query.filter(
            (User.full_name.ilike(f"%{search}%"))
            | (User.email.ilike(f"%{search}%"))
            | (User.username.ilike(f"%{search}%"))
        )
    users = query.order_by(User.id.asc()).all()
    return jsonify({"users": [u.to_dict() for u in users]}), 200


@users_bp.post("/users")
@role_required("ADMIN")
def create_user():
    data = request.get_json(silent=True) or {}
    email = (data.get("email") or "").strip().lower()
    username = (data.get("username") or "").strip()
    full_name = (data.get("full_name") or "").strip()
    password = data.get("password") or ""
    role_name = (data.get("role") or "VIEWER").strip().upper()

    if not email or "@" not in email:
        return jsonify({"error": "Valid email is required"}), 400
    if not username or len(username) < 3:
        return jsonify({"error": "Username must be at least 3 characters"}), 400
    if not full_name:
        return jsonify({"error": "Full name is required"}), 400
    if len(password) < 8:
        return jsonify({"error": "Password must be at least 8 characters"}), 400

    role = Role.query.filter_by(name=role_name).first()
    if not role:
        return jsonify({"error": f"Invalid role '{role_name}'"}), 400

    if User.query.filter((User.email == email) | (User.username == username)).first():
        return jsonify({"error": "Email or username already exists"}), 409

    user = User(
        email=email,
        username=username,
        full_name=full_name,
        role_id=role.id,
        department=(data.get("department") or "").strip() or None,
        phone=(data.get("phone") or "").strip() or None,
        is_active=bool(data.get("is_active", True)),
    )
    user.set_password(password)
    db.session.add(user)
    db.session.commit()
    return jsonify({"user": user.to_dict()}), 201


@users_bp.put("/users/<int:user_id>")
@role_required("ADMIN")
def update_user(user_id: int):
    user = db.session.get(User, user_id)
    if not user:
        return jsonify({"error": "User not found"}), 404

    data = request.get_json(silent=True) or {}
    current = get_current_user()

    if "full_name" in data and data["full_name"].strip():
        user.full_name = data["full_name"].strip()
    if "department" in data:
        user.department = (data["department"] or "").strip() or None
    if "phone" in data:
        user.phone = (data["phone"] or "").strip() or None
    if "role" in data and data["role"]:
        role = Role.query.filter_by(name=data["role"].strip().upper()).first()
        if not role:
            return jsonify({"error": "Invalid role"}), 400
        if current and current.id == user.id and role.name != "ADMIN":
            return jsonify({"error": "Cannot remove your own ADMIN role"}), 400
        user.role_id = role.id
    if "is_active" in data:
        if current and current.id == user.id and not bool(data["is_active"]):
            return jsonify({"error": "Cannot deactivate your own account"}), 400
        user.is_active = bool(data["is_active"])
    if data.get("password"):
        if len(data["password"]) < 8:
            return jsonify({"error": "Password must be at least 8 characters"}), 400
        user.set_password(data["password"])

    db.session.commit()
    return jsonify({"user": user.to_dict()}), 200


@users_bp.delete("/users/<int:user_id>")
@role_required("ADMIN")
def deactivate_user(user_id: int):
    user = db.session.get(User, user_id)
    if not user:
        return jsonify({"error": "User not found"}), 404
    current = get_current_user()
    if current and current.id == user.id:
        return jsonify({"error": "Cannot deactivate your own account"}), 400
    user.is_active = False
    db.session.commit()
    return jsonify({"message": "User deactivated", "user": user.to_dict()}), 200
