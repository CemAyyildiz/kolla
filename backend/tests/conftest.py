import json
import os
import tempfile
from datetime import datetime

os.environ.update(
    DATABASE_URL=os.environ.get("TEST_DATABASE_URL", "sqlite:///:memory:"),
    SEED_PASSWORD="test-password",
    EVIDENCE_DIR=tempfile.mkdtemp(prefix="nobetci-evidence-"),
    LLM_BASE_URL="",
    LLM_MODEL="",
    EMERGENCY_WEBHOOK_URL="",
    TELEGRAM_BOT_TOKEN="",
    ENVIRONMENT="test",
    BCRYPT_ROUNDS="4",
    JWT_SECRET="test-secret-test-secret-test-secret-1234",
    WEBHOOK_SECRET="hook-secret-hook-secret-hook-1234",
)

import cv2  # noqa: E402
import numpy as np  # noqa: E402
import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import select  # noqa: E402

from app import clock, runtime  # noqa: E402
from app import db as database  # noqa: E402
from app.api import auth as auth_api  # noqa: E402
from app.bus import bus  # noqa: E402
from app.llm.client import LLMError  # noqa: E402
from app.main import app  # noqa: E402
from app.models import Camera, User  # noqa: E402
from app.seed import seed  # noqa: E402
from app.services import notify  # noqa: E402

T0 = datetime(2026, 12, 21, 8, 0, 0)  # Monday 11:00 in Istanbul


class ScriptedLLM:
    """Test double that replays a fixed list of assistant messages. Lives only in tests."""

    configured = True

    def __init__(self, *replies):
        self.replies = list(replies)
        self.calls = []

    def chat(self, messages, tools=None):
        self.calls.append((messages, tools))
        if not self.replies:
            raise LLMError("script exhausted")
        reply = self.replies.pop(0)
        if isinstance(reply, Exception):
            raise reply
        return reply


def call(name, **args):
    return {
        "content": "",
        "tool_calls": [
            {
                "id": f"c-{name}",
                "type": "function",
                "function": {"name": name, "arguments": json.dumps(args)},
            }
        ],
    }


def say(payload):
    return {"content": payload if isinstance(payload, str) else json.dumps(payload)}


def jpeg(seed_value=0, size=(240, 320)):
    rng = np.random.default_rng(seed_value)
    image = rng.integers(0, 255, (*size, 3), dtype=np.uint8)
    return cv2.imencode(".jpg", image)[1].tobytes()


@pytest.fixture(autouse=True)
def fresh_state():
    database.Base.metadata.drop_all(database.engine)
    database.Base.metadata.create_all(database.engine)
    with database.SessionLocal() as session:
        seed(session)
    clock.set_now(T0)
    bus.history.clear()
    bus.keep_history = True
    auth_api._failures.clear()
    notify.forget_all()
    runtime.reset_pipeline()
    yield
    clock.set_now(None)


@pytest.fixture
def db():
    with database.SessionLocal() as session:
        yield session


@pytest.fixture
def client():
    return TestClient(app)


@pytest.fixture
def login(client):
    def _login(username):
        response = client.post(
            "/api/auth/login", json={"username": username, "password": "test-password"}
        )
        assert response.status_code == 200, response.text
        return {"Authorization": f"Bearer {response.json()['access_token']}"}

    return _login


@pytest.fixture
def user(db):
    return lambda username: db.scalar(select(User).where(User.username == username))


@pytest.fixture
def camera(db):
    return lambda name: db.scalar(select(Camera).where(Camera.name == f"{name} kamerası"))
