import httpx
import pytest

from app.config import get_settings
from app.models import Level, Severity
from app.services import incidents, notify

from .conftest import jpeg


@pytest.fixture
def twilio(monkeypatch):
    sent = []

    def handler(request):
        sent.append((str(request.url), dict(httpx.QueryParams(request.read().decode()))))
        return httpx.Response(201, json={"sid": "SM1"})

    s = get_settings()
    monkeypatch.setattr(s, "twilio_account_sid", "AC123")
    monkeypatch.setattr(s, "twilio_auth_token", "token")
    monkeypatch.setattr(s, "twilio_whatsapp_from", "whatsapp:+14155238886")
    monkeypatch.setattr(notify, "_transport", httpx.MockTransport(handler))
    return sent


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("0555 000 00 01", "+905550000001"),
        ("+90 (555) 000-00-01", "+905550000001"),
        ("905550000001", "+905550000001"),
        ("5550000001", "+905550000001"),
        ("00905550000001", "+905550000001"),
        ("0232 000 00 00", None),
        ("12345", None),
        ("", None),
        (None, None),
    ],
)
def test_phone_normalisation(raw, expected):
    assert notify.normalize_phone(raw) == expected


def test_nothing_is_sent_when_twilio_is_not_configured(db, camera, user):
    inc = incidents.create_incident(db, camera=camera("Koridor"), severity=Severity.MEDIUM)
    assert notify.notify_duty_teacher(inc, user("ogretmen1"))["whatsapp"] == "not_configured"


@pytest.fixture(autouse=True)
def phones(db, user):
    for i, name in enumerate(("guvenlik", "mudury", "mudury2", "mudur", "ogretmen1"), start=1):
        user(name).phone = f"0555 000 00 0{i}"
    db.commit()


def test_duty_teacher_gets_location_and_task_link_but_no_image(db, camera, user, twilio):
    inc = incidents.create_incident(
        db,
        camera=camera("Koridor"),
        severity=Severity.MEDIUM,
        threat_type="İtişme",
        summary="İki öğrenci itişiyor",
        evidence_jpeg=jpeg(),
    )
    result = notify.notify_duty_teacher(inc, user("ogretmen1"), wait=True)
    assert result["whatsapp"] == "queued"
    url, form = twilio[0]
    assert url.endswith("/Accounts/AC123/Messages.json")
    assert form["To"] == "whatsapp:+905550000005" and form["From"] == "whatsapp:+14155238886"
    assert "Koridor" in form["Body"] and "/gorev/" in form["Body"]
    assert "MediaUrl" not in form


def test_critical_goes_to_on_site_responders_only(db, camera, user, twilio):
    user("mudur").on_site = False
    user("rehber").phone = "0555 111 11 11"
    db.commit()
    inc = incidents.create_incident(
        db, camera=camera("Koridor"), severity=Severity.CRITICAL, threat_type="Kesici alet"
    )
    result = notify.notify_critical(db, inc, wait=True)["whatsapp"]
    assert set(result) == {"Kemal Aksoy", "Zeynep Arslan", "Emre Şahin"}
    assert len(twilio) == 3 and all("KRİTİK" in form["Body"] for _, form in twilio)


def test_staff_without_a_usable_phone_is_skipped(db, camera, user, twilio):
    user("guvenlik").phone = None
    db.commit()
    inc = incidents.create_incident(db, camera=camera("Koridor"), severity=Severity.CRITICAL)
    assert notify.notify_critical(db, inc, wait=True)["whatsapp"]["Kemal Aksoy"] == "no_phone"


def test_twilio_outage_does_not_raise(db, camera, user, monkeypatch, twilio):
    monkeypatch.setattr(notify, "_transport", httpx.MockTransport(lambda r: httpx.Response(500)))
    inc = incidents.create_incident(db, camera=camera("Koridor"), severity=Severity.MEDIUM)
    assert notify.notify_duty_teacher(inc, user("ogretmen1"), wait=True)["whatsapp"] == "queued"


def test_management_can_set_and_clear_phone_numbers(client, login, user):
    headers = login("mudury")
    url = f"/api/management/staff/{user('ogretmen1').id}/phone"
    assert client.put(url, json={"phone": "0532 123 45 67"}, headers=headers).json()["phone"] == (
        "+905321234567"
    )
    assert client.put(url, json={"phone": "abc"}, headers=headers).status_code == 422
    assert client.put(url, json={"phone": ""}, headers=headers).json()["phone"] is None
    assert (
        client.put(url, json={"phone": "0532 123 45 67"}, headers=login("guvenlik")).status_code
        == 403
    )


