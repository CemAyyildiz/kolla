"""Who hears about an incident first, and who is next when they stay silent."""

from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import clock
from ..config import get_settings
from ..models import DutyShift, Level, Role, Severity, User

CHAIN = {
    Level.SECURITY: Level.VICE_PRINCIPAL,
    Level.DUTY_TEACHER: Level.VICE_PRINCIPAL,
    Level.VICE_PRINCIPAL: Level.PRINCIPAL,
    Level.PRINCIPAL: Level.DISTRICT,
}
LEVEL_ROLE = {
    Level.SECURITY: Role.SECURITY,
    Level.DUTY_TEACHER: Role.DUTY_TEACHER,
    Level.VICE_PRINCIPAL: Role.VICE_PRINCIPAL,
    Level.PRINCIPAL: Role.PRINCIPAL,
}


def time_slot(at: datetime) -> str:
    """Hour bucket in school-local time, e.g. '10:00-11:00'."""
    local = clock.to_local(at, get_settings().timezone)
    return f"{local.hour:02d}:00-{(local.hour + 1) % 24:02d}:00"


def on_site(db: Session, role: Role) -> list[User]:
    stmt = select(User).where(User.role == role, User.on_site.is_(True)).order_by(User.id)
    return list(db.scalars(stmt))


def find_duty_teacher(db: Session, location_id: int, at: datetime) -> User | None:
    local = clock.to_local(at, get_settings().timezone)
    shifts = db.scalars(
        select(DutyShift).where(DutyShift.location_id == location_id).order_by(DutyShift.id)
    )
    for shift in shifts:
        if shift.weekday is not None and shift.weekday != local.weekday():
            continue
        if shift.start <= local.time() < shift.end and shift.teacher.on_site:
            return shift.teacher
    return None


def _staffed(db: Session, level: Level) -> bool:
    return level == Level.DISTRICT or bool(on_site(db, LEVEL_ROLE[level]))


def next_level(db: Session, level: Level) -> Level:
    """Next link in the chain, skipping roles nobody on site can fill."""
    nxt = CHAIN[level]
    while not _staffed(db, nxt):
        nxt = CHAIN[nxt]
    return nxt


def first_level(
    db: Session, severity: Severity, location_id: int, at: datetime
) -> tuple[Level, User | None]:
    if severity == Severity.CRITICAL:
        level = Level.SECURITY
        if not _staffed(db, level):
            level = next_level(db, level)
        return level, None
    if severity == Severity.MEDIUM:
        teacher = find_duty_teacher(db, location_id, at)
        if teacher is not None:
            return Level.DUTY_TEACHER, teacher
    level = Level.VICE_PRINCIPAL
    if not _staffed(db, level):
        level = next_level(db, level)
    return level, None


def deadline_seconds(level: Level, severity: str) -> int:
    s = get_settings()
    if severity == Severity.CRITICAL:
        return s.critical_claim_s
    return {
        Level.DUTY_TEACHER: s.duty_claim_s,
        Level.VICE_PRINCIPAL: s.vp_claim_s,
        Level.PRINCIPAL: s.principal_claim_s,
    }.get(level, s.vp_claim_s)


def level_owner(db: Session, level: Level, assigned: User | None) -> User | None:
    if level == Level.DUTY_TEACHER:
        return assigned
    people = on_site(db, LEVEL_ROLE[level])
    return people[0] if people else None


def emergency_contact(db: Session) -> User | None:
    for role in (Role.SECURITY, Role.VICE_PRINCIPAL, Role.PRINCIPAL):
        people = on_site(db, role)
        if people:
            return people[0]
    return None
