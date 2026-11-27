"""AppContext: everything a tool needs, built once at startup and passed to each server."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from config.settings import Settings
from core.approvals import ApprovalStore
from core.policy import Policy
from core.timeutil import get_tz
from servers.calendar.google_calendar import DummyCalendarClient, RealCalendarClient
from servers.email.gmail_client import DummyGmailClient, RealGmailClient
from servers.github.client import DummyGitHubClient, RealGitHubClient
from servers.linkedin.client import DummyLinkedInClient, RealLinkedInClient
from servers.reminders.notifications import ConsoleNotifier
from storage.models import Database


@dataclass
class AppContext:
    settings: Settings
    db: Database
    policy: Policy
    approvals: ApprovalStore
    gmail: Any
    calendar: Any
    github: Any
    linkedin: Any
    notifier: Any


def build_context(settings: Settings | None = None) -> AppContext:
    settings = settings or Settings.from_env()
    db = Database(settings.db_path)
    policy = Policy.load(settings.permissions_path)
    if settings.use_dummy_apis:
        gmail, calendar = DummyGmailClient(), DummyCalendarClient(get_tz(settings.timezone))
        github, linkedin = DummyGitHubClient(), DummyLinkedInClient()
    else:
        gmail, calendar = RealGmailClient(), RealCalendarClient()
        github, linkedin = RealGitHubClient(), RealLinkedInClient()
    return AppContext(
        settings=settings, db=db, policy=policy,
        approvals=ApprovalStore(db, policy),
        gmail=gmail, calendar=calendar, github=github, linkedin=linkedin,
        notifier=ConsoleNotifier(db),
    )
