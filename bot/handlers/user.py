"""User features: Bookmarks and optional Daily Research Learning."""

from __future__ import annotations

import asyncio
import logging
from datetime import datetime, timezone

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import CallbackQueryHandler, CommandHandler, ContextTypes

from bot.config import Settings
from bot.database import Database
from bot.formatting import (
    RESOURCE_TYPE_META,
    esc,
    format_resource_card,
    is_valid_http_url,
    nav_row,
    paginate,
    pagination_row,
    safe_edit_or_reply,
)

logger = logging.getLogger(__name__)


def _format_lesson(lesson: dict) -> str:
    lines = [
        "📅 <b>Daily Research Learning</b>",
        f"<i>{esc(lesson['category'])}</i>\n",
        f"<b>{esc(lesson['title'])}</b>\n",
        esc(lesson["content"]),
    ]
    if lesson.get("key_takeaway"):
        lines.append(f"\n💡 <b>Key Takeaway:</b> {esc(lesson['key_takeaway'])}")
    return "\n".join(lines)


async def bookmarks_view(update: Update, context: ContextTypes.DEFAULT_TYPE, req_page: int = 0) -> None:
    user = update.effective_user
    if not user:
        return
    db: Database = context.bot_data["db"]
    settings: Settings = context.bot_data["settings"]
    db.upsert_user(user.id, user.username, user.first_name)

    _, total = db.list_bookmarks(user.id, limit=1, offset=0)
    page, total_pages, offset = paginate(total, req_page, settings.page_size)
    items, _ = db.list_bookmarks(user.id, limit=settings.page_size, offset=offset)

    if not items:
        await safe_edit_or_reply(
            update,
            "🔖 <b>Your Bookmarks</b>\n\n"
            "You have not saved any resources yet. Open any book, video, article, or tool "
            "and tap <b>🔖 Save Bookmark</b> to keep it here.",
            InlineKeyboardMarkup([nav_row(show_main=True)]),
        )
        return

    rows: list[list[InlineKeyboardButton]] = []
    for item in items:
        icon = RESOURCE_TYPE_META.get(item["resource_type"], {}).get("icon", "📌")
        title = item["title"]
        if len(title) > 46:
            title = title[:43].rstrip() + "…"
        rows.append([InlineKeyboardButton(f"{icon} {title}", callback_data=f"res:{item['id']}:b:0:{page}")])

    pg = pagination_row("bookmarks", page, total_pages)
    if pg:
        rows.append(pg)
    rows.append(nav_row(show_main=True))

    await safe_edit_or_reply(
        update,
        f"🔖 <b>Your Bookmarks</b>\nShowing {offset + 1}–{offset + len(items)} of {total} saved resource(s):",
        InlineKeyboardMarkup(rows),
    )


async def bookmarks_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await bookmarks_view(update, context, req_page=0)


async def bookmarks_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    if not query or not query.data:
        return
    await query.answer()
    try:
        page = int(query.data.split(":", 1)[1])
    except (IndexError, ValueError):
        page = 0
    await bookmarks_view(update, context, req_page=page)


async def toggle_bookmark_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    if not query or not query.data:
        return
    user = update.effective_user
    if not user:
        await query.answer()
        return

    parts = query.data.split(":")
    try:
        res_id = int(parts[1])
    except (IndexError, ValueError):
        await query.answer("Invalid resource.", show_alert=True)
        return
    origin = parts[2] if len(parts) > 2 else "c"
    ref_id = parts[3] if len(parts) > 3 else ""
    ref_page = parts[4] if len(parts) > 4 else "0"

    db: Database = context.bot_data["db"]
    db.upsert_user(user.id, user.username, user.first_name)
    resource = db.get_resource(res_id)
    if not resource:
        await query.answer("Resource not found.", show_alert=True)
        return

    saved = db.toggle_bookmark(user.id, res_id)
    await query.answer("Saved to bookmarks!" if saved else "Removed from bookmarks.")

    bm_label = "💔 Remove Bookmark" if saved else "🔖 Save Bookmark"
    rows: list[list[InlineKeyboardButton]] = []
    if resource.get("url") and is_valid_http_url(resource["url"]):
        rows.append([InlineKeyboardButton("🔗 Open Resource", url=resource["url"])])
    if resource.get("tutorial_url") and is_valid_http_url(resource["tutorial_url"]):
        rows.append([InlineKeyboardButton("🎓 Beginner Tutorial", url=resource["tutorial_url"])])
    rows.append([InlineKeyboardButton(bm_label, callback_data=f"bm:{res_id}:{origin}:{ref_id}:{ref_page}")])

    if origin == "b":
        back_data = f"bookmarks:{ref_page}"
    elif origin == "s":
        back_data = f"search:page:{ref_page}"
    elif origin == "l":
        back_type = ref_id or resource["resource_type"]
        back_data = f"latest:{back_type}:{ref_page}"
    else:
        back_cat = ref_id or str(resource["category_id"])
        back_data = f"cat:{back_cat}:{ref_page}"
    rows.append(nav_row(back_data=back_data, show_main=True))

    await safe_edit_or_reply(update, format_resource_card(resource, show_full=True), InlineKeyboardMarkup(rows))


