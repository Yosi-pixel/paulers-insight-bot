"""Unified keyword search across books, videos, articles, and tools."""

from __future__ import annotations

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import (
    CallbackQueryHandler,
    CommandHandler,
    ContextTypes,
    ConversationHandler,
    MessageHandler,
    filters,
)

from bot.config import Settings
from bot.database import Database
from bot.formatting import (
    RESOURCE_TYPE_META,
    esc,
    nav_row,
    paginate,
    pagination_row,
    safe_edit_or_reply,
)

WAIT_SEARCH_QUERY = 1


async def _render_search_results(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
    query_text: str,
    *,
    resource_type: str | None = None,
    page: int = 0,
    log_query: bool = False,
) -> None:
    db: Database = context.bot_data["db"]
    settings: Settings = context.bot_data["settings"]
    _, total = db.search_resources(query_text, resource_type=resource_type, limit=1, offset=0)
    clamped, total_pages, offset = paginate(total, page, settings.page_size)
    items, _ = db.search_resources(
        query_text,
        resource_type=resource_type,
        limit=settings.page_size,
        offset=offset,
    )

    user = update.effective_user
    if log_query and user:
        db.upsert_user(user.id, user.username, user.first_name)
        db.log_search(user.id, query_text, resource_type or "all", total)

    context.user_data["last_search_query"] = query_text
    context.user_data["last_search_type"] = resource_type

    scope = RESOURCE_TYPE_META[resource_type]["label"] if resource_type in RESOURCE_TYPE_META else "All Resources"
    if not items:
        text = (
            f"🔍 <b>Search Results</b> ({esc(scope)})\n"
            f"Query: <i>{esc(query_text)}</i>\n\n"
            "No matching items found in the curated library.\n"
            "Try a shorter keyword or search live on <b>PubMed</b>."
        )
        rows = [
            [InlineKeyboardButton("🔎 Search PubMed Instead", callback_data="articles:pubmed")],
            [InlineKeyboardButton("🔍 New Search", callback_data="search:prompt")],
            nav_row(show_main=True),
        ]
        await safe_edit_or_reply(update, text, InlineKeyboardMarkup(rows))
        return

    text = (
        f"🔍 <b>Search Results</b> ({esc(scope)})\n"
        f"Query: <i>{esc(query_text)}</i>\n"
        f"Showing {offset + 1}–{offset + len(items)} of {total} match(es):"
    )
    rows: list[list[InlineKeyboardButton]] = []
    for item in items:
        icon = RESOURCE_TYPE_META.get(item["resource_type"], {}).get("icon", "📌")
        title = item["title"]
        if len(title) > 46:
            title = title[:43].rstrip() + "…"
        rows.append([InlineKeyboardButton(f"{icon} {title}", callback_data=f"res:{item['id']}:s:0:{clamped}")])

    pg = pagination_row("search:page", clamped, total_pages)
    if pg:
        rows.append(pg)
    rows.append([InlineKeyboardButton("🔍 New Search", callback_data="search:prompt")])
    rows.append(nav_row(show_main=True))

    await safe_edit_or_reply(update, text, InlineKeyboardMarkup(rows))


async def search_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message:
        return
    term = " ".join(context.args or []).strip()
    if not term:
        await update.message.reply_text(
            "Usage: <code>/search biostatistics</code>\n"
            "Searches books, videos, research articles, and tools.",
            parse_mode="HTML",
        )
        return
    await _render_search_results(update, context, term, log_query=True)


async def search_prompt_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    if not query or not query.data:
        return ConversationHandler.END
    await query.answer()

    if query.data.startswith("search:type:"):
        rtype = query.data.split(":", 2)[2]
        context.user_data["search_scope"] = rtype if rtype in RESOURCE_TYPE_META else None
        label = RESOURCE_TYPE_META.get(rtype, {}).get("label", "All Resources")
    else:
        context.user_data["search_scope"] = None
        label = "All Resources"

    text = (
        f"🔍 <b>Search {esc(label)}</b>\n\n"
        "Send a keyword (e.g., <i>odds ratio</i>, <i>SPSS</i>, <i>PRISMA</i>, <i>regression</i>, <i>Zotero</i>).\n\n"
        "Send /cancel to exit."
    )
    await safe_edit_or_reply(update, text, InlineKeyboardMarkup([nav_row(show_main=True)]))
    return WAIT_SEARCH_QUERY


async def search_input_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    if not update.message or not update.message.text:
        return ConversationHandler.END
    term = update.message.text.strip()
    scope = context.user_data.get("search_scope")
    await _render_search_results(update, context, term, resource_type=scope, page=0, log_query=True)
    return ConversationHandler.END


async def search_page_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    if not query or not query.data:
        return
    await query.answer()
    try:
        page = int(query.data.split(":", 2)[2])
    except (IndexError, ValueError):
        page = 0
    term = context.user_data.get("last_search_query", "")
    scope = context.user_data.get("last_search_type")
    if not term:
        await safe_edit_or_reply(
            update,
            "No active search. Tap <b>Search</b> to start a new query.",
            InlineKeyboardMarkup([nav_row(show_main=True)]),
        )
        return
    await _render_search_results(update, context, term, resource_type=scope, page=page, log_query=False)


async def _cancel_search(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    if update.message:
        await update.message.reply_text("Search cancelled.")
    return ConversationHandler.END


def register_search_handlers(app) -> None:
    app.add_handler(CommandHandler("search", search_command))
    app.add_handler(CallbackQueryHandler(search_page_callback, pattern=r"^search:page:\d+$"))
    conv = ConversationHandler(
        entry_points=[
            CallbackQueryHandler(search_prompt_callback, pattern=r"^search:prompt$"),
            CallbackQueryHandler(search_prompt_callback, pattern=r"^search:type:(book|video|article|tool)$"),
        ],
        states={
            WAIT_SEARCH_QUERY: [
                MessageHandler(filters.TEXT & ~filters.COMMAND & filters.UpdateType.MESSAGE, search_input_handler)
            ]
        },
        fallbacks=[
            CommandHandler("cancel", _cancel_search),
            CallbackQueryHandler(_cancel_search, pattern=r"^menu:main$"),
        ],
        allow_reentry=True,
        per_message=False,
    )
    app.add_handler(conv)
