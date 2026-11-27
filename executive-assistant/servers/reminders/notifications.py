"""Notification delivery. ConsoleNotifier logs + records to the outbox table.

Add real channels (email, Telegram, push...) by implementing `send` and routing on `channel`.
"""
from __future__ import annotations

import logging
from typing import Protocol

from core.timeutil import to_utc_iso, utcnow
from storage.models import Database

log = logging.getLogger("reminders")


class Notifier(Protocol):
    def send(self, channel: str, message: str) -> None: ...


class ConsoleNotifier:
    def __init__(self, db: Database):
        self.db = db

    def send(self, channel: str, message: str) -> None:
        log.info("[reminder:%s] %s", channel, message)
        self.db.execute("INSERT INTO outbox (channel, message, created_at) VALUES (?,?,?)",
                        (channel, message, to_utc_iso(utcnow())))
