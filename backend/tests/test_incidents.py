from datetime import timedelta

import pytest
from sqlalchemy import select

from app import clock
from app.models import Severity, Status, Violation
from app.services import incidents

from .conftest import T0, jpeg


def make(db, camera, severity, place="Koridor"):
    return incidents.create_incident(
        db,
        camera=camera(place),
        severity=severity,
        threat_type="test",
        summary="s",
        evidence_jpeg=jpeg(),
    )


def advance(db, seconds):
    clock.set_now(clock.now() + timedelta(seconds=seconds))
    incidents.escalate_overdue(db)


def test_critical_goes_to_security_with_30s_deadline(db, camera):
    inc = make(db, camera, Severity.CRITICAL)
    assert inc.escalation_level == "security"
    assert inc.deadline_at == T0 + timedelta(seconds=30)
    assert inc.evidence_path


def test_medium_goes_to_duty_teacher_of_that_location(db, camera):
    inc = make(db, camera, Severity.MEDIUM, "Bahçe")
    assert inc.escalation_level == "duty_teacher"
    assert inc.assigned_to.full_name == "Elif Çelik"
    assert inc.deadline_at == T0 + timedelta(seconds=180)


def test_medium_without_duty_teacher_starts_at_vice_principal(db, camera, user):
    user("ogretmen1").on_site = False
    db.commit()
    inc = make(db, camera, Severity.MEDIUM)
    assert inc.escalation_level == "vice_principal"
    assert inc.assigned_to is None


def test_critical_without_security_guard_starts_at_vice_principal(db, camera, user):
    user("guvenlik").on_site = False
    db.commit()
    assert make(db, camera, Severity.CRITICAL).escalation_level == "vice_principal"


def test_suppressed_and_low_store_no_frame_and_start_no_clock(db, camera):
    for severity in (Severity.SUPPRESSED, Severity.LOW):
        inc = make(db, camera, severity)
        assert inc.status == Status.CLOSED
        assert inc.evidence_path is None
        assert inc.deadline_at is None


def fight_goes_on(db, inc, seconds):
    """Advance the clock while the camera keeps seeing the fight."""
    while seconds > 0:
        step = min(seconds, 30)
        incidents.note_still_ongoing(db, inc, "kavga sürüyor")
        advance(db, step)
        seconds -= step
    db.refresh(inc)


def test_medium_incident_settles_by_itself_once_the_fight_is_no_longer_seen(db, camera):
    inc = make(db, camera, Severity.MEDIUM)
    advance(db, 74)
    db.refresh(inc)
    assert inc.status == Status.OPEN
    advance(db, 1)
    db.refresh(inc)
    assert inc.status == Status.RESOLVED and inc.deadline_at is None
    assert inc.events[-1].kind == "settled" and inc.events[-1].actor == "kamera"
    advance(db, 600)
    assert db.scalars(select(Violation)).all() == [], "nobody is blamed for a fight that ended"


def test_seen_incident_also_settles_without_a_resolve_tap(db, camera, user):
    inc = make(db, camera, Severity.MEDIUM)
    incidents.claim(db, inc, user("ogretmen1"))
    advance(db, 75)
    db.refresh(inc)
    assert inc.status == Status.RESOLVED and inc.claimed_by.full_name == "Murat Kaya"


def test_critical_incident_never_settles_by_itself(db, camera, user):
    inc = make(db, camera, Severity.CRITICAL)
    incidents.claim(db, inc, user("guvenlik"))
    advance(db, 3600)
    db.refresh(inc)
    assert inc.status == Status.CLAIMED


def test_medium_chain_runs_to_district_and_records_each_missed_step(db, camera):
    inc = make(db, camera, Severity.MEDIUM)
    fight_goes_on(db, inc, 179)
    assert inc.escalation_level == "duty_teacher"
    fight_goes_on(db, inc, 1)
    assert inc.escalation_level == "vice_principal"
    fight_goes_on(db, inc, 120)
    assert inc.escalation_level == "principal"
    fight_goes_on(db, inc, 120)
    assert inc.status == Status.UNANSWERED
    assert inc.escalation_level == "district"
    rows = db.scalars(select(Violation).order_by(Violation.id)).all()
    assert [(v.level, v.person, v.deadline_s) for v in rows] == [
        ("duty_teacher", "Murat Kaya", 180),
        ("vice_principal", "Zeynep Arslan", 120),
        ("principal", "Ayşe Demir", 120),
    ]


