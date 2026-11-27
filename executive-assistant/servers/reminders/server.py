"""Reminder tools. Delivery is done by worker/reminder_worker.py, not by the MCP server."""
from __future__ import annotations

from core.context import AppContext
from core.timeutil import get_tz, parse_dt, utcnow
from core.tooling import READ_ONLY, WRITE
from servers.reminders.scheduler import ReminderScheduler


class ReminderService:
    def __init__(self, ctx: AppContext):
        self.tz = get_tz(ctx.settings.timezone)
        self.scheduler = ReminderScheduler(ctx.db)

    def create(self, message: str, due_at: str, channel: str = "console") -> dict:
        due = parse_dt(due_at, self.tz)
        if due <= utcnow():
            return {"error": "due_at is in the past"}
        return self.scheduler.create(message, due, channel)

    def list(self, status: str = "pending") -> list[dict]:
        return self.scheduler.list(status)

    def cancel(self, reminder_id: int) -> dict:
        return {"cancelled": self.scheduler.cancel(reminder_id)}


def register(mcp, ctx: AppContext) -> ReminderService:
    svc = ReminderService(ctx)

    @mcp.tool(annotations=WRITE)
    def reminders_create(message: str, due_at: str, channel: str = "console") -> dict:
        """Schedule a reminder. due_at is ISO-8601 (naive times use the configured timezone)."""
        return svc.create(message, due_at, channel)

    @mcp.tool(annotations=READ_ONLY)
    def reminders_list(status: str = "pending") -> list[dict]:
        """List reminders by status: pending, fired or cancelled."""
        return svc.list(status)

    @mcp.tool(annotations=WRITE)
    def reminders_cancel(reminder_id: int) -> dict:
        """Cancel a pending reminder."""
        return svc.cancel(reminder_id)

    return svc


if __name__ == "__main__":  # python -m servers.reminders.server
    from core.app import serve_single
    serve_single("reminders", register)
