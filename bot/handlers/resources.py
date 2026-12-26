"""Category browsing, paginated lists, topic guides, and resource detail cards."""

from __future__ import annotations

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import CallbackQueryHandler, ContextTypes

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
    safe_answer_query,
    safe_edit_or_reply,
)


def _track_user(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    db: Database = context.bot_data["db"]
    user = update.effective_user
    if user:
        db.upsert_user(user.id, user.username, user.first_name)


async def show_categories_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    if not query or not query.data:
        return
    await safe_answer_query(query)
    _track_user(update, context)

    rtype = query.data.split(":", 1)[1]
    if rtype not in RESOURCE_TYPE_META:
        return

    db: Database = context.bot_data["db"]
    meta = RESOURCE_TYPE_META[rtype]
    categories = db.get_categories(rtype)

    rows: list[list[InlineKeyboardButton]] = []
    if rtype == "tool":
        featured_row: list[InlineKeyboardButton] = []
        for label, term in (("SPSS", "SPSS"), ("Mendeley", "Mendeley"), ("Zotero", "Zotero")):
            tool = db.get_resource_by_title("tool", term)
            if tool:
                featured_row.append(
                    InlineKeyboardButton(f"⭐ {label}", callback_data=f"res:{tool['id']}:c:{tool['category_id']}:0")
                )
        if featured_row:
            rows.append(featured_row)
    elif rtype in {"video", "article"}:
        latest_label = "🆕 Latest Added Videos" if rtype == "video" else "🆕 Latest Shared Articles"
        rows.append([InlineKeyboardButton(latest_label, callback_data=f"latest:{rtype}:0")])
    elif rtype == "book":
        rows.append([InlineKeyboardButton("📤 Upload / Submit a Book", callback_data="submit:type:book")])

    for cat in categories:
        count = int(cat.get("resource_count", 0))
        label = f"{meta['icon']} {cat['name']} ({count})"
        rows.append([InlineKeyboardButton(label, callback_data=f"cat:{cat['id']}:0")])

    back_target = "articles:menu" if rtype == "article" else "menu:main"
    rows.append([InlineKeyboardButton("🔍 Search This Section", callback_data=f"search:type:{rtype}")])
    rows.append(nav_row(back_data=back_target, show_main=True))

    text = (
        f"{meta['icon']} <b>{esc(meta['label'])}</b>\n\n"
        f"Select a category below to browse curated {esc(meta['label'].lower())}."
    )
    if rtype == "book":
        text += (
            "\n\n<i>All books linked here are legally accessible, open-access, "
            "or official institutional editions.</i>"
        )
    elif rtype == "video":
        text += (
            "\n\n<i>Includes Medical Research Lounge &amp; university lectures. "
            "New video links added by admins appear under Latest Added Videos.</i>"
        )
    elif rtype == "tool":
        text += "\n\n<i>Quick access: SPSS, Mendeley &amp; Zotero, or browse all 6 categories below.</i>"

    await safe_edit_or_reply(update, text, InlineKeyboardMarkup(rows))


async def show_latest_resources_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    if not query or not query.data:
        return
    await safe_answer_query(query)
    _track_user(update, context)

    parts = query.data.split(":")
    if len(parts) != 3:
        return
    rtype = parts[1]
    if rtype not in RESOURCE_TYPE_META:
        return
    try:
        req_page = int(parts[2])
    except ValueError:
        req_page = 0

    db: Database = context.bot_data["db"]
    settings: Settings = context.bot_data["settings"]
    meta = RESOURCE_TYPE_META[rtype]
    _, total = db.list_resources(resource_type=rtype, limit=1, offset=0, newest_first=True)
    page, total_pages, offset = paginate(total, req_page, settings.page_size)
    items, _ = db.list_resources(
        resource_type=rtype,
        limit=settings.page_size,
        offset=offset,
        newest_first=True,
    )

    heading = "🆕 <b>Latest Added Videos</b>" if rtype == "video" else "🆕 <b>Latest Shared Articles</b>"
    lines = [heading, ""]
    if not items:
        lines.append("No resources added yet.")
    else:
        lines.append(f"Showing {offset + 1}–{offset + len(items)} of {total} item(s) (newest first):")

    rows: list[list[InlineKeyboardButton]] = []
    for item in items:
        title = item["title"]
        if len(title) > 48:
            title = title[:45].rstrip() + "…"
        rows.append([InlineKeyboardButton(f"{meta['icon']} {title}", callback_data=f"res:{item['id']}:l:{rtype}:{page}")])

    pg_row = pagination_row(f"latest:{rtype}", page, total_pages)
    if pg_row:
        rows.append(pg_row)

    back_target = "articles:menu" if rtype == "article" else f"catlist:{rtype}"
    rows.append(nav_row(back_data=back_target, show_main=True))
    await safe_edit_or_reply(update, "\n".join(lines), InlineKeyboardMarkup(rows))


async def show_category_items_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    if not query or not query.data:
        return
    await query.answer()
    _track_user(update, context)

    parts = query.data.split(":")
    if len(parts) != 3:
        return
    try:
        cat_id = int(parts[1])
        req_page = int(parts[2])
    except ValueError:
        return

    db: Database = context.bot_data["db"]
    settings: Settings = context.bot_data["settings"]
    cat = db.get_category(cat_id)
    if not cat:
        await safe_edit_or_reply(
            update,
            "That category was not found.",
            InlineKeyboardMarkup([nav_row(show_main=True)]),
        )
        return

    rtype = cat["resource_type"]
    meta = RESOURCE_TYPE_META.get(rtype, {"label": "Resources", "singular": "Resource", "icon": "📌"})
    _, total = db.list_resources(resource_type=rtype, category_id=cat_id, limit=1, offset=0)
    page, total_pages, offset = paginate(total, req_page, settings.page_size)
    items, _ = db.list_resources(
        resource_type=rtype,
        category_id=cat_id,
        limit=settings.page_size,
        offset=offset,
    )

    lines = [
        f"{meta['icon']} <b>{esc(cat['name'])}</b>",
        f"<i>{esc(cat.get('description', ''))}</i>" if cat.get("description") else "",
        "",
    ]
    if not items:
        lines.append("No resources have been added to this category yet.")
    else:
        lines.append(f"Showing {offset + 1}–{offset + len(items)} of {total} resource(s). Select an item for details:")

    rows: list[list[InlineKeyboardButton]] = []
    for item in items:
        title = item["title"]
        if len(title) > 48:
            title = title[:45].rstrip() + "…"
        rows.append([InlineKeyboardButton(f"{meta['icon']} {title}", callback_data=f"res:{item['id']}:c:{cat_id}:{page}")])

    if cat.get("topic_guide"):
        rows.append([InlineKeyboardButton("🧭 Topic Roadmap & Subtopics", callback_data=f"topic:{cat_id}:{page}")])

    pg_row = pagination_row(f"cat:{cat_id}", page, total_pages)
    if pg_row:
        rows.append(pg_row)

    rows.append(nav_row(back_data=f"catlist:{rtype}", show_main=True))

    await safe_edit_or_reply(
        update,
        "\n".join(line for line in lines if line is not None),
        InlineKeyboardMarkup(rows),
    )


async def show_topic_guide_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    if not query or not query.data:
        return
    await query.answer()
    parts = query.data.split(":")
    try:
        cat_id = int(parts[1])
        page = int(parts[2]) if len(parts) > 2 else 0
    except ValueError:
        return

    db: Database = context.bot_data["db"]
    cat = db.get_category(cat_id)
    if not cat or not cat.get("topic_guide"):
        await safe_edit_or_reply(update, "Topic roadmap not available.", InlineKeyboardMarkup([nav_row(show_main=True)]))
        return

    text = (
        f"🧭 <b>{esc(cat['name'])} — Topic Roadmap</b>\n\n"
        f"{esc(cat['topic_guide'])}\n\n"
        "<i>Use the resources inside this category or Search to explore each topic.</i>"
    )
    rows = [
        [InlineKeyboardButton("🔍 Search Articles on PubMed", callback_data="articles:pubmed")],
        nav_row(back_data=f"cat:{cat_id}:{page}", show_main=True),
    ]
    await safe_edit_or_reply(update, text, InlineKeyboardMarkup(rows))


async def show_resource_detail_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    if not query or not query.data:
        return
    await query.answer()
    _track_user(update, context)

    parts = query.data.split(":")
    try:
        res_id = int(parts[1])
    except (IndexError, ValueError):
        return

    # Origin encoding for clean Back button
    origin = parts[2] if len(parts) > 2 else "c"
    ref_id = parts[3] if len(parts) > 3 else ""
    ref_page = parts[4] if len(parts) > 4 else "0"

    db: Database = context.bot_data["db"]
    resource = db.get_resource(res_id)
    if not resource:
        await safe_edit_or_reply(
            update,
            "This resource is no longer available.",
            InlineKeyboardMarkup([nav_row(show_main=True)]),
        )
        return

    user = update.effective_user
    bookmarked = db.is_bookmarked(user.id, res_id) if user else False
    bm_label = "💔 Remove Bookmark" if bookmarked else "🔖 Save Bookmark"
    bm_cb = f"bm:{res_id}:{origin}:{ref_id}:{ref_page}"

    rows: list[list[InlineKeyboardButton]] = []
    if resource.get("telegram_file_id"):
        fname = resource.get("file_name") or "PDF / Document"
        rows.append([InlineKeyboardButton(f"📥 Download File ({fname[:28]})", callback_data=f"file:{res_id}")])
    if resource.get("url") and is_valid_http_url(resource["url"]):
        rows.append([InlineKeyboardButton("🔗 Open Resource", url=resource["url"])])
    if resource.get("tutorial_url") and is_valid_http_url(resource["tutorial_url"]):
        rows.append([InlineKeyboardButton("🎓 Beginner Tutorial", url=resource["tutorial_url"])])
    rows.append([InlineKeyboardButton(bm_label, callback_data=bm_cb)])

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

    await safe_edit_or_reply(
        update,
        format_resource_card(resource, show_full=True),
        InlineKeyboardMarkup(rows),
    )


async def send_file_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    if not query or not query.data:
        return
    try:
        res_id = int(query.data.split(":", 1)[1])
    except (IndexError, ValueError):
        await safe_answer_query(query, "Invalid file.", show_alert=True)
        return

    db: Database = context.bot_data["db"]
    resource = db.get_resource(res_id)
    if not resource or not resource.get("telegram_file_id"):
        await safe_answer_query(query, "File not available.", show_alert=True)
        return

    await safe_answer_query(query, "Sending file...")
    chat_id = query.message.chat_id if query.message else update.effective_user.id
    await context.bot.send_document(
        chat_id=chat_id,
        document=resource["telegram_file_id"],
        caption=f"📚 {resource['title']}",
    )


def register_resource_handlers(app) -> None:
    app.add_handler(CallbackQueryHandler(show_categories_callback, pattern=r"^catlist:(book|video|article|tool)$"))
    app.add_handler(CallbackQueryHandler(show_latest_resources_callback, pattern=r"^latest:(book|video|article|tool):\d+$"))
    app.add_handler(CallbackQueryHandler(show_category_items_callback, pattern=r"^cat:\d+:\d+$"))
    app.add_handler(CallbackQueryHandler(show_topic_guide_callback, pattern=r"^topic:\d+:\d+$"))
    app.add_handler(CallbackQueryHandler(show_resource_detail_callback, pattern=r"^res:\d+:[a-z]:[^:]*:\d+$"))
    app.add_handler(CallbackQueryHandler(send_file_callback, pattern=r"^file:\d+$"))
