"""Demo school: staff, cameras, timetable and duty roster. Safe to run repeatedly."""

import logging
import secrets
from datetime import time

from sqlalchemy import select
from sqlalchemy.orm import Session

from .config import get_settings
from .models import Camera, DutyShift, Location, Role, User, ZoneSchedule
from .security import hash_password

log = logging.getLogger(__name__)

# Phone numbers are entered by management in the panel; none are seeded so that
# no alert can ever be sent to a number nobody chose.
STAFF = [
    ("guvenlik", "Kemal Aksoy", Role.SECURITY, None),
    ("mudury", "Zeynep Arslan", Role.VICE_PRINCIPAL, None),
    ("mudury2", "Emre Şahin", Role.VICE_PRINCIPAL, None),
    ("mudur", "Ayşe Demir", Role.PRINCIPAL, None),
    ("rehber", "Selin Aydın", Role.COUNSELOR, None),
    ("ilce", "Hakan Yıldız", Role.DISTRICT, None),
    ("ogretmen1", "Murat Kaya", Role.DUTY_TEACHER, None),
    ("ogretmen2", "Elif Çelik", Role.DUTY_TEACHER, None),
]
LOCATIONS = [
    ("Giriş", "A blok, zemin kat, ana kapı"),
    ("Koridor", "B blok, 2. kat, doğu koridoru"),
    ("Bahçe", "Arka bahçe, spor sahası yanı"),
    ("Resim Atölyesi", "A blok, 1. kat, 104 numaralı atölye"),
]
ALL_DAY = (time(0, 0), time(23, 59, 59))
SCHEDULES = {
    "Resim Atölyesi": (
        "Görsel sanatlar dersi sürüyor; öğrenciler masalarda el işi yapıyor",
        "makas, maket bıçağı, cetvel, fırça",
    ),
    "Koridor": ("Geçiş alanı; ders veya atölye çalışması yok", ""),
    "Bahçe": ("Teneffüs ve beden eğitimi alanı; top oyunları olağan", "top, ip"),
    "Giriş": ("Giriş çıkış noktası; ziyaretçi kaydı yapılır", ""),
}
SHIFTS = {"ogretmen1": ["Koridor", "Giriş"], "ogretmen2": ["Bahçe", "Resim Atölyesi"]}


def seed(db: Session) -> None:
    settings = get_settings()
    password = settings.seed_password
    if db.scalar(select(User.id).limit(1)) is None and not password:
        password = secrets.token_urlsafe(9)
        log.warning("SEED_PASSWORD is empty; generated demo password: %s", password)

    users: dict[str, User] = {u.username: u for u in db.scalars(select(User))}
    for username, full_name, role, phone in STAFF:
        if username in users:
            continue
        can_login = role != Role.DUTY_TEACHER
        user = User(
            username=username,
            full_name=full_name,
            role=role,
            phone=phone,
            password_hash=hash_password(password) if can_login else None,
        )
        db.add(user)
        users[username] = user

    locations: dict[str, Location] = {loc.name: loc for loc in db.scalars(select(Location))}
    for name, detail in LOCATIONS:
        if name not in locations:
            locations[name] = Location(name=name, detail=detail)
            db.add(locations[name])
    db.flush()

    cameras = {c.name for c in db.scalars(select(Camera))}
    for name in locations:
        if f"{name} kamerası" not in cameras:
            db.add(Camera(name=f"{name} kamerası", location_id=locations[name].id))

    if db.scalar(select(ZoneSchedule.id).limit(1)) is None:
        for name, (activity, objects) in SCHEDULES.items():
            db.add(
                ZoneSchedule(
                    location_id=locations[name].id,
                    weekday=None,
                    start=ALL_DAY[0],
                    end=ALL_DAY[1],
                    activity=activity,
                    expected_objects=objects,
                )
            )
    if db.scalar(select(DutyShift.id).limit(1)) is None:
        for username, places in SHIFTS.items():
            for place in places:
                db.add(
                    DutyShift(
                        teacher_id=users[username].id,
                        location_id=locations[place].id,
                        weekday=None,
                        start=ALL_DAY[0],
                        end=ALL_DAY[1],
                    )
                )
    db.commit()
