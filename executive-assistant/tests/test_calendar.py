from datetime import date, datetime, time, timedelta, timezone

from servers.calendar.availability import find_free_slots
from servers.calendar.google_calendar import Event
from servers.calendar.server import CalendarService

UTC = timezone.utc
MON = date(2026, 12, 7)  # a Monday


def ev(h1, m1, h2, m2, day=MON):
    return Event("e", "x", datetime.combine(day, time(h1, m1), tzinfo=UTC),
                 datetime.combine(day, time(h2, m2), tzinfo=UTC))


def test_gaps_between_meetings():
    slots = find_free_slots([ev(10, 0, 11, 0), ev(14, 0, 15, 30)], MON, MON, timedelta(minutes=30), UTC)
    spans = [(a.hour, a.minute, b.hour, b.minute) for a, b in slots]
    assert spans == [(9, 0, 10, 0), (11, 0, 14, 0), (15, 30, 17, 0)]


def test_duration_filters_short_gaps():
    slots = find_free_slots([ev(9, 30, 16, 30)], MON, MON, timedelta(hours=1), UTC)
    assert slots == []  # 30min before and 30min after: too short


def test_overlapping_meetings_are_merged():
    slots = find_free_slots([ev(9, 0, 12, 0), ev(10, 0, 11, 0)], MON, MON, timedelta(minutes=30), UTC)
    assert [(a.hour, b.hour) for a, b in slots] == [(12, 17)]  # nested meeting must not reopen 11:00


def test_weekends_are_skipped():
    sat, sun = date(2026, 12, 12), date(2026, 12, 13)
    assert find_free_slots([], sat, sun, timedelta(minutes=30), UTC) == []


def test_service_create_list_and_delete_gate(ctx):
    svc = CalendarService(ctx)
    created = svc.create_event("Planning", "2026-12-08T09:00", "2026-12-08T10:00", ["a@b.example"])
    assert svc.list_events("2026-12-08T00:00", "2026-12-09T00:00")[0]["title"] == "Planning"
    assert "error" in svc.create_event("Bad", "2026-12-08T10:00", "2026-12-08T09:00")
    res = svc.delete_event(created["id"])
    assert res["status"] == "pending_approval"
    assert svc.list_events("2026-12-08T00:00", "2026-12-09T00:00")  # still there
    ctx.approvals.approve(res["approval_id"])
    assert svc.list_events("2026-12-08T00:00", "2026-12-09T00:00") == []


def test_find_free_slots_tool_validates_range(ctx):
    svc = CalendarService(ctx)
    assert "error" in svc.find_free_slots("2026-12-10", "2026-12-01")[0]
    assert svc.find_free_slots("2026-12-08", "2026-12-08", 60)
