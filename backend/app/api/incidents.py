import hmac
from pathlib import Path

from fastapi import APIRouter, Depends, Header, HTTPException, Query
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..clock import iso
from ..config import get_settings
from ..db import get_db
from ..models import (
    MANAGEMENT,
    RESPONDERS,
    EmergencyPackage,
    Incident,
    Level,
    Role,
    Severity,
    Status,
    TraceStep,
    User,
)
from ..security import read_task_token, require_roles
from ..serializers import incident_out, package_out, trace_out
from ..services import emergency, incidents

router = APIRouter()
responder = require_roles(*RESPONDERS)
manager = require_roles(*MANAGEMENT)
viewer = require_roles(*RESPONDERS, Role.COUNSELOR)


class Note(BaseModel):
    note: str = Field(default="", max_length=500)


def _incident(db: Session, incident_id: int) -> Incident:
    inc = db.get(Incident, incident_id)
    if inc is None:
        raise HTTPException(404, "Olay bulunamadı")
    return inc


def _evidence(inc: Incident) -> FileResponse:
    root = Path(get_settings().evidence_dir).resolve()
    path = Path(inc.evidence_path).resolve() if inc.evidence_path else None
    if path is None or root not in path.parents or not path.is_file():
        raise HTTPException(404, "Bu olay için kayıtlı kare yok")
    return FileResponse(path, media_type="image/jpeg", headers={"Cache-Control": "no-store"})


def _act(fn, *args) -> dict:
    try:
        inc = fn(*args)
    except incidents.Conflict as exc:
        raise HTTPException(409, str(exc)) from None
    return incident_out(inc, args[-1].role if isinstance(args[-1], User) else None)


@router.get("/incidents")
def list_incidents(
    status: Status | None = None,
    severity: Severity | None = None,
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
    user: User = Depends(viewer),
) -> list[dict]:
    stmt = select(Incident).order_by(Incident.created_at.desc(), Incident.id.desc()).limit(limit)
    if status:
        stmt = stmt.where(Incident.status == status)
    if severity:
        stmt = stmt.where(Incident.severity == severity)
    if user.role == Role.COUNSELOR:
        # The counselor only gets a summary once the incident is over, never the frame.
        stmt = stmt.where(
            Incident.status.in_([Status.RESOLVED, Status.CLOSED]),
            Incident.severity.in_([Severity.CRITICAL, Severity.MEDIUM]),
        )
        return [{**incident_out(i), "has_evidence": False} for i in db.scalars(stmt)]
    return [incident_out(i, user.role) for i in db.scalars(stmt)]


@router.get("/incidents/{incident_id}")
def get_incident(
    incident_id: int, db: Session = Depends(get_db), user: User = Depends(responder)
) -> dict:
    inc = _incident(db, incident_id)
    steps = db.scalars(
        select(TraceStep).where(TraceStep.incident_id == inc.id).order_by(TraceStep.id)
    )
    pkg = db.scalar(
        select(EmergencyPackage)
        .where(EmergencyPackage.incident_id == inc.id)
        .order_by(EmergencyPackage.id.desc())
    )
    return {
        **incident_out(inc, user.role),
        "events": [
            {"at": iso(e.at), "kind": e.kind, "actor": e.actor, "detail": e.detail}
            for e in inc.events
        ],
        "trace": [trace_out(s) for s in steps],
        "package": package_out(pkg) if pkg else None,
    }


@router.get("/incidents/{incident_id}/evidence")
def incident_evidence(
    incident_id: int, db: Session = Depends(get_db), _: User = Depends(responder)
) -> FileResponse:
    return _evidence(_incident(db, incident_id))


@router.post("/incidents/{incident_id}/claim")
def claim(incident_id: int, db: Session = Depends(get_db), user: User = Depends(responder)):
    return _act(incidents.claim, db, _incident(db, incident_id), user)


@router.post("/incidents/{incident_id}/resolve")
def resolve(
    incident_id: int,
    body: Note | None = None,
    db: Session = Depends(get_db),
    user: User = Depends(responder),
):
    note = body.note if body else ""
    try:
        return incident_out(
            incidents.resolve(db, _incident(db, incident_id), user, note), user.role
        )
    except incidents.Conflict as exc:
        raise HTTPException(409, str(exc)) from None


@router.post("/incidents/{incident_id}/close")
def close(
    incident_id: int,
    body: Note | None = None,
    db: Session = Depends(get_db),
    user: User = Depends(manager),
):
    note = body.note if body else ""
    try:
        return incident_out(incidents.close(db, _incident(db, incident_id), user, note), user.role)
    except incidents.Conflict as exc:
        raise HTTPException(409, str(exc)) from None


