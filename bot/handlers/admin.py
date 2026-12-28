"""Administrator dashboard for managing resources, categories, and usage stats."""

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
    format_resource_card,
    is_valid_http_url,
    nav_row,
    paginate,
    pagination_row,
    safe_edit_or_reply,
)
from bot.handlers.user import send_due_daily_lessons

(
    ADD_CHOOSE_TYPE,
    ADD_CHOOSE_CAT,
    ADD_TITLE,
    ADD_AUTHOR,
    ADD_DESCRIPTION,
    ADD_URL,
    ADD_EXTRAS,
    EDIT_VALUE,
) = range(8)

EDITABLE_FIELDS = {
    "title": "Title",
    "author_or_source": "Author / Source",
    "description": "Description",
    "features": "Features / Topics",
    "url": "URL",
    "tutorial_url": "Tutorial URL",
    "year": "Year",
}


def is_authorized(update: Update, context: ContextTypes.DEFAULT_TYPE) -> bool:
    settings: Settings = context.bot_data["settings"]
    user = update.effective_user
    return settings.is_admin(user.id if user else None)


async def _deny(update: Update) -> None:
    msg = "⛔ Unauthorized. This action is restricted to bot administrators."
    if update.callback_query:
        await update.callback_query.answer(msg, show_alert=True)
        return
    if update.message:
        await update.message.reply_text(msg)


def _admin_menu_kb(pending_count: int = 0) -> InlineKeyboardMarkup:
    pending_label = f"📥 Pending Submissions ({pending_count})"
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("📊 Usage Statistics", callback_data="admin:stats")],
        [InlineKeyboardButton(pending_label, callback_data="admin:pending:0")],
        [InlineKeyboardButton("➕ Add Resource", callback_data="admin:add")],
        [InlineKeyboardButton("✏️ Manage / Edit / Delete", callback_data="admin:manage:book:0")],
        [InlineKeyboardButton("📅 Send Daily Lesson Now", callback_data="admin:daily_send")],
        nav_row(show_main=True),
    ])


async def admin_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not is_authorized(update, context):
        await _deny(update)
        return
    db: Database = context.bot_data["db"]
    _, pending_count = db.list_pending_resources(limit=1)
    await safe_edit_or_reply(
        update,
        "⚙️ <b>Administrator Dashboard</b>\n\nManage the Research Education Hub catalog and review usage metrics.",
        _admin_menu_kb(pending_count),
    )


async def admin_menu_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not is_authorized(update, context):
        await _deny(update)
        return
    if update.callback_query:
        await update.callback_query.answer()
    db: Database = context.bot_data["db"]
    _, pending_count = db.list_pending_resources(limit=1)
    await safe_edit_or_reply(
        update,
        "⚙️ <b>Administrator Dashboard</b>\n\nManage the Research Education Hub catalog and review usage metrics.",
        _admin_menu_kb(pending_count),
    )


async def admin_stats_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not is_authorized(update, context):
        await _deny(update)
        return
    if update.callback_query:
        await update.callback_query.answer()

    db: Database = context.bot_data["db"]
    stats = db.get_stats()
    by_type = stats["resources_by_type"]
    lines = [
        "📊 <b>Bot Usage Statistics</b>\n",
        f"👥 Registered users: <b>{stats['users']}</b>",
        f"🔔 Daily lesson subscribers: <b>{stats['daily_subscribers']}</b>",
        f"🔖 Total bookmarks: <b>{stats['bookmarks']}</b>",
        f"🔍 Searches performed: <b>{stats['searches']}</b>",
        f"📂 Categories: <b>{stats['categories']}</b>",
        f"📅 Daily lessons loaded: <b>{stats['daily_lessons']}</b>\n",
        f"<b>Resources ({stats['resources_total']} total):</b>",
        f"• 📚 Books: {by_type.get('book', 0)}",
        f"• 🎥 Videos: {by_type.get('video', 0)}",
        f"• 📄 Articles: {by_type.get('article', 0)}",
        f"• 🛠 Tools: {by_type.get('tool', 0)}",
    ]
    if stats["top_queries"]:
        lines.append("\n<b>Top Search Queries:</b>")
        for row in stats["top_queries"]:
            lines.append(f"• {esc(row['query'])} ({row['cnt']})")

    await safe_edit_or_reply(
        update,
        "\n".join(lines),
        InlineKeyboardMarkup([nav_row(back_data="admin:menu", show_main=True)]),
    )


