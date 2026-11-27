"""Calendar tools: list events, find free time, create events, delete (approval-gated)."""
from __future__ import annotations

from datetime import date, datetime, time, timedelta

from core.context import AppContext
from core.timeutil import get_tz, parse_dt
from core.tooling import GATED_EXTERNAL, READ_EXTERNAL, WRITE
from servers.calendar.availability import find_free_slots


class CalendarService:
    def __init__(self, ctx: AppContext):
        self.ctx = ctx
        self.client = ctx.calendar
        self.tz = get_tz(ctx.settings.timezone)
        ctx.approvals.register_executor("calendar.delete_event", self._execute_delete)

    def list_events(self, start: str, end: str) -> list[dict]:
        return [e.to_dict() for e in self.client.list_events(parse_dt(start, self.tz), parse_dt(end, self.tz))]

    def find_free_slots(self, date_from: str, date_to: str, duration_minutes: int = 30) -> list[dict]:
        d0, d1 = date.fromisoformat(date_from), date.fromisoformat(date_to)
        if d1 < d0 or (d1 - d0).days > 31:
            return [{"error": "date_to must be on/after date_from and within 31 days"}]
        lo = datetime.combine(d0, time.min, tzinfo=self.tz)
        hi = datetime.combine(d1 + timedelta(days=1), time.min, tzinfo=self.tz)
        s = self.ctx.settings
        windows = find_free_slots(
            self.client.list_events(lo, hi), d0, d1, timedelta(minutes=duration_minutes), self.tz,
            time(s.work_start_hour), time(s.work_end_hour))
        return [{"start": a.isoformat(timespec="minutes"), "end": b.isoformat(timespec="minutes")}
                for a, b in windows]

    def create_event(self, title: str, start: str, end: str,
                     attendees: list[str] | None = None, location: str = "") -> dict:
        s, e = parse_dt(start, self.tz), parse_dt(end, self.tz)
        if e <= s:
            return {"error": "end must be after start"}
        return self.client.create_event(title, s, e, attendees, location).to_dict()

    def delete_event(self, event_id: str) -> dict:
        return self.ctx.approvals.gate(
            tool="calendar_delete_event", action="calendar.delete_event",
            payload={"event_id": event_id},
            summary=f"Delete calendar event {event_id}", run=self._execute_delete)

    def _execute_delete(self, payload: dict) -> dict:
        return {"deleted": self.client.delete_event(payload["event_id"])}


def register(mcp, ctx: AppContext) -> CalendarService:
    svc = CalendarService(ctx)

    @mcp.tool(annotations=READ_EXTERNAL)
    def calendar_list_events(start: str, end: str) -> list[dict]:
        """List events between two ISO-8601 datetimes, e.g. 2026-12-01T00:00 and 2026-12-02T00:00.
        Datetimes without a timezone are read in the assistant's configured timezone."""
        return svc.list_events(start, end)

    @mcp.tool(annotations=READ_EXTERNAL)
    def calendar_find_free_slots(date_from: str, date_to: str, duration_minutes: int = 30) -> list[dict]:
        """Find open windows (at least duration_minutes long) within working hours on weekdays.
        Dates are YYYY-MM-DD, inclusive. Each result is a whole gap between meetings."""
        return svc.find_free_slots(date_from, date_to, duration_minutes)

    @mcp.tool(annotations=WRITE)
    def calendar_create_event(title: str, start: str, end: str,
                              attendees: list[str] | None = None, location: str = "") -> dict:
        """Create a calendar event (ISO-8601 start/end). Check calendar_find_free_slots first."""
        return svc.create_event(title, start, end, attendees, location)

    @mcp.tool(annotations=GATED_EXTERNAL)
    def calendar_delete_event(event_id: str) -> dict:
        """Request deleting an event. Queues it for the user's approval; does not delete immediately."""
        return svc.delete_event(event_id)

    return svc


if __name__ == "__main__":  # python -m servers.calendar.server
    from core.app import serve_single
    serve_single("calendar", register)
