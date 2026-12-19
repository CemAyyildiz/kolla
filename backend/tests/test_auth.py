from datetime import timedelta

from app import clock

from .conftest import T0


def test_health(client):
    assert client.get("/api/health").json() == {"status": "ok"}


def test_login_returns_token_and_role(client):
    response = client.post(
        "/api/auth/login", json={"username": "guvenlik", "password": "test-password"}
    )
    assert response.status_code == 200
    assert response.json()["user"]["role"] == "security"


def test_wrong_password_is_rejected(client):
    response = client.post("/api/auth/login", json={"username": "mudur", "password": "nope"})
    assert response.status_code == 401


def test_duty_teacher_cannot_log_in(client):
    response = client.post(
        "/api/auth/login", json={"username": "ogretmen1", "password": "test-password"}
    )
    assert response.status_code == 401


def test_missing_and_expired_tokens_are_rejected(client, login):
    assert client.get("/api/auth/me").status_code == 401
    headers = login("mudur")
    assert client.get("/api/auth/me", headers=headers).status_code == 200
    clock.set_now(T0 + timedelta(days=2))
    assert client.get("/api/auth/me", headers=headers).status_code == 401


def test_tampered_token_is_rejected(client, login):
    headers = login("mudur")
    headers["Authorization"] += "x"
    assert client.get("/api/auth/me", headers=headers).status_code == 401


def test_roles_cannot_reach_each_others_screens(client, login):
    assert client.get("/api/district/report", headers=login("mudur")).status_code == 403
    assert client.get("/api/counselor/case-files", headers=login("guvenlik")).status_code == 403
    assert client.get("/api/management/staff", headers=login("rehber")).status_code == 403
    assert client.get("/api/cameras", headers=login("ilce")).status_code == 403
    assert client.get("/api/incidents", headers=login("ilce")).status_code == 403


def test_repeated_failures_are_throttled(client):
    for _ in range(8):
        client.post("/api/auth/login", json={"username": "mudur", "password": "bad"})
    response = client.post(
        "/api/auth/login", json={"username": "mudur", "password": "test-password"}
    )
    assert response.status_code == 429
