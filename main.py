"""Entry point for the Research Education Hub Telegram Bot."""

from __future__ import annotations

import asyncio
import logging
import sys

from telegram import Update
from telegram.ext import Application, ContextTypes

from bot.config import Settings, load_settings
from bot.database import Database
from bot.handlers.admin import register_admin_handlers
from bot.handlers.articles import register_article_handlers
from bot.handlers.menu import register_menu_handlers
from bot.handlers.resources import register_resource_handlers
from bot.handlers.search import register_search_handlers
from bot.handlers.submit import register_submit_handlers
from bot.handlers.user import daily_scheduler_loop, register_user_handlers
from bot.seed_data import seed_database

logger = logging.getLogger(__name__)


def configure_logging(level: str = "INFO") -> None:
    logging.basicConfig(
        level=getattr(logging, level.upper(), logging.INFO),
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        stream=sys.stdout,
        force=True,
    )
    # Reduce noisy HTTP request logs that could contain sensitive token URLs
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("httpcore").setLevel(logging.WARNING)


async def error_handler(update: object, context: ContextTypes.DEFAULT_TYPE) -> None:
    logger.exception("Unhandled exception while processing update: %s", context.error)
    if isinstance(update, Update) and update.effective_message:
        try:
            await update.effective_message.reply_text(
                "⚠️ An unexpected error occurred. Please try again or return to /start."
            )
        except Exception:
            pass


async def _post_init(app: Application) -> None:
    app.bot_data["daily_task"] = asyncio.create_task(daily_scheduler_loop(app))
    logger.info("Daily research learning scheduler started.")


async def _post_shutdown(app: Application) -> None:
    task = app.bot_data.get("daily_task")
    if task:
        task.cancel()
        try:
            await task
        except asyncio.CancelledError:
            pass
    db: Database | None = app.bot_data.get("db")
    if db:
        db.close()
    logger.info("Bot shutdown complete.")


def build_application(settings: Settings, db: Database) -> Application:
    """Construct and wire the Telegram Application with all handlers."""
    app = (
        Application.builder()
        .token(settings.bot_token)
        .post_init(_post_init)
        .post_shutdown(_post_shutdown)
        .build()
    )
    app.bot_data["settings"] = settings
    app.bot_data["db"] = db

    register_menu_handlers(app)
    register_resource_handlers(app)
    register_article_handlers(app)
    register_search_handlers(app)
    register_submit_handlers(app)
    register_user_handlers(app)
    register_admin_handlers(app)
    app.add_error_handler(error_handler)
    return app


def main() -> None:
    settings = load_settings()
    configure_logging(settings.log_level)
    settings.validate()

    db = Database(database_url=settings.database_url, sqlite_path=settings.sqlite_path)
    db.connect()
    summary = seed_database(db)
    logger.info(
        "Database ready (%s). Categories: %d, new resources seeded: %d, daily lessons: %d",
        "PostgreSQL" if db.is_postgres else str(db.sqlite_path),
        summary["categories"],
        summary["resources_added"],
        summary["lessons"],
    )

    app = build_application(settings, db)
    print("Research Education Hub bot is running...", flush=True)
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
