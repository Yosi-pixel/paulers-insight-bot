"""Bot configuration loaded strictly from environment variables."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path


def _parse_int_set(raw: str) -> frozenset[int]:
    ids: set[int] = set()
    for part in raw.split(","):
        item = part.strip()
        if not item:
            continue
        try:
            ids.add(int(item))
        except ValueError:
            continue
    return frozenset(ids)


def _parse_int(raw: str | None, default: int, minimum: int = 0, maximum: int | None = None) -> int:
    if not raw:
        return default
    try:
        value = int(raw.strip())
    except ValueError:
        return default
    if value < minimum:
        return minimum
    if maximum is not None and value > maximum:
        return maximum
    return value


@dataclass(frozen=True)
class Settings:
    """Immutable runtime settings for the bot."""

    bot_token: str = ""
    admin_ids: frozenset[int] = field(default_factory=frozenset)
    database_url: str = ""
    sqlite_path: str = "data/research_bot.db"
    page_size: int = 5
    pubmed_api_key: str = ""
    pubmed_email: str = ""
    pubmed_timeout: float = 15.0
    daily_hour_utc: int = 8
    contact_info: str = (
        "Email: support@example.edu\n"
        "Telegram: Configure SUPPORT_CONTACT in environment variables."
    )
    organization_name: str = "Research Education Hub"
    log_level: str = "INFO"

    @property
    def is_postgres(self) -> bool:
        url = self.database_url.lower()
        return url.startswith("postgres://") or url.startswith("postgresql://")

    def is_admin(self, user_id: int | None) -> bool:
        return user_id is not None and user_id in self.admin_ids

    def resolved_sqlite_path(self) -> Path:
        if self.database_url.startswith("sqlite:///"):
            return Path(self.database_url.removeprefix("sqlite:///"))
        return Path(self.sqlite_path)

    def validate(self) -> None:
        if not self.bot_token:
            raise ValueError(
                "BOT_TOKEN environment variable is missing! "
                "Set BOT_TOKEN before starting the bot."
            )


def load_settings() -> Settings:
    """Load settings from the current process environment."""
    # Optional minimal .env loader if python-dotenv isn't installed
    env_file = Path(".env")
    if env_file.is_file():
        for raw_line in env_file.read_text(encoding="utf-8").splitlines():
            line = raw_line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, val = line.split("=", 1)
            key = key.strip()
            val = val.strip().strip('"').strip("'")
            if key and key not in os.environ:
                os.environ[key] = val

    return Settings(
        bot_token=os.environ.get("BOT_TOKEN", "").strip(),
        admin_ids=_parse_int_set(os.environ.get("ADMIN_IDS", "")),
        database_url=os.environ.get("DATABASE_URL", "").strip(),
        sqlite_path=os.environ.get("SQLITE_PATH", "data/research_bot.db").strip() or "data/research_bot.db",
        page_size=_parse_int(os.environ.get("PAGE_SIZE"), default=5, minimum=1, maximum=10),
        pubmed_api_key=os.environ.get("PUBMED_API_KEY", "").strip(),
        pubmed_email=os.environ.get("PUBMED_EMAIL", "").strip(),
        pubmed_timeout=float(os.environ.get("PUBMED_TIMEOUT", "15") or 15),
        daily_hour_utc=_parse_int(os.environ.get("DAILY_HOUR_UTC"), default=8, minimum=0, maximum=23),
        contact_info=os.environ.get("SUPPORT_CONTACT", "").strip()
        or "For academic support, resource suggestions, or issue reports, contact your platform administrator.\n(Set SUPPORT_CONTACT env var to customize this message.)",
        organization_name=os.environ.get("ORG_NAME", "Research Education Hub").strip() or "Research Education Hub",
        log_level=os.environ.get("LOG_LEVEL", "INFO").strip().upper() or "INFO",
    )
