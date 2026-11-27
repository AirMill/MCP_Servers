# executive-assistant (MCP server)

One remote MCP endpoint that gives Claude an executive assistant: email, calendar, reminders,
notes/contacts, GitHub and LinkedIn. All external APIs are **dummy fakes** for now
(`USE_DUMMY_APIS=true`); swap in the `Real*Client` classes one at a time.

## Quick start

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
python -m pytest                 # 23 tests
python -m core.app               # http://127.0.0.1:8000/mcp
python -m worker.reminder_worker # separate terminal: delivers due reminders
```

## Layout

| Path | Purpose |
|---|---|
| `core/app.py` | Builds the single MCP endpoint, `/health`, and the `/approvals` routes |
| `core/approvals.py` | Approval queue (also a CLI: `python -m core.approvals list`) |
| `core/policy.py`, `config/permissions.yaml` | Which tools run freely vs. need approval; table access rules |
| `core/auth.py` | Bearer-token middleware |
| `servers/<name>/server.py` | Tool definitions (`register(mcp, ctx)`) + a testable `*Service` class |
| `servers/<name>/*_client.py` | Dummy + Real API clients (Gmail, Calendar, GitHub, LinkedIn) |
| `storage/` | SQLite layer; schema lives in `storage/migrations/*.sql` |
| `worker/reminder_worker.py` | Background delivery loop |

## Safety model

* Tools tagged `approval` in `permissions.yaml` (send email, delete event, create GitHub issue,
  send LinkedIn message) **only queue** the action and return an `approval_id`.
* A human approves with `POST /approvals/<id>/approve` or `python -m core.approvals approve <id>`.
  There is no MCP tool for approving, so Claude cannot approve its own requests.
* Tools missing from `permissions.yaml` default to `approval` (fail closed).
* The database server has no raw-SQL tool; only fixed parameterised queries, filtered per table.
* The server refuses to bind to a non-local interface unless `MCP_AUTH_TOKEN` is set.

## Connecting to Claude

Claude needs a **public HTTPS URL** (e.g. `https://your-domain/mcp`; for local dev use a tunnel
such as cloudflared or ngrok). Auth options:

1. **Static header** (what this repo implements): set `MCP_AUTH_TOKEN`, and enter it as a request
   header when adding the connector. Claude's docs list this as a beta feature configured by an
   organization admin, so availability depends on your plan.
2. **OAuth**: the SDK supports `auth=` / `token_verifier=` on `MCPServer`. Needed if static headers
   aren't available to you. Self-hosted OAuth with claude.ai has had reported issues; test early.

Behind a domain name, also consider passing `transport_security=` (DNS-rebinding allow-list) to
`streamable_http_app()` in `core/app.py`.

## Adding a new integration

1. `servers/foo/client.py` — Protocol, `DummyFooClient`, `RealFooClient` (stub).
2. `servers/foo/server.py` — a `FooService` plus `register(mcp, ctx)`; use
   `ctx.approvals.gate(...)` for anything with side effects outside this machine.
3. Add the client to `core/context.py`, the module to `ALL_SERVERS` in `core/app.py`,
   and the tool names + tiers to `config/permissions.yaml`.
4. Add `tests/test_foo.py`.

## Going real (suggested order)

Calendar (read-only first) → Gmail (`gmail.readonly`, then `gmail.send`) → GitHub → LinkedIn.
Keep OAuth tokens in `credentials/` (git-ignored). Everything stays behind the same approval gate.
