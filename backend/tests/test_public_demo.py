import pytest

from app.config import get_settings


@pytest.fixture
def public_demo(monkeypatch):
    monkeypatch.setattr(get_settings(), "public_demo", True)


def test_password_is_published_only_in_the_public_demo(client, monkeypatch):
    assert client.get("/api/settings/public").json()["demo_password"] is None
    monkeypatch.setattr(get_settings(), "public_demo", True)
    assert client.get("/api/settings/public").json()["demo_password"] == "test-password"


def test_public_demo_refuses_changes_that_spoil_it_for_others(client, login, user, public_demo):
    headers = login("mudur")
    target = user("guvenlik").id
    refused = [
        client.post(
            "/api/auth/password",
            json={"current_password": "test-password", "new_password": "baska-parola-2026"},
            headers=headers,
        ),
        client.post(
            "/api/management/staff",
            json={"username": "yeni1", "full_name": "Yeni", "role": "security"},
            headers=headers,
        ),
        client.delete(f"/api/management/staff/{target}", headers=headers),
        client.put(
            f"/api/management/staff/{target}/on-site", json={"on_site": False}, headers=headers
        ),
        client.put(f"/api/management/staff/{target}/phone", json={"phone": ""}, headers=headers),
        client.put("/api/management/duty-shifts", json={"shifts": []}, headers=headers),
    ]
    assert [r.status_code for r in refused] == [403] * len(refused)
    assert "demoda" in refused[0].json()["detail"]
    # The demo password still works for the next visitor.
    assert login("mudur")


def test_public_demo_keeps_reading_and_incident_work_open(client, login, public_demo):
    headers = login("mudur")
    assert client.get("/api/management/staff", headers=headers).status_code == 200
    assert client.get("/api/auth/me", headers=headers).status_code == 200
