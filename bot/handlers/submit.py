"""User & admin upload/submission flow for books and research articles (PDF/file or URL)."""

from __future__ import annotations

import logging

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
    is_valid_http_url,
    nav_row,
    safe_answer_query,
    safe_edit_or_reply,
)

logger = logging.getLogger(__name__)

(
    SUB_CHOOSE_TYPE,
    SUB_CHOOSE_CAT,
    SUB_TITLE,
    SUB_AUTHOR,
    SUB_DESCRIPTION,
    SUB_FILE_OR_URL,
) = range(6)


async def submit_entry(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Entry point via /upload, /submit, submit:start, or submit:type:<rtype>."""
    db: Database = context.bot_data["db"]
    user = update.effective_user
    if user:
        db.upsert_user(user.id, user.username, user.first_name)

    context.user_data["submission"] = {}
    query = update.callback_query
    if query:
        await safe_answer_query(query)
        if query.data and query.data.startswith("submit:type:"):
            rtype = query.data.split(":", 2)[2]
            if rtype in {"book", "article"}:
                context.user_data["submission"]["resource_type"] = rtype
                return await _prompt_category(update, context, rtype)

    rows = [
        [
            InlineKeyboardButton("📚 Upload / Submit a Book", callback_data="submit:picktype:book"),
            InlineKeyboardButton("📄 Submit a Research Article", callback_data="submit:picktype:article"),
        ],
        [InlineKeyboardButton("Cancel", callback_data="submit:cancel")],
    ]
    await safe_edit_or_reply(
        update,
        "📤 <b>Upload or Share a Research Resource</b>\n\n"
        "You can upload a <b>PDF/document file</b> directly in Telegram or share a <b>legal open-access link</b>.\n\n"
        "Step 1/5: What would you like to submit?",
        InlineKeyboardMarkup(rows),
    )
    return SUB_CHOOSE_TYPE


async def submit_pick_type(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    if not query or not query.data:
        return ConversationHandler.END
    await safe_answer_query(query)
    rtype = query.data.split(":", 2)[2]
    if rtype not in {"book", "article"}:
        return ConversationHandler.END
    context.user_data.setdefault("submission", {})["resource_type"] = rtype
    return await _prompt_category(update, context, rtype)


async def _prompt_category(update: Update, context: ContextTypes.DEFAULT_TYPE, rtype: str) -> int:
    db: Database = context.bot_data["db"]
    cats = db.get_categories(rtype)
    meta = RESOURCE_TYPE_META[rtype]
    rows = [[InlineKeyboardButton(c["name"], callback_data=f"submit:cat:{c['id']}")] for c in cats]
    rows.append([InlineKeyboardButton("Cancel", callback_data="submit:cancel")])
    await safe_edit_or_reply(
        update,
        f"📤 <b>Submit {esc(meta['singular'])}</b>\nStep 2/5: Select a category:",
        InlineKeyboardMarkup(rows),
    )
    return SUB_CHOOSE_CAT


async def submit_pick_category(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    if not query or not query.data:
        return ConversationHandler.END
    await safe_answer_query(query)
    cat_id = int(query.data.split(":", 2)[2])
    context.user_data.setdefault("submission", {})["category_id"] = cat_id
    await safe_edit_or_reply(
        update,
        "Step 3/5: Send the <b>title</b> of the book or article (or /cancel):",
    )
    return SUB_TITLE


async def submit_title(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    if not update.message or not update.message.text:
        return SUB_TITLE
    context.user_data.setdefault("submission", {})["title"] = update.message.text.strip()
    await update.message.reply_text(
        "Step 4/5: Send the <b>author(s) / journal / source</b> (or send <code>-</code> to skip):",
        parse_mode="HTML",
    )
    return SUB_AUTHOR


async def submit_author(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    if not update.message or not update.message.text:
        return SUB_AUTHOR
    val = update.message.text.strip()
    context.user_data.setdefault("submission", {})["author_or_source"] = "" if val == "-" else val
    await update.message.reply_text(
        "Step 5/5: Send a short <b>description or abstract</b> (or send <code>-</code> to skip):",
        parse_mode="HTML",
    )
    return SUB_DESCRIPTION


async def submit_description(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    if not update.message or not update.message.text:
        return SUB_DESCRIPTION
    val = update.message.text.strip()
    context.user_data.setdefault("submission", {})["description"] = "" if val == "-" else val
    await update.message.reply_text(
        "Final step: <b>Upload your PDF / document file</b> directly in this chat, "
        "<b>OR</b> paste a legal <b>http(s):// link</b> to it.",
        parse_mode="HTML",
    )
    return SUB_FILE_OR_URL


async def submit_file_or_url(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    if not update.message:
        return SUB_FILE_OR_URL

    data = context.user_data.get("submission", {})
    if not data or "category_id" not in data or "resource_type" not in data:
        await update.message.reply_text("Submission session expired. Please start again with /upload.")
        return ConversationHandler.END

    file_id = ""
    file_name = ""
    url = ""

    if update.message.document:
        doc = update.message.document
        file_id = doc.file_id
        file_name = doc.file_name or "resource.pdf"
    elif update.message.text:
        candidate = update.message.text.strip()
        if not is_valid_http_url(candidate):
            await update.message.reply_text(
                "⚠️ Please attach a <b>PDF/document file</b> or send a valid URL starting with <code>http://</code> or <code>https://</code>.",
                parse_mode="HTML",
            )
            return SUB_FILE_OR_URL
        url = candidate
    else:
        await update.message.reply_text(
            "⚠️ Please attach a <b>document file</b> or send an <code>https://</code> link.",
            parse_mode="HTML",
        )
        return SUB_FILE_OR_URL

    db: Database = context.bot_data["db"]
    settings: Settings = context.bot_data["settings"]
    user = update.effective_user
    user_id = user.id if user else None
    is_admin = settings.is_admin(user_id)
    status = "approved" if (is_admin or not settings.admin_ids) else "pending"

    res_id = db.add_resource(
        resource_type=data["resource_type"],
        category_id=data["category_id"],
        title=data["title"],
        author_or_source=data.get("author_or_source", ""),
        description=data.get("description", ""),
        url=url,
        telegram_file_id=file_id,
        file_name=file_name,
        submitted_by=user_id,
        status=status,
    )
    context.user_data.pop("submission", None)

    if status == "approved":
        rows = []
        if is_admin:
            rows.append([InlineKeyboardButton("📢 Share with Subscribers", callback_data=f"admin:broadcast_res:{res_id}")])
        rows.append(nav_row(show_main=True))
        await update.message.reply_text(
            f"✅ Published <b>#{res_id}</b> (<i>{esc(data['title'])}</i>)!",
            parse_mode="HTML",
            reply_markup=InlineKeyboardMarkup(rows),
        )
    else:
        await update.message.reply_text(
            f"✅ Thank you! Your submission <b>#{res_id}</b> (<i>{esc(data['title'])}</i>) "
            "has been sent to administrators for review and will appear once approved.",
            parse_mode="HTML",
            reply_markup=InlineKeyboardMarkup([nav_row(show_main=True)]),
        )
        # Notify all configured admins in Telegram
        submitter = f"@{user.username}" if (user and user.username) else (user.first_name if user else "User")
        kind = RESOURCE_TYPE_META[data["resource_type"]]["singular"]
        attach_info = f"File: {esc(file_name)}" if file_id else f"URL: {esc(url)}"
        admin_text = (
            f"📥 <b>New {esc(kind)} Submission (#{res_id})</b>\n"
            f"<b>From:</b> {esc(submitter)} (<code>{user_id}</code>)\n"
            f"<b>Title:</b> {esc(data['title'])}\n"
            f"<b>{attach_info}</b>"
        )
        admin_kb = InlineKeyboardMarkup([
            [
                InlineKeyboardButton("✅ Approve & Publish", callback_data=f"admin:approve:{res_id}"),
                InlineKeyboardButton("❌ Reject", callback_data=f"admin:reject:{res_id}"),
            ],
            [InlineKeyboardButton("📥 Open Pending Queue", callback_data="admin:pending:0")],
        ])
        for admin_id in settings.admin_ids:
            try:
                await context.bot.send_message(chat_id=admin_id, text=admin_text, parse_mode="HTML", reply_markup=admin_kb)
            except Exception as exc:
                logger.warning("Failed to notify admin %s about submission %s: %s", admin_id, res_id, exc)

    return ConversationHandler.END


async def submit_cancel(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    context.user_data.pop("submission", None)
    if update.callback_query:
        await safe_answer_query(update.callback_query, "Cancelled.")
    await safe_edit_or_reply(
        update,
        "Upload cancelled.",
        InlineKeyboardMarkup([nav_row(show_main=True)]),
    )
    return ConversationHandler.END


def register_submit_handlers(app) -> None:
    conv = ConversationHandler(
        entry_points=[
            CommandHandler("upload", submit_entry),
            CommandHandler("submit", submit_entry),
            CallbackQueryHandler(submit_entry, pattern=r"^submit:(start|type:(book|article))$"),
        ],
        states={
            SUB_CHOOSE_TYPE: [CallbackQueryHandler(submit_pick_type, pattern=r"^submit:picktype:(book|article)$")],
            SUB_CHOOSE_CAT: [CallbackQueryHandler(submit_pick_category, pattern=r"^submit:cat:\d+$")],
            SUB_TITLE: [MessageHandler(filters.TEXT & ~filters.COMMAND & filters.UpdateType.MESSAGE, submit_title)],
            SUB_AUTHOR: [MessageHandler(filters.TEXT & ~filters.COMMAND & filters.UpdateType.MESSAGE, submit_author)],
            SUB_DESCRIPTION: [MessageHandler(filters.TEXT & ~filters.COMMAND & filters.UpdateType.MESSAGE, submit_description)],
            SUB_FILE_OR_URL: [
                MessageHandler(
                    (filters.Document.ALL | (filters.TEXT & ~filters.COMMAND)) & filters.UpdateType.MESSAGE,
                    submit_file_or_url,
                )
            ],
        },
        fallbacks=[
            CommandHandler("cancel", submit_cancel),
            CommandHandler("start", submit_cancel),
            CallbackQueryHandler(submit_cancel, pattern=r"^submit:cancel$"),
            CallbackQueryHandler(submit_cancel, pattern=r"^menu:main$"),
        ],
        allow_reentry=True,
        per_message=False,
    )
    app.add_handler(conv)
