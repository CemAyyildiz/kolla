"""Incident lifecycle: creation, claiming, closing, the 112 call and escalation."""

import logging
import secrets
import threading
from datetime import datetime, timedelta
from pathlib import Path

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from .. import clock
from ..bus import bus
from ..config import get_settings
from ..models import (
    MANAGEMENT,
    RESPONDERS,
    Camera,
    Incident,
    IncidentEvent,
    Level,
    Role,
    Severity,
    Status,
    User,
    Violation,
)
from ..serializers import incident_out
from . import notify, routing

log = logging.getLogger(__name__)
_emergency_lock = threading.Lock()
ALERTING = (Severity.CRITICAL, Severity.MEDIUM, Severity.REVIEW)


class Conflict(Exception):
    """The request is valid but the incident is not in a state that allows it."""


def add_event(db: Session, inc: Incident, kind: str, actor: str = "system", detail: str = ""):
    inc.events.append(IncidentEvent(kind=kind, actor=actor, detail=detail, at=clock.now()))


def publish(inc: Incident, type_: str = "incident.updated") -> None:
    for role in RESPONDERS:
        bus.publish(type_, incident_out(inc, role), roles={role})


def _store_evidence(jpeg: bytes) -> str:
    folder = Path(get_settings().evidence_dir)
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{clock.now():%Y%m%d-%H%M%S}-{secrets.token_hex(8)}.jpg"
    path.write_bytes(jpeg)
    return str(path)


def create_incident(
    db: Session,
    *,
    camera: Camera,
    severity: Severity,
    threat_type: str = "",
    summary: str = "",
    rationale: str = "",
    people_count: int | None = None,
    injury: bool = False,
    evidence_jpeg: bytes | None = None,
) -> Incident:
    """Persist an incident and start its response clock.

    Evidence must already be face-blurred. Nothing is stored for suppressed or low records.
    """
    now = clock.now()
    alerting = severity in ALERTING
    inc = Incident(
        camera_id=camera.id,
        location_id=camera.location_id,
        severity=severity,
        status=Status.OPEN if alerting else Status.CLOSED,
        threat_type=threat_type[:128],
        summary=summary,
        rationale=rationale,
        people_count=people_count,
        injury=injury,
        created_at=now,
        escalation_level=Level.SECURITY,
    )
    if alerting:
        level, assigned = routing.first_level(db, severity, camera.location_id, now)
        inc.escalation_level = level
        inc.assigned_to_id = assigned.id if assigned else None
        inc.level_started_at = now
        inc.deadline_at = now + timedelta(seconds=routing.deadline_seconds(level, severity))
        if evidence_jpeg:
            inc.evidence_path = _store_evidence(evidence_jpeg)
    db.add(inc)
    db.flush()
    add_event(db, inc, "created", "olay agent'ı", rationale)
    if alerting:
        add_event(db, inc, "routed", detail=f"İlk muhatap: {inc.escalation_level}")
    db.commit()
    db.refresh(inc)
    publish(inc, "incident.created")
    return inc


def last_seen(inc: Incident) -> datetime:
    """When the camera last saw this incident still going on."""
    seen = [e.at for e in inc.events if e.kind == "still_ongoing"]
    return max([inc.created_at, *seen])


def ongoing(db: Session, location_id: int, severity: Severity) -> Incident | None:
    """An incident of this level at this place that was seen recently and is still live."""
    since = clock.now() - timedelta(seconds=get_settings().merge_window_s)
    candidates = db.scalars(
        select(Incident)
        .where(
            Incident.location_id == location_id,
            Incident.severity == severity,
            Incident.status.in_([Status.OPEN, Status.CLAIMED]),
        )
        .order_by(Incident.id.desc())
    )
    return next((inc for inc in candidates if last_seen(inc) >= since), None)


def settle_quiet(db: Session) -> list[Incident]:
    """Close medium incidents the camera has stopped seeing.

    The duty teacher is told and goes; whether it worked is read from the scene itself. If
    the fight is no longer visible the incident settles without anyone reporting back, and
    only a fight that is still going on when a deadline passes is escalated.
    """
    now = clock.now()
    quiet = timedelta(seconds=get_settings().quiet_settle_s)
    live = db.scalars(
        select(Incident).where(
            Incident.severity == Severity.MEDIUM,
            Incident.status.in_([Status.OPEN, Status.CLAIMED]),
        )
    ).all()
    settled = [inc for inc in live if now - last_seen(inc) >= quiet]
    for inc in settled:
        inc.status = Status.RESOLVED
        inc.resolved_at = now
        inc.deadline_at = None
        add_event(
            db, inc, "settled", "kamera", "Kavga artık görünmüyor; olay kendiliğinden kapandı"
        )
        db.commit()
        db.refresh(inc)
        publish(inc)
    return settled


def note_still_ongoing(db: Session, inc: Incident, summary: str) -> Incident:
    add_event(db, inc, "still_ongoing", "olay agent'ı", summary)
    db.commit()
    db.refresh(inc)
    publish(inc)
    return inc


