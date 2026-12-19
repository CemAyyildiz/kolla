"""Reach staff on their phones over WhatsApp. The web panels work without it.

Two senders are supported: Meta's WhatsApp Cloud API (preferred) and Twilio.

Messages carry no image and no name of any student: location, incident type and a link.
"""

import logging
import re
import threading
import time
from concurrent.futures import ThreadPoolExecutor

import httpx
from sqlalchemy.orm import Session

from ..config import get_settings
from ..models import RESPONDERS, Incident, Severity, User
from ..serializers import task_url
from . import routing

log = logging.getLogger(__name__)
_pool = ThreadPoolExecutor(max_workers=4, thread_name_prefix="notify")
_transport: httpx.BaseTransport | None = None  # tests swap this for a mock
# CallMeBot answers 503 "Too many requests" to bursts on one key; wait and try again.
_RETRY_DELAYS_S: tuple[float, ...] = (3, 8)
_RATE_LIMITED = (429, 503)
# Phones already messaged about each incident; escalations do not message them again.
# In memory, like the rest of the live state: a restart only costs one repeated message.
_notified: dict[int, set[str]] = {}
_notified_lock = threading.Lock()
_NOTIFIED_KEEP = 500


def normalize_phone(raw: str | None) -> str | None:
    """Turn a Turkish mobile number in any common spelling into +90XXXXXXXXXX."""
    digits = re.sub(r"\D", "", raw or "")
    if digits.startswith("0090"):
        digits = digits[4:]
    elif digits.startswith("90") and len(digits) == 12:
        digits = digits[2:]
    elif digits.startswith("0"):
        digits = digits[1:]
    if len(digits) == 10 and digits.startswith("5"):
        return f"+90{digits}"
    return None


def _callmebot_keys() -> dict[str, str]:
    keys = {}
    for pair in get_settings().callmebot_keys.split(","):
        phone, _, key = pair.strip().partition(":")
        normalized = normalize_phone(phone)
        if normalized and key.strip():
            keys[normalized] = key.strip()
    return keys


def provider() -> str | None:
    s = get_settings()
    if _callmebot_keys():
        return "callmebot"
    if s.meta_wa_token and s.meta_wa_phone_id:
        return "meta"
    if s.twilio_account_sid and s.twilio_auth_token and s.twilio_whatsapp_from:
        return "twilio"
    return None


def configured() -> bool:
    return provider() is not None


def _send(to: str, body: str) -> bool:
    s = get_settings()
    try:
        with httpx.Client(timeout=8, transport=_transport) as client:
            if provider() == "callmebot":
                key = _callmebot_keys().get(to)
                if key is None:
                    log.warning("whatsapp skipped: this phone has not opted in to callmebot")
                    return False
                params = {"phone": to, "text": body, "apikey": key}
                url = "https://api.callmebot.com/whatsapp.php"
                response = client.get(url, params=params)
                for delay in _RETRY_DELAYS_S:
                    if response.status_code not in _RATE_LIMITED:
                        break
                    time.sleep(delay)
                    response = client.get(url, params=params)
                response.raise_for_status()
                return True
            if provider() == "meta":
                # Free-form text is only delivered inside the 24-hour window that opens when
                # the recipient messages the business number; outside it Meta wants a template.
                response = client.post(
                    f"https://graph.facebook.com/{s.meta_graph_version}/{s.meta_wa_phone_id}/messages",
                    headers={"Authorization": f"Bearer {s.meta_wa_token}"},
                    json={
                        "messaging_product": "whatsapp",
                        "to": to.lstrip("+"),
                        "type": "text",
                        "text": {"body": body, "preview_url": False},
                    },
                )
                response.raise_for_status()
                return True
            response = client.post(
                f"https://api.twilio.com/2010-04-01/Accounts/{s.twilio_account_sid}/Messages.json",
                data={"From": s.twilio_whatsapp_from, "To": f"whatsapp:{to}", "Body": body},
                auth=(s.twilio_account_sid, s.twilio_auth_token),
            )
            response.raise_for_status()
        return True
    except httpx.HTTPStatusError as exc:
        # The provider's own error text says what to fix (expired token, closed window...).
        log.warning(
            "whatsapp delivery failed: HTTP %s %s",
            exc.response.status_code,
            exc.response.text[:300],
        )
        return False
    except httpx.HTTPError as exc:
        log.warning("whatsapp delivery failed: %s", type(exc).__name__)
        return False


