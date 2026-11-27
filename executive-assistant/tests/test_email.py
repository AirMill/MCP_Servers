from servers.email.server import EmailService


def test_search_and_read(ctx):
    svc = EmailService(ctx)
    hits = svc.search("roadmap")
    assert hits and "body" not in hits[0] and "snippet" in hits[0]
    assert "45 minutes" in svc.read(hits[0]["id"])["body"]
    assert "error" in svc.read("nope")


def test_drafting_does_not_send(ctx):
    svc = EmailService(ctx)
    d = svc.create_draft("dana@acme.example", "Re: roadmap", "Thursday works.")
    assert d["status"] == "draft"
    assert ctx.gmail.sent == []


def test_send_is_gated_until_approved(ctx):
    svc = EmailService(ctx)
    d = svc.create_draft("dana@acme.example", "Re: roadmap", "Thursday works.")
    res = svc.send_draft(d["id"])
    assert res["status"] == "pending_approval"
    assert ctx.gmail.sent == []                      # nothing sent yet
    out = ctx.approvals.approve(res["approval_id"])  # the human step
    assert out["status"] == "approved"
    assert len(ctx.gmail.sent) == 1
    assert svc.drafts.get(d["id"])["status"] == "sent"
    assert "error" in svc.send_draft(d["id"])        # can't send twice


def test_unknown_draft(ctx):
    assert "error" in EmailService(ctx).send_draft(999)
