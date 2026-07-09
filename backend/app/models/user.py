"""
RelationalDatabase: User table
Corresponds to `User` and `UserAuthentication` in the UML Class Diagram.
"""
from datetime import datetime, timezone
from werkzeug.security import generate_password_hash, check_password_hash
from app import db


class User(db.Model):
    __tablename__ = "users"

    user_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    push_token = db.Column(db.String(255), nullable=True)  # for push notification service
    notify_email = db.Column(db.Boolean, default=True)
    notify_push = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    watchlist_items = db.relationship(
        "WatchlistItem", backref="user", lazy=True, cascade="all, delete-orphan"
    )

    # --- UserAuthentication behavior ---
    def set_password(self, raw_password: str) -> None:
        self.password_hash = generate_password_hash(raw_password)

    def check_password(self, raw_password: str) -> bool:
        return check_password_hash(self.password_hash, raw_password)

    def to_dict(self) -> dict:
        return {
            "user_id": self.user_id,
            "name": self.name,
            "email": self.email,
            "notify_email": self.notify_email,
            "notify_push": self.notify_push,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }

    def __repr__(self):
        return f"<User {self.email}>"
