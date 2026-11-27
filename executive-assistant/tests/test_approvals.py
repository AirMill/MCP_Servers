import pytest

from core.approvals import ApprovalError
from servers.email.server import EmailService


def _pending(ctx):
    svc = EmailService(ctx)
    d = svc.create_draft("a@b.example", "Hi", "Body")
    return svc.send_draft(d["id"])["approval_id"]


def test_double_approve_rejected(ctx):
    aid = _pending(ctx)
    ctx.approvals.approve(aid)
    with pytest.raises(ApprovalError):
        ctx.approvals.approve(aid)
    assert len(ctx.gmail.sent) == 1


def test_reject_prevents_execution(ctx):
    aid = _pending(ctx)
    ctx.approvals.reject(aid, "not now")
    with pytest.raises(ApprovalError):
        ctx.approvals.approve(aid)
    assert ctx.gmail.sent == []


def test_unknown_id(ctx):
    with pytest.raises(ApprovalError):
        ctx.approvals.approve("does-not-exist")


def test_executor_failure_is_recorded(ctx):
    ctx.approvals.register_executor("boom", lambda p: 1 / 0)
    res = ctx.approvals.request("boom", {}, "will fail")
    out = ctx.approvals.approve(res["approval_id"])
    assert out["status"] == "failed" and "division" in out["result"]["error"]


def test_unlisted_tool_fails_closed(ctx):
    ran = []
    res = ctx.approvals.gate("brand_new_tool", "x.y", {}, "s", lambda p: ran.append(1) or {})
    assert res["status"] == "pending_approval" and not ran


def test_http_endpoints_need_token(tmp_path):
    from dataclasses import replace
    from starlette.testclient import TestClient
    from config.settings import Settings
    from core.app import build_app
    from core.context import build_context

    settings = Settings(db_path=tmp_path / "h.db", auth_token="s3cret")
    ctx = build_context(settings)
    aid = _pending(ctx)
    with TestClient(build_app(ctx)) as client:
        assert client.get("/health").status_code == 200
        assert client.get("/approvals").status_code == 401
        assert client.post(f"/approvals/{aid}/approve").status_code == 401
        auth = {"Authorization": "Bearer s3cret"}
        assert client.get("/approvals", headers=auth).json()[0]["id"] == aid
        assert client.post(f"/approvals/{aid}/approve", headers=auth).json()["status"] == "approved"
        assert client.post(f"/approvals/{aid}/approve", headers=auth).status_code == 409
        assert client.post("/mcp", json={}).status_code == 401  # MCP endpoint is guarded too
