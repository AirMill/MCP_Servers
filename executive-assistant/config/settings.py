"""Runtime settings, read from environment variables (and an optional .env file)."""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _load_dotenv(path: Path) -> None:
    """Minimal .env loader. Real environment variables always win."""
    if not path.exists():
        return
    for line in path.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


def _flag(name: str, default: bool) -> bool:
    raw = os.environ.get(name)
    return default if raw is None else raw.strip().lower() in {"1", "true", "yes", "on"}


@dataclass(frozen=True)
class Settings:
    env: str = "dev"
    host: str = "127.0.0.1"
    port: int = 8000
    db_path: Path = ROOT / "storage" / "assistant.db"
    permissions_path: Path = ROOT / "config" / "permissions.yaml"
    use_dummy_apis: bool = True
    auth_token: str | None = None
    timezone: str = "UTC"
    work_start_hour: int = 9
    work_end_hour: int = 17
    worker_interval_seconds: int = 30

    @classmethod
    def from_env(cls) -> "Settings":
        _load_dotenv(ROOT / ".env")
        e = os.environ.get
        return cls(
            env=e("APP_ENV", "dev"),
            host=e("HOST", "127.0.0.1"),
            port=int(e("PORT", "8000")),
            db_path=Path(e("DB_PATH", str(ROOT / "storage" / "assistant.db"))),
            permissions_path=Path(e("PERMISSIONS_PATH", str(ROOT / "config" / "permissions.yaml"))),
            use_dummy_apis=_flag("USE_DUMMY_APIS", True),
            auth_token=e("MCP_AUTH_TOKEN") or None,
            timezone=e("TIMEZONE", "UTC"),
            work_start_hour=int(e("WORK_START_HOUR", "9")),
            work_end_hour=int(e("WORK_END_HOUR", "17")),
            worker_interval_seconds=int(e("WORKER_INTERVAL_SECONDS", "30")),
        )
