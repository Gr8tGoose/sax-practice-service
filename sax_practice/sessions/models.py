"""Persisted saxophone practice sessions."""

from ..extensions import db


class PracticeSession(db.Model):
    __tablename__ = "practice_sessions"
    __table_args__ = (
        db.CheckConstraint("minutes >= 0", name="ck_practice_minutes_nonnegative"),
    )

    id = db.Column(db.Integer, primary_key=True)
    practice_date = db.Column(db.Date, nullable=False)
    minutes = db.Column(db.Integer, nullable=False)
    focus = db.Column(db.Text, nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    user = db.relationship("User", back_populates="practice_sessions")
