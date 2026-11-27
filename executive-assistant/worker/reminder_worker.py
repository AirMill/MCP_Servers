"""Background process that delivers due reminders.

Run next to the MCP server:  python -m worker.reminder_worker
(They share the SQLite file; WAL mode makes that safe.)
"""
from __future__ import annotations

import logging
import time
from datetime import datetime

from core.context import AppContext, build_context
from core.timeutil import utcnow
from servers.reminders.scheduler import ReminderScheduler

log = logging.getLogger("worker")


def run_once(ctx: AppContext, now: datetime | None = None) -> int:
    """Deliver every due reminder once. Returns how many were delivered."""
    now = now or utcnow()
    scheduler = ReminderScheduler(ctx.db)
    delivered = 0
    for r in scheduler.due(now):
        try:
            ctx.notifier.send(r["channel"], r["message"])
        except Exception:  # noqa: BLE001 - leave it pending and retry next tick
            log.exception("failed to deliver reminder %s", r["id"])
            continue
        scheduler.mark_fired(r["id"], now)
        delivered += 1
    return delivered


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(message)s")
    ctx = build_context()
    log.info("reminder worker started (every %ss)", ctx.settings.worker_interval_seconds)
    while True:
        n = run_once(ctx)
        if n:
            log.info("delivered %d reminder(s)", n)
        time.sleep(ctx.settings.worker_interval_seconds)


if __name__ == "__main__":
    main()