@router.post("/incidents/{incident_id}/call-112")
def call_112(incident_id: int, db: Session = Depends(get_db), user: User = Depends(responder)):
    return _act(incidents.call_emergency, db, _incident(db, incident_id), user)


@router.get("/trace/recent")
def recent_trace(
    limit: int = Query(120, ge=1, le=500),
    db: Session = Depends(get_db),
    _: User = Depends(responder),
) -> list[dict]:
    steps = db.scalars(
        select(TraceStep)
        .where(TraceStep.agent.in_(["incident", "oversight"]))
        .order_by(TraceStep.id.desc())
        .limit(limit)
    ).all()
    return [trace_out(s) for s in reversed(steps)]


# --- duty teacher task link (no login, signed token) -------------------------------------


def _task(db: Session, token: str) -> tuple[Incident, User]:
    try:
        incident_id, teacher_id = read_task_token(token)
    except ValueError:
        raise HTTPException(404, "Bağlantı geçersiz veya süresi dolmuş") from None
    inc, teacher = db.get(Incident, incident_id), db.get(User, teacher_id)
    if inc is None or teacher is None or teacher.role != Role.DUTY_TEACHER:
        raise HTTPException(404, "Bağlantı geçersiz veya süresi dolmuş")
    return inc, teacher


def _task_view(inc: Incident, teacher: User) -> dict:
    mine = inc.claimed_by_id == teacher.id
    return {
        "incident": incident_out(inc),
        "teacher_name": teacher.full_name,
        "can_claim": inc.status == Status.OPEN and inc.escalation_level == Level.DUTY_TEACHER,
        "can_resolve": inc.status == Status.CLAIMED and mine,
    }


@router.get("/task/{token}")
def task_view(token: str, db: Session = Depends(get_db)) -> dict:
    return _task_view(*_task(db, token))


@router.get("/task/{token}/evidence")
def task_evidence(token: str, db: Session = Depends(get_db)) -> FileResponse:
    inc, _ = _task(db, token)
    return _evidence(inc)


@router.post("/task/{token}/claim")
def task_claim(token: str, db: Session = Depends(get_db)) -> dict:
    inc, teacher = _task(db, token)
    if inc.escalation_level != Level.DUTY_TEACHER:
        raise HTTPException(409, "Süre doldu; olay yönetime devredildi")
    try:
        incidents.claim(db, inc, teacher)
    except incidents.Conflict as exc:
        raise HTTPException(409, str(exc)) from None
    return _task_view(inc, teacher)


@router.post("/task/{token}/resolve")
def task_resolve(token: str, db: Session = Depends(get_db)) -> dict:
    inc, teacher = _task(db, token)
    if inc.claimed_by_id != teacher.id:
        raise HTTPException(409, "Bu olayı siz üstlenmediniz")
    try:
        incidents.resolve(db, inc, teacher)
    except incidents.Conflict as exc:
        raise HTTPException(409, str(exc)) from None
    return _task_view(inc, teacher)


# --- 112 simulation console --------------------------------------------------------------


class WebhookBody(BaseModel):
    package_id: int


def _package(db: Session, package_id: int) -> EmergencyPackage:
    pkg = db.get(EmergencyPackage, package_id)
    if pkg is None:
        raise HTTPException(404, "Paket bulunamadı")
    return pkg


@router.get("/sim112/packages")
def sim_packages(db: Session = Depends(get_db), _: User = Depends(responder)) -> list[dict]:
    """The simulated console shows incident details, so it is only open to on-site staff."""
    rows = db.scalars(
        select(EmergencyPackage)
        .where(EmergencyPackage.delivered_at.is_not(None))
        .order_by(EmergencyPackage.id.desc())
        .limit(30)
    )
    return [package_out(p) for p in rows]


@router.post("/sim112/packages", status_code=201)
def sim_receive(
    body: WebhookBody,
    db: Session = Depends(get_db),
    x_webhook_secret: str = Header(default=""),
) -> dict:
    if not hmac.compare_digest(x_webhook_secret, get_settings().webhook_secret):
        raise HTTPException(401, "Webhook anahtarı geçersiz")
    emergency.mark_delivered(db, _package(db, body.package_id))
    return {"received": True}


@router.get("/sim112/packages/{package_id}/evidence")
def sim_evidence(package_id: int, key: str = "", db: Session = Depends(get_db)) -> FileResponse:
    pkg = _package(db, package_id)
    if not hmac.compare_digest(key, pkg.evidence_key):
        raise HTTPException(404, "Paket bulunamadı")
    return _evidence(pkg.incident)
