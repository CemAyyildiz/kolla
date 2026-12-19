import threading

import pytest
from sqlalchemy import select
from starlette.websockets import WebSocketDisconnect

from app import runtime
from app.agents import pattern
from app.bus import bus
from app.models import (
    CaseFile,
    EmergencyPackage,
    Incident,
    Observation,
    PatternThreshold,
    Severity,
    User,
)
from app.security import create_task_token
from app.services import emergency, incidents

from .conftest import T0, ScriptedLLM, call, jpeg

SECRET = {"X-Webhook-Secret": "hook-secret-hook-secret-hook-1234"}


def make(db, camera, severity, place="Koridor"):
    return incidents.create_incident(
        db,
        camera=camera(place),
        severity=severity,
        threat_type="İtişme",
        summary="s",
        evidence_jpeg=jpeg(),
    )


# --- 112 simulation console ---------------------------------------------------------------


def test_package_reaches_console_only_through_authenticated_webhook(client, login, db, camera):
    inc = make(db, camera, Severity.CRITICAL)
    pkg = emergency.build_package(db, inc)
    staff = login("guvenlik")
    assert client.get("/api/sim112/packages").status_code == 401, "console needs a login"
    assert client.get("/api/sim112/packages", headers=login("ilce")).status_code == 403
    assert client.get("/api/sim112/packages", headers=staff).json() == []
    body = {"package_id": pkg.id}
    assert client.post("/api/sim112/packages", json=body).status_code == 401
    wrong = {"X-Webhook-Secret": "guess"}
    assert client.post("/api/sim112/packages", json=body, headers=wrong).status_code == 401
    assert client.post("/api/sim112/packages", json=body, headers=SECRET).status_code == 201
    listed = client.get("/api/sim112/packages", headers=staff).json()
    assert len(listed) == 1 and listed[0]["simulation"] is True
    assert set(listed[0]["payload"]) >= {
        "school_name",
        "address",
        "location",
        "threat_type",
        "people_count",
        "injury",
        "time",
        "contact_name",
        "contact_phone",
        "updates",
    }


def test_package_frame_needs_its_key(client, db, camera):
    pkg = emergency.build_package(db, make(db, camera, Severity.CRITICAL))
    base = f"/api/sim112/packages/{pkg.id}/evidence"
    assert client.get(base).status_code == 404
    assert client.get(f"{base}?key=wrong").status_code == 404
    assert client.get(f"{base}?key={pkg.evidence_key}").headers["content-type"] == "image/jpeg"


def test_package_is_refused_for_non_critical_incident(db, camera):
    with pytest.raises(ValueError):
        emergency.build_package(db, make(db, camera, Severity.MEDIUM))


def test_console_shows_who_called_112(client, login, db, camera):
    inc = make(db, camera, Severity.CRITICAL)
    emergency.dispatch(db, emergency.build_package(db, inc))
    client.post(f"/api/incidents/{inc.id}/call-112", headers=login("mudury"))
    listed = client.get("/api/sim112/packages", headers=login("mudury")).json()
    assert listed[0]["called_by"]["full_name"] == "Zeynep Arslan"


# --- duty teacher task link ---------------------------------------------------------------


def test_duty_teacher_claims_and_resolves_through_task_link(client, db, camera):
    inc = make(db, camera, Severity.MEDIUM)
    token = create_task_token(inc.id, inc.assigned_to_id)
    view = client.get(f"/api/task/{token}").json()
    assert (view["teacher_name"], view["can_claim"], view["can_resolve"]) == (
        "Murat Kaya",
        True,
        False,
    )
    assert client.get(f"/api/task/{token}/evidence").headers["content-type"] == "image/jpeg"
    claimed = client.post(f"/api/task/{token}/claim").json()
    assert (claimed["can_claim"], claimed["can_resolve"]) == (False, True)
    assert client.post(f"/api/task/{token}/claim").status_code == 409
    assert client.post(f"/api/task/{token}/resolve").json()["incident"]["status"] == "resolved"


def test_forged_or_stale_task_links_are_rejected(client, db, camera, login):
    inc = make(db, camera, Severity.MEDIUM)
    assert client.get("/api/task/not-a-token").status_code == 404
    access = login("mudur")["Authorization"].split()[1]
    assert client.get(f"/api/task/{access}").status_code == 404, "login tokens are not task links"
    token = create_task_token(inc.id, inc.assigned_to_id)
    from datetime import timedelta

    from app import clock

    clock.set_now(T0 + timedelta(hours=13))
    assert client.get(f"/api/task/{token}").status_code == 404


