"""Reusable authentication guards for protected routes."""

from functools import wraps

import jwt
from flask import current_app, g, jsonify, request


def unauthorized(message="Authentication required."):
    return jsonify({"code": "UNAUTHORIZED", "message": message}), 401


def require_auth(view):
    """Verify a Bearer JWT and expose its user ID for this request."""

    @wraps(view)
    def wrapped(*args, **kwargs):
        parts = request.headers.get("Authorization", "").split()
        if len(parts) != 2 or parts[0] != "Bearer":
            return unauthorized()

        try:
            payload = jwt.decode(
                parts[1],
                current_app.config["JWT_SECRET_KEY"],
                algorithms=[current_app.config["JWT_ALGORITHM"]],
                options={"require": ["sub", "exp"]},
            )
            user_id = int(payload["sub"])
            if user_id <= 0:
                return unauthorized()
        except jwt.ExpiredSignatureError:
            return unauthorized("Authentication token has expired.")
        except (jwt.InvalidTokenError, TypeError, ValueError):
            return unauthorized()

        g.user_id = user_id
        return view(*args, **kwargs)

    return wrapped