async def daily_menu_view(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user = update.effective_user
    if not user:
        return
    db: Database = context.bot_data["db"]
    settings: Settings = context.bot_data["settings"]
    db.upsert_user(user.id, user.username, user.first_name)
    record = db.get_user(user.id)
    subscribed = bool(record and record.get("daily_subscribed"))

    status = "✅ Subscribed" if subscribed else "🔕 Not subscribed"
    toggle_label = "🔕 Unsubscribe from Daily Tips" if subscribed else "🔔 Subscribe to Daily Tips"
    text = (
        "📅 <b>Daily Research Learning</b>\n\n"
        "Receive one concise daily micro-lesson covering Research Methodology, "
        "Biostatistics, Epidemiology, or Data Analysis.\n\n"
        f"<b>Status:</b> {status}\n"
        f"<b>Delivery time:</b> ~{settings.daily_hour_utc:02d}:00 UTC"
    )
    rows = [
        [InlineKeyboardButton(toggle_label, callback_data="daily:toggle")],
        [InlineKeyboardButton("📖 Read Today's Lesson", callback_data="daily:today")],
        nav_row(show_main=True),
    ]
    await safe_edit_or_reply(update, text, InlineKeyboardMarkup(rows))


async def daily_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await daily_menu_view(update, context)


async def daily_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    if not query or not query.data:
        return
    action = query.data.split(":", 1)[1]
    user = update.effective_user
    if not user:
        await query.answer()
        return

    db: Database = context.bot_data["db"]
    db.upsert_user(user.id, user.username, user.first_name)

    if action == "toggle":
        record = db.get_user(user.id)
        new_state = not bool(record and record.get("daily_subscribed"))
        db.set_daily_subscription(user.id, new_state)
        await query.answer("Subscribed to daily research lessons!" if new_state else "Unsubscribed.")
        await daily_menu_view(update, context)
        return

    if action == "today":
        await query.answer()
        lesson = db.get_daily_lesson_for_date()
        if not lesson:
            await safe_edit_or_reply(
                update,
                "No daily lessons available yet.",
                InlineKeyboardMarkup([nav_row(back_data="daily:menu", show_main=True)]),
            )
            return
        await safe_edit_or_reply(
            update,
            _format_lesson(lesson),
            InlineKeyboardMarkup([nav_row(back_data="daily:menu", show_main=True)]),
        )
        return

    await query.answer()
    await daily_menu_view(update, context)


async def send_due_daily_lessons(bot, db: Database, *, now_utc: datetime | None = None) -> int:
    """Send today's lesson to all subscribed users who have not yet received it."""
    current = now_utc or datetime.now(timezone.utc)
    today = current.strftime("%Y-%m-%d")
    lesson = db.get_daily_lesson_for_date(today)
    if not lesson:
        return 0
    due_users = db.get_daily_subscribers_due(today)
    text = _format_lesson(lesson)
    sent = 0
    for u in due_users:
        try:
            await bot.send_message(chat_id=u["user_id"], text=text, parse_mode="HTML")
            db.mark_daily_sent(u["user_id"], today)
            sent += 1
        except Exception as exc:
            logger.warning("Failed sending daily lesson to %s: %s", u["user_id"], exc)
    return sent


async def daily_scheduler_loop(app) -> None:
    """Background UTC loop checking every 15 minutes whether daily lessons are due."""
    settings: Settings = app.bot_data["settings"]
    db: Database = app.bot_data["db"]
    while True:
        try:
            now = datetime.now(timezone.utc)
            if now.hour >= settings.daily_hour_utc:
                sent = await send_due_daily_lessons(app.bot, db, now_utc=now)
                if sent:
                    logger.info("Sent daily research lesson to %d subscriber(s).", sent)
        except asyncio.CancelledError:
            raise
        except Exception as exc:
            logger.warning("Daily scheduler error: %s", exc)
        await asyncio.sleep(900)


def register_user_handlers(app) -> None:
    app.add_handler(CommandHandler("bookmarks", bookmarks_command))
    app.add_handler(CallbackQueryHandler(bookmarks_callback, pattern=r"^bookmarks:\d+$"))
    app.add_handler(CallbackQueryHandler(toggle_bookmark_callback, pattern=r"^bm:\d+:[a-z]:[^:]*:\d+$"))
    app.add_handler(CommandHandler("daily", daily_command))
    app.add_handler(CallbackQueryHandler(daily_callback, pattern=r"^daily:(menu|toggle|today)$"))
