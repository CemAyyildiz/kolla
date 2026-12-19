from sqlalchemy import select

from app.models import Severity, User
from app.services import incidents


def test_manager_adds_a_staff_member_who_can_log_in(client, login, db):
    body = {
        "username": "guvenlik2",
        "full_name": "Ali Yılmaz",
        "role": "security",
        "phone": "0532 123 45 67",
        "password": "yeni-parola-123",
    }
    created = client.post("/api/management/staff", json=body, headers=login("mudur"))
    assert created.status_code == 200
    assert created.json()["phone"] == "+905321234567"
    assert db.scalar(select(User).where(User.username == "guvenlik2")) is not None
    token = client.post(
        "/api/auth/login", json={"username": "guvenlik2", "password": "yeni-parola-123"}
    )
    assert token.status_code == 200
    again = client.post("/api/management/staff", json=body, headers=login("mudur"))
    assert again.status_code == 409


def test_bad_input_and_non_managers_are_refused(client, login):
    ok = {"username": "x1", "full_name": "X", "role": "security"}
    headers = login("mudur")
    bad_role = client.post(
        "/api/management/staff", json={**ok, "role": "district"}, headers=headers
    )
    assert bad_role.status_code == 422
    bad_phone = client.post("/api/management/staff", json={**ok, "phone": "12"}, headers=headers)
    assert bad_phone.status_code == 422
    assert (
        client.post("/api/management/staff", json=ok, headers=login("guvenlik")).status_code == 403
    )


def test_manager_deletes_a_staff_member_without_incident_history(client, login, db):
    headers = login("mudur")
    new = client.post(
        "/api/management/staff",
        json={"username": "silinecek", "full_name": "Silinecek Kişi", "role": "duty_teacher"},
        headers=headers,
    ).json()
    assert client.delete(f"/api/management/staff/{new['id']}", headers=headers).status_code == 200
    assert db.get(User, new["id"]) is None
    assert client.delete(f"/api/management/staff/{new['id']}", headers=headers).status_code == 404


def test_staff_with_incident_history_or_self_cannot_be_deleted(client, login, db, camera, user):
    inc = incidents.create_incident(db, camera=camera("Koridor"), severity=Severity.MEDIUM)
    inc.claimed_by_id = user("guvenlik").id
    db.commit()
    headers = login("mudur")
    assert (
        client.delete(f"/api/management/staff/{user('guvenlik').id}", headers=headers).status_code
        == 409
    )
    assert (
        client.delete(f"/api/management/staff/{user('mudur').id}", headers=headers).status_code
        == 409
    )


def test_duty_teacher_gets_no_password(client, login):
    body = {
        "username": "ogr3",
        "full_name": "Öğretmen",
        "role": "duty_teacher",
        "password": "parola-12345",
    }
    assert (
        client.post("/api/management/staff", json=body, headers=login("mudur")).status_code == 422
    )
