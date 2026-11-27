"""Draft storage. Drafts live in our DB so Claude can iterate before anything is sent."""
from __future__ import annotations

from core.timeutil import to_utc_iso, utcnow
from storage.models import Database


class DraftStore:
    def __init__(self, db: Database):
        self.db = db

    def create(self, to: str, subject: str, body: str, in_reply_to: str | None = None) -> dict:
        draft_id = self.db.execute(
            "INSERT INTO drafts (to_addr, subject, body, in_reply_to, created_at) VALUES (?,?,?,?,?)",
            (to, subject, body, in_reply_to, to_utc_iso(utcnow())),
        ).lastrowid
        return self.get(draft_id)  # type: ignore[return-value]

    def get(self, draft_id: int) -> dict | None:
        return self.db.one("SELECT * FROM drafts WHERE id = ?", (draft_id,))

    def list(self, status: str = "draft") -> list[dict]:
        return self.db.query("SELECT * FROM drafts WHERE status = ? ORDER BY id DESC", (status,))

    def mark_sent(self, draft_id: int) -> None:
        self.db.execute("UPDATE drafts SET status = 'sent' WHERE id = ?", (draft_id,))
