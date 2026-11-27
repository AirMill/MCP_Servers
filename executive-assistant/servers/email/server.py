"""Email tools: search/read the inbox, write drafts, send (approval-gated)."""
from __future__ import annotations

from core.context import AppContext
from core.tooling import GATED_EXTERNAL, READ_EXTERNAL, READ_ONLY, WRITE
from servers.email.drafts import DraftStore


class EmailService:
    def __init__(self, ctx: AppContext):
        self.ctx = ctx
        self.gmail = ctx.gmail
        self.drafts = DraftStore(ctx.db)
        ctx.approvals.register_executor("email.send_draft", self._execute_send)

    def search(self, query: str, limit: int = 10) -> list[dict]:
        return [m.to_dict(full=False) for m in self.gmail.search(query, limit)]

    def read(self, message_id: str) -> dict:
        msg = self.gmail.get(message_id)
        return msg.to_dict() if msg else {"error": f"message {message_id!r} not found"}

    def create_draft(self, to: str, subject: str, body: str, in_reply_to: str | None = None) -> dict:
        return self.drafts.create(to, subject, body, in_reply_to)

    def list_drafts(self) -> list[dict]:
        return self.drafts.list()

    def send_draft(self, draft_id: int) -> dict:
        draft = self.drafts.get(draft_id)
        if draft is None:
            return {"error": f"draft {draft_id} not found"}
        if draft["status"] != "draft":
            return {"error": f"draft {draft_id} is already {draft['status']}"}
        return self.ctx.approvals.gate(
            tool="email_send_draft", action="email.send_draft",
            payload={"draft_id": draft_id},
            summary=f"Send email to {draft['to_addr']} — “{draft['subject']}”",
            run=self._execute_send,
        )

    def _execute_send(self, payload: dict) -> dict:
        draft = self.drafts.get(payload["draft_id"])
        if draft is None or draft["status"] != "draft":
            raise ValueError("draft no longer exists or was already sent")
        result = self.gmail.send(draft["to_addr"], draft["subject"], draft["body"], draft["in_reply_to"])
        self.drafts.mark_sent(draft["id"])
        return {"sent": True, **result}


def register(mcp, ctx: AppContext) -> EmailService:
    svc = EmailService(ctx)

    @mcp.tool(annotations=READ_EXTERNAL)
    def email_search(query: str, limit: int = 10) -> list[dict]:
        """Search the inbox. Matches sender, subject and body; empty query lists recent mail.
        Returns summaries (id, sender, subject, snippet, unread). Use email_read for the full body."""
        return svc.search(query, limit)

    @mcp.tool(annotations=READ_EXTERNAL)
    def email_read(message_id: str) -> dict:
        """Read one email in full by its id (from email_search)."""
        return svc.read(message_id)

    @mcp.tool(annotations=WRITE)
    def email_create_draft(to: str, subject: str, body: str, in_reply_to: str | None = None) -> dict:
        """Save an email draft. Nothing is sent. Show the draft to the user, revise if asked,
        and only then call email_send_draft."""
        return svc.create_draft(to, subject, body, in_reply_to)

    @mcp.tool(annotations=READ_ONLY)
    def email_list_drafts() -> list[dict]:
        """List unsent drafts."""
        return svc.list_drafts()

    @mcp.tool(annotations=GATED_EXTERNAL)
    def email_send_draft(draft_id: int) -> dict:
        """Request sending a draft. This does NOT send immediately: it queues the email for the
        user's approval and returns an approval_id. Tell the user it is waiting for approval."""
        return svc.send_draft(draft_id)

    return svc


if __name__ == "__main__":  # standalone debugging: python -m servers.email.server
    from core.app import serve_single
    serve_single("email", register)