async def admin_daily_send_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not is_authorized(update, context):
        await _deny(update)
        return
    query = update.callback_query
    if query:
        await query.answer("Sending due daily lessons...")
    db: Database = context.bot_data["db"]
    sent = await send_due_daily_lessons(context.bot, db)
    await safe_edit_or_reply(
        update,
        f"📅 Daily research lesson dispatch complete.\nSent to <b>{sent}</b> due subscriber(s).",
        InlineKeyboardMarkup([nav_row(back_data="admin:menu", show_main=True)]),
    )


# ------------------------------------------------------------------
# Manage / Edit / Delete
# ------------------------------------------------------------------
async def admin_manage_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not is_authorized(update, context):
        await _deny(update)
        return
    query = update.callback_query
    if not query or not query.data:
        return
    await query.answer()

    parts = query.data.split(":")
    rtype = parts[2] if len(parts) > 2 else "book"
    if rtype not in RESOURCE_TYPE_META:
        rtype = "book"
    try:
        req_page = int(parts[3]) if len(parts) > 3 else 0
    except ValueError:
        req_page = 0

    db: Database = context.bot_data["db"]
    _, total = db.list_resources(resource_type=rtype, limit=1, offset=0)
    page, total_pages, offset = paginate(total, req_page, 6)
    items, _ = db.list_resources(resource_type=rtype, limit=6, offset=offset)

    tabs = [
        InlineKeyboardButton(
            f"{'• ' if t == rtype else ''}{meta['icon']}",
            callback_data=f"admin:manage:{t}:0",
        )
        for t, meta in RESOURCE_TYPE_META.items()
    ]
    rows: list[list[InlineKeyboardButton]] = [tabs]
    for item in items:
        label = item["title"]
        if len(label) > 40:
            label = label[:37].rstrip() + "…"
        rows.append([InlineKeyboardButton(f"#{item['id']} {label}", callback_data=f"admin:item:{item['id']}:{rtype}:{page}")])

    pg = pagination_row(f"admin:manage:{rtype}", page, total_pages)
    if pg:
        rows.append(pg)
    rows.append(nav_row(back_data="admin:menu", show_main=True))

    meta = RESOURCE_TYPE_META[rtype]
    await safe_edit_or_reply(
        update,
        f"✏️ <b>Manage {esc(meta['label'])}</b> ({total} item(s))\nSelect a resource to edit, move category, or delete:",
        InlineKeyboardMarkup(rows),
    )


async def admin_item_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not is_authorized(update, context):
        await _deny(update)
        return
    query = update.callback_query
    if not query or not query.data:
        return
    await query.answer()

    parts = query.data.split(":")
    res_id = int(parts[2])
    rtype = parts[3] if len(parts) > 3 else "book"
    page = parts[4] if len(parts) > 4 else "0"

    db: Database = context.bot_data["db"]
    item = db.get_resource(res_id)
    if not item:
        await safe_edit_or_reply(
            update,
            "Resource not found.",
            InlineKeyboardMarkup([nav_row(back_data=f"admin:manage:{rtype}:{page}", show_main=True)]),
        )
        return

    text = (
        f"⚙️ <b>Resource #{item['id']}</b>\n"
        f"<b>Title:</b> {esc(item['title'])}\n"
        f"<b>Type:</b> {esc(item['resource_type'])}\n"
        f"<b>Category:</b> {esc(item['category_name'])}\n"
        f"<b>Author/Source:</b> {esc(item['author_or_source'] or '-')}\n"
        f"<b>URL:</b> {esc(item['url'] or '-')}"
    )
    rows = [
        [
            InlineKeyboardButton("✏️ Title", callback_data=f"admin:edit:{res_id}:title"),
            InlineKeyboardButton("✏️ Author", callback_data=f"admin:edit:{res_id}:author_or_source"),
        ],
        [
            InlineKeyboardButton("✏️ Desc", callback_data=f"admin:edit:{res_id}:description"),
            InlineKeyboardButton("✏️ URL", callback_data=f"admin:edit:{res_id}:url"),
        ],
        [
            InlineKeyboardButton("✏️ Topics/Features", callback_data=f"admin:edit:{res_id}:features"),
            InlineKeyboardButton("📂 Move Category", callback_data=f"admin:move:{res_id}"),
        ],
        [InlineKeyboardButton("🗑 Delete Resource", callback_data=f"admin:delconfirm:{res_id}:{rtype}:{page}")],
        nav_row(back_data=f"admin:manage:{rtype}:{page}", show_main=True),
    ]
    await safe_edit_or_reply(update, text, InlineKeyboardMarkup(rows))


