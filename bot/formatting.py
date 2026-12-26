"""Formatting, validation, and inline-keyboard helpers."""

from __future__ import annotations

import html
import math
from urllib.parse import urlparse

from telegram import InlineKeyboardButton, InlineKeyboardMarkup

TELEGRAM_MAX_TEXT = 4096

RESOURCE_TYPE_META: dict[str, dict[str, str]] = {
    "book": {"label": "Books", "singular": "Book", "icon": "📚"},
    "video": {"label": "Educational Videos", "singular": "Video", "icon": "🎥"},
    "article": {"label": "Research Articles", "singular": "Article", "icon": "📄"},
    "tool": {"label": "Research Tools", "singular": "Tool", "icon": "🛠"},
}


def esc(value: object) -> str:
    """Safely escape any value for Telegram HTML parse mode."""
    return html.escape(str(value or ""), quote=True)


def truncate(text: str, limit: int = 3900) -> str:
    """Safely truncate text to stay under Telegram's message length limit."""
    if len(text) <= limit:
        return text
    return text[: max(0, limit - 1)].rstrip() + "…"


def is_valid_http_url(url: str) -> bool:
    """Validate that a URL is an http/https link with a host."""
    try:
        parsed = urlparse(url.strip())
    except ValueError:
        return False
    return parsed.scheme in {"http", "https"} and bool(parsed.netloc)


def paginate(total_items: int, page: int, page_size: int) -> tuple[int, int, int]:
    """Return (clamped_page, total_pages, offset) for 0-indexed pagination."""
    safe_size = max(1, page_size)
    total_pages = max(1, math.ceil(max(0, total_items) / safe_size))
    clamped = max(0, min(page, total_pages - 1))
    return clamped, total_pages, clamped * safe_size


def format_resource_card(resource: dict, *, show_full: bool = True) -> str:
    """Render a resource dictionary into safe Telegram HTML."""
    rtype = resource.get("resource_type", "")
    meta = RESOURCE_TYPE_META.get(rtype, {"singular": "Resource", "icon": "📌"})
    icon = meta["icon"]
    title = esc(resource.get("title", "Untitled"))
    lines = [f"{icon} <b>{title}</b>"]

    if resource.get("category_name"):
        lines.append(f"<i>{esc(meta['singular'])} · {esc(resource['category_name'])}</i>")
    else:
        lines.append(f"<i>{esc(meta['singular'])}</i>")

    author = (resource.get("author_or_source") or "").strip()
    year = (resource.get("year") or "").strip()
    if author:
        label = {
            "book": "Author(s)",
            "video": "Source / Channel",
            "article": "Author(s) / Source",
            "tool": "Developer / Purpose",
        }.get(rtype, "Source")
        year_suffix = f" ({esc(year)})" if year else ""
        lines.append(f"<b>{label}:</b> {esc(author)}{year_suffix}")
    elif year:
        lines.append(f"<b>Year:</b> {esc(year)}")

    description = (resource.get("description") or "").strip()
    if description:
        if not show_full and len(description) > 180:
            description = description[:177].rstrip() + "…"
        lines.append(f"\n{esc(description)}")

    features = (resource.get("features") or "").strip()
    if features and show_full:
        label = "Main Features" if rtype == "tool" else "Key Topics"
        lines.append(f"\n<b>{label}:</b> {esc(features)}")

    url = (resource.get("url") or "").strip()
    if url and is_valid_http_url(url) and show_full:
        link_label = {
            "book": "Access Resource (Legal / Open Access)",
            "video": "Watch Video / Playlist",
            "article": "Open Article / Database",
            "tool": "Visit Official Website",
        }.get(rtype, "Open Link")
        lines.append(f'\n🔗 <a href="{esc(url)}">{esc(link_label)}</a>')

    tutorial_url = (resource.get("tutorial_url") or "").strip()
    if tutorial_url and is_valid_http_url(tutorial_url) and show_full:
        lines.append(f'🎓 <a href="{esc(tutorial_url)}">Beginner Tutorial</a>')

    return truncate("\n".join(lines), TELEGRAM_MAX_TEXT - 50)


def nav_row(*, back_data: str | None = None, show_main: bool = True) -> list[InlineKeyboardButton]:
    """Standard Back / Main Menu navigation row."""
    row: list[InlineKeyboardButton] = []
    if back_data:
        row.append(InlineKeyboardButton("⬅️ Back", callback_data=back_data))
    if show_main:
        row.append(InlineKeyboardButton("🏠 Main Menu", callback_data="menu:main"))
    return row


def pagination_row(prefix: str, page: int, total_pages: int) -> list[InlineKeyboardButton]:
    """Build a compact inline pagination row."""
    if total_pages <= 1:
        return []
    buttons: list[InlineKeyboardButton] = []
    if page > 0:
        buttons.append(InlineKeyboardButton("◀️ Prev", callback_data=f"{prefix}:{page - 1}"))
    buttons.append(InlineKeyboardButton(f"Page {page + 1}/{total_pages}", callback_data="noop"))
    if page < total_pages - 1:
        buttons.append(InlineKeyboardButton("Next ▶️", callback_data=f"{prefix}:{page + 1}"))
    return buttons


async def safe_answer_query(query, text: str | None = None, *, show_alert: bool = False) -> None:
    """Answer a callback query safely, ignoring expired/stale query errors."""
    if not query:
        return
    from telegram.error import BadRequest

    try:
        await query.answer(text=text, show_alert=show_alert)
    except BadRequest:
        pass


async def safe_edit_or_reply(update, text: str, reply_markup: InlineKeyboardMarkup | None = None, *, disable_web_page_preview: bool = True) -> None:
    """Edit the triggering callback message or send a new message cleanly."""
    from telegram.error import BadRequest

    safe_text = truncate(text, TELEGRAM_MAX_TEXT - 20)
    query = getattr(update, "callback_query", None)
    if query and query.message:
        try:
            await query.edit_message_text(
                text=safe_text,
                reply_markup=reply_markup,
                parse_mode="HTML",
                disable_web_page_preview=disable_web_page_preview,
            )
            return
        except BadRequest as exc:
            if "message is not modified" in str(exc).lower():
                return
            await query.message.reply_text(
                text=safe_text,
                reply_markup=reply_markup,
                parse_mode="HTML",
                disable_web_page_preview=disable_web_page_preview,
            )
            return

    msg = getattr(update, "message", None)
    if msg:
        await msg.reply_text(
            text=safe_text,
            reply_markup=reply_markup,
            parse_mode="HTML",
            disable_web_page_preview=disable_web_page_preview,
        )
