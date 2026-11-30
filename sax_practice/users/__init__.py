"""Protected user profile routes."""

from flask import Blueprint, g, jsonify, request
from sqlalchemy.exc import IntegrityError

from ..auth.decorators import require_auth
from ..auth.models import User
from ..errors import username_taken, validation_error
from ..extensions import db
from ..validation import USERNAME_PATTERN


users_bp = Blueprint("users", __name__)


def profile_payload(user):
    return {
        "id": user.id,
        "username": user.username,
        "created_at": user.created_at.isoformat(),
    }


@users_bp.get("/me")
@require_auth
def get_profile():
    user = db.session.get(User, g.user_id)
    if user is None:
        return jsonify({"code": "NOT_FOUND", "message": "User not found."}), 404
    return jsonify(profile_payload(user))


@users_bp.patch("/me")
@require_auth
def update_profile():
    user = db.session.get(User, g.user_id)
    if user is None:
        return jsonify({"code": "NOT_FOUND", "message": "User not found."}), 404

    data = request.get_json(silent=True) if request.is_json else None
    if not isinstance(data, dict) or set(data) != {"username"}:
        return validation_error("Provide username only.")
    raw_username = data["username"]
    if not isinstance(raw_username, str):
        return validation_error("username must be a string.")
    username = raw_username.strip()
    if not USERNAME_PATTERN.fullmatch(username):
        return validation_error("username must be 3 to 50 letters, digits, or underscores.")
    if username == user.username:
        return jsonify(profile_payload(user))
    if db.session.scalar(db.select(User).where(User.username == username)) is not None:
        return username_taken()

    user.username = username
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        if db.session.scalar(db.select(User).where(User.username == username)) is not None:
            return username_taken()
        raise
    return jsonify(profile_payload(user))
