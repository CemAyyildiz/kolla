from .clock import iso
from .config import get_settings
from .models import (
    MANAGEMENT,
    Camera,
    CaseFile,
    DutyShift,
    EmergencyPackage,
    Incident,
    Level,
    Location,
    Severity,
    TraceStep,
    User,
)
from .security import create_task_token


def user_out(user: User | None, with_phone: bool = False) -> dict | None:
    if user is None:
        return None
    out = {
        "id": user.id,
        "username": user.username,
        "full_name": user.full_name,
        "role": user.role,
        "on_site": user.on_site,
    }
    if with_phone:
        out["phone"] = user.phone
    return out


def location_out(loc: Location) -> dict:
    return {"id": loc.id, "name": loc.name, "detail": loc.detail}


def camera_out(cam: Camera) -> dict:
    return {"id": cam.id, "name": cam.name, "location": location_out(cam.location)}


def task_url(inc: Incident) -> str | None:
    if inc.escalation_level != Level.DUTY_TEACHER or inc.assigned_to_id is None:
        return None
    token = create_task_token(inc.id, inc.assigned_to_id)
    return f"{get_settings().public_base_url.rstrip('/')}/gorev/{token}"


def incident_out(inc: Incident, viewer_role: str | None = None) -> dict:
    out = {
        "id": inc.id,
        "severity": inc.severity,
        "status": inc.status,
        "threat_type": inc.threat_type,
        "summary": inc.summary,
        "rationale": inc.rationale,
        "people_count": inc.people_count,
        "injury": inc.injury,
        "camera": {"id": inc.camera.id, "name": inc.camera.name},
        "location": location_out(inc.location),
        "created_at": iso(inc.created_at),
        "deadline_at": iso(inc.deadline_at),
        "escalation_level": inc.escalation_level,
        "assigned_to": user_out(inc.assigned_to),
        "claimed_by": user_out(inc.claimed_by),
        "claimed_at": iso(inc.claimed_at),
        "resolved_at": iso(inc.resolved_at),
        "emergency_called_by": user_out(inc.emergency_called_by),
        "emergency_called_at": iso(inc.emergency_called_at),
        "has_evidence": bool(inc.evidence_path),
        "task_url": None,
    }
    if viewer_role in MANAGEMENT and inc.severity == Severity.MEDIUM:
        out["task_url"] = task_url(inc)
    return out


def trace_out(step: TraceStep) -> dict:
    return {
        "id": step.id,
        "run_id": step.run_id,
        "agent": step.agent,
        "incident_id": step.incident_id,
        "seq": step.seq,
        "kind": step.kind,
        "name": step.name,
        "content": step.content,
        "at": iso(step.at),
    }


def package_out(pkg: EmergencyPackage) -> dict:
    base = get_settings().public_base_url.rstrip("/")
    inc = pkg.incident
    return {
        "id": pkg.id,
        "incident_id": pkg.incident_id,
        "version": pkg.version,
        "sent_at": iso(pkg.sent_at),
        "simulation": True,
        "called_by": user_out(inc.emergency_called_by),
        "called_at": iso(inc.emergency_called_at),
        "payload": pkg.payload,
        "evidence_url": (
            f"{base}/api/sim112/packages/{pkg.id}/evidence?key={pkg.evidence_key}"
            if inc.evidence_path
            else None
        ),
    }


def case_file_out(cf: CaseFile) -> dict:
    return {
        "id": cf.id,
        "location": {"id": cf.location.id, "name": cf.location.name},
        "time_slot": cf.time_slot,
        "status": cf.status,
        "summary": cf.summary,
        "suggestion": cf.suggestion,
        "created_at": iso(cf.created_at),
        "observations": [
            {"id": o.id, "at": iso(o.at), "kind": o.kind, "description": o.description}
            for o in cf.observations
        ],
    }


def shift_out(shift: DutyShift) -> dict:
    return {
        "id": shift.id,
        "teacher": {"id": shift.teacher.id, "full_name": shift.teacher.full_name},
        "location": {"id": shift.location.id, "name": shift.location.name},
        "weekday": shift.weekday,
        "start": shift.start.strftime("%H:%M"),
        "end": shift.end.strftime("%H:%M"),
    }
