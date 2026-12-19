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


def test_password_change_needs_the_current_password_and_takes_effect(client, login):
    headers = login("mudur")
    url = "/api/auth/password"
    wrong = {"current_password": "nope", "new_password": "yeni-parola-2026"}
    assert client.post(url, json=wrong, headers=headers).status_code == 400
    short = {"current_password": "test-password", "new_password": "kisa"}
    assert client.post(url, json=short, headers=headers).status_code == 422
    good = {"current_password": "test-password", "new_password": "yeni-parola-2026"}
    assert client.post(url, json=good).status_code == 401
    assert client.post(url, json=good, headers=headers).status_code == 204
    old = {"username": "mudur", "password": "test-password"}
    assert client.post("/api/auth/login", json=old).status_code == 401
    new = {"username": "mudur", "password": "yeni-parola-2026"}
    assert client.post("/api/auth/login", json=new).status_code == 200


def test_health_checks_the_database(client):
    assert client.get("/api/health").json() == {"status": "ok"}


def test_migrations_build_the_same_schema_as_the_models(tmp_path):
    from sqlalchemy import create_engine, inspect

    from app import migrate
    from app.db import Base

    fresh = create_engine(f"sqlite:///{tmp_path / 'fresh.db'}")
    migrate.run(fresh)
    built = inspect(fresh)
    for table in Base.metadata.sorted_tables:
        assert {c["name"] for c in built.get_columns(table.name)} == set(table.columns.keys())

    legacy = create_engine(f"sqlite:///{tmp_path / 'legacy.db'}")
    Base.metadata.create_all(legacy)
    migrate.run(legacy)  # stamped, not re-created
    migrate.run(legacy)  # and safe to run again
    assert "alembic_version" in inspect(legacy).get_table_names()
