"""Assembles every server into ONE MCP endpoint (so claude.ai needs a single connector URL).

Run:  python -m core.app            -> http://HOST:PORT/mcp   (streamable HTTP)
      GET  /health                  -> liveness
      GET  /approvals               -> pending approvals        (human only, needs token)
      POST /approvals/<id>/approve  -> approve and execute      (human only, needs token)
      POST /approvals/<id>/reject   -> reject                   (human only, needs token)
"""
from __future__ import annotations

import logging
from typing import Callable

from mcp.server.mcpserver import MCPServer
from starlette.applications import Starlette
from starlette.requests import Request
from starlette.responses import JSONResponse

from core.approvals import ApprovalError
from core.auth import BearerAuthMiddleware
from core.context import AppContext, build_context
from servers.calendar import server as calendar_server
from servers.database import server as database_server
from servers.email import server as email_server
from servers.github import server as github_server
from servers.linkedin import server as linkedin_server
from servers.reminders import server as reminders_server

INSTRUCTIONS = (
    "Executive assistant tools: email, calendar, reminders, notes/contacts, GitHub, LinkedIn. "
    "Read-only tools and drafts are safe to use freely. Tools that send or delete things on the "
    "user's behalf do not act immediately: they return status 'pending_approval' with an "
    "approval_id. When that happens, tell the user what is waiting and that they must approve it "
    "outside this chat. Never claim a pending action was completed."
)

ALL_SERVERS = (email_server, calendar_server, reminders_server, database_server,
               github_server, linkedin_server)

LOOPBACK = {"127.0.0.1", "::1", "localhost"}


def build_mcp(ctx: AppContext) -> MCPServer:
    mcp = MCPServer("executive-assistant", instructions=INSTRUCTIONS)
    for module in ALL_SERVERS:
        module.register(mcp, ctx)
    return mcp


def _approval_routes(ctx: AppContext):
    def guard(request: Request) -> JSONResponse | None:
        # With a token configured the middleware already authenticated the caller.
        # Without one, only allow requests from the local machine.
        if not ctx.settings.auth_token and (request.client is None or request.client.host not in LOOPBACK):
            return JSONResponse({"error": "approvals are local-only until MCP_AUTH_TOKEN is set"}, 403)
        return None

    async def list_pending(request: Request) -> JSONResponse:
        return guard(request) or JSONResponse(ctx.approvals.list())

    async def decide(request: Request) -> JSONResponse:
        if (denied := guard(request)) is not None:
            return denied
        approval_id = request.path_params["approval_id"]
        verb = request.path_params["verb"]
        try:
            if verb == "approve":
                return JSONResponse(ctx.approvals.approve(approval_id))
            return JSONResponse(ctx.approvals.reject(approval_id))
        except ApprovalError as exc:
            return JSONResponse({"error": str(exc)}, 409)

    async def health(_: Request) -> JSONResponse:
        return JSONResponse({"status": "ok"})

    return health, list_pending, decide


def build_app(ctx: AppContext | None = None) -> Starlette:
    ctx = ctx or build_context()
    mcp = build_mcp(ctx)
    app = mcp.streamable_http_app(stateless_http=True, json_response=True, host=ctx.settings.host)
    health, list_pending, decide = _approval_routes(ctx)
    app.add_route("/health", health, methods=["GET"])
    app.add_route("/approvals", list_pending, methods=["GET"])
    app.add_route("/approvals/{approval_id}/{verb:str}", decide, methods=["POST"])
    if ctx.settings.auth_token:
        app.add_middleware(BearerAuthMiddleware, token=ctx.settings.auth_token)
    return app


def serve_single(name: str, register: Callable) -> None:
    """Run just one server over stdio (handy for debugging with the MCP inspector)."""
    ctx = build_context()
    mcp = MCPServer(f"executive-assistant-{name}")
    register(mcp, ctx)
    mcp.run("stdio")


def main() -> None:
    import uvicorn

    logging.basicConfig(level=logging.INFO)
    ctx = build_context()
    if not ctx.settings.auth_token and ctx.settings.host not in LOOPBACK:
        raise SystemExit("Refusing to listen on a non-local interface without MCP_AUTH_TOKEN set.")
    uvicorn.run(build_app(ctx), host=ctx.settings.host, port=ctx.settings.port)


if __name__ == "__main__":
    main()
