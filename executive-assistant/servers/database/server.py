"""Notes and contacts: the assistant's own memory, separate from Gmail/Calendar."""
from __future__ import annotations

from core.context import AppContext
from core.tooling import READ_ONLY, WRITE
from servers.database.queries import Queries


def register(mcp, ctx: AppContext) -> Queries:
    q = Queries(ctx.db, ctx.policy)

    @mcp.tool(annotations=WRITE)
    def db_save_note(title: str, body: str = "", tags: str = "") -> dict:
        """Save a note (comma-separated tags optional) to the assistant's notebook."""
        return q.save_note(title, body, tags)

    @mcp.tool(annotations=READ_ONLY)
    def db_search_notes(query: str, limit: int = 20) -> list[dict]:
        """Search saved notes by title, body or tags."""
        return q.search_notes(query, limit)

    @mcp.tool(annotations=WRITE)
    def db_add_contact(name: str, email: str = "", company: str = "", notes: str = "") -> dict:
        """Add a contact to the assistant's address book."""
        return q.add_contact(name, email, company, notes)

    @mcp.tool(annotations=READ_ONLY)
    def db_find_contacts(query: str, limit: int = 20) -> list[dict]:
        """Find contacts by name, email or company."""
        return q.find_contacts(query, limit)

    return q


if __name__ == "__main__":  # python -m servers.database.server
    from core.app import serve_single
    serve_single("database", register)