async def admin_move_category_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not is_authorized(update, context):
        await _deny(update)
        return
    query = update.callback_query
    if not query or not query.data:
        return
    await query.answer()

    parts = query.data.split(":")
    res_id = int(parts[2])
    db: Database = context.bot_data["db"]
    item = db.get_resource(res_id)
    if not item:
        return

    if len(parts) == 4:
        new_cat_id = int(parts[3])
        db.update_resource_field(res_id, "category_id", new_cat_id)
        await safe_edit_or_reply(
            update,
            f"✅ Moved resource #{res_id} to its new category.",
            InlineKeyboardMarkup([nav_row(back_data=f"admin:item:{res_id}:{item['resource_type']}:0", show_main=True)]),
        )
        return

    cats = db.get_categories(item["resource_type"])
    rows = [
        [InlineKeyboardButton(c["name"], callback_data=f"admin:move:{res_id}:{c['id']}")]
        for c in cats
    ]
    rows.append(nav_row(back_data=f"admin:item:{res_id}:{item['resource_type']}:0", show_main=True))
    await safe_edit_or_reply(
        update,
        f"📂 Select new category for <b>{esc(item['title'])}</b>:",
        InlineKeyboardMarkup(rows),
    )


async def admin_delete_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not is_authorized(update, context):
        await _deny(update)
        return
    query = update.callback_query
    if not query or not query.data:
        return
    await query.answer()

    parts = query.data.split(":")
    action = parts[1]
    res_id = int(parts[2])
    rtype = parts[3] if len(parts) > 3 else "book"
    page = parts[4] if len(parts) > 4 else "0"

    if action == "delconfirm":
        rows = [
            [InlineKeyboardButton("✅ Yes, Delete Permanently", callback_data=f"admin:delyes:{res_id}:{rtype}:{page}")],
            [InlineKeyboardButton("Cancel", callback_data=f"admin:item:{res_id}:{rtype}:{page}")],
        ]
        await safe_edit_or_reply(
            update,
            f"⚠️ Permanently delete resource #{res_id}?",
            InlineKeyboardMarkup(rows),
        )
        return

    db: Database = context.bot_data["db"]
    deleted = db.delete_resource(res_id)
    msg = f"🗑 Deleted resource #{res_id}." if deleted else "Resource was already removed."
    await safe_edit_or_reply(
        update,
        msg,
        InlineKeyboardMarkup([nav_row(back_data=f"admin:manage:{rtype}:{page}", show_main=True)]),
    )


# ------------------------------------------------------------------
# Add Resource Conversation
# ------------------------------------------------------------------
async def add_start_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    if not is_authorized(update, context):
        await _deny(update)
        return ConversationHandler.END
    if update.callback_query:
        await update.callback_query.answer()
    context.user_data["admin_new"] = {}
    rows = [
        [InlineKeyboardButton(f"{meta['icon']} {meta['singular']}", callback_data=f"admin:addtype:{t}")]
        for t, meta in RESOURCE_TYPE_META.items()
    ]
    rows.append([InlineKeyboardButton("Cancel", callback_data="admin:cancel")])
    await safe_edit_or_reply(
        update,
        "➕ <b>Add New Resource</b>\nStep 1/6: Choose the resource type:",
        InlineKeyboardMarkup(rows),
    )
    return ADD_CHOOSE_TYPE


