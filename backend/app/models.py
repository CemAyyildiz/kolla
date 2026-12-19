from datetime import datetime, time
from enum import StrEnum

from sqlalchemy import JSON, ForeignKey, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from . import clock
from .db import Base


class Role(StrEnum):
    SECURITY = "security"
    DUTY_TEACHER = "duty_teacher"
    VICE_PRINCIPAL = "vice_principal"
    PRINCIPAL = "principal"
    COUNSELOR = "counselor"
    DISTRICT = "district"


class Severity(StrEnum):
    CRITICAL = "critical"
    MEDIUM = "medium"
    LOW = "low"
    SUPPRESSED = "suppressed"
    REVIEW = "review"


class Status(StrEnum):
    OPEN = "open"
    CLAIMED = "claimed"
    RESOLVED = "resolved"
    CLOSED = "closed"
    UNANSWERED = "unanswered"


class Level(StrEnum):
    SECURITY = "security"
    DUTY_TEACHER = "duty_teacher"
    VICE_PRINCIPAL = "vice_principal"
    PRINCIPAL = "principal"
    DISTRICT = "district"


MANAGEMENT = (Role.VICE_PRINCIPAL, Role.PRINCIPAL)
RESPONDERS = (Role.SECURITY, Role.VICE_PRINCIPAL, Role.PRINCIPAL)


class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(64), unique=True)
    password_hash: Mapped[str | None] = mapped_column(String(128))
    full_name: Mapped[str] = mapped_column(String(128))
    role: Mapped[str] = mapped_column(String(32), index=True)
    on_site: Mapped[bool] = mapped_column(default=True)
    phone: Mapped[str | None] = mapped_column(String(32))
    telegram_chat_id: Mapped[str | None] = mapped_column(String(64))


class Location(Base):
    __tablename__ = "locations"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(128), unique=True)
    detail: Mapped[str] = mapped_column(String(255), default="")


class Camera(Base):
    __tablename__ = "cameras"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(128), unique=True)
    location_id: Mapped[int] = mapped_column(ForeignKey("locations.id"))
    location: Mapped[Location] = relationship(lazy="joined")


class ZoneSchedule(Base):
    """What is expected to happen at a location at a given time."""

    __tablename__ = "zone_schedules"
    id: Mapped[int] = mapped_column(primary_key=True)
    location_id: Mapped[int] = mapped_column(ForeignKey("locations.id"), index=True)
    weekday: Mapped[int | None]
    start: Mapped[time]
    end: Mapped[time]
    activity: Mapped[str] = mapped_column(String(255))
    expected_objects: Mapped[str] = mapped_column(String(255), default="")


class DutyShift(Base):
    __tablename__ = "duty_shifts"
    id: Mapped[int] = mapped_column(primary_key=True)
    teacher_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    location_id: Mapped[int] = mapped_column(ForeignKey("locations.id"), index=True)
    weekday: Mapped[int | None]
    start: Mapped[time]
    end: Mapped[time]
    teacher: Mapped[User] = relationship(lazy="joined")
    location: Mapped[Location] = relationship(lazy="joined")


class Incident(Base):
    __tablename__ = "incidents"
    id: Mapped[int] = mapped_column(primary_key=True)
    camera_id: Mapped[int] = mapped_column(ForeignKey("cameras.id"))
    location_id: Mapped[int] = mapped_column(ForeignKey("locations.id"), index=True)
    severity: Mapped[str] = mapped_column(String(16), index=True)
    status: Mapped[str] = mapped_column(String(16), index=True)
    threat_type: Mapped[str] = mapped_column(String(128), default="")
    summary: Mapped[str] = mapped_column(Text, default="")
    rationale: Mapped[str] = mapped_column(Text, default="")
    people_count: Mapped[int | None]
    injury: Mapped[bool] = mapped_column(default=False)
    evidence_path: Mapped[str | None] = mapped_column(String(255))
    created_at: Mapped[datetime] = mapped_column(default=clock.now, index=True)
    escalation_level: Mapped[str] = mapped_column(String(32))
    level_started_at: Mapped[datetime | None]
    deadline_at: Mapped[datetime | None] = mapped_column(index=True)
    assigned_to_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"))
    claimed_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"))
    claimed_at: Mapped[datetime | None]
    resolved_at: Mapped[datetime | None]
    emergency_called_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"))
    emergency_called_at: Mapped[datetime | None]

    camera: Mapped[Camera] = relationship(lazy="joined")
    location: Mapped[Location] = relationship(lazy="joined")
    assigned_to: Mapped[User | None] = relationship(foreign_keys=[assigned_to_id], lazy="joined")
    claimed_by: Mapped[User | None] = relationship(foreign_keys=[claimed_by_id], lazy="joined")
    emergency_called_by: Mapped[User | None] = relationship(
        foreign_keys=[emergency_called_by_id], lazy="joined"
    )
    events: Mapped[list["IncidentEvent"]] = relationship(
        order_by="IncidentEvent.id", cascade="all, delete-orphan"
    )


