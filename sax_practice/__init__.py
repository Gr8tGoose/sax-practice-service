"""Saxophone practice log application."""

from flask import Flask, jsonify
from werkzeug.exceptions import HTTPException

from .admin import admin_bp
from .auth import models as auth_models
from .auth.routes import auth_bp
from .config import DevelopmentConfig, ProductionConfig, TestingConfig
from .extensions import db, migrate
from .health import health_bp
from .sessions import sessions_bp
from .sessions import models as session_models
from .users import users_bp


def create_app(config_name="development"):
    configs = {
        "development": DevelopmentConfig,
        "testing": TestingConfig,
        "production": ProductionConfig,
    }
    app = Flask(__name__)
    app.config.from_object(configs[config_name])
    if not app.config["SECRET_KEY"]:
        raise RuntimeError("SAX_SECRET environment variable is required")
    if not app.config["JWT_SECRET_KEY"]:
        raise RuntimeError("SAX_JWT_SECRET or SAX_SECRET environment variable is required")
    if app.config["JWT_LIFETIME_SECONDS"] <= 0:
        raise RuntimeError("SAX_JWT_LIFETIME_SECONDS must be positive")
    if not app.config["SQLALCHEMY_DATABASE_URI"]:
        raise RuntimeError("SAX_DATABASE_URI environment variable is required")
    db.init_app(app)
    migrate.init_app(app, db)
    app.register_blueprint(auth_bp, url_prefix="/auth")
    app.register_blueprint(sessions_bp, url_prefix="/sessions")
    app.register_blueprint(users_bp, url_prefix="/users")
    app.register_blueprint(admin_bp, url_prefix="/admin")
    app.register_blueprint(health_bp)

    @app.errorhandler(HTTPException)
    def http_error(error):
        codes = {
            400: "VALIDATION_ERROR",
            401: "UNAUTHORIZED",
            403: "FORBIDDEN",
            404: "NOT_FOUND",
            405: "METHOD_NOT_ALLOWED",
        }
        code = codes.get(error.code, "HTTP_ERROR")
        return jsonify({"code": code, "message": error.description}), error.code

    @app.errorhandler(500)
    def internal_error(_error):
        db.session.rollback()
        return jsonify({"code": "INTERNAL_ERROR", "message": "An internal error occurred."}), 500

    return app
