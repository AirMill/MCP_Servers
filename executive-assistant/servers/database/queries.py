"""Fixed, parameterised queries. There is intentionally no raw-SQL tool."""
from __future__ import annotations

from core.policy import Policy
from core.timeutil import to_utc_iso, utcnow
from servers.database.permissions import ensure
from storage.models import Database


class Queries:
    def __init__(self, db: Database, policy: Policy):
        self.db, self.policy = db, policy

    def save_note(self, title: str, body: str = "", tags: str = "") -> dict:
        ensure(self.policy, "notes", "write")
        nid = self.db.execute("INSERT INTO notes (title, body, tags, created_at) VALUES (?,?,?,?)",
                              (title, body, tags, to_utc_iso(utcnow()))).lastrowid
        return self.db.one("SELECT * FROM notes WHERE id = ?", (nid,))  # type: ignore[return-value]

    def search_notes(self, query: str, limit: int = 20) -> list[dict]:
        ensure(self.policy, "notes", "read")
        like = f"%{query}%"
        return self.db.query(
            "SELECT * FROM notes WHERE title LIKE ? OR body LIKE ? OR tags LIKE ? "
            "ORDER BY id DESC LIMIT ?", (like, like, like, limit))

    def add_contact(self, name: str, email: str = "", company: str = "", notes: str = "") -> dict:
        ensure(self.policy, "contacts", "write")
        cid = self.db.execute(
            "INSERT INTO contacts (name, email, company, notes, created_at) VALUES (?,?,?,?,?)",
            (name, email, company, notes, to_utc_iso(utcnow()))).lastrowid
        return self.db.one("SELECT * FROM contacts WHERE id = ?", (cid,))  # type: ignore[return-value]

    def find_contacts(self, query: str, limit: int = 20) -> list[dict]:
        ensure(self.policy, "contacts", "read")
        like = f"%{query}%"
        return self.db.query(
            "SELECT * FROM contacts WHERE name LIKE ? OR email LIKE ? OR company LIKE ? "
            "ORDER BY name LIMIT ?", (like, like, like, limit))