async def add_choose_type(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    if not is_authorized(update, context):
        await _deny(update)
        return ConversationHandler.END
    query = update.callback_query
    if not query or not query.data:
        return ConversationHandler.END
    await query.answer()
    rtype = query.data.split(":", 2)[2]
    context.user_data["admin_new"]["resource_type"] = rtype
    db: Database = context.bot_data["db"]
    cats = db.get_categories(rtype)
    rows = [[InlineKeyboardButton(c["name"], callback_data=f"admin:addcat:{c['id']}")] for c in cats]
    rows.append([InlineKeyboardButton("Cancel", callback_data="admin:cancel")])
    await safe_edit_or_reply(
        update,
        "Step 2/6: Choose a category:",
        InlineKeyboardMarkup(rows),
    )
    return ADD_CHOOSE_CAT


async def add_choose_cat(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    if not is_authorized(update, context):
        await _deny(update)
        return ConversationHandler.END
    query = update.callback_query
    if not query or not query.data:
        return ConversationHandler.END
    await query.answer()
    context.user_data["admin_new"]["category_id"] = int(query.data.split(":", 2)[2])
    await safe_edit_or_reply(update, "Step 3/6: Send the <b>title</b> of the resource (or /cancel):")
    return ADD_TITLE


async def add_title(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    if not is_authorized(update, context):
        await _deny(update)
        return ConversationHandler.END
    if not update.message or not update.message.text:
        return ADD_TITLE
    context.user_data["admin_new"]["title"] = update.message.text.strip()
    await update.message.reply_text("Step 4/6: Send the <b>author / source / channel</b> (or send <code>-</code> to skip):", parse_mode="HTML")
    return ADD_AUTHOR


async def add_author(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    if not update.message or not update.message.text:
        return ADD_AUTHOR
    val = update.message.text.strip()
    context.user_data["admin_new"]["author_or_source"] = "" if val == "-" else val
    await update.message.reply_text("Step 5/6: Send a concise <b>description</b>:", parse_mode="HTML")
    return ADD_DESCRIPTION


async def add_description(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    if not update.message or not update.message.text:
        return ADD_DESCRIPTION
    context.user_data["admin_new"]["description"] = update.message.text.strip()
    await update.message.reply_text("Step 6/6: Send the official/legal <b>http(s) URL</b>:", parse_mode="HTML")
    return ADD_URL


async def add_url(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    if not update.message or not update.message.text:
        return ADD_URL
    url = update.message.text.strip()
    if not is_valid_http_url(url):
        await update.message.reply_text("⚠️ Please send a valid URL starting with <code>http://</code> or <code>https://</code>.", parse_mode="HTML")
        return ADD_URL
    context.user_data["admin_new"]["url"] = url
    await update.message.reply_text(
        "Optional: send <b>key topics/features</b> (or send <code>-</code> to finish immediately):",
        parse_mode="HTML",
    )
    return ADD_EXTRAS


async def add_extras(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    if not update.message or not update.message.text:
        return ADD_EXTRAS
    val = update.message.text.strip()
    data = context.user_data.pop("admin_new", {})
    data["features"] = "" if val == "-" else val
    db: Database = context.bot_data["db"]
    res_id = db.add_resource(
        resource_type=data["resource_type"],
        category_id=data["category_id"],
        title=data["title"],
        author_or_source=data.get("author_or_source", ""),
        description=data.get("description", ""),
        features=data.get("features", ""),
        url=data.get("url", ""),
    )
    rows = [
        [InlineKeyboardButton("📢 Notify Subscribers", callback_data=f"admin:broadcast_res:{res_id}")],
        nav_row(back_data="admin:menu", show_main=True),
    ]
    await update.message.reply_text(
        f"✅ Resource <b>#{res_id}</b> (<i>{esc(data['title'])}</i>) added successfully!",
        parse_mode="HTML",
        reply_markup=InlineKeyboardMarkup(rows),
    )
    return ConversationHandler.END


async def _quick_add_resource(update: Update, context: ContextTypes.DEFAULT_TYPE, rtype: str) -> None:
    if not is_authorized(update, context):
        await _deny(update)
        return
    if not update.message:
        return

    raw = (update.message.text or "").split(None, 1)
    payload = raw[1].strip() if len(raw) > 1 else ""
    parts = [p.strip() for p in payload.split("|")] if payload else []

    if len(parts) < 2 or not parts[0] or not is_valid_http_url(parts[1]):
        cmd = "/addvideo" if rtype == "video" else "/addarticle"
        sample = (
            f"{cmd} Sample Size Explained | https://www.youtube.com/@medicalresearchlounge | Medical Research Lounge | Short summary"
            if rtype == "video"
            else f"{cmd} New RCT on Hypertension | https://pubmed.ncbi.nlm.nih.gov/39000001/ | NEJM (2026) | Brief clinical takeaway"
        )
        await update.message.reply_text(
            f"<b>Quick Add ({esc(RESOURCE_TYPE_META[rtype]['singular'])})</b>\n\n"
            f"Format:\n<code>{esc(cmd)} Title | https://url | Author/Source (optional) | Description (optional)</code>\n\n"
            f"Example:\n<code>{esc(sample)}</code>",
            parse_mode="HTML",
        )
        return

    title = parts[0]
    url = parts[1]
    author = parts[2] if len(parts) > 2 else ""
    desc = parts[3] if len(parts) > 3 else ""

    db: Database = context.bot_data["db"]
    cats = db.get_categories(rtype)
    if not cats:
        await update.message.reply_text("No categories configured for this resource type.")
        return

    res_id = db.add_resource(
        resource_type=rtype,
        category_id=cats[0]["id"],
        title=title,
        author_or_source=author,
        description=desc,
        url=url,
    )
    rows = [
        [InlineKeyboardButton("📢 Share with Subscribers", callback_data=f"admin:broadcast_res:{res_id}")],
        nav_row(back_data="admin:menu", show_main=True),
    ]
    await update.message.reply_text(
        f"✅ Added <b>#{res_id}</b> (<i>{esc(title)}</i>) to <b>{esc(RESOURCE_TYPE_META[rtype]['label'])}</b>.\n"
        "Users can see it right away under <b>Latest</b>!",
        parse_mode="HTML",
        reply_markup=InlineKeyboardMarkup(rows),
    )


async def addvideo_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await _quick_add_resource(update, context, "video")


async def addarticle_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await _quick_add_resource(update, context, "article")


async def admin_broadcast_resource_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not is_authorized(update, context):
        await _deny(update)
        return
    query = update.callback_query
    if not query or not query.data:
        return
    await query.answer("Sharing with subscribers...")
    try:
        res_id = int(query.data.split(":", 2)[2])
    except (IndexError, ValueError):
        return

    db: Database = context.bot_data["db"]
    resource = db.get_resource(res_id)
    if not resource:
        await safe_edit_or_reply(update, "Resource not found.", InlineKeyboardMarkup([nav_row(back_data="admin:menu", show_main=True)]))
        return

    with db._lock:
        rows = db._execute("SELECT user_id FROM users WHERE daily_subscribed = 1").fetchall()
        sub_ids = [int(r["user_id"] if isinstance(r, dict) else r[0]) for r in rows]

    header = "🆕 <b>New Research Update Shared</b>\n\n"
    card = header + format_resource_card(resource, show_full=True)
    sent = 0
    for uid in sub_ids:
        try:
            await context.bot.send_message(chat_id=uid, text=card, parse_mode="HTML", disable_web_page_preview=True)
            sent += 1
        except Exception:
            continue

    await safe_edit_or_reply(
        update,
        f"📢 Shared <b>{esc(resource['title'])}</b> with <b>{sent}</b> subscribed user(s).",
        InlineKeyboardMarkup([nav_row(back_data="admin:menu", show_main=True)]),
    )


async def admin_pending_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not is_authorized(update, context):
        await _deny(update)
        return
    query = update.callback_query
    if not query or not query.data:
        return
    await query.answer()
    try:
        req_page = int(query.data.split(":", 2)[2])
    except (IndexError, ValueError):
        req_page = 0

    db: Database = context.bot_data["db"]
    _, total = db.list_pending_resources(limit=1, offset=0)
    page, total_pages, offset = paginate(total, req_page, 5)
    items, _ = db.list_pending_resources(limit=5, offset=offset)

    if not items:
        await safe_edit_or_reply(
            update,
            "📥 <b>Pending Submissions</b>\n\nNo pending user submissions to review.",
            InlineKeyboardMarkup([nav_row(back_data="admin:menu", show_main=True)]),
        )
        return

    lines = [f"📥 <b>Pending Submissions ({total})</b>\n"]
    rows: list[list[InlineKeyboardButton]] = []
    for item in items:
        kind = RESOURCE_TYPE_META.get(item["resource_type"], {}).get("singular", "Resource")
        attach = f"File: {item['file_name']}" if item.get("telegram_file_id") else (item.get("url") or "No attachment")
        lines.append(f"• <b>#{item['id']} [{esc(kind)}] {esc(item['title'])}</b>\n  {esc(attach)}")
        if item.get("telegram_file_id"):
            rows.append([InlineKeyboardButton(f"📥 Preview #{item['id']} File", callback_data=f"file:{item['id']}")])
        rows.append([
            InlineKeyboardButton(f"✅ Approve #{item['id']}", callback_data=f"admin:approve:{item['id']}"),
            InlineKeyboardButton(f"❌ Reject #{item['id']}", callback_data=f"admin:reject:{item['id']}"),
        ])

    pg = pagination_row("admin:pending", page, total_pages)
    if pg:
        rows.append(pg)
    rows.append(nav_row(back_data="admin:menu", show_main=True))
    await safe_edit_or_reply(update, "\n".join(lines), InlineKeyboardMarkup(rows))


async def admin_moderate_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not is_authorized(update, context):
        await _deny(update)
        return
    query = update.callback_query
    if not query or not query.data:
        return
    parts = query.data.split(":")
    action = parts[1]
    res_id = int(parts[2])

    db: Database = context.bot_data["db"]
    resource = db.get_resource(res_id)
    if not resource:
        await query.answer("Submission not found.", show_alert=True)
        return

    new_status = "approved" if action == "approve" else "rejected"
    db.set_resource_status(res_id, new_status)
    await query.answer("Approved & published!" if new_status == "approved" else "Rejected.")

    submitter_id = resource.get("submitted_by")
    if submitter_id:
        try:
            msg = (
                f"✅ Your submitted resource <b>{esc(resource['title'])}</b> has been approved and published!"
                if new_status == "approved"
                else f"❌ Your submitted resource <b>{esc(resource['title'])}</b> was not approved."
            )
            await context.bot.send_message(chat_id=int(submitter_id), text=msg, parse_mode="HTML")
        except Exception:
            pass

    await safe_edit_or_reply(
        update,
        f"{'✅ Approved' if new_status == 'approved' else '❌ Rejected'} submission <b>#{res_id}</b> (<i>{esc(resource['title'])}</i>).",
        InlineKeyboardMarkup([
            [InlineKeyboardButton("📥 Back to Pending Queue", callback_data="admin:pending:0")],
            nav_row(back_data="admin:menu", show_main=True),
        ]),
    )


# ------------------------------------------------------------------
# Edit Field Conversation
# ------------------------------------------------------------------
async def edit_field_start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    if not is_authorized(update, context):
        await _deny(update)
        return ConversationHandler.END
    query = update.callback_query
    if not query or not query.data:
        return ConversationHandler.END
    await query.answer()
    parts = query.data.split(":")
    res_id = int(parts[2])
    field = parts[3]
    if field not in EDITABLE_FIELDS:
        return ConversationHandler.END
    context.user_data["admin_edit"] = {"resource_id": res_id, "field": field}
    await safe_edit_or_reply(
        update,
        f"Send the new value for <b>{esc(EDITABLE_FIELDS[field])}</b> of resource #{res_id} (or /cancel):",
    )
    return EDIT_VALUE


async def edit_field_save(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    if not is_authorized(update, context):
        await _deny(update)
        return ConversationHandler.END
    if not update.message or not update.message.text:
        return EDIT_VALUE
    info = context.user_data.get("admin_edit")
    if not info:
        return ConversationHandler.END
    value = update.message.text.strip()
    if info["field"] in {"url", "tutorial_url"} and not is_valid_http_url(value):
        await update.message.reply_text("⚠️ Please send a valid <code>http://</code> or <code>https://</code> URL.", parse_mode="HTML")
        return EDIT_VALUE
    db: Database = context.bot_data["db"]
    db.update_resource_field(info["resource_id"], info["field"], value)
    item = db.get_resource(info["resource_id"])
    rtype = item["resource_type"] if item else "book"
    context.user_data.pop("admin_edit", None)
    await update.message.reply_text(
        f"✅ Updated <b>{esc(EDITABLE_FIELDS[info['field']])}</b> for resource #{info['resource_id']}.",
        parse_mode="HTML",
        reply_markup=InlineKeyboardMarkup([nav_row(back_data=f"admin:item:{info['resource_id']}:{rtype}:0", show_main=True)]),
    )
    return ConversationHandler.END


async def admin_cancel(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    context.user_data.pop("admin_new", None)
    context.user_data.pop("admin_edit", None)
    if update.callback_query:
        await update.callback_query.answer("Cancelled.")
    await safe_edit_or_reply(
        update,
        "Action cancelled.",
        InlineKeyboardMarkup([nav_row(back_data="admin:menu", show_main=True)]),
    )
    return ConversationHandler.END


def register_admin_handlers(app) -> None:
    app.add_handler(CommandHandler("admin", admin_command))
    app.add_handler(CommandHandler("addvideo", addvideo_command))
    app.add_handler(CommandHandler("addarticle", addarticle_command))
    app.add_handler(CallbackQueryHandler(admin_menu_callback, pattern=r"^admin:menu$"))
    app.add_handler(CallbackQueryHandler(admin_stats_callback, pattern=r"^admin:stats$"))
    app.add_handler(CallbackQueryHandler(admin_daily_send_callback, pattern=r"^admin:daily_send$"))
    app.add_handler(CallbackQueryHandler(admin_broadcast_resource_callback, pattern=r"^admin:broadcast_res:\d+$"))
    app.add_handler(CallbackQueryHandler(admin_pending_callback, pattern=r"^admin:pending:\d+$"))
    app.add_handler(CallbackQueryHandler(admin_moderate_callback, pattern=r"^admin:(approve|reject):\d+$"))
    app.add_handler(CallbackQueryHandler(admin_manage_callback, pattern=r"^admin:manage:(book|video|article|tool):\d+$"))
    app.add_handler(CallbackQueryHandler(admin_item_callback, pattern=r"^admin:item:\d+:(book|video|article|tool):\d+$"))
    app.add_handler(CallbackQueryHandler(admin_move_category_callback, pattern=r"^admin:move:\d+(:\d+)?$"))
    app.add_handler(CallbackQueryHandler(admin_delete_callback, pattern=r"^admin:(delconfirm|delyes):\d+:(book|video|article|tool):\d+$"))

    add_conv = ConversationHandler(
        entry_points=[CallbackQueryHandler(add_start_callback, pattern=r"^admin:add$")],
        states={
            ADD_CHOOSE_TYPE: [CallbackQueryHandler(add_choose_type, pattern=r"^admin:addtype:(book|video|article|tool)$")],
            ADD_CHOOSE_CAT: [CallbackQueryHandler(add_choose_cat, pattern=r"^admin:addcat:\d+$")],
            ADD_TITLE: [MessageHandler(filters.TEXT & ~filters.COMMAND & filters.UpdateType.MESSAGE, add_title)],
            ADD_AUTHOR: [MessageHandler(filters.TEXT & ~filters.COMMAND & filters.UpdateType.MESSAGE, add_author)],
            ADD_DESCRIPTION: [MessageHandler(filters.TEXT & ~filters.COMMAND & filters.UpdateType.MESSAGE, add_description)],
            ADD_URL: [MessageHandler(filters.TEXT & ~filters.COMMAND & filters.UpdateType.MESSAGE, add_url)],
            ADD_EXTRAS: [MessageHandler(filters.TEXT & ~filters.COMMAND & filters.UpdateType.MESSAGE, add_extras)],
        },
        fallbacks=[
            CommandHandler("cancel", admin_cancel),
            CallbackQueryHandler(admin_cancel, pattern=r"^admin:cancel$"),
        ],
        allow_reentry=True,
        per_message=False,
    )
    edit_conv = ConversationHandler(
        entry_points=[CallbackQueryHandler(edit_field_start, pattern=r"^admin:edit:\d+:[a-z_]+$")],
        states={
            EDIT_VALUE: [MessageHandler(filters.TEXT & ~filters.COMMAND & filters.UpdateType.MESSAGE, edit_field_save)],
        },
        fallbacks=[
            CommandHandler("cancel", admin_cancel),
            CallbackQueryHandler(admin_cancel, pattern=r"^admin:cancel$"),
        ],
        allow_reentry=True,
        per_message=False,
    )
    app.add_handler(add_conv)
    app.add_handler(edit_conv)
