"""Health endpoint for service checks."""

from flask import Blueprint, jsonify


health_bp = Blueprint("health", __name__)


@health_bp.get("/health")
def health():
    return jsonify({"service": "sax-practice", "status": "ok"})
