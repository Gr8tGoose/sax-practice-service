"""Account registration endpoints."""

from datetime import datetime, timedelta, timezone

import jwt
from flask import Blueprint, current_app, jsonify, request
from sqlalchemy.exc import IntegrityError
from werkzeug.security import generate_password_hash

from ..extensions import db
from ..errors import username_taken, validation_error
from ..validation import USERNAME_PATTERN
from .models import User


auth_bp = Blueprint("auth", __name__)
def invalid_credentials():
    return jsonify({"code": "INVALID_CREDENTIALS", "message": "Invalid username or password."}), 401


@auth_bp.post("/register")
def register():
    data = request.get_json(silent=True) if request.is_json else None
    if not isinstance(data, dict):
        return validation_error("A JSON object is required.")
    if set(data) != {"username", "password"}:
        return validation_error("Provide username and password only.")

    raw_username = data["username"]
    password = data["password"]
    if not isinstance(raw_username, str):
        return validation_error("username must be a string.")
    username = raw_username.strip()
    if not USERNAME_PATTERN.fullmatch(username):
        return validation_error("username must be 3 to 50 letters, digits, or underscores.")
    if not isinstance(password, str) or not 12 <= len(password) <= 128:
        return validation_error("password must be 12 to 128 characters.")

    if db.session.scalar(db.select(User).where(User.username == username)) is not None:
        return username_taken()

    user = User(username=username, password_hash=generate_password_hash(password))
    db.session.add(user)
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        if db.session.scalar(db.select(User).where(User.username == username)) is not None:
            return username_taken()
        raise

    db.session.refresh(user)
    return jsonify({
        "id": user.id,
        "username": user.username,
        "created_at": user.created_at.isoformat(),
    }), 201


@auth_bp.post("/login")
def login():
    data = request.get_json(silent=True) if request.is_json else None
    if not isinstance(data, dict):
        return validation_error("A JSON object is required.")
    if set(data) != {"username", "password"}:
        return validation_error("Provide username and password only.")
    username = data["username"]
    password = data["password"]
    if not isinstance(username, str) or not isinstance(password, str):
        return validation_error("username and password must be strings.")

    user = db.session.scalar(db.select(User).where(User.username == username))
    if user is None or not user.check_password(password):
        return invalid_credentials()

    payload = {
        "sub": str(user.id),
        "role": user.role,
        "exp": datetime.now(timezone.utc)
        + timedelta(seconds=current_app.config["JWT_LIFETIME_SECONDS"]),
    }
    token = jwt.encode(
        payload,
        current_app.config["JWT_SECRET_KEY"],
        algorithm=current_app.config["JWT_ALGORITHM"],
    )
    return jsonify({"access_token": token, "token_type": "Bearer"}), 200
