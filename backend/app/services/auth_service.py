"""
UserAuthentication service — UML Class Diagram:
    +validateToken(String token) : Boolean
    +login(String email, String pass)
"""
from flask_jwt_extended import create_access_token, decode_token
from app import db
from app.models.user import User


class AuthError(Exception):
    pass


class AuthService:
    @staticmethod
    def register(name: str, email: str, password: str) -> User:
        if User.query.filter_by(email=email).first():
            raise AuthError("A user with this email already exists.")
        if not name or not email or not password:
            raise AuthError("Name, email and password are required.")
        if len(password) < 6:
            raise AuthError("Password must be at least 6 characters.")

        user = User(name=name, email=email)
        user.set_password(password)
        db.session.add(user)
        db.session.commit()
        return user

    @staticmethod
    def login(email: str, password: str) -> tuple[User, str]:
        user = User.query.filter_by(email=email).first()
        if not user or not user.check_password(password):
            raise AuthError("Invalid email or password.")

        token = create_access_token(identity=str(user.user_id))
        return user, token

    @staticmethod
    def validate_token(token: str) -> bool:
        try:
            decode_token(token)
            return True
        except Exception:
            return False