def test_task_link_cannot_claim_after_escalation(client, db, camera):
    from datetime import timedelta

    from app import clock

    inc = make(db, camera, Severity.MEDIUM)
    token = create_task_token(inc.id, inc.assigned_to_id)
    clock.set_now(T0 + timedelta(seconds=181))
    incidents.escalate_overdue(db)
    assert client.post(f"/api/task/{token}/claim").status_code == 409


def test_management_sees_task_link_but_security_does_not(client, login, db, camera):
    inc = make(db, camera, Severity.MEDIUM)
    as_vp = client.get(f"/api/incidents/{inc.id}", headers=login("mudury")).json()
    as_guard = client.get(f"/api/incidents/{inc.id}", headers=login("guvenlik")).json()
    assert "/gorev/" in as_vp["task_url"] and as_guard["task_url"] is None
    assert [e["kind"] for e in as_vp["events"]][:2] == ["created", "routed"]


# --- live events --------------------------------------------------------------------------


def test_websocket_rejects_bad_token_and_anonymous_console(client, login, db, camera):
    for token in ("garbage", "public-112"):
        with (
            pytest.raises(WebSocketDisconnect),
            client.websocket_connect(f"/api/ws?token={token}"),
        ):
            pass
    guard = login("guvenlik")["Authorization"].split()[1]
    with client.websocket_connect(f"/api/ws?token={guard}") as as_guard:
        inc = make(db, camera, Severity.CRITICAL)
        assert as_guard.receive_json()["type"] == "incident.created"
        emergency.dispatch(db, emergency.build_package(db, inc))
        assert as_guard.receive_json()["type"] == "emergency.package"


def test_counselor_socket_gets_no_incident_events(client, login, db, camera):
    token = login("rehber")["Authorization"].split()[1]
    with client.websocket_connect(f"/api/ws?token={token}") as socket:
        make(db, camera, Severity.CRITICAL)
        bus.publish("casefile.updated", {"id": 1}, roles={"counselor"})
        assert socket.receive_json()["type"] == "casefile.updated"


# --- management ---------------------------------------------------------------------------


def test_duty_roster_validation_and_replace(client, login, user, db):
    headers = login("mudury")
    locations = client.get("/api/management/locations", headers=headers).json()
    teacher, guard = user("ogretmen2"), user("guvenlik")
    shift = {
        "teacher_id": teacher.id,
        "location_id": locations[0]["id"],
        "weekday": 0,
        "start": "09:00",
        "end": "12:00",
    }

    def put(shifts):
        return client.put(
            "/api/management/duty-shifts",
            json={"shifts": shifts},  # noqa: E731
            headers=headers,
        )

    assert put([{**shift, "teacher_id": guard.id}]).status_code == 422
    assert put([{**shift, "start": "12:00", "end": "09:00"}]).status_code == 422
    assert put([{**shift, "location_id": 9999}]).status_code == 422
    assert put([{**shift, "weekday": 9}]).status_code == 422
    saved = put([shift]).json()
    assert [(s["teacher"]["full_name"], s["start"], s["end"]) for s in saved] == [
        ("Elif Çelik", "09:00", "12:00")
    ]


def test_marking_security_off_site_reroutes_next_critical(client, login, user, db, camera):
    response = client.put(
        f"/api/management/staff/{user('guvenlik').id}/on-site",
        json={"on_site": False},
        headers=login("mudur"),
    )
    assert response.json()["on_site"] is False
    assert make(db, camera, Severity.CRITICAL).escalation_level == "vice_principal"


def test_weekly_report_counts_and_llm_outage(client, login, db, camera, user):
    inc = make(db, camera, Severity.MEDIUM)
    incidents.claim(db, inc, user("mudury"))
    make(db, camera, Severity.SUPPRESSED)
    headers = login("mudur")
    report = client.get("/api/management/weekly-report", headers=headers).json()
    assert report["total"] == 2 and report["by_severity"]["medium"] == 1
    assert report["claimed_in_time_pct"] == 100 and report["violations"] == 0
    assert client.post("/api/management/weekly-report", headers=headers).status_code == 503
    cells = client.get("/api/management/heatmap", headers=headers).json()["cells"]
    assert cells == [{"location": "Koridor", "hour": 11, "count": 1}]


