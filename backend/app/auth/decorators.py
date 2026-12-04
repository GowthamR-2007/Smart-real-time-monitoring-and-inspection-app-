"""Authentication and role-based access control decorators."""

from functools import wraps
from flask import jsonify
from flask_jwt_extended import get_jwt_identity, verify_jwt_in_request
from app.extensions import db
from app.models import User


def get_current_user():
    """Return the active User object for the current JWT, or None."""
    identity = get_jwt_identity()
    if identity is None:
        return None
    try:
        user_id = int(identity)
    except (TypeError, ValueError):
        return None
    return db.session.get(User, user_id)


def role_required(*allowed_roles):
    """Ensure JWT is valid, user is active, and user's role is in allowed_roles."""

    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            verify_jwt_in_request()
            user = get_current_user()
            if not user or not user.is_active:
                return jsonify({"error": "Account is inactive or not found"}), 401
            if allowed_roles and user.role_name not in allowed_roles:
                return (
                    jsonify(
                        {
                            "error": "Forbidden: insufficient permissions",
                            "required_roles": list(allowed_roles),
                            "current_role": user.role_name,
                        }
                    ),
                    403,
                )
            return fn(*args, **kwargs)

        return wrapper

    return decorator
