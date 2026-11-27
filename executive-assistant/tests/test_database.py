import pytest

from servers.database.queries import Queries


def test_notes_roundtrip(ctx):
    q = Queries(ctx.db, ctx.policy)
    q.save_note("Launch plan", "ship the MCP server", "work,mcp")
    assert [n["title"] for n in q.search_notes("mcp")] == ["Launch plan"]
    assert q.search_notes("nothing-matches") == []


def test_contacts_roundtrip(ctx):
    q = Queries(ctx.db, ctx.policy)
    q.add_contact("Dana Kowalski", "dana@acme.example", "Acme")
    assert q.find_contacts("acme")[0]["email"] == "dana@acme.example"


def test_search_is_parameterised(ctx):
    q = Queries(ctx.db, ctx.policy)
    q.save_note("safe", "body")
    assert q.search_notes("'; DROP TABLE notes; --") == []
    assert q.search_notes("safe")  # table still exists


def test_denied_table_access(ctx):
    from servers.database.permissions import ensure
    with pytest.raises(PermissionError):
        ensure(ctx.policy, "approvals", "read")
    with pytest.raises(PermissionError):
        ensure(ctx.policy, "reminders", "write")
    with pytest.raises(PermissionError):
        ensure(ctx.policy, "not_listed", "read")  # fail closed
