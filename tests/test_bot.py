"""Comprehensive unit and handler integration tests for Research Education Hub."""

from __future__ import annotations

import asyncio
import os
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock

from bot.config import Settings, load_settings
from bot.database import Database
from bot.formatting import (
    esc,
    format_resource_card,
    is_valid_http_url,
    paginate,
    pagination_row,
)
from bot.handlers import admin as admin_handlers
from bot.handlers import menu as menu_handlers
from bot.handlers import resources as resource_handlers
from bot.handlers import search as search_handlers
from bot.handlers import submit as submit_handlers
from bot.handlers import user as user_handlers
from bot.seed_data import seed_database
from bot.services.pubmed import parse_pubmed_xml
from main import build_application

SAMPLE_PUBMED_XML = """<?xml version="1.0" ?>
<PubmedArticleSet>
  <PubmedArticle>
    <MedlineCitation>
      <PMID>39000001</PMID>
      <Article>
        <Journal>
          <JournalIssue>
            <PubDate><Year>2025</Year></PubDate>
          </JournalIssue>
          <Title>Journal of Clinical Epidemiology</Title>
        </Journal>
        <ArticleTitle>Randomized trial of <i>structured</i> research training.</ArticleTitle>
        <Abstract>
          <AbstractText Label="BACKGROUND">Students need practical research skills.</AbstractText>
          <AbstractText Label="RESULTS">Scores improved significantly.</AbstractText>
        </Abstract>
        <AuthorList>
          <Author><LastName>Smith</LastName><Initials>JA</Initials></Author>
          <Author><LastName>Bekele</LastName><Initials>T</Initials></Author>
        </AuthorList>
      </Article>
    </MedlineCitation>
    <PubmedData>
      <ArticleIdList>
        <ArticleId IdType="pubmed">39000001</ArticleId>
        <ArticleId IdType="pmc">PMC1234567</ArticleId>
      </ArticleIdList>
    </PubmedData>
  </PubmedArticle>
</PubmedArticleSet>
"""


def _make_update(*, user_id: int = 1001, text: str = "", callback_data: str = "", args: list[str] | None = None):
    user = SimpleNamespace(id=user_id, username="student", first_name="Alex")
    sent_messages: list[tuple[str, object]] = []
    edited_messages: list[tuple[str, object]] = []
    answers: list[tuple[str | None, bool]] = []

    async def reply_text(text=None, reply_markup=None, parse_mode=None, disable_web_page_preview=True):
        sent_messages.append((text, reply_markup))

    async def edit_message_text(text=None, reply_markup=None, parse_mode=None, disable_web_page_preview=True):
        edited_messages.append((text, reply_markup))

    async def answer(text=None, show_alert=False):
        answers.append((text, show_alert))

    message = SimpleNamespace(text=text, reply_text=reply_text)
    callback_query = (
        SimpleNamespace(data=callback_data, message=message, answer=answer, edit_message_text=edit_message_text)
        if callback_data
        else None
    )
    update = SimpleNamespace(
        effective_user=user,
        message=None if callback_query else message,
        effective_message=message,
        callback_query=callback_query,
    )
    return update, sent_messages, edited_messages, answers


def _make_context(settings: Settings, db: Database, *, args: list[str] | None = None, user_data: dict | None = None):
    return SimpleNamespace(
        bot_data={"settings": settings, "db": db},
        user_data={} if user_data is None else user_data,
        args=args or [],
        bot=SimpleNamespace(send_message=AsyncMock(), send_document=AsyncMock()),
    )


