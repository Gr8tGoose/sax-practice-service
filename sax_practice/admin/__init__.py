"""Admin-only account diagnostics."""

from flask import Blueprint, g, jsonify

from ..auth.decorators import require_auth, unauthorized
from ..auth.models import User
from ..extensions import db


admin_bp = Blueprint("admin", __name__)


@admin_bp.get("/users")
@require_auth
def list_users():
    caller = db.session.get(User, g.user_id)
    if caller is None:
        return unauthorized()
    if caller.role != "admin":
        return jsonify({"code": "FORBIDDEN", "message": "Admin access required."}), 403

    users = db.session.scalars(db.select(User).order_by(User.id)).all()
    return jsonify([{"id": user.id, "username": user.username} for user in users])
