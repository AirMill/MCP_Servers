"""Reminder persistence and due-time logic."""
from __future__ import annotations

from datetime import datetime

from core.timeutil import to_utc_iso, utcnow
from storage.models import Database


class ReminderScheduler:
    def __init__(self, db: Database):
        self.db = db

    def create(self, message: str, due_at: datetime, channel: str = "console") -> dict:
        rid = self.db.execute(
            "INSERT INTO reminders (message, due_at, channel, created_at) VALUES (?,?,?,?)",
            (message, to_utc_iso(due_at), channel, to_utc_iso(utcnow())),
        ).lastrowid
        return self.db.one("SELECT * FROM reminders WHERE id = ?", (rid,))  # type: ignore[return-value]

    def list(self, status: str = "pending") -> list[dict]:
        return self.db.query("SELECT * FROM reminders WHERE status = ? ORDER BY due_at", (status,))

    def cancel(self, reminder_id: int) -> bool:
        return self.db.execute(
            "UPDATE reminders SET status = 'cancelled' WHERE id = ? AND status = 'pending'",
            (reminder_id,)).rowcount > 0

    def due(self, now: datetime) -> list[dict]:
        # due_at is stored as UTC ISO-8601 with a fixed format, so string comparison is safe.
        return self.db.query(
            "SELECT * FROM reminders WHERE status = 'pending' AND due_at <= ? ORDER BY due_at",
            (to_utc_iso(now),))

    def mark_fired(self, reminder_id: int, now: datetime) -> None:
        self.db.execute("UPDATE reminders SET status = 'fired', fired_at = ? WHERE id = ?",
                        (to_utc_iso(now), reminder_id))
