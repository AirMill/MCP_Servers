"""Small datetime helpers. Everything stored in the DB is UTC ISO-8601."""
from __future__ import annotations

from datetime import datetime, timezone, tzinfo
from zoneinfo import ZoneInfo


def get_tz(name: str) -> tzinfo:
    return timezone.utc if name.upper() == "UTC" else ZoneInfo(name)


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def parse_dt(value: str, tz: tzinfo) -> datetime:
    """Parse an ISO-8601 string. Naive values are interpreted in `tz`."""
    dt = datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
    return dt.replace(tzinfo=tz) if dt.tzinfo is None else dt


def to_utc_iso(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).isoformat(timespec="seconds")
