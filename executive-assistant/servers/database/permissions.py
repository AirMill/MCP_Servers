"""Table-level access checks for the database server, driven by permissions.yaml."""
from __future__ import annotations

from core.policy import Policy


def ensure(policy: Policy, table: str, mode: str) -> None:
    if not policy.table_access(table, mode):
        raise PermissionError(f"{mode} access to table {table!r} is not allowed by permissions.yaml")