def note_calm_clip(db: Session, inc: Incident, summary: str) -> Incident:
    add_event(db, inc, "calm_clip", "olay agent'ı", summary)
    db.commit()
    db.refresh(inc)
    return inc


def claim(db: Session, inc: Incident, user: User) -> Incident:
    if inc.status != Status.OPEN:
        raise Conflict("Olay zaten üstlenilmiş veya kapatılmış")
    inc.status = Status.CLAIMED
    inc.claimed_by_id = user.id
    inc.claimed_at = clock.now()
    inc.deadline_at = None
    add_event(db, inc, "claimed", user.full_name)
    db.commit()
    db.refresh(inc)
    publish(inc)
    return inc


def resolve(db: Session, inc: Incident, user: User, note: str = "") -> Incident:
    if inc.status not in (Status.OPEN, Status.CLAIMED, Status.UNANSWERED):
        raise Conflict("Olay zaten çözülmüş veya kapatılmış")
    if inc.claimed_by_id is None:
        inc.claimed_by_id = user.id
        inc.claimed_at = clock.now()
    inc.status = Status.RESOLVED
    inc.resolved_at = clock.now()
    inc.deadline_at = None
    add_event(db, inc, "resolved", user.full_name, note)
    db.commit()
    db.refresh(inc)
    publish(inc)
    return inc


def close(db: Session, inc: Incident, user: User, note: str = "") -> Incident:
    if inc.status == Status.CLOSED:
        raise Conflict("Olay zaten kapatılmış")
    inc.status = Status.CLOSED
    inc.resolved_at = inc.resolved_at or clock.now()
    inc.deadline_at = None
    add_event(db, inc, "closed", user.full_name, note)
    db.commit()
    db.refresh(inc)
    publish(inc)
    return inc


def call_emergency(db: Session, inc: Incident, user: User) -> Incident:
    """Record that an authorised person started the 112 call. Only the first caller wins."""
    if inc.severity != Severity.CRITICAL:
        raise Conflict("112 çağrısı yalnızca kritik olaylarda başlatılabilir")
    # The conditional UPDATE is what makes this safe across processes; the lock also keeps
    # concurrent callers in this process from sharing a half-finished transaction.
    with _emergency_lock:
        result = db.execute(
            update(Incident)
            .where(Incident.id == inc.id, Incident.emergency_called_at.is_(None))
            .values(emergency_called_at=clock.now(), emergency_called_by_id=user.id)
        )
        if result.rowcount == 0:
            db.rollback()
            raise Conflict("112 zaten arandı")
        add_event(
            db, inc, "emergency_called", user.full_name, "112 çağrısı başlatıldı (simülasyon)"
        )
        db.commit()
        db.refresh(inc)
    publish(inc)
    from .emergency import publish_called

    publish_called(db, inc)
    return inc


def escalate_overdue(db: Session) -> list[Incident]:
    """Move every incident whose deadline has passed to the next link in the chain."""
    settle_quiet(db)
    now = clock.now()
    overdue = db.scalars(
        select(Incident).where(
            Incident.status == Status.OPEN,
            Incident.deadline_at.is_not(None),
            Incident.deadline_at <= now,
        )
    ).all()
    for inc in overdue:
        _escalate(db, inc)
    return list(overdue)


def _escalate(db: Session, inc: Incident) -> None:
    now = clock.now()
    level = Level(inc.escalation_level)
    owner = routing.level_owner(db, level, inc.assigned_to)
    allowed = routing.deadline_seconds(level, inc.severity)
    started = inc.level_started_at or inc.created_at
    exists = db.scalar(
        select(Violation.id).where(Violation.incident_id == inc.id, Violation.level == level)
    )
    if not exists:
        db.add(
            Violation(
                incident_id=inc.id,
                level=level,
                user_id=owner.id if owner else None,
                person=owner.full_name if owner else "Görevli yok",
                deadline_s=allowed,
                elapsed_s=int((now - started).total_seconds()),
                at=now,
            )
        )
    nxt = routing.next_level(db, level)
    inc.escalation_level = nxt
    inc.level_started_at = now
    if nxt == Level.DISTRICT:
        inc.status = Status.UNANSWERED
        inc.deadline_at = None
        add_event(db, inc, "unanswered", detail="Zincir tükendi; ilçe raporuna ihlal olarak düştü")
    else:
        inc.deadline_at = now + timedelta(seconds=routing.deadline_seconds(nxt, inc.severity))
        reason = "olay hâlâ sürüyor" if inc.severity == Severity.MEDIUM else "yanıt vermedi"
        add_event(db, inc, "escalated", detail=f"{level}: {reason}; {nxt} seviyesine yükseldi")
        if inc.severity == Severity.CRITICAL:
            add_event(db, inc, "realarm", detail="Alarm tekrarlandı; yönetim telefonla aranmalı")
    db.commit()
    db.refresh(inc)
    publish(inc)
    if nxt != Level.DISTRICT:
        notify.notify_escalation(db, inc)


def visible_to(role: str) -> tuple[Role, ...]:
    return MANAGEMENT if role in MANAGEMENT else RESPONDERS
