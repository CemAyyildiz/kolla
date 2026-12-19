"""Emergency package for 112. Delivery is a simulation: 112 has no public intake API."""

import logging
import secrets

import httpx
from sqlalchemy.orm import Session

from .. import clock
from ..bus import PUBLIC_112, bus
from ..config import get_settings
from ..models import RESPONDERS, EmergencyPackage, Incident, Severity
from ..serializers import package_out
from . import routing
from .incidents import add_event

log = logging.getLogger(__name__)
AUDIENCE = {PUBLIC_112, *RESPONDERS}


def build_package(db: Session, inc: Incident) -> EmergencyPackage:
    if inc.severity != Severity.CRITICAL:
        raise ValueError("emergency packages are only built for critical incidents")
    settings = get_settings()
    contact = routing.emergency_contact(db)
    local = clock.to_local(inc.created_at, settings.timezone)
    payload = {
        "school_name": settings.school_name,
        "address": settings.school_address,
        "location": f"{inc.location.name} — {inc.location.detail}".strip(" —"),
        "threat_type": inc.threat_type,
        "people_count": inc.people_count,
        "injury": inc.injury,
        "time": local.strftime("%H:%M:%S"),
        "evidence_url": None,
        "contact_name": contact.full_name if contact else None,
        "contact_phone": contact.phone if contact else None,
        "updates": [],
    }
    pkg = EmergencyPackage(
        incident_id=inc.id, payload=payload, evidence_key=secrets.token_urlsafe(24)
    )
    db.add(pkg)
    db.commit()
    db.refresh(pkg)
    return pkg


def mark_delivered(db: Session, pkg: EmergencyPackage) -> None:
    if pkg.delivered_at is None:
        pkg.delivered_at = clock.now()
        add_event(db, pkg.incident, "package_delivered", detail="112 simülasyon konsoluna ulaştı")
        db.commit()
    bus.publish("emergency.package", package_out(pkg), roles=AUDIENCE)


def dispatch(db: Session, pkg: EmergencyPackage) -> bool:
    """Send the package to the simulation console. Returns True if the webhook accepted it."""
    settings = get_settings()
    if settings.emergency_webhook_url:
        try:
            response = httpx.post(
                settings.emergency_webhook_url,
                json={"package_id": pkg.id},
                headers={"X-Webhook-Secret": settings.webhook_secret},
                timeout=5,
            )
            response.raise_for_status()
            db.refresh(pkg)
            return True
        except httpx.HTTPError as exc:
            log.warning("emergency webhook failed: %s", exc)
            add_event(db, pkg.incident, "package_webhook_failed", detail=str(exc)[:200])
    mark_delivered(db, pkg)
    return False


def publish_called(db: Session, inc: Incident) -> None:
    pkg = (
        db.query(EmergencyPackage)
        .filter_by(incident_id=inc.id)
        .order_by(EmergencyPackage.id.desc())
        .first()
    )
    data = package_out(pkg) if pkg else {"incident_id": inc.id}
    bus.publish("emergency.called", data, roles=AUDIENCE)
