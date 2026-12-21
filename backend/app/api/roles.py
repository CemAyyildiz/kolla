"""Screens that only one role sees: counselor, management, district."""

from datetime import time
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import delete, or_, select
from sqlalchemy.orm import Session

from .. import runtime
from ..agents import oversight, pattern
from ..clock import iso
from ..db import get_db
from ..llm.client import LLMError
from ..models import (
    MANAGEMENT,
    CaseFile,
    DutyShift,
    Incident,
    Location,
    Role,
    StoredReport,
    User,
    Violation,
)
from ..security import hash_password, not_in_public_demo, require_roles
from ..serializers import case_file_out, location_out, shift_out, user_out
from ..services import notify, reports

router = APIRouter()
counselor = require_roles(Role.COUNSELOR)
manager = require_roles(*MANAGEMENT)
district_only = require_roles(Role.DISTRICT)
demo_lock = [Depends(not_in_public_demo)]
STAFF_ROLES = (Role.SECURITY, Role.DUTY_TEACHER, Role.VICE_PRINCIPAL, Role.PRINCIPAL)


def _llm_failure(exc: LLMError) -> HTTPException:
    return HTTPException(503, f"Model şu anda yanıt vermiyor: {exc}")


def _latest(db: Session, kind: str) -> StoredReport | None:
    return db.scalar(
        select(StoredReport).where(StoredReport.kind == kind).order_by(StoredReport.id.desc())
    )


# --- counselor ---------------------------------------------------------------------------


class Verdict(BaseModel):
    verdict: Literal["valid", "unfounded"]


@router.get("/counselor/case-files")
def case_files(db: Session = Depends(get_db), _: User = Depends(counselor)) -> list[dict]:
    rows = db.scalars(select(CaseFile).order_by(CaseFile.created_at.desc()))
    return [case_file_out(cf) for cf in rows]


@router.get("/counselor/case-files/{case_file_id}")
def case_file(case_file_id: int, db: Session = Depends(get_db), _: User = Depends(counselor)):
    cf = db.get(CaseFile, case_file_id)
    if cf is None:
        raise HTTPException(404, "Vaka dosyası bulunamadı")
    return case_file_out(cf)


@router.post("/counselor/case-files/{case_file_id}/verdict")
def verdict(
    case_file_id: int,
    body: Verdict,
    db: Session = Depends(get_db),
    _: User = Depends(counselor),
) -> dict:
    cf = db.get(CaseFile, case_file_id)
    if cf is None:
        raise HTTPException(404, "Vaka dosyası bulunamadı")
    if cf.status != "open":
        raise HTTPException(409, "Bu dosya zaten değerlendirilmiş")
    return case_file_out(pattern.apply_verdict(db, cf, body.verdict))


@router.post("/counselor/scan")
def scan(db: Session = Depends(get_db), _: User = Depends(counselor)) -> dict:
    return {"case_files_opened": pattern.scan(db, runtime.llm)}


@router.get("/counselor/report")
def counselor_report(db: Session = Depends(get_db), _: User = Depends(counselor)) -> dict:
    report = _latest(db, "counselor")
    return {
        "generated_at": iso(report.generated_at) if report else None,
        "text": report.text if report else "",
        "clusters": pattern.clusters(db),
    }


@router.post("/counselor/report")
def build_counselor_report(db: Session = Depends(get_db), _: User = Depends(counselor)) -> dict:
    try:
        report = pattern.build_report(db, runtime.llm)
    except LLMError as exc:
        raise _llm_failure(exc) from None
    return {
        "generated_at": iso(report.generated_at),
        "text": report.text,
        "clusters": pattern.clusters(db),
    }


# --- management --------------------------------------------------------------------------


class ShiftIn(BaseModel):
    teacher_id: int
    location_id: int
    weekday: int | None = Field(default=None, ge=0, le=6)
    start: time
    end: time


class ShiftsBody(BaseModel):
    shifts: list[ShiftIn] = Field(max_length=200)


class OnSite(BaseModel):
    on_site: bool


class Phone(BaseModel):
    phone: str = Field(max_length=32)


class NewStaff(BaseModel):
    username: str = Field(min_length=2, max_length=64, pattern=r"^[a-z0-9._-]+$")
    full_name: str = Field(min_length=2, max_length=128)
    role: Literal["security", "duty_teacher", "vice_principal", "principal"]
    phone: str = Field(default="", max_length=32)
    password: str = Field(default="", max_length=128)


@router.get("/management/weekly-report")
def weekly_report(db: Session = Depends(get_db), _: User = Depends(manager)) -> dict:
    report = _latest(db, "management")
    return {
        **reports.weekly(db),
        "generated_at": iso(report.generated_at) if report else None,
        "text": report.text if report else "",
    }


@router.post("/management/weekly-report")
def build_weekly_report(db: Session = Depends(get_db), _: User = Depends(manager)) -> dict:
    try:
        report = oversight.build_report(db, runtime.llm)
    except LLMError as exc:
        raise _llm_failure(exc) from None
    return {"generated_at": iso(report.generated_at), "text": report.text}


@router.get("/management/heatmap")
def heatmap(db: Session = Depends(get_db), _: User = Depends(manager)) -> dict:
    return reports.heatmap(db)


