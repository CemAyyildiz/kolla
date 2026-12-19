"""Reach staff on their phones over WhatsApp. The web panels work without it.

Two senders are supported: Meta's WhatsApp Cloud API (preferred) and Twilio.

Messages carry no image and no name of any student: location, incident type and a link.
"""

import logging
import re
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
                    log.info("whatsapp skipped: this phone has not opted in to callmebot")
                    return False
                response = client.get(
                    "https://api.callmebot.com/whatsapp.php",
                    params={"phone": to, "text": body, "apikey": key},
                )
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
    if not configured():
        return "not_configured"
    to = normalize_phone(user.phone)
    if to is None:
        return "no_phone"
    future = _pool.submit(_send, to, body)
    if wait:
        future.result()
    return "queued"


def _panel_url() -> str:
    return get_settings().public_base_url.rstrip("/")


def notify_duty_teacher(inc: Incident, teacher: User, wait: bool = False) -> dict:
    url = task_url(inc)
    body = (
        f"🟠 Nöbetçi: orta seviye olay\nYer: {inc.location.name} ({inc.location.detail})\n"
        f"Durum: {inc.threat_type}\n{inc.summary}\n\n"
        f"Olay yerine gidin; bir şeye basmanız gerekmez. Ayrıntı:\n{url}"
    )
    return {"task_url": url, "whatsapp": send_whatsapp(teacher, body, wait)}


def notify_critical(db: Session, inc: Incident, wait: bool = False) -> dict:
    """Critical alarm to everyone who may respond and is on site."""
    body = (
        f"🔴 Nöbetçi: KRİTİK OLAY\nYer: {inc.location.name} ({inc.location.detail})\n"
        f"Durum: {inc.threat_type}\n{inc.summary}\n\nPanel: {_panel_url()}"
    )
    results = {
        user.full_name: send_whatsapp(user, body, wait)
        for role in RESPONDERS
        for user in routing.on_site(db, role)
    }
    return {"whatsapp": results}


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
    return {
        "whatsapp": {u.full_name: send_whatsapp(u, body, wait) for u in routing.on_site(db, role)}
    }
