"""Gmail access. DummyGmailClient is an in-memory fake; RealGmailClient is a stub to fill in."""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Protocol


@dataclass
class EmailMessage:
    id: str
    sender: str
    to: str
    subject: str
    body: str
    received_at: str
    unread: bool = True
    labels: list[str] = field(default_factory=lambda: ["INBOX"])

    def to_dict(self, full: bool = True) -> dict:
        d = asdict(self)
        if not full:
            d["snippet"] = self.body[:120]
            del d["body"]
        return d


class GmailClient(Protocol):
    def search(self, query: str, limit: int = 10) -> list[EmailMessage]: ...
    def get(self, message_id: str) -> EmailMessage | None: ...
    def send(self, to: str, subject: str, body: str, in_reply_to: str | None = None) -> dict: ...


class DummyGmailClient:
    def __init__(self) -> None:
        self.sent: list[dict] = []
        self._messages = [
            EmailMessage("m1", "Dana Kowalski <dana@acme.example>", "me@example.com",
                         "Q4 roadmap review", "Can we meet this week to go over the Q4 roadmap? "
                         "I'd like 45 minutes.", "2026-11-25T09:12:00+00:00"),
            EmailMessage("m2", "GitHub <noreply@github.example>", "me@example.com",
                         "[mcp-server] PR #42 needs your review", "Alex requested your review "
                         "on 'Add retry logic'.", "2026-11-25T14:03:00+00:00"),
            EmailMessage("m3", "Billing <billing@cloudhost.example>", "me@example.com",
                         "Invoice #8841 due Friday", "Your invoice for November is attached. "
                         "Payment is due Friday.", "2026-11-24T07:45:00+00:00", unread=False),
            EmailMessage("m4", "Sam Lee <sam@startup.example>", "me@example.com",
                         "Intro: partnership idea", "Hi! I'd love to chat about a possible "
                         "partnership. Free next Tuesday?", "2026-11-26T16:30:00+00:00"),
            EmailMessage("m5", "LinkedIn <jobs@linkedin.example>", "me@example.com",
                         "5 new jobs for you", "Senior engineer roles matching your profile.",
                         "2026-11-23T05:00:00+00:00", unread=False, labels=["INBOX", "PROMOTIONS"]),
        ]

    def search(self, query: str, limit: int = 10) -> list[EmailMessage]:
        q = query.lower().strip()
        hits = [m for m in self._messages
                if not q or q in m.subject.lower() or q in m.body.lower() or q in m.sender.lower()]
        return sorted(hits, key=lambda m: m.received_at, reverse=True)[:limit]

    def get(self, message_id: str) -> EmailMessage | None:
        return next((m for m in self._messages if m.id == message_id), None)

    def send(self, to: str, subject: str, body: str, in_reply_to: str | None = None) -> dict:
        record = {"id": f"sent-{len(self.sent) + 1}", "to": to, "subject": subject,
                  "body": body, "in_reply_to": in_reply_to}
        self.sent.append(record)
        return {"message_id": record["id"], "to": to}


class RealGmailClient:
    """TODO: implement with google-api-python-client (gmail.readonly + gmail.send scopes).

    Keep OAuth tokens in credentials/ (git-ignored) and implement the GmailClient protocol.
    """

    def __init__(self) -> None:
        raise NotImplementedError("RealGmailClient is not implemented yet; set USE_DUMMY_APIS=true")
