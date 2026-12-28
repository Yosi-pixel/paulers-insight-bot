"""Research Articles hub, database directory, and live PubMed search."""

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
from bot.formatting import esc, nav_row, safe_edit_or_reply, truncate
from bot.services.pubmed import PubMedArticle, search_pubmed

logger = logging.getLogger(__name__)

WAIT_PUBMED_QUERY = 1

DATABASES_DIRECTORY = [
    ("PubMed", "https://pubmed.ncbi.nlm.nih.gov/", "Biomedical & life sciences citation database (NCBI/NLM)."),
    ("PubMed Central (PMC)", "https://pmc.ncbi.nlm.nih.gov/", "Free full-text archive of open-access biomedical articles."),
    ("Google Scholar", "https://scholar.google.com/", "Broad multidisciplinary scholarly search engine."),
    ("DOAJ", "https://doaj.org/", "Directory of Open Access peer-reviewed journals."),
    ("Cochrane Library", "https://www.cochranelibrary.com/", "Gold-standard systematic reviews and clinical evidence."),
    ("WHO Publications", "https://www.who.int/publications", "Official global public health guidelines and reports."),
    ("ResearchGate", "https://www.researchgate.net/", "Academic network (access author-shared copies where legal)."),
]


def _format_pubmed_results(query: str, articles: list[PubMedArticle], *, oa_only: bool) -> str:
    mode = "Open-Access (Free Full Text)" if oa_only else "All PubMed Articles"
    lines = [f"🔬 <b>PubMed Results for:</b> <i>{esc(query)}</i>", f"<i>Filter: {mode}</i>\n"]
    for idx, art in enumerate(articles, start=1):
        abstract = art.abstract
        if len(abstract) > 260:
            abstract = abstract[:257].rstrip() + "…"
        lines.append(f"<b>{idx}. {esc(art.title)}</b>")
        lines.append(f"<i>{esc(art.authors)} ({esc(art.year)})</i>")
        if art.journal:
            lines.append(f"Journal: {esc(art.journal)}")
        if abstract:
            lines.append(f"{esc(abstract)}")
        link_parts = [f'<a href="{esc(art.pubmed_url)}">PubMed</a>']
        if art.pmc_url:
            link_parts.append(f'<a href="{esc(art.pmc_url)}">Free Full Text (PMC)</a>')
        lines.append("🔗 " + " | ".join(link_parts) + "\n")
    return truncate("\n".join(lines), 3950)


async def articles_menu_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    if not query:
        return
    await query.answer()
    text = (
        "📄 <b>Research Articles &amp; Scientific Literature</b>\n\n"
        "Explore curated article guides by study design, browse reputable open-access "
        "databases, or run a live keyword search on <b>PubMed</b> (prioritizing free full-text articles)."
    )
    rows = [
        [InlineKeyboardButton("🆕 Latest Shared Articles", callback_data="latest:article:0")],
        [InlineKeyboardButton("📤 Submit Research Article", callback_data="submit:type:article")],
        [InlineKeyboardButton("📂 Browse Article Categories", callback_data="catlist:article")],
        [InlineKeyboardButton("🔎 Live PubMed Search (Open Access)", callback_data="articles:pubmed")],
        [InlineKeyboardButton("🌐 Trusted Research Databases", callback_data="articles:dbs")],
        nav_row(show_main=True),
    ]
    await safe_edit_or_reply(update, text, InlineKeyboardMarkup(rows))


async def databases_directory_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    if not query:
        return
    await query.answer()
    lines = ["🌐 <b>Trusted Scientific Research Databases</b>\n"]
    rows: list[list[InlineKeyboardButton]] = []
    for name, url, desc in DATABASES_DIRECTORY:
        lines.append(f'• <a href="{esc(url)}"><b>{esc(name)}</b></a> — {esc(desc)}')
        rows.append([InlineKeyboardButton(f"🔗 {name}", url=url)])
    rows.append(nav_row(back_data="articles:menu", show_main=True))
    await safe_edit_or_reply(update, "\n".join(lines), InlineKeyboardMarkup(rows))


