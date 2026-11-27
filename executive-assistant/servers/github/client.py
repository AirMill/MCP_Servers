"""GitHub access (added beyond the original backbone). Dummy fake + real stub."""
from __future__ import annotations

from typing import Protocol


class GitHubClient(Protocol):
    def list_issues(self, repo: str, state: str = "open") -> list[dict]: ...
    def list_pull_requests(self, repo: str, state: str = "open") -> list[dict]: ...
    def create_issue(self, repo: str, title: str, body: str = "") -> dict: ...


class DummyGitHubClient:
    def __init__(self) -> None:
        self.created: list[dict] = []
        self._issues = [
            {"number": 17, "title": "Crash when config is empty", "state": "open", "author": "alex"},
            {"number": 23, "title": "Add dark mode", "state": "open", "author": "sam"},
            {"number": 9, "title": "Typo in README", "state": "closed", "author": "dana"},
        ]
        self._prs = [
            {"number": 42, "title": "Add retry logic", "state": "open", "author": "alex", "review_requested": True},
            {"number": 40, "title": "Bump dependencies", "state": "closed", "author": "dependabot", "review_requested": False},
        ]

    def list_issues(self, repo: str, state: str = "open") -> list[dict]:
        return [{**i, "repo": repo} for i in self._issues if state == "all" or i["state"] == state]

    def list_pull_requests(self, repo: str, state: str = "open") -> list[dict]:
        return [{**p, "repo": repo} for p in self._prs if state == "all" or p["state"] == state]

    def create_issue(self, repo: str, title: str, body: str = "") -> dict:
        issue = {"number": 100 + len(self.created), "repo": repo, "title": title, "body": body, "state": "open"}
        self.created.append(issue)
        return issue


class RealGitHubClient:
    """TODO: implement with the GitHub REST API (fine-grained token in .env)."""

    def __init__(self) -> None:
        raise NotImplementedError("RealGitHubClient is not implemented yet; set USE_DUMMY_APIS=true")
