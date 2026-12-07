"""Practice session feature blueprint."""

from datetime import date
import re

from flask import Blueprint, g, jsonify, request

from ..auth.decorators import require_auth
from ..errors import validation_error
from ..extensions import db
from .models import PracticeSession


sessions_bp = Blueprint("sessions", __name__)


@sessions_bp.get("")
@require_auth
def list_sessions():
    if len(request.args.getlist("page")) > 1:
        return validation_error("page must be provided only once.")
    if len(request.args.getlist("per_page")) > 1:
        return validation_error("per_page must be provided only once.")
    raw_page = request.args.get("page", "1")
    raw_per_page = request.args.get("per_page", "20")
    if len(raw_page) > 9 or re.fullmatch(r"[0-9]+", raw_page) is None or int(raw_page) < 1:
        return validation_error("page must be a positive integer.")
    if len(raw_per_page) > 2 or re.fullmatch(r"[0-9]+", raw_per_page) is None or not 1 <= int(raw_per_page) <= 50:
        return validation_error("per_page must be an integer from 1 to 50.")
    page = int(raw_page)
    per_page = int(raw_per_page)
    total = db.session.scalar(
        db.select(db.func.count(PracticeSession.id))
        .where(PracticeSession.user_id == g.user_id)
    )
    pages = (total + per_page - 1) // per_page

    sessions = db.session.execute(
        db.select(PracticeSession)
        .where(PracticeSession.user_id == g.user_id)
        .order_by(PracticeSession.practice_date, PracticeSession.id)
        .offset((page - 1) * per_page)
        .limit(per_page)
    ).scalars().all()
    return jsonify({
        "page": page,
        "per_page": per_page,
        "total": total,
        "pages": pages,
        "items": [
            {
                "id": session.id,
                "practice_date": session.practice_date.isoformat(),
                "minutes": session.minutes,
                "focus": session.focus,
            }
            for session in sessions
        ],
    })


@sessions_bp.get("/summary")
@require_auth
def session_summary():
    total_sessions, total_minutes = db.session.execute(
        db.select(
            db.func.count(PracticeSession.id),
            db.func.coalesce(db.func.sum(PracticeSession.minutes), 0),
        ).where(PracticeSession.user_id == g.user_id)
    ).one()
    return jsonify({"total_sessions": total_sessions, "total_minutes": total_minutes})


@sessions_bp.post("")
@require_auth
def create_session():
    data = request.get_json(silent=True) if request.is_json else None
    if not isinstance(data, dict):
        return validation_error("A JSON object is required.")
    if not {"practice_date", "minutes", "focus"} <= data.keys():
        return validation_error("Provide practice_date, minutes, and focus.")
    if set(data) - {"practice_date", "minutes", "focus", "user_id"}:
        return validation_error("Unknown session fields.")

    raw_date = data["practice_date"]
    if not isinstance(raw_date, str):
        return validation_error("practice_date must be an ISO date.")
    try:
        practice_date = date.fromisoformat(raw_date)
    except ValueError:
        return validation_error("practice_date must be an ISO date.")
    minutes = data["minutes"]
    if isinstance(minutes, bool) or not isinstance(minutes, int) or minutes < 0:
        return validation_error("minutes must be a nonnegative integer.")
    focus = data["focus"]
    if not isinstance(focus, str) or not focus.strip():
        return validation_error("focus must be nonempty text.")

    session = PracticeSession(
        practice_date=practice_date,
        minutes=minutes,
        focus=focus.strip(),
        user_id=g.user_id,
    )
    db.session.add(session)
    db.session.commit()
    return jsonify({
        "id": session.id,
        "practice_date": session.practice_date.isoformat(),
        "minutes": session.minutes,
        "focus": session.focus,
        "user_id": session.user_id,
    }), 201


@sessions_bp.get("/<int:session_id>")
@require_auth
def get_session(session_id):
    session = db.session.get(PracticeSession, session_id)
    if session is None or session.user_id != g.user_id:
        return jsonify({"code": "NOT_FOUND", "message": "Practice session not found."}), 404
    return jsonify({
        "id": session.id,
        "practice_date": session.practice_date.isoformat(),
        "minutes": session.minutes,
        "focus": session.focus,
    })


@sessions_bp.patch("/<int:session_id>")
@require_auth
def update_session(session_id):
    session = db.session.get(PracticeSession, session_id)
    if session is None or session.user_id != g.user_id:
        return jsonify({"code": "NOT_FOUND", "message": "Practice session not found."}), 404
    data = request.get_json(silent=True) if request.is_json else None
    if not isinstance(data, dict) or not data or set(data) - {"practice_date", "minutes", "focus"}:
        return validation_error("Provide at least one valid session field.")

    changes = {}
    if "practice_date" in data:
        raw_date = data["practice_date"]
        if not isinstance(raw_date, str):
            return validation_error("practice_date must be an ISO date.")
        try:
            changes["practice_date"] = date.fromisoformat(raw_date)
        except ValueError:
            return validation_error("practice_date must be an ISO date.")
    if "minutes" in data:
        minutes = data["minutes"]
        if isinstance(minutes, bool) or not isinstance(minutes, int) or minutes < 0:
            return validation_error("minutes must be a nonnegative integer.")
        changes["minutes"] = minutes
    if "focus" in data:
        focus = data["focus"]
        if not isinstance(focus, str) or not focus.strip():
            return validation_error("focus must be nonempty text.")
        changes["focus"] = focus.strip()

    for field, value in changes.items():
        setattr(session, field, value)
    db.session.commit()
    return jsonify({
        "id": session.id,
        "practice_date": session.practice_date.isoformat(),
        "minutes": session.minutes,
        "focus": session.focus,
    })


@sessions_bp.delete("/<int:session_id>")
@require_auth
def delete_session(session_id):
    session = db.session.get(PracticeSession, session_id)
    if session is None or session.user_id != g.user_id:
        return jsonify({"code": "NOT_FOUND", "message": "Practice session not found."}), 404
    db.session.delete(session)
    db.session.commit()
    return "", 204