class IncidentEvent(Base):
    __tablename__ = "incident_events"
    id: Mapped[int] = mapped_column(primary_key=True)
    incident_id: Mapped[int] = mapped_column(ForeignKey("incidents.id"), index=True)
    at: Mapped[datetime] = mapped_column(default=clock.now)
    kind: Mapped[str] = mapped_column(String(48))
    actor: Mapped[str] = mapped_column(String(128), default="system")
    detail: Mapped[str] = mapped_column(Text, default="")


class TraceStep(Base):
    __tablename__ = "trace_steps"
    id: Mapped[int] = mapped_column(primary_key=True)
    run_id: Mapped[str] = mapped_column(String(32), index=True)
    agent: Mapped[str] = mapped_column(String(16))
    incident_id: Mapped[int | None] = mapped_column(ForeignKey("incidents.id"), index=True)
    seq: Mapped[int]
    kind: Mapped[str] = mapped_column(String(16))
    name: Mapped[str] = mapped_column(String(64), default="")
    content: Mapped[str] = mapped_column(Text, default="")
    at: Mapped[datetime] = mapped_column(default=clock.now)


class EmergencyPackage(Base):
    __tablename__ = "emergency_packages"
    id: Mapped[int] = mapped_column(primary_key=True)
    incident_id: Mapped[int] = mapped_column(ForeignKey("incidents.id"), index=True)
    version: Mapped[int] = mapped_column(default=1)
    payload: Mapped[dict] = mapped_column(JSON)
    evidence_key: Mapped[str] = mapped_column(String(64))
    sent_at: Mapped[datetime] = mapped_column(default=clock.now)
    delivered_at: Mapped[datetime | None]
    incident: Mapped[Incident] = relationship(lazy="joined")


class Violation(Base):
    __tablename__ = "violations"
    id: Mapped[int] = mapped_column(primary_key=True)
    incident_id: Mapped[int] = mapped_column(ForeignKey("incidents.id"), index=True)
    level: Mapped[str] = mapped_column(String(32))
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"))
    person: Mapped[str] = mapped_column(String(128), default="")
    deadline_s: Mapped[int]
    elapsed_s: Mapped[int]
    at: Mapped[datetime] = mapped_column(default=clock.now)
    __table_args__ = (UniqueConstraint("incident_id", "level"),)


class CaseFile(Base):
    __tablename__ = "case_files"
    id: Mapped[int] = mapped_column(primary_key=True)
    location_id: Mapped[int] = mapped_column(ForeignKey("locations.id"), index=True)
    time_slot: Mapped[str] = mapped_column(String(32))
    status: Mapped[str] = mapped_column(String(16), default="open")
    summary: Mapped[str] = mapped_column(Text, default="")
    suggestion: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(default=clock.now)
    decided_at: Mapped[datetime | None]
    location: Mapped[Location] = relationship(lazy="joined")
    observations: Mapped[list["Observation"]] = relationship(order_by="Observation.at")


class Observation(Base):
    """A low-severity sighting. Keyed by place and time slot, never by person."""

    __tablename__ = "observations"
    id: Mapped[int] = mapped_column(primary_key=True)
    location_id: Mapped[int] = mapped_column(ForeignKey("locations.id"), index=True)
    time_slot: Mapped[str] = mapped_column(String(32), index=True)
    kind: Mapped[str] = mapped_column(String(128))
    description: Mapped[str] = mapped_column(Text, default="")
    at: Mapped[datetime] = mapped_column(default=clock.now)
    incident_id: Mapped[int | None] = mapped_column(ForeignKey("incidents.id"))
    case_file_id: Mapped[int | None] = mapped_column(ForeignKey("case_files.id"), index=True)
    location: Mapped[Location] = relationship(lazy="joined")


class PatternThreshold(Base):
    __tablename__ = "pattern_thresholds"
    id: Mapped[int] = mapped_column(primary_key=True)
    location_id: Mapped[int] = mapped_column(ForeignKey("locations.id"))
    time_slot: Mapped[str] = mapped_column(String(32))
    threshold: Mapped[int]
    __table_args__ = (UniqueConstraint("location_id", "time_slot"),)


class StoredReport(Base):
    __tablename__ = "stored_reports"
    id: Mapped[int] = mapped_column(primary_key=True)
    kind: Mapped[str] = mapped_column(String(32), index=True)
    text: Mapped[str] = mapped_column(Text)
    generated_at: Mapped[datetime] = mapped_column(default=clock.now)