def send_whatsapp(user: User, body: str, wait: bool = False) -> str:
    """Queue a message. Returns 'queued', 'not_configured' or 'no_phone'."""
    return send_to_all([user], body, wait)[user.full_name]


def forget_all() -> None:
    with _notified_lock:
        _notified.clear()


def _claim_phone(incident_id: int, phone: str) -> bool:
    """Record that this phone hears about the incident; False if it already has."""
    with _notified_lock:
        phones = _notified.setdefault(incident_id, set())
        if phone in phones:
            return False
        phones.add(phone)
        while len(_notified) > _NOTIFIED_KEEP:
            del _notified[next(iter(_notified))]
        return True


def send_to_all(
    users: list[User],
    body: str,
    wait: bool = False,
    incident_id: int | None = None,
    skip_known: bool = False,
) -> dict[str, str]:
    """Queue one message per phone: staff who share a number get it once, not in a burst.

    With skip_known, phones that already got a message about incident_id are left out.
    """
    results: dict[str, str] = {}
    futures = []
    queued_to: set[str] = set()
    for user in users:
        if not configured():
            results[user.full_name] = "not_configured"
            continue
        to = normalize_phone(user.phone)
        if to is None:
            results[user.full_name] = "no_phone"
            continue
        if to not in queued_to:
            fresh = incident_id is None or _claim_phone(incident_id, to)
            if skip_known and not fresh:
                results[user.full_name] = "already_notified"
                continue
            queued_to.add(to)
            futures.append(_pool.submit(_send, to, body))
        results[user.full_name] = "queued"
    if wait:
        for future in futures:
            future.result()
    return results


def _panel_url() -> str:
    return get_settings().public_base_url.rstrip("/")


def notify_duty_teacher(inc: Incident, teacher: User, wait: bool = False) -> dict:
    url = task_url(inc)
    body = (
        f"🟠 Nöbetçi: orta seviye olay\nYer: {inc.location.name} ({inc.location.detail})\n"
        f"Durum: {inc.threat_type}\n{inc.summary}\n\n"
        f"Olay yerine gidin; bir şeye basmanız gerekmez. Ayrıntı:\n{url}"
    )
    return {
        "task_url": url,
        "whatsapp": send_to_all([teacher], body, wait, inc.id)[teacher.full_name],
    }


def notify_critical(db: Session, inc: Incident, wait: bool = False) -> dict:
    """Critical alarm to everyone who may respond and is on site."""
    body = (
        f"🔴 Nöbetçi: KRİTİK OLAY\nYer: {inc.location.name} ({inc.location.detail})\n"
        f"Durum: {inc.threat_type}\n{inc.summary}\n\nPanel: {_panel_url()}"
    )
    users = [user for role in RESPONDERS for user in routing.on_site(db, role)]
    return {"whatsapp": send_to_all(users, body, wait, inc.id)}


def notify_escalation(db: Session, inc: Incident, wait: bool = False) -> dict:
    """Tell the people at the level an incident has just been escalated to."""
    role = routing.LEVEL_ROLE.get(inc.escalation_level)
    if role is None:
        return {"whatsapp": {}}
    headline = (
        "kavga hâlâ sürüyor, olay size yükseltildi"
        if inc.severity == Severity.MEDIUM
        else "yanıtsız kritik olay size yükseltildi"
    )
    body = (
        f"⏱ Nöbetçi: {headline}\nYer: {inc.location.name}\n"
        f"Durum: {inc.threat_type}\n\nPanel: {_panel_url()}"
    )
    users = routing.on_site(db, role)
    return {"whatsapp": send_to_all(users, body, wait, inc.id, skip_known=True)}
