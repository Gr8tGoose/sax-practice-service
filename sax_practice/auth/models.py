"""Accounts for the practice log."""

from werkzeug.security import check_password_hash

from ..extensions import db


class User(db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False, default="user", server_default="user")
    created_at = db.Column(
        db.DateTime, nullable=False, server_default=db.func.current_timestamp()
    )
    practice_sessions = db.relationship("PracticeSession", back_populates="user")

    def check_password(self, candidate):
        """Verify a login candidate against the stored one-way hash."""
        return check_password_hash(self.password_hash, candidate)