async def _run_and_reply_pubmed(update: Update, context: ContextTypes.DEFAULT_TYPE, term: str) -> None:
    settings: Settings = context.bot_data["settings"]
    db: Database = context.bot_data["db"]
    user = update.effective_user
    if user:
        db.upsert_user(user.id, user.username, user.first_name)

    try:
        articles = await search_pubmed(
            term,
            max_results=5,
            open_access_only=True,
            api_key=settings.pubmed_api_key,
            email=settings.pubmed_email,
            timeout=settings.pubmed_timeout,
        )
        oa_only = True
        if not articles:
            articles = await search_pubmed(
                term,
                max_results=5,
                open_access_only=False,
                api_key=settings.pubmed_api_key,
                email=settings.pubmed_email,
                timeout=settings.pubmed_timeout,
            )
            oa_only = False
    except Exception as exc:
        logger.warning("PubMed search error for '%s': %s", term, exc)
        await safe_edit_or_reply(
            update,
            "⚠️ Could not reach PubMed right now. Please try again in a moment or search directly on PubMed.",
            InlineKeyboardMarkup([
                [InlineKeyboardButton("🔗 Open PubMed", url="https://pubmed.ncbi.nlm.nih.gov/")],
                nav_row(back_data="articles:menu", show_main=True),
            ]),
        )
        return

    if user:
        db.log_search(user.id, term, "pubmed", len(articles))

    if not articles:
        await safe_edit_or_reply(
            update,
            f"No PubMed articles found for <i>{esc(term)}</i>. Try broader medical keywords.",
            InlineKeyboardMarkup([
                [InlineKeyboardButton("🔎 Search Again", callback_data="articles:pubmed")],
                nav_row(back_data="articles:menu", show_main=True),
            ]),
        )
        return

    text = _format_pubmed_results(term, articles, oa_only=oa_only)
    rows = [
        [InlineKeyboardButton("🔎 New PubMed Search", callback_data="articles:pubmed")],
        nav_row(back_data="articles:menu", show_main=True),
    ]
    await safe_edit_or_reply(update, text, InlineKeyboardMarkup(rows))


async def pubmed_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message:
        return
    term = " ".join(context.args or []).strip()
    if not term:
        await update.message.reply_text(
            "Usage: <code>/pubmed hypertension randomized trial</code>\n"
            "Or tap <b>Research Articles → Live PubMed Search</b>.",
            parse_mode="HTML",
        )
        return
    await _run_and_reply_pubmed(update, context, term)


async def pubmed_prompt_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    if query:
        await query.answer()
    text = (
        "🔎 <b>Live PubMed Search</b>\n\n"
        "Send a research topic or keyword (for example: <i>diabetes systematic review</i> "
        "or <i>malaria vaccine clinical trial</i>).\n\n"
        "I will prioritize open-access (free full-text) articles.\n"
        "Send /cancel to exit."
    )
    await safe_edit_or_reply(update, text, InlineKeyboardMarkup([nav_row(back_data="articles:menu", show_main=True)]))
    return WAIT_PUBMED_QUERY


async def pubmed_query_input(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    if not update.message or not update.message.text:
        return ConversationHandler.END
    term = update.message.text.strip()
    await _run_and_reply_pubmed(update, context, term)
    return ConversationHandler.END


async def _cancel_pubmed(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    if update.message:
        await update.message.reply_text("PubMed search cancelled.")
    return ConversationHandler.END


def register_article_handlers(app) -> None:
    app.add_handler(CallbackQueryHandler(articles_menu_callback, pattern=r"^articles:menu$"))
    app.add_handler(CallbackQueryHandler(databases_directory_callback, pattern=r"^articles:dbs$"))
    app.add_handler(CommandHandler("pubmed", pubmed_command))
    conv = ConversationHandler(
        entry_points=[CallbackQueryHandler(pubmed_prompt_callback, pattern=r"^articles:pubmed$")],
        states={
            WAIT_PUBMED_QUERY: [
                MessageHandler(filters.TEXT & ~filters.COMMAND & filters.UpdateType.MESSAGE, pubmed_query_input)
            ]
        },
        fallbacks=[
            CommandHandler("cancel", _cancel_pubmed),
            CallbackQueryHandler(articles_menu_callback, pattern=r"^articles:menu$"),
            CallbackQueryHandler(_cancel_pubmed, pattern=r"^menu:main$"),
        ],
        allow_reentry=True,
        per_message=False,
    )
    app.add_handler(conv)
