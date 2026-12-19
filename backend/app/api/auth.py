import time
from collections import defaultdict, deque

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import runtime
from ..config import get_settings
from ..db import get_db
from ..models import Role, User
from ..security import create_access_token, current_user, verify_password
from ..serializers import user_out
from ..services import notify

router = APIRouter()
MAX_FAILURES, WINDOW_S = 8, 60
_failures: dict[str, deque] = defaultdict(deque)


class LoginBody(BaseModel):
    username: str = Field(min_length=1, max_length=64)
    password: str = Field(min_length=1, max_length=128)


def _throttle(key: str) -> deque:
    attempts = _failures[key]
    cutoff = time.monotonic() - WINDOW_S
    while attempts and attempts[0] < cutoff:
        attempts.popleft()
    if len(attempts) >= MAX_FAILURES:
        raise HTTPException(429, "Çok fazla hatalı deneme. Bir dakika sonra tekrar deneyin.")
    return attempts


@router.post("/auth/login")
def login(body: LoginBody, request: Request, db: Session = Depends(get_db)) -> dict:
    client = request.client.host if request.client else "?"
    attempts = _throttle(f"{client}:{body.username.lower()}")
    user = db.scalar(select(User).where(User.username == body.username.strip().lower()))
    if (
        user is None
        or user.role == Role.DUTY_TEACHER
        or not verify_password(body.password, user.password_hash)
    ):
        attempts.append(time.monotonic())
        raise HTTPException(401, "Kullanıcı adı veya parola hatalı")
    attempts.clear()
    return {"access_token": create_access_token(user), "user": user_out(user)}


@router.get("/auth/me")
def me(user: User = Depends(current_user)) -> dict:
    return user_out(user)


@router.get("/settings/public")
def public_settings() -> dict:
    s = get_settings()
    return {
        "school_name": s.school_name,
        "timers": {
            "critical_claim_s": s.critical_claim_s,
            "duty_claim_s": s.duty_claim_s,
            "vp_claim_s": s.vp_claim_s,
            "principal_claim_s": s.principal_claim_s,
        },
        "llm_configured": runtime.llm.configured,
        "whatsapp_configured": notify.configured(),
        "screen_replay_demo": s.screen_replay_demo,
        "detector": runtime.get_pipeline().detector_name,
    }


@router.get("/health")
def health() -> dict:
    return {"status": "ok"}
