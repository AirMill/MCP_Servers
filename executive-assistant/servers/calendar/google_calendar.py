"""Calendar access. DummyCalendarClient is an in-memory fake; RealCalendarClient is a stub."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, time, timedelta, tzinfo
from typing import Protocol

from core.timeutil import to_utc_iso, utcnow


@dataclass
class Event:
    id: str
    title: str
    start: datetime
    end: datetime
    attendees: list[str] = field(default_factory=list)
    location: str = ""

    def to_dict(self) -> dict:
        return {"id": self.id, "title": self.title, "start": to_utc_iso(self.start),
                "end": to_utc_iso(self.end), "attendees": self.attendees, "location": self.location}


class CalendarClient(Protocol):
    def list_events(self, start: datetime, end: datetime) -> list[Event]: ...
    def create_event(self, title: str, start: datetime, end: datetime,
                     attendees: list[str] | None = None, location: str = "") -> Event: ...
    def delete_event(self, event_id: str) -> bool: ...


class DummyCalendarClient:
    def __init__(self, tz: tzinfo):
        self._events: list[Event] = []
        self._next = 1
        base = utcnow().astimezone(tz).date() + timedelta(days=1)

        def at(day_offset: int, hour: int, minute: int = 0) -> datetime:
            d = base + timedelta(days=day_offset)
            return datetime.combine(d, time(hour, minute), tzinfo=tz)

        self.create_event("Team sync", at(0, 10), at(0, 11), ["team@example.com"])
        self.create_event("Design review", at(0, 14), at(0, 15, 30), ["dana@acme.example"])
        self.create_event("1:1 with Alex", at(1, 9, 30), at(1, 10), ["alex@example.com"])
        self.create_event("Lunch with Sam", at(1, 12), at(1, 13), location="Café Central")

    def list_events(self, start: datetime, end: datetime) -> list[Event]:
        return sorted((e for e in self._events if e.end > start and e.start < end),
                      key=lambda e: e.start)

    def create_event(self, title: str, start: datetime, end: datetime,
                     attendees: list[str] | None = None, location: str = "") -> Event:
        ev = Event(f"evt-{self._next}", title, start, end, attendees or [], location)
        self._next += 1
        self._events.append(ev)
        return ev

    def delete_event(self, event_id: str) -> bool:
        before = len(self._events)
        self._events = [e for e in self._events if e.id != event_id]
        return len(self._events) < before


class RealCalendarClient:
    """TODO: implement with google-api-python-client (calendar scope), tokens in credentials/."""

    def __init__(self) -> None:
        raise NotImplementedError("RealCalendarClient is not implemented yet; set USE_DUMMY_APIS=true")