def test_meta_cloud_api_is_preferred_and_gets_plain_text(db, camera, user, twilio, monkeypatch):
    sent = []

    def handler(request):
        sent.append((str(request.url), request.headers["authorization"], request.read()))
        return httpx.Response(200, json={"messages": [{"id": "wamid.1"}]})

    s = get_settings()
    monkeypatch.setattr(s, "meta_wa_token", "meta-token")
    monkeypatch.setattr(s, "meta_wa_phone_id", "12345")
    monkeypatch.setattr(notify, "_transport", httpx.MockTransport(handler))
    inc = incidents.create_incident(
        db, camera=camera("Koridor"), severity=Severity.MEDIUM, threat_type="İtişme"
    )
    assert notify.provider() == "meta"
    notify.notify_duty_teacher(inc, user("ogretmen1"), wait=True)
    url, auth, body = sent[0]
    assert url == "https://graph.facebook.com/v25.0/12345/messages" and auth == "Bearer meta-token"
    assert b'"to":"905550000005"' in body.replace(b" ", b"") and b'"type":"text"' in body.replace(
        b" ", b""
    )
    assert twilio == []


def test_meta_rejection_is_logged_not_raised(db, camera, user, monkeypatch, caplog):
    s = get_settings()
    monkeypatch.setattr(s, "meta_wa_token", "t")
    monkeypatch.setattr(s, "meta_wa_phone_id", "1")
    monkeypatch.setattr(
        notify,
        "_transport",
        httpx.MockTransport(
            lambda r: httpx.Response(400, json={"error": {"message": "Re-engagement message"}})
        ),
    )
    inc = incidents.create_incident(db, camera=camera("Koridor"), severity=Severity.MEDIUM)
    assert notify.notify_duty_teacher(inc, user("ogretmen1"), wait=True)["whatsapp"] == "queued"
    assert "Re-engagement" in caplog.text


def test_callmebot_sends_only_to_phones_that_opted_in(db, camera, user, monkeypatch):
    sent = []

    def handler(request):
        sent.append(dict(request.url.params))
        return httpx.Response(200, text="Message queued")

    monkeypatch.setattr(get_settings(), "callmebot_keys", "0555 000 00 05:abc123, bad")
    monkeypatch.setattr(notify, "_transport", httpx.MockTransport(handler))
    inc = incidents.create_incident(
        db, camera=camera("Koridor"), severity=Severity.MEDIUM, threat_type="İtişme"
    )
    assert notify.provider() == "callmebot"
    notify.notify_duty_teacher(inc, user("ogretmen1"), wait=True)
    notify.send_whatsapp(user("mudur"), "x", wait=True)
    assert len(sent) == 1
    assert sent[0]["phone"] == "+905550000005" and sent[0]["apikey"] == "abc123"
    assert "Koridor" in sent[0]["text"]


@pytest.fixture
def callmebot(monkeypatch):
    sent = []
    monkeypatch.setattr(get_settings(), "callmebot_keys", "0555 000 00 01:abc123")
    monkeypatch.setattr(notify, "_RETRY_DELAYS_S", (0, 0))

    def use(handler):
        def record(request):
            sent.append(dict(request.url.params))
            return handler(request)

        monkeypatch.setattr(notify, "_transport", httpx.MockTransport(record))
        return sent

    return use


def test_one_message_per_phone_when_responders_share_a_number(db, camera, user, callmebot):
    for name in ("guvenlik", "mudury", "mudury2", "mudur"):
        user(name).phone = "0555 000 00 01"
    db.commit()
    sent = callmebot(lambda r: httpx.Response(210, text="Message queued"))
    inc = incidents.create_incident(db, camera=camera("Koridor"), severity=Severity.CRITICAL)
    result = notify.notify_critical(db, inc, wait=True)["whatsapp"]
    assert len(sent) == 1 and "KRİTİK" in sent[0]["text"]
    assert set(result.values()) == {"queued"}


def test_callmebot_rate_limit_is_retried(db, camera, user, callmebot):
    replies = iter([httpx.Response(503, text="Too many requests"), httpx.Response(210)])
    sent = callmebot(lambda r: next(replies))
    assert notify._send("+905550000001", "x") is True
    assert len(sent) == 2


def test_escalation_skips_phones_that_already_got_this_incident(db, camera, user, twilio):
    inc = incidents.create_incident(db, camera=camera("Koridor"), severity=Severity.CRITICAL)
    notify.notify_critical(db, inc, wait=True)
    before = len(twilio)
    inc.escalation_level = Level.VICE_PRINCIPAL
    result = notify.notify_escalation(db, inc, wait=True)["whatsapp"]
    assert len(twilio) == before
    assert set(result.values()) == {"already_notified"}


def test_escalation_still_reaches_new_phones(db, camera, user, twilio):
    inc = incidents.create_incident(db, camera=camera("Koridor"), severity=Severity.MEDIUM)
    notify.notify_duty_teacher(inc, user("ogretmen1"), wait=True)
    inc.escalation_level = Level.VICE_PRINCIPAL
    result = notify.notify_escalation(db, inc, wait=True)["whatsapp"]
    assert set(result.values()) == {"queued"}
    assert {form["To"] for _, form in twilio[1:]} == {
        "whatsapp:+905550000002",
        "whatsapp:+905550000003",
    }
