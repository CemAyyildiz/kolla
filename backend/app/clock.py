"""Single source of time so tests can move the clock."""

from datetime import UTC, datetime
from zoneinfo import ZoneInfo

_override: datetime | None = None


def now() -> datetime:
    """Naive UTC timestamp (what the database stores)."""
    if _override is not None:
        return _override
    return datetime.now(UTC).replace(tzinfo=None)


def set_now(value: datetime | None) -> None:
    global _override
    _override = value


def to_local(value: datetime, tz: str) -> datetime:
    return value.replace(tzinfo=UTC).astimezone(ZoneInfo(tz))


def iso(value: datetime | None) -> str | None:
    return None if value is None else value.replace(microsecond=0).isoformat() + "Z"
