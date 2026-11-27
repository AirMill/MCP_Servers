"""GitHub tools: read issues/PRs; creating an issue is approval-gated."""
from __future__ import annotations

from core.context import AppContext
from core.tooling import GATED_EXTERNAL, READ_EXTERNAL


class GitHubService:
    def __init__(self, ctx: AppContext):
        self.ctx, self.client = ctx, ctx.github
        ctx.approvals.register_executor("github.create_issue", self._execute_create)

    def create_issue(self, repo: str, title: str, body: str = "") -> dict:
        return self.ctx.approvals.gate(
            tool="github_create_issue", action="github.create_issue",
            payload={"repo": repo, "title": title, "body": body},
            summary=f"Create GitHub issue in {repo}: “{title}”", run=self._execute_create)

    def _execute_create(self, payload: dict) -> dict:
        return self.client.create_issue(payload["repo"], payload["title"], payload.get("body", ""))


def register(mcp, ctx: AppContext) -> GitHubService:
    svc = GitHubService(ctx)

    @mcp.tool(annotations=READ_EXTERNAL)
    def github_list_issues(repo: str, state: str = "open") -> list[dict]:
        """List issues in a repo ('owner/name'). state: open, closed or all."""
        return svc.client.list_issues(repo, state)

    @mcp.tool(annotations=READ_EXTERNAL)
    def github_list_pull_requests(repo: str, state: str = "open") -> list[dict]:
        """List pull requests in a repo ('owner/name'). state: open, closed or all."""
        return svc.client.list_pull_requests(repo, state)

    @mcp.tool(annotations=GATED_EXTERNAL)
    def github_create_issue(repo: str, title: str, body: str = "") -> dict:
        """Request creating an issue. Queued for the user's approval; not created immediately."""
        return svc.create_issue(repo, title, body)

    return svc


if __name__ == "__main__":  # python -m servers.github.server
    from core.app import serve_single
    serve_single("github", register)
