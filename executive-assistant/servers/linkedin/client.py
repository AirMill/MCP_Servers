"""LinkedIn access (added beyond the original backbone). Dummy fake + real stub.

Note: LinkedIn's official API is heavily restricted; a real integration will likely be
partial (or go through an approved partner). The dummy lets you build the workflow first.
"""
from __future__ import annotations

from typing import Protocol


class LinkedInClient(Protocol):
    def lookup_profile(self, name: str) -> list[dict]: ...
    def list_messages(self, limit: int = 10) -> list[dict]: ...
    def send_message(self, recipient: str, message: str) -> dict: ...


class DummyLinkedInClient:
    def __init__(self) -> None:
        self.sent: list[dict] = []
        self._profiles = [
            {"name": "Dana Kowalski", "headline": "VP Product at Acme", "location": "Berlin", "mutual_connections": 12},
            {"name": "Sam Lee", "headline": "Founder at Startup Co", "location": "Remote", "mutual_connections": 3},
            {"name": "Priya Nair", "headline": "Staff Engineer at CloudHost", "location": "London", "mutual_connections": 7},
        ]
        self._messages = [
            {"id": "li1", "from": "Priya Nair", "text": "Great talk yesterday — could we connect?", "unread": True},
            {"id": "li2", "from": "Recruiter Bot", "text": "We have an exciting opportunity...", "unread": False},
        ]

    def lookup_profile(self, name: str) -> list[dict]:
        q = name.lower().strip()
        return [p for p in self._profiles if q in p["name"].lower()]

    def list_messages(self, limit: int = 10) -> list[dict]:
        return self._messages[:limit]

    def send_message(self, recipient: str, message: str) -> dict:
        record = {"id": f"li-sent-{len(self.sent) + 1}", "to": recipient, "text": message}
        self.sent.append(record)
        return record


class RealLinkedInClient:
    """TODO: implement against whatever LinkedIn access you are approved for."""

    def __init__(self) -> None:
        raise NotImplementedError("RealLinkedInClient is not implemented yet; set USE_DUMMY_APIS=true")
