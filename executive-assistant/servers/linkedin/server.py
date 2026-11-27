"""LinkedIn tools: look up people, read messages; sending is approval-gated."""
from __future__ import annotations

from core.context import AppContext
from core.tooling import GATED_EXTERNAL, READ_EXTERNAL


class LinkedInService:
    def __init__(self, ctx: AppContext):
        self.ctx, self.client = ctx, ctx.linkedin
        ctx.approvals.register_executor("linkedin.send_message", self._execute_send)

    def send_message(self, recipient: str, message: str) -> dict:
        return self.ctx.approvals.gate(
            tool="linkedin_send_message", action="linkedin.send_message",
            payload={"recipient": recipient, "message": message},
            summary=f"Send LinkedIn message to {recipient}", run=self._execute_send)

    def _execute_send(self, payload: dict) -> dict:
        return self.client.send_message(payload["recipient"], payload["message"])


def register(mcp, ctx: AppContext) -> LinkedInService:
    svc = LinkedInService(ctx)

    @mcp.tool(annotations=READ_EXTERNAL)
    def linkedin_lookup_profile(name: str) -> list[dict]:
        """Look up LinkedIn profiles by (partial) name."""
        return svc.client.lookup_profile(name)

    @mcp.tool(annotations=READ_EXTERNAL)
    def linkedin_list_messages(limit: int = 10) -> list[dict]:
        """List recent LinkedIn messages."""
        return svc.client.list_messages(limit)

    @mcp.tool(annotations=GATED_EXTERNAL)
    def linkedin_send_message(recipient: str, message: str) -> dict:
        """Request sending a LinkedIn message. Queued for the user's approval; not sent immediately."""
        return svc.send_message(recipient, message)

    return svc


if __name__ == "__main__":  # python -m servers.linkedin.server
    from core.app import serve_single
    serve_single("linkedin", register)