class ConfigAndFormattingTests(unittest.TestCase):
    def test_settings_validation_and_admin_check(self) -> None:
        empty = Settings(bot_token="")
        with self.assertRaises(ValueError):
            empty.validate()
        cfg = Settings(bot_token="123:ABC", admin_ids=frozenset({42, 99}))
        cfg.validate()
        self.assertTrue(cfg.is_admin(42))
        self.assertFalse(cfg.is_admin(7))
        self.assertFalse(cfg.is_admin(None))

    def test_load_settings_strips_token_and_parses_admins(self) -> None:
        backup = {k: os.environ.get(k) for k in ("BOT_TOKEN", "ADMIN_IDS")}
        try:
            os.environ["BOT_TOKEN"] = "  999:TOKEN  "
            os.environ["ADMIN_IDS"] = "11, 22, invalid, 33"
            cfg = load_settings()
            self.assertEqual(cfg.bot_token, "999:TOKEN")
            self.assertEqual(cfg.admin_ids, frozenset({11, 22, 33}))
        finally:
            for k, v in backup.items():
                if v is None:
                    os.environ.pop(k, None)
                else:
                    os.environ[k] = v

    def test_url_validation_and_html_escaping(self) -> None:
        self.assertTrue(is_valid_http_url("https://www.openintro.org/book/os/"))
        self.assertTrue(is_valid_http_url("http://example.org/resource"))
        self.assertFalse(is_valid_http_url("javascript:alert(1)"))
        self.assertFalse(is_valid_http_url("ftp://example.org/file"))
        self.assertFalse(is_valid_http_url("not-a-url"))
        self.assertEqual(esc("<script>&\"x\""), "&lt;script&gt;&amp;&quot;x&quot;")

    def test_pagination_helpers(self) -> None:
        self.assertEqual(paginate(12, 0, 5), (0, 3, 0))
        self.assertEqual(paginate(12, 5, 5), (2, 3, 10))
        self.assertEqual(paginate(0, 0, 5), (0, 1, 0))
        row = pagination_row("cat:1", 1, 3)
        self.assertEqual(len(row), 3)
        self.assertEqual(pagination_row("cat:1", 0, 1), [])

    def test_format_resource_card_escapes_special_chars(self) -> None:
        card = format_resource_card(
            {
                "resource_type": "book",
                "title": "Stats & <Design>",
                "category_name": "Biostatistics",
                "author_or_source": "Jane Doe",
                "year": "2024",
                "description": "Covers p < 0.05 & CIs.",
                "features": "t-tests, ANOVA",
                "url": "https://www.openintro.org/",
            }
        )
        self.assertIn("Stats &amp; &lt;Design&gt;", card)
        self.assertIn("p &lt; 0.05 &amp; CIs.", card)
        self.assertIn('href="https://www.openintro.org/"', card)


class PubMedParserTests(unittest.TestCase):
    def test_parse_pubmed_xml(self) -> None:
        articles = parse_pubmed_xml(SAMPLE_PUBMED_XML)
        self.assertEqual(len(articles), 1)
        art = articles[0]
        self.assertEqual(art.pmid, "39000001")
        self.assertEqual(art.title, "Randomized trial of structured research training.")
        self.assertEqual(art.authors, "Smith JA, Bekele T")
        self.assertEqual(art.year, "2025")
        self.assertIn("BACKGROUND: Students need practical research skills.", art.abstract)
        self.assertEqual(art.pubmed_url, "https://pubmed.ncbi.nlm.nih.gov/39000001/")
        self.assertEqual(art.pmc_url, "https://pmc.ncbi.nlm.nih.gov/articles/PMC1234567/")


class DatabaseAndSeedTests(unittest.TestCase):
    def setUp(self) -> None:
        self.db = Database(sqlite_path=":memory:")
        self.db.connect()
        self.summary = seed_database(self.db)

    def tearDown(self) -> None:
        self.db.close()

    def test_seed_covers_all_required_categories_and_is_idempotent(self) -> None:
        self.assertEqual(len(self.db.get_categories("book")), 4)
        self.assertEqual(len(self.db.get_categories("video")), 8)
        self.assertEqual(len(self.db.get_categories("article")), 8)
        self.assertEqual(len(self.db.get_categories("tool")), 6)
        self.assertGreaterEqual(self.summary["resources_added"], 40)
        self.assertEqual(self.summary["lessons"], 12)

        # Verify every seeded URL is valid http/https
        items, total = self.db.list_resources(limit=500, offset=0)
        self.assertEqual(len(items), total)
        for item in items:
            self.assertTrue(is_valid_http_url(item["url"]), f"Invalid URL: {item}")
            if item["tutorial_url"]:
                self.assertTrue(is_valid_http_url(item["tutorial_url"]), f"Invalid tutorial URL: {item}")

        # Re-seeding adds zero duplicates
        second = seed_database(self.db)
        self.assertEqual(second["resources_added"], 0)

    def test_crud_search_bookmarks_and_stats(self) -> None:
        book_cats = self.db.get_categories("book")
        cid = book_cats[0]["id"]
        rid = self.db.add_resource(
            resource_type="book",
            category_id=cid,
            title="Clinical Research Starter",
            author_or_source="University Press",
            description="Sample size and protocol design.",
            url="https://example.org/clinical-starter",
            tags="sample size protocol",
        )
        self.assertEqual(self.db.get_resource(rid)["title"], "Clinical Research Starter")
        self.db.update_resource_field(rid, "title", "Clinical Research Guide")
        self.assertEqual(self.db.get_resource(rid)["title"], "Clinical Research Guide")

        matches, count = self.db.search_resources("clinical research guide")
        self.assertEqual(count, 1)
        self.assertEqual(matches[0]["id"], rid)

        self.db.upsert_user(555, "user555", "Maya")
        self.assertTrue(self.db.toggle_bookmark(555, rid))
        bms, btotal = self.db.list_bookmarks(555)
        self.assertEqual(btotal, 1)
        self.assertEqual(bms[0]["id"], rid)
        self.assertFalse(self.db.toggle_bookmark(555, rid))
        self.assertEqual(self.db.list_bookmarks(555)[1], 0)

        self.db.log_search(555, "odds ratio", "all", 2)
        stats = self.db.get_stats()
        self.assertEqual(stats["users"], 1)
        self.assertEqual(stats["searches"], 1)

        self.assertTrue(self.db.delete_resource(rid))
        self.assertIsNone(self.db.get_resource(rid))


class HandlersIntegrationTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self) -> None:
        self.db = Database(sqlite_path=":memory:")
        self.db.connect()
        seed_database(self.db)
        self.settings = Settings(
            bot_token="123456:ABC-DEF1234ghIkl-zyx57W2v1u123ew11",
            admin_ids=frozenset({999}),
            page_size=5,
        )

    def tearDown(self) -> None:
        self.db.close()

    async def test_start_menu_and_admin_button_visibility(self) -> None:
        upd, sent, _, _ = _make_update(user_id=100)
        await menu_handlers.start_handler(upd, _make_context(self.settings, self.db))
        text, kb = sent[0]
        self.assertIn("Welcome to Research Education Hub!", text)
        flat = [btn.text for row in kb.inline_keyboard for btn in row]
        for label in ("📚 Books", "🎥 Educational Videos", "📄 Research Articles", "🛠 Research Tools", "ℹ️ About Us", "📞 Contact / Support"):
            self.assertIn(label, flat)
        self.assertNotIn("⚙️ Admin Dashboard", flat)

        upd_admin, sent_admin, _, _ = _make_update(user_id=999)
        await menu_handlers.start_handler(upd_admin, _make_context(self.settings, self.db))
        flat_admin = [btn.text for row in sent_admin[0][1].inline_keyboard for btn in row]
        self.assertIn("⚙️ Admin Dashboard", flat_admin)

    async def test_browse_books_topic_guide_and_bookmark_toggle(self) -> None:
        ctx = _make_context(self.settings, self.db)
        upd, _, edited, _ = _make_update(user_id=200, callback_data="catlist:book")
        await resource_handlers.show_categories_callback(upd, ctx)
        book_menu_labels = [btn.text for row in edited[0][1].inline_keyboard for btn in row]
        self.assertIn("📤 Upload / Submit a Book", book_menu_labels)
        self.assertTrue(any("Research Methodology" in lbl for lbl in book_menu_labels))

        book_cat = self.db.get_categories("book")[0]
        upd2, _, edited2, _ = _make_update(user_id=200, callback_data=f"cat:{book_cat['id']}:0")
        await resource_handlers.show_category_items_callback(upd2, ctx)
        self.assertIn("Research Methodology", edited2[0][0])

        upd_topic, _, edited_topic, _ = _make_update(user_id=200, callback_data=f"topic:{book_cat['id']}:0")
        await resource_handlers.show_topic_guide_callback(upd_topic, ctx)
        self.assertIn("PICO", edited_topic[0][0])

        first_book = self.db.list_resources(resource_type="book", category_id=book_cat["id"], limit=1)[0][0]
        upd_bm, _, edited_bm, answers = _make_update(user_id=200, callback_data=f"bm:{first_book['id']}:c:{book_cat['id']}:0")
        await user_handlers.toggle_bookmark_callback(upd_bm, ctx)
        self.assertEqual(answers[0][0], "Saved to bookmarks!")
        self.assertTrue(self.db.is_bookmarked(200, first_book["id"]))
        self.assertIn("Remove Bookmark", str(edited_bm[0][1]))

    async def test_search_command(self) -> None:
        upd, sent, _, _ = _make_update(user_id=300, text="/search OpenEpi")
        ctx = _make_context(self.settings, self.db, args=["OpenEpi"])
        await search_handlers.search_command(upd, ctx)
        self.assertIn("Search Results", sent[0][0])
        labels = [btn.text for row in sent[0][1].inline_keyboard for btn in row]
        self.assertTrue(any("OpenEpi" in label for label in labels))

    async def test_daily_learning_subscription_and_deduplication(self) -> None:
        ctx = _make_context(self.settings, self.db)
        upd, _, _, answers = _make_update(user_id=400, callback_data="daily:toggle")
        await user_handlers.daily_callback(upd, ctx)
        self.assertIn("Subscribed", answers[0][0])

        sent_first = await user_handlers.send_due_daily_lessons(ctx.bot, self.db)
        sent_second = await user_handlers.send_due_daily_lessons(ctx.bot, self.db)
        self.assertEqual(sent_first, 1)
        self.assertEqual(sent_second, 0)

    async def test_admin_permissions_enforced(self) -> None:
        # Non-admin denied on /admin and stats callback
        upd_cmd, sent_cmd, _, _ = _make_update(user_id=123, text="/admin")
        await admin_handlers.admin_command(upd_cmd, _make_context(self.settings, self.db))
        self.assertIn("Unauthorized", sent_cmd[0][0])

        upd_cb, _, _, ans_cb = _make_update(user_id=123, callback_data="admin:stats")
        await admin_handlers.admin_stats_callback(upd_cb, _make_context(self.settings, self.db))
        self.assertIn("Unauthorized", ans_cb[0][0])
        self.assertTrue(ans_cb[0][1])

        # Authorized admin allowed
        upd_ok, _, edited_ok, _ = _make_update(user_id=999, callback_data="admin:stats")
        await admin_handlers.admin_stats_callback(upd_ok, _make_context(self.settings, self.db))
        self.assertIn("Bot Usage Statistics", edited_ok[0][0])

    async def test_build_application_wires_all_handlers(self) -> None:
        app = build_application(self.settings, self.db)
        self.assertGreater(len(app.handlers[0]), 15)

    async def test_medical_research_lounge_featured_tools_and_dynamic_commands(self) -> None:
        # 1. Medical Research Lounge is seeded in Videos
        mrl = self.db.get_resource_by_title("video", "Medical Research Lounge")
        self.assertIsNotNone(mrl)
        self.assertEqual(mrl["url"], "https://www.youtube.com/@medicalresearchlounge")

        # 2. Featured Tools (SPSS, Mendeley, Zotero) appear at top of Research Tools
        ctx = _make_context(self.settings, self.db)
        upd_tools, _, edited_tools, _ = _make_update(user_id=600, callback_data="catlist:tool")
        await resource_handlers.show_categories_callback(upd_tools, ctx)
        first_row_labels = [btn.text for btn in edited_tools[0][1].inline_keyboard[0]]
        self.assertEqual(first_row_labels, ["⭐ SPSS", "⭐ Mendeley", "⭐ Zotero"])

        # 3. Non-admin cannot use /addvideo or /addarticle
        upd_no, sent_no, _, _ = _make_update(user_id=123, text="/addvideo Test | https://youtube.com/@x")
        await admin_handlers.addvideo_command(upd_no, _make_context(self.settings, self.db))
        self.assertIn("Unauthorized", sent_no[0][0])

        # 4. Admin can dynamically add a video and an article, and both appear in Latest
        upd_vid, sent_vid, _, _ = _make_update(
            user_id=999,
            text="/addvideo Regression Basics | https://www.youtube.com/@medicalresearchlounge | Medical Research Lounge | Quick intro",
        )
        await admin_handlers.addvideo_command(upd_vid, _make_context(self.settings, self.db))
        self.assertIn("Added", sent_vid[0][0])

        upd_art, sent_art, _, _ = _make_update(
            user_id=999,
            text="/addarticle Hypertension Trial 2026 | https://pubmed.ncbi.nlm.nih.gov/39000001/ | NEJM | Landmark RCT",
        )
        await admin_handlers.addarticle_command(upd_art, _make_context(self.settings, self.db))
        self.assertIn("Added", sent_art[0][0])

        upd_latest, _, edited_latest, _ = _make_update(user_id=600, callback_data="latest:article:0")
        await resource_handlers.show_latest_resources_callback(upd_latest, ctx)
        latest_labels = [btn.text for row in edited_latest[0][1].inline_keyboard for btn in row]
        self.assertTrue(any("Hypertension Trial 2026" in lbl for lbl in latest_labels))

        # 5. Admin can share newly added article with subscribers
        self.db.upsert_user(777, "sub", "Sub")
        self.db.set_daily_subscription(777, True)
        new_art = self.db.get_resource_by_title("article", "Hypertension Trial 2026")
        bctx = _make_context(self.settings, self.db)
        upd_bc, _, edited_bc, _ = _make_update(user_id=999, callback_data=f"admin:broadcast_res:{new_art['id']}")
        await admin_handlers.admin_broadcast_resource_callback(upd_bc, bctx)
        self.assertIn("Shared", edited_bc[0][0])
        bctx.bot.send_message.assert_awaited_once()

    async def test_user_file_upload_moderation_and_download(self) -> None:
        # 1. Main menu displays Upload Book / Article button
        upd_menu, sent_menu, _, _ = _make_update(user_id=501)
        await menu_handlers.start_handler(upd_menu, _make_context(self.settings, self.db))
        labels = [btn.text for row in sent_menu[0][1].inline_keyboard for btn in row]
        self.assertIn("📤 Upload Book / Article", labels)

        # 2. Regular user uploads a PDF book -> pending until admin approves
        book_cat = self.db.get_categories("book")[0]
        user_data = {
            "submission": {
                "resource_type": "book",
                "category_id": book_cat["id"],
                "title": "My Clinical Notes",
                "author_or_source": "Student A",
                "description": "Open lecture notes.",
            }
        }
        ctx = _make_context(self.settings, self.db, user_data=user_data)
        doc = SimpleNamespace(file_id="BQACAgQAAxkBAAIB", file_name="clinical_notes.pdf")
        reply_msgs: list[tuple[str, object]] = []

        async def reply_text(text=None, reply_markup=None, parse_mode=None, disable_web_page_preview=True):
            reply_msgs.append((text, reply_markup))

        msg = SimpleNamespace(text=None, document=doc, reply_text=reply_text, chat_id=501)
        upd_doc = SimpleNamespace(
            effective_user=SimpleNamespace(id=501, username="stud", first_name="Stud"),
            message=msg,
            effective_message=msg,
            callback_query=None,
        )
        await submit_handlers.submit_file_or_url(upd_doc, ctx)
        self.assertIn("sent to administrators for review", reply_msgs[0][0])
        ctx.bot.send_message.assert_awaited_once()

        pending, pcount = self.db.list_pending_resources()
        self.assertEqual(pcount, 1)
        sub_id = pending[0]["id"]

        # Not visible in public search yet
        _, public_hits = self.db.search_resources("My Clinical Notes")
        self.assertEqual(public_hits, 0)

        # 3. Admin approves -> becomes visible & download button sends document
        actx = _make_context(self.settings, self.db)
        upd_app, _, edited_app, _ = _make_update(user_id=999, callback_data=f"admin:approve:{sub_id}")
        await admin_handlers.admin_moderate_callback(upd_app, actx)
        self.assertIn("Approved", edited_app[0][0])

        _, public_hits_after = self.db.search_resources("My Clinical Notes")
        self.assertEqual(public_hits_after, 1)

        # 4. Resource detail card includes Download File button & file:<id> sends document
        upd_det, _, edited_det, _ = _make_update(user_id=501, callback_data=f"res:{sub_id}:c:{book_cat['id']}:0")
        await resource_handlers.show_resource_detail_callback(upd_det, actx)
        det_labels = [btn.text for row in edited_det[0][1].inline_keyboard for btn in row]
        self.assertTrue(any("Download File" in lbl for lbl in det_labels))

        upd_dl, _, _, _ = _make_update(user_id=501, callback_data=f"file:{sub_id}")
        upd_dl.callback_query.message.chat_id = 501
        await resource_handlers.send_file_callback(upd_dl, actx)
        actx.bot.send_document.assert_awaited_once_with(
            chat_id=501,
            document="BQACAgQAAxkBAAIB",
            caption="📚 My Clinical Notes",
        )

    async def test_contact_support_details(self) -> None:
        upd, _, edited, _ = _make_update(user_id=502, callback_data="info:contact")
        await menu_handlers.info_callback(upd, _make_context(self.settings, self.db))
        text = edited[0][0]
        for expected in (
            "@HulubanteAmareMengiste",
            "@HundaolS",
            "@Iosyas",
            "befekadueyosias@gmail.com",
            "0952396995",
            "0973376555",
        ):
            self.assertIn(expected, text)


if __name__ == "__main__":
    unittest.main()
