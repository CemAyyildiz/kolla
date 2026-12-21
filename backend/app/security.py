from datetime import timedelta

import bcrypt
import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from . import clock
from .config import get_settings
from .db import get_db
from .models import Role, User

ALGORITHM = "HS256"
_bearer = HTTPBearer(auto_error=False)


def hash_password(password: str) -> str:
    return bcrypt.hashpw(
        password.encode(), bcrypt.gensalt(rounds=get_settings().bcrypt_rounds)
    ).decode()


def verify_password(password: str, hashed: str | None) -> bool:
    if not hashed:
        return False
    try:
        return bcrypt.checkpw(password.encode(), hashed.encode())
    except ValueError:
        return False


def _encode(claims: dict, ttl: timedelta) -> str:
    issued = clock.now()
    payload = {**claims, "iat": int(issued.timestamp()), "exp": int((issued + ttl).timestamp())}
    return jwt.encode(payload, get_settings().jwt_secret, algorithm=ALGORITHM)


def _decode(token: str, purpose: str) -> dict:
    try:
        # Expiry is checked against our own clock so tests can move time.
        claims = jwt.decode(
            token,
            get_settings().jwt_secret,
            algorithms=[ALGORITHM],
            options={"verify_exp": False, "verify_iat": False, "require": ["exp"]},
        )
    except jwt.PyJWTError as exc:
        raise ValueError("invalid token") from exc
    if claims.get("purpose") != purpose or claims["exp"] < int(clock.now().timestamp()):
        raise ValueError("invalid token")
    return claims


def create_access_token(user: User) -> str:
    ttl = timedelta(minutes=get_settings().jwt_ttl_minutes)
    return _encode({"sub": str(user.id), "role": user.role, "purpose": "access"}, ttl)


def create_task_token(incident_id: int, teacher_id: int) -> str:
    return _encode({"inc": incident_id, "tch": teacher_id, "purpose": "task"}, timedelta(hours=12))


def read_task_token(token: str) -> tuple[int, int]:
    claims = _decode(token, "task")
    return int(claims["inc"]), int(claims["tch"])


def user_from_token(db: Session, token: str) -> User:
    claims = _decode(token, "access")
    user = db.get(User, int(claims["sub"]))
    if user is None or user.role == Role.DUTY_TEACHER:
        raise ValueError("unknown user")
    return user


def current_user(
    creds: HTTPAuthorizationCredentials | None = Depends(_bearer),
    db: Session = Depends(get_db),
) -> User:
    if creds is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Giriş gerekli")
    try:
        return user_from_token(db, creds.credentials)
    except ValueError:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Oturum geçersiz") from None


def require_roles(*roles: Role):
    allowed = {str(r) for r in roles}

    def dependency(user: User = Depends(current_user)) -> User:
        if user.role not in allowed:
            raise HTTPException(status.HTTP_403_FORBIDDEN, "Bu işlem için yetkiniz yok")
        return user

    return dependency


def not_in_public_demo() -> None:
    """Refuse a change that one visitor of the public demo could use to spoil it for others."""
    if get_settings().public_demo:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Herkese açık demoda bu işlem kapalı")
