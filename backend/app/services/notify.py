"""Reach staff on their phones over WhatsApp (Twilio). The web panels work without it.

Messages carry no image and no name of any student: location, incident type and a link.
"""

import logging
import re
from concurrent.futures import ThreadPoolExecutor

import httpx
from sqlalchemy.orm import Session

from ..config import get_settings
from ..models import RESPONDERS, Incident, User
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


def configured() -> bool:
    s = get_settings()
    return bool(s.twilio_account_sid and s.twilio_auth_token and s.twilio_whatsapp_from)


def _send(to: str, body: str) -> bool:
    s = get_settings()
    try:
        with httpx.Client(timeout=8, transport=_transport) as client:
            response = client.post(
                f"https://api.twilio.com/2010-04-01/Accounts/{s.twilio_account_sid}/Messages.json",
                data={"From": s.twilio_whatsapp_from, "To": f"whatsapp:{to}", "Body": body},
                auth=(s.twilio_account_sid, s.twilio_auth_token),
            )
            response.raise_for_status()
        return True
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
        f"Durum: {inc.threat_type}\n{inc.summary}\n\nÜstlenmek için: {url}"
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
    body = (
        f"⏱ Nöbetçi: yanıtsız olay size yükseltildi\nYer: {inc.location.name}\n"
        f"Durum: {inc.threat_type}\n\nPanel: {_panel_url()}"
    )
    return {
        "whatsapp": {u.full_name: send_whatsapp(u, body, wait) for u in routing.on_site(db, role)}
    }
