"""Human-in-the-loop approval queue.

Tools whose tier is `approval` call `ApprovalStore.gate(...)`. Instead of acting, they
store a pending request and tell Claude the approval_id. A human then approves it via
the HTTP endpoint or the CLI below. There is deliberately NO MCP tool to approve, so the
model cannot approve its own actions.

CLI:  python -m core.approvals list
      python -m core.approvals approve <id>
      python -m core.approvals reject <id>
"""
from __future__ import annotations

import json
import sys
import uuid
from typing import Any, Callable

from core.policy import Policy
from core.timeutil import to_utc_iso, utcnow
from storage.models import Database

Executor = Callable[[dict], dict]


class ApprovalError(Exception):
    pass


class ApprovalStore:
    def __init__(self, db: Database, policy: Policy):
        self.db = db
        self.policy = policy
        self._executors: dict[str, Executor] = {}

    def register_executor(self, action: str, fn: Executor) -> None:
        self._executors[action] = fn

    # -- queueing ---------------------------------------------------------
    def request(self, action: str, payload: dict, summary: str) -> dict:
        approval_id = uuid.uuid4().hex[:12]
        self.db.execute(
            "INSERT INTO approvals (id, action, payload, summary, status, created_at) "
            "VALUES (?, ?, ?, ?, 'pending', ?)",
            (approval_id, action, json.dumps(payload), summary, to_utc_iso(utcnow())),
        )
        return {
            "status": "pending_approval",
            "approval_id": approval_id,
            "summary": summary,
            "message": (
                "This action needs the user's approval and has NOT been performed yet. "
                "Tell the user to approve it (approval_id above) outside of this chat."
            ),
        }

    def gate(self, tool: str, action: str, payload: dict, summary: str,
             run: Executor) -> dict:
        """Run `run(payload)` now if the tool is auto-tier, otherwise queue it."""
        if self.policy.requires_approval(tool):
            return self.request(action, payload, summary)
        return run(payload)

    # -- reading ----------------------------------------------------------
    def get(self, approval_id: str) -> dict | None:
        row = self.db.one("SELECT * FROM approvals WHERE id = ?", (approval_id,))
        if row:
            row["payload"] = json.loads(row["payload"])
            row["result"] = json.loads(row["result"]) if row["result"] else None
        return row

    def list(self, status: str = "pending") -> list[dict]:
        rows = self.db.query(
            "SELECT id, action, summary, status, created_at FROM approvals "
            "WHERE status = ? ORDER BY created_at", (status,))
        return rows

    # -- deciding (human side only) ---------------------------------------
    def approve(self, approval_id: str) -> dict:
        rec = self.get(approval_id)
        if rec is None:
            raise ApprovalError(f"approval {approval_id!r} not found")
        executor = self._executors.get(rec["action"])
        if executor is None:
            raise ApprovalError(f"no executor registered for action {rec['action']!r}")
        # Atomically claim it so a double-click can't execute twice.
        claimed = self.db.execute(
            "UPDATE approvals SET status = 'running' WHERE id = ? AND status = 'pending'",
            (approval_id,),
        ).rowcount
        if not claimed:
            raise ApprovalError(f"approval {approval_id!r} is already {rec['status']}")
        try:
            result: Any = executor(rec["payload"])
            status = "approved"
        except Exception as exc:  # noqa: BLE001 - surface any executor failure to the human
            result, status = {"error": str(exc)}, "failed"
        self.db.execute(
            "UPDATE approvals SET status = ?, decided_at = ?, result = ? WHERE id = ?",
            (status, to_utc_iso(utcnow()), json.dumps(result), approval_id),
        )
        return {"approval_id": approval_id, "status": status, "result": result}

    def reject(self, approval_id: str, reason: str | None = None) -> dict:
        rec = self.get(approval_id)
        if rec is None:
            raise ApprovalError(f"approval {approval_id!r} not found")
        changed = self.db.execute(
            "UPDATE approvals SET status = 'rejected', decided_at = ?, result = ? "
            "WHERE id = ? AND status = 'pending'",
            (to_utc_iso(utcnow()), json.dumps({"reason": reason}), approval_id),
        ).rowcount
        if not changed:
            raise ApprovalError(f"approval {approval_id!r} is already {rec['status']}")
        return {"approval_id": approval_id, "status": "rejected"}


def _cli(argv: list[str]) -> int:
    from core.context import build_context  # imported late: builds clients + executors
    from core.app import build_mcp

    ctx = build_context()
    build_mcp(ctx)  # registers every executor on ctx.approvals
    cmd = argv[0] if argv else "list"
    if cmd == "list":
        for row in ctx.approvals.list():
            print(f"{row['id']}  {row['action']:<22} {row['summary']}")
        return 0
    if cmd in {"approve", "reject"} and len(argv) == 2:
        fn = ctx.approvals.approve if cmd == "approve" else ctx.approvals.reject
        print(json.dumps(fn(argv[1]), indent=2))
        return 0
    print(__doc__)
    return 1


if __name__ == "__main__":
    sys.exit(_cli(sys.argv[1:]))