@router.get("/management/locations")
def locations(db: Session = Depends(get_db), _: User = Depends(manager)) -> list[dict]:
    return [location_out(loc) for loc in db.scalars(select(Location).order_by(Location.id))]


@router.get("/management/staff")
def staff(db: Session = Depends(get_db), _: User = Depends(manager)) -> list[dict]:
    rows = db.scalars(select(User).where(User.role.in_(STAFF_ROLES)).order_by(User.id))
    return [user_out(u, with_phone=True) for u in rows]


@router.post("/management/staff", dependencies=demo_lock)
def add_staff(body: NewStaff, db: Session = Depends(get_db), _: User = Depends(manager)) -> dict:
    """Staff without a password only receive alerts; with one they can also log in."""
    if db.scalar(select(User.id).where(User.username == body.username)) is not None:
        raise HTTPException(409, "Bu kullanıcı adı zaten var")
    raw = body.phone.strip()
    if raw and notify.normalize_phone(raw) is None:
        raise HTTPException(422, "Geçerli bir cep telefonu girin (05XX XXX XX XX)")
    if body.password and body.role == Role.DUTY_TEACHER:
        raise HTTPException(422, "Nöbetçi öğretmen giriş yapmaz; parola vermeyin")
    if body.password and len(body.password) < 8:
        raise HTTPException(422, "Parola en az 8 karakter olmalı")
    user = User(
        username=body.username,
        full_name=body.full_name.strip(),
        role=body.role,
        phone=notify.normalize_phone(raw) if raw else None,
        password_hash=hash_password(body.password) if body.password else None,
    )
    db.add(user)
    db.commit()
    return user_out(user, with_phone=True)


@router.delete("/management/staff/{user_id}", dependencies=demo_lock)
def delete_staff(user_id: int, db: Session = Depends(get_db), me: User = Depends(manager)) -> dict:
    target = db.get(User, user_id)
    if target is None or target.role not in STAFF_ROLES:
        raise HTTPException(404, "Personel bulunamadı")
    if target.id == me.id:
        raise HTTPException(409, "Kendi hesabınızı silemezsiniz")
    history = db.scalar(
        select(Incident.id)
        .where(
            or_(
                Incident.assigned_to_id == user_id,
                Incident.claimed_by_id == user_id,
                Incident.emergency_called_by_id == user_id,
            )
        )
        .limit(1)
    )
    if history is not None:
        # The response record must keep who was assigned and who answered.
        raise HTTPException(
            409, "Bu kişinin olay kaydı var; silmek yerine 'Yerinde değil' olarak işaretleyin"
        )
    db.execute(delete(DutyShift).where(DutyShift.teacher_id == user_id))
    for violation in db.scalars(select(Violation).where(Violation.user_id == user_id)):
        violation.user_id = None
    db.delete(target)
    db.commit()
    return {"deleted": user_id}


@router.put("/management/staff/{user_id}/on-site", dependencies=demo_lock)
def set_on_site(
    user_id: int, body: OnSite, db: Session = Depends(get_db), _: User = Depends(manager)
) -> dict:
    target = db.get(User, user_id)
    if target is None or target.role not in STAFF_ROLES:
        raise HTTPException(404, "Personel bulunamadı")
    target.on_site = body.on_site
    db.commit()
    return user_out(target, with_phone=True)


@router.put("/management/staff/{user_id}/phone", dependencies=demo_lock)
def set_phone(
    user_id: int, body: Phone, db: Session = Depends(get_db), _: User = Depends(manager)
) -> dict:
    target = db.get(User, user_id)
    if target is None or target.role not in STAFF_ROLES:
        raise HTTPException(404, "Personel bulunamadı")
    raw = body.phone.strip()
    if raw and notify.normalize_phone(raw) is None:
        raise HTTPException(422, "Geçerli bir cep telefonu girin (05XX XXX XX XX)")
    target.phone = notify.normalize_phone(raw) if raw else None
    db.commit()
    return user_out(target, with_phone=True)


@router.get("/management/duty-shifts")
def duty_shifts(db: Session = Depends(get_db), _: User = Depends(manager)) -> list[dict]:
    return [shift_out(s) for s in db.scalars(select(DutyShift).order_by(DutyShift.id))]


@router.put("/management/duty-shifts", dependencies=demo_lock)
def replace_duty_shifts(
    body: ShiftsBody, db: Session = Depends(get_db), _: User = Depends(manager)
) -> list[dict]:
    teachers = set(db.scalars(select(User.id).where(User.role == Role.DUTY_TEACHER)))
    places = set(db.scalars(select(Location.id)))
    for shift in body.shifts:
        if shift.teacher_id not in teachers:
            raise HTTPException(422, "Nöbet yalnızca nöbetçi öğretmene atanabilir")
        if shift.location_id not in places:
            raise HTTPException(422, "Konum bulunamadı")
        if shift.start >= shift.end:
            raise HTTPException(422, "Nöbet bitişi başlangıçtan sonra olmalı")
    db.execute(delete(DutyShift))
    db.add_all(DutyShift(**shift.model_dump()) for shift in body.shifts)
    db.commit()
    return [shift_out(s) for s in db.scalars(select(DutyShift).order_by(DutyShift.id))]


# --- district ----------------------------------------------------------------------------


@router.get("/district/report")
def district_report(db: Session = Depends(get_db), _: User = Depends(district_only)) -> dict:
    return reports.district(db)
