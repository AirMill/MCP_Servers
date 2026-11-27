"""Free-time computation (pure logic, no I/O)."""
from __future__ import annotations

from datetime import date, datetime, time, timedelta, tzinfo

from servers.calendar.google_calendar import Event


def find_free_slots(events: list[Event], start_day: date, end_day: date, duration: timedelta,
                    tz: tzinfo, work_start: time = time(9), work_end: time = time(17),
                    ) -> list[tuple[datetime, datetime]]:
    """Return free windows (>= duration) inside working hours, weekdays only.

    Each window is a maximal gap between meetings, so a 3h gap is returned once,
    not as many 30-minute slices.
    """
    busy = sorted(((e.start.astimezone(tz), e.end.astimezone(tz)) for e in events))
    windows: list[tuple[datetime, datetime]] = []
    day = start_day
    while day <= end_day:
        if day.weekday() < 5:
            cursor = datetime.combine(day, work_start, tzinfo=tz)
            day_end = datetime.combine(day, work_end, tzinfo=tz)
            for b_start, b_end in busy:
                if b_end <= cursor or b_start >= day_end:
                    continue
                if b_start - cursor >= duration:
                    windows.append((cursor, b_start))
                cursor = max(cursor, b_end)
            if day_end - cursor >= duration:
                windows.append((cursor, day_end))
        day += timedelta(days=1)
    return windows