def test_chain_skips_principal_who_is_off_site(db, camera, user):
    user("mudur").on_site = False
    db.commit()
    inc = make(db, camera, Severity.MEDIUM)
    fight_goes_on(db, inc, 300)
    assert inc.status == Status.UNANSWERED


def test_chain_reaches_district_even_with_nobody_on_site(db, camera, user):
    for name in ("guvenlik", "mudury", "mudury2", "mudur"):
        user(name).on_site = False
    db.commit()
    inc = make(db, camera, Severity.CRITICAL)
    assert inc.status == Status.UNANSWERED or inc.escalation_level == "district"


def test_unclaimed_critical_realarms_after_30s(db, camera):
    inc = make(db, camera, Severity.CRITICAL)
    advance(db, 30)
    db.refresh(inc)
    assert inc.escalation_level == "vice_principal"
    assert "realarm" in [e.kind for e in inc.events]


def test_claim_stops_the_clock_and_cannot_be_repeated(db, camera, user):
    inc = make(db, camera, Severity.CRITICAL)
    incidents.claim(db, inc, user("guvenlik"))
    advance(db, 600)
    db.refresh(inc)
    assert inc.status == Status.CLAIMED
    assert db.scalar(select(Violation.id)) is None
    with pytest.raises(incidents.Conflict):
        incidents.claim(db, inc, user("mudur"))


def test_112_call_is_recorded_once(db, camera, user):
    inc = make(db, camera, Severity.CRITICAL)
    incidents.call_emergency(db, inc, user("guvenlik"))
    with pytest.raises(incidents.Conflict):
        incidents.call_emergency(db, inc, user("mudur"))
    db.refresh(inc)
    assert inc.emergency_called_by.full_name == "Kemal Aksoy"


def test_112_cannot_be_called_for_a_medium_incident(db, camera, user):
    with pytest.raises(incidents.Conflict):
        incidents.call_emergency(db, make(db, camera, Severity.MEDIUM), user("mudur"))


def test_second_112_call_over_http_returns_409(client, login, db, camera):
    inc = make(db, camera, Severity.CRITICAL)
    first = client.post(f"/api/incidents/{inc.id}/call-112", headers=login("guvenlik"))
    second = client.post(f"/api/incidents/{inc.id}/call-112", headers=login("mudury"))
    assert (first.status_code, second.status_code) == (200, 409)
    assert first.json()["emergency_called_by"]["full_name"] == "Kemal Aksoy"


def test_evidence_is_limited_to_responders(client, login, db, camera):
    inc = make(db, camera, Severity.CRITICAL)
    url = f"/api/incidents/{inc.id}/evidence"
    assert client.get(url, headers=login("guvenlik")).headers["content-type"] == "image/jpeg"
    assert client.get(url, headers=login("rehber")).status_code == 403
    assert client.get(url, headers=login("ilce")).status_code == 403
    assert client.get(url).status_code == 401


def test_counselor_sees_only_finished_incidents_without_frames(client, login, db, camera, user):
    open_inc = make(db, camera, Severity.MEDIUM)
    done = make(db, camera, Severity.MEDIUM)
    incidents.resolve(db, done, user("mudury"))
    rows = client.get("/api/incidents", headers=login("rehber")).json()
    assert [r["id"] for r in rows] == [done.id]
    assert rows[0]["has_evidence"] is False
    assert open_inc.id not in [r["id"] for r in rows]


def test_only_management_can_close(client, login, db, camera):
    inc = make(db, camera, Severity.MEDIUM)
    assert (
        client.post(f"/api/incidents/{inc.id}/close", headers=login("guvenlik")).status_code == 403
    )
    assert client.post(f"/api/incidents/{inc.id}/close", headers=login("mudur")).status_code == 200


def test_district_report_has_numbers_but_no_image_fields(client, login, db, camera):
    inc = make(db, camera, Severity.MEDIUM)
    fight_goes_on(db, inc, 180)
    body = client.get("/api/district/report", headers=login("ilce")).text
    assert '"violations"' in body and "Murat Kaya" in body
    assert "evidence" not in body and ".jpg" not in body
    assert inc.id
