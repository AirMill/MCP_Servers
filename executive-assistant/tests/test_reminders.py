from datetime import timedelta

from core.timeutil import utcnow
from servers.reminders.server import ReminderService
from worker.reminder_worker import run_once


def test_create_rejects_past(ctx):
    svc = ReminderService(ctx)
    past = (utcnow() - timedelta(hours=1)).isoformat()
    assert "error" in svc.create("too late", past)


def test_worker_fires_due_reminders_once(ctx):
    svc = ReminderService(ctx)
    soon = (utcnow() + timedelta(minutes=5)).isoformat()
    r = svc.create("call Dana", soon)
    assert run_once(ctx) == 0                                    # not due yet
    assert run_once(ctx, now=utcnow() + timedelta(minutes=6)) == 1
    assert run_once(ctx, now=utcnow() + timedelta(minutes=7)) == 0  # never re-fires
    assert svc.list("fired")[0]["id"] == r["id"]
    assert ctx.db.query("SELECT message FROM outbox")[0]["message"] == "call Dana"


def test_cancel(ctx):
    svc = ReminderService(ctx)
    r = svc.create("nope", (utcnow() + timedelta(hours=1)).isoformat())
    assert svc.cancel(r["id"]) == {"cancelled": True}
    assert svc.cancel(r["id"]) == {"cancelled": False}
    assert run_once(ctx, now=utcnow() + timedelta(hours=2)) == 0
