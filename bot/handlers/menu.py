"""Main menu, /start, /help, About Us, and Contact / Support handlers."""

from __future__ import annotations

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import CallbackQueryHandler, CommandHandler, ContextTypes

from bot.config import Settings
from bot.database import Database
from bot.formatting import esc, nav_row, safe_edit_or_reply

WELCOME_TEXT = (
    "🎓 <b>Welcome to Research Education Hub!</b>\n\n"
    "Your centralized platform for learning research methodology, understanding "
    "scientific literature, developing analytical skills, and accessing essential "
    "research resources.\n\n"
    "Choose a category to begin."
)


def main_menu_keyboard(*, is_admin: bool = False) -> InlineKeyboardMarkup:
    rows = [
        [
            InlineKeyboardButton("📚 Books", callback_data="catlist:book"),
            InlineKeyboardButton("🎥 Educational Videos", callback_data="catlist:video"),
        ],
        [
            InlineKeyboardButton("📄 Research Articles", callback_data="articles:menu"),
            InlineKeyboardButton("🛠 Research Tools", callback_data="catlist:tool"),
        ],
        [
            InlineKeyboardButton("ℹ️ About Us", callback_data="info:about"),
            InlineKeyboardButton("📞 Contact / Support", callback_data="info:contact"),
        ],
        [
            InlineKeyboardButton("📤 Upload Book / Article", callback_data="submit:start"),
        ],
        [
            InlineKeyboardButton("🔍 Search All", callback_data="search:prompt"),
            InlineKeyboardButton("🔖 Bookmarks", callback_data="bookmarks:0"),
        ],
        [
            InlineKeyboardButton("📅 Daily Learning", callback_data="daily:menu"),
        ],
    ]
    if is_admin:
        rows.append([InlineKeyboardButton("⚙️ Admin Dashboard", callback_data="admin:menu")])
    return InlineKeyboardMarkup(rows)


def _track_user(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    db: Database = context.bot_data["db"]
    user = update.effective_user
    if user:
        db.upsert_user(user.id, user.username, user.first_name)


async def start_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    _track_user(update, context)
    settings: Settings = context.bot_data["settings"]
    user = update.effective_user
    is_admin = settings.is_admin(user.id if user else None)
    await safe_edit_or_reply(update, WELCOME_TEXT, main_menu_keyboard(is_admin=is_admin))


async def help_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    _track_user(update, context)
    settings: Settings = context.bot_data["settings"]
    user = update.effective_user
    is_admin = settings.is_admin(user.id if user else None)
    admin_line = (
        "\n/admin — Manage resources and view bot statistics"
        "\n/addvideo — Quick-add a YouTube/video link"
        "\n/addarticle — Quick-share a research article link"
        if is_admin
        else ""
    )
    text = (
        "ℹ️ <b>How to Use Research Education Hub</b>\n\n"
        "Use the interactive buttons or these shortcuts:\n"
        "/start — Open the main menu\n"
        "/upload — Upload a book PDF or submit a research article\n"
        "/search <i>keyword</i> — Search books, videos, articles &amp; tools\n"
        "/pubmed <i>topic</i> — Live search open-access PubMed articles\n"
        "/bookmarks — View your saved resources\n"
        "/daily — Manage daily research learning tips\n"
        "/cancel — Cancel an active input flow"
        f"{admin_line}"
    )
    await safe_edit_or_reply(update, text, InlineKeyboardMarkup([nav_row(show_main=True)]))


async def menu_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    if not query:
        return
    await query.answer()
    _track_user(update, context)
    settings: Settings = context.bot_data["settings"]
    user = update.effective_user
    is_admin = settings.is_admin(user.id if user else None)
    await safe_edit_or_reply(update, WELCOME_TEXT, main_menu_keyboard(is_admin=is_admin))


async def info_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    if not query:
        return
    await query.answer()
    _track_user(update, context)
    settings: Settings = context.bot_data["settings"]
    target = query.data.split(":", 1)[1] if query.data and ":" in query.data else "about"

    if target == "about":
        text = (
            f"ℹ️ <b>About {esc(settings.organization_name)}</b>\n\n"
            "An academic Telegram learning hub built for medical students, health science "
            "students, university learners, and early-career researchers.\n\n"
            "<b>What you can access:</b>\n"
            "• Open-access textbooks &amp; topic roadmaps (Methodology, Biostatistics, Epidemiology, Data Analysis)\n"
            "• Curated university &amp; institutional educational videos\n"
            "• Scientific literature categories &amp; live PubMed search\n"
            "• Essential reference, statistical, review, writing &amp; calculator tools\n"
            "• Bookmarks &amp; optional daily research lessons\n\n"
            "⚖️ <i>Academic Integrity Notice:</i> All listed materials point strictly to "
            "legally accessible open-access editions, institutional repositories, or official websites."
        )
    else:
        text = (
            "📞 <b>Contact &amp; Support</b>\n\n"
            f"{esc(settings.contact_info)}\n\n"
            "Have a legally accessible book, lecture playlist, or research tool to suggest? "
            "Reach out so administrators can review and add it to the hub."
        )

    await safe_edit_or_reply(update, text, InlineKeyboardMarkup([nav_row(show_main=True)]))


async def noop_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if update.callback_query:
        await update.callback_query.answer()


def register_menu_handlers(app) -> None:
    app.add_handler(CommandHandler("start", start_handler))
    app.add_handler(CommandHandler("help", help_handler))
    app.add_handler(CallbackQueryHandler(menu_callback, pattern=r"^menu:main$"))
    app.add_handler(CallbackQueryHandler(info_callback, pattern=r"^info:(about|contact)$"))
    app.add_handler(CallbackQueryHandler(noop_callback, pattern=r"^noop$"))
