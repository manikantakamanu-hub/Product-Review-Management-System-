"""Token authentication and role-based access control."""
from functools import wraps

from flask import current_app, g, jsonify, request
from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer

from .models import User, db

TOKEN_MAX_AGE = 60 * 60 * 8  # 8 hours


def _serializer():
    return URLSafeTimedSerializer(current_app.config["SECRET_KEY"], salt="prms-auth")


def make_token(user):
    return _serializer().dumps({"uid": user.id})


def _user_from_request():
    header = request.headers.get("Authorization", "")
    if not header.startswith("Bearer "):
        return None
    try:
        data = _serializer().loads(header[7:], max_age=TOKEN_MAX_AGE)
    except (BadSignature, SignatureExpired):
        return None
    return db.session.get(User, data["uid"])


def require_roles(*roles):
    """Allow only logged-in users whose role is in `roles` (any user if empty)."""

    def decorator(view):
        @wraps(view)
        def wrapper(*args, **kwargs):
            user = _user_from_request()
            if user is None:
                return jsonify({"error": "Authentication required"}), 401
            if roles and user.role not in roles:
                return jsonify({"error": "Access denied"}), 403
            g.user = user
            return view(*args, **kwargs)

        return wrapper

    return decorator
