"""Reach the duty teacher on their phone. Telegram is optional; the task link always works."""

import logging

import httpx

from ..config import get_settings
from ..models import Incident, User
from ..serializers import task_url

log = logging.getLogger(__name__)


def notify_duty_teacher(inc: Incident, teacher: User) -> dict:
    url = task_url(inc)
    sent = False
    token = get_settings().telegram_bot_token
    if token and teacher.telegram_chat_id and url:
        text = (
            f"🟠 Orta seviye olay\nYer: {inc.location.name}\nDurum: {inc.threat_type}\n"
            f"{inc.summary}\n\nÜstlenmek için: {url}"
        )
        try:
            response = httpx.post(
                f"https://api.telegram.org/bot{token}/sendMessage",
                json={"chat_id": teacher.telegram_chat_id, "text": text},
                timeout=5,
            )
            response.raise_for_status()
            sent = True
        except httpx.HTTPError as exc:
            log.warning("telegram delivery failed: %s", type(exc).__name__)
    return {"task_url": url, "telegram_sent": sent}