def test_oversight_agent_writes_report_from_tools(client, login, db, camera, monkeypatch):
    make(db, camera, Severity.MEDIUM)
    llm = ScriptedLLM(
        call("get_response_stats"),
        call("get_violations"),
        call("build_report", text="Bu hafta 1 orta seviye olay oldu."),
    )
    monkeypatch.setattr(runtime, "llm", llm)
    body = client.post("/api/management/weekly-report", headers=login("mudur")).json()
    assert body["text"] == "Bu hafta 1 orta seviye olay oldu."
    stats = [m for m in llm.calls[1][0] if m["role"] == "tool"][0]["content"]
    assert '"total": 1' in stats


# --- pattern agent and counselor ----------------------------------------------------------


def sightings(db, camera, n, place="Bahçe"):
    for _ in range(n):
        db.add(
            Observation(
                location_id=camera(place).location_id,
                time_slot="11:00-12:00",
                kind="Çevreleme",
                description="Bir öğrenci çevrelenmiş.",
                at=T0,
            )
        )
    db.commit()


def opener(location_id):
    return ScriptedLLM(
        call("get_observations", location_id=location_id, time_slot="11:00-12:00"),
        call(
            "open_case_file",
            location_id=location_id,
            time_slot="11:00-12:00",
            summary="Aynı teneffüste tekrarlayan çevreleme.",
            suggestion="Bu saatte bahçeye ikinci nöbetçi öğretmen.",
        ),
    )


def test_two_sightings_stay_below_threshold_third_opens_a_file(db, camera):
    location_id = camera("Bahçe").location_id
    sightings(db, camera, 2)
    idle = ScriptedLLM()
    pattern.on_observation(db, idle, location_id, T0)
    assert idle.calls == [] and db.scalar(select(CaseFile.id)) is None
    sightings(db, camera, 1)
    pattern.on_observation(db, opener(location_id), location_id, T0)
    case = db.scalar(select(CaseFile))
    assert case.status == "open" and len(case.observations) == 3
    assert "nöbetçi" in case.suggestion


def test_case_file_cannot_be_opened_on_one_sighting(db, camera):
    location_id = camera("Bahçe").location_id
    sightings(db, camera, 1)
    assert pattern.review_cluster(db, opener(location_id), location_id, "11:00-12:00") == []


def test_counselor_verdict_tunes_the_threshold(client, login, db, camera):
    location_id = camera("Bahçe").location_id
    sightings(db, camera, 3)
    pattern.review_cluster(db, opener(location_id), location_id, "11:00-12:00")
    headers = login("rehber")
    case = client.get("/api/counselor/case-files", headers=headers).json()[0]
    url = f"/api/counselor/case-files/{case['id']}/verdict"
    assert client.post(url, json={"verdict": "maybe"}, headers=headers).status_code == 422
    assert (
        client.post(url, json={"verdict": "unfounded"}, headers=headers).json()["status"]
        == "unfounded"
    )
    assert db.scalar(select(PatternThreshold)).threshold == 4
    assert client.post(url, json={"verdict": "valid"}, headers=headers).status_code == 409
    assert client.post(url, json={"verdict": "valid"}, headers=login("mudur")).status_code == 403


def test_scan_opens_files_for_clusters_over_threshold(client, login, db, camera, monkeypatch):
    sightings(db, camera, 3)
    monkeypatch.setattr(runtime, "llm", opener(camera("Bahçe").location_id))
    response = client.post("/api/counselor/scan", headers=login("rehber"))
    assert response.json() == {"case_files_opened": 1}
    report = client.get("/api/counselor/report", headers=login("rehber")).json()
    assert report["text"] == "" and report["clusters"] == []


def test_scan_survives_model_outage(client, login, db, camera):
    sightings(db, camera, 3)
    response = client.post("/api/counselor/scan", headers=login("rehber"))
    assert response.status_code == 200 and response.json() == {"case_files_opened": 0}


def test_concurrent_112_calls_record_exactly_one(db, camera, user):
    from app import db as database

    inc = make(db, camera, Severity.CRITICAL)
    outcomes = []
    # Each caller gets its own session, loaded up front; only the call itself races.
    sessions = [database.SessionLocal() for _ in range(3)]
    callers = [
        (s, s.get(Incident, inc.id), s.scalar(select(User).where(User.username == name)))
        for s, name in zip(sessions, ("guvenlik", "mudury", "mudur"), strict=True)
    ]

    def press(session, incident, caller):
        try:
            incidents.call_emergency(session, incident, caller)
            outcomes.append("ok")
        except incidents.Conflict:
            outcomes.append("conflict")

    threads = [threading.Thread(target=press, args=args) for args in callers]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    for s in sessions:
        s.close()
    assert sorted(outcomes) == ["conflict", "conflict", "ok"]
    assert db.scalar(select(EmergencyPackage.id)) is None
