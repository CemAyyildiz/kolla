"""Numbers for management and the district. The district never receives images."""

from datetime import timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import clock
from ..clock import iso
from ..config import get_settings
from ..models import Incident, Severity, Status, Violation


def _recent(db: Session, days: int = 7) -> list[Incident]:
    since = clock.now() - timedelta(days=days)
    return list(db.scalars(select(Incident).where(Incident.created_at >= since)))


def open_incidents(db: Session) -> list[Incident]:
    stmt = select(Incident).where(Incident.status.in_([Status.OPEN, Status.CLAIMED]))
    return list(db.scalars(stmt.order_by(Incident.created_at.desc())))


def violations(db: Session, days: int = 7) -> list[dict]:
    since = clock.now() - timedelta(days=days)
    rows = db.scalars(select(Violation).where(Violation.at >= since).order_by(Violation.at.desc()))
    return [
        {
            "incident_id": v.incident_id,
            "level": v.level,
            "person": v.person,
            "deadline_s": v.deadline_s,
            "elapsed_s": v.elapsed_s,
            "at": iso(v.at),
        }
        for v in rows
    ]


def weekly(db: Session) -> dict:
    now = clock.now()
    rows = _recent(db)
    alerting = [i for i in rows if i.severity in (Severity.CRITICAL, Severity.MEDIUM)]
    claim_times = [(i.claimed_at - i.created_at).total_seconds() for i in alerting if i.claimed_at]
    late = {v["incident_id"] for v in violations(db)}
    in_time = [i for i in alerting if i.claimed_at and i.id not in late]
    return {
        "from": iso(now - timedelta(days=7)),
        "to": iso(now),
        "total": len(rows),
        "by_severity": {s.value: sum(1 for i in rows if i.severity == s) for s in Severity},
        "avg_claim_s": round(sum(claim_times) / len(claim_times), 1) if claim_times else None,
        "claimed_in_time_pct": round(100 * len(in_time) / len(alerting)) if alerting else None,
        "violations": len(violations(db)),
        "unanswered": sum(1 for i in rows if i.status == Status.UNANSWERED),
    }


def heatmap(db: Session) -> dict:
    tz = get_settings().timezone
    cells: dict[tuple[str, int], int] = {}
    for inc in _recent(db, days=30):
        if inc.severity == Severity.SUPPRESSED:
            continue
        key = (inc.location.name, clock.to_local(inc.created_at, tz).hour)
        cells[key] = cells.get(key, 0) + 1
    return {
        "cells": [
            {"location": loc, "hour": hour, "count": n} for (loc, hour), n in sorted(cells.items())
        ]
    }


def district(db: Session) -> dict:
    rows = _recent(db, days=30)
    alerting = [i for i in rows if i.severity in (Severity.CRITICAL, Severity.MEDIUM)]
    times = [(i.claimed_at - i.created_at).total_seconds() for i in alerting if i.claimed_at]
    return {
        "schools": [
            {
                "name": get_settings().school_name,
                "incidents": len(alerting),
                "by_severity": {
                    "critical": sum(1 for i in alerting if i.severity == Severity.CRITICAL),
                    "medium": sum(1 for i in alerting if i.severity == Severity.MEDIUM),
                },
                "avg_response_s": round(sum(times) / len(times), 1) if times else None,
                "unanswered": sum(1 for i in rows if i.status == Status.UNANSWERED),
                "violations": violations(db, days=30),
            }
        ]
    }
