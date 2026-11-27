"""Loads config/permissions.yaml and answers "does this tool need approval?"."""
from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

AUTO = "auto"
APPROVAL = "approval"


class Policy:
    def __init__(self, data: dict[str, Any]):
        self.default_tier: str = data.get("default_tier", APPROVAL)
        self.tools: dict[str, str] = data.get("tools") or {}
        self.tables: dict[str, dict[str, bool]] = (data.get("database") or {}).get("tables") or {}
        for name, tier in {**self.tools, "default_tier": self.default_tier}.items():
            if tier not in (AUTO, APPROVAL):
                raise ValueError(f"permissions.yaml: invalid tier {tier!r} for {name!r}")

    @classmethod
    def load(cls, path: str | Path) -> "Policy":
        return cls(yaml.safe_load(Path(path).read_text()) or {})

    def tier(self, tool: str) -> str:
        return self.tools.get(tool, self.default_tier)

    def requires_approval(self, tool: str) -> bool:
        return self.tier(tool) == APPROVAL

    def table_access(self, table: str, mode: str) -> bool:
        """mode is 'read' or 'write'. Unlisted tables are denied."""
        return bool(self.tables.get(table, {}).get(mode, False))
