"""Database layer supporting SQLite (default) and PostgreSQL (via DATABASE_URL)."""

from __future__ import annotations

import logging
import sqlite3
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _today_utc() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d")


class Database:
    """Lightweight relational store for SQLite and PostgreSQL.

    Uses `?` placeholders internally and converts them to `%s` when connected
    to PostgreSQL via `psycopg` (v3) or `psycopg2`.
    """

    def __init__(self, *, database_url: str = "", sqlite_path: str | Path = "data/research_bot.db") -> None:
        self.database_url = database_url.strip()
        self.is_postgres = self.database_url.lower().startswith(("postgres://", "postgresql://"))
        if self.database_url.lower().startswith("sqlite:///"):
            self.sqlite_path = Path(self.database_url.removeprefix("sqlite:///"))
        else:
            self.sqlite_path = Path(sqlite_path)
        self._lock = threading.RLock()
        self._conn: Any = None
        self._pg_driver: str | None = None

    def connect(self) -> None:
        with self._lock:
            if self._conn is not None:
                return
            if self.is_postgres:
                self._conn = self._open_postgres()
            else:
                if str(self.sqlite_path) != ":memory:":
                    self.sqlite_path.parent.mkdir(parents=True, exist_ok=True)
                conn = sqlite3.connect(str(self.sqlite_path), check_same_thread=False)
                conn.row_factory = sqlite3.Row
                conn.execute("PRAGMA foreign_keys = ON")
                conn.execute("PRAGMA journal_mode = WAL")
                self._conn = conn
            self.init_schema()

    def _open_postgres(self) -> Any:
        url = self.database_url
        if url.startswith("postgres://"):
            url = "postgresql://" + url.removeprefix("postgres://")
        try:
            import psycopg  # type: ignore[import-not-found]
            from psycopg.rows import dict_row  # type: ignore[import-not-found]

            self._pg_driver = "psycopg3"
            return psycopg.connect(url, row_factory=dict_row, autocommit=False)
        except ImportError:
            pass
        try:
            import psycopg2  # type: ignore[import-not-found]
            import psycopg2.extras  # type: ignore[import-not-found]

            self._pg_driver = "psycopg2"
            conn = psycopg2.connect(url, cursor_factory=psycopg2.extras.RealDictCursor)
            conn.autocommit = False
            return conn
        except ImportError as exc:
            raise RuntimeError(
                "PostgreSQL DATABASE_URL detected, but neither 'psycopg' nor 'psycopg2' "
                "is installed. Install 'psycopg[binary]' or unset DATABASE_URL to use SQLite."
            ) from exc

    def close(self) -> None:
        with self._lock:
            if self._conn is not None:
                self._conn.close()
                self._conn = None

    def _sql(self, query: str) -> str:
        return query.replace("?", "%s") if self.is_postgres else query

    def _execute(self, query: str, params: tuple[Any, ...] = ()) -> Any:
        assert self._conn is not None, "Database.connect() must be called first."
        cur = self._conn.cursor()
        cur.execute(self._sql(query), params)
        return cur

    def _row_to_dict(self, row: Any) -> dict[str, Any] | None:
        if row is None:
            return None
        return dict(row)

    def _rows_to_dicts(self, rows: list[Any]) -> list[dict[str, Any]]:
        return [dict(r) for r in rows]

    def init_schema(self) -> None:
        pk = "SERIAL PRIMARY KEY" if self.is_postgres else "INTEGER PRIMARY KEY AUTOINCREMENT"
        statements = [
            f"""
            CREATE TABLE IF NOT EXISTS categories (
                id {pk},
                resource_type TEXT NOT NULL,
                slug TEXT NOT NULL,
                name TEXT NOT NULL,
                description TEXT NOT NULL DEFAULT '',
                topic_guide TEXT NOT NULL DEFAULT '',
                sort_order INTEGER NOT NULL DEFAULT 0,
                UNIQUE(resource_type, slug)
            )
            """,
            f"""
            CREATE TABLE IF NOT EXISTS resources (
                id {pk},
                resource_type TEXT NOT NULL,
                category_id INTEGER NOT NULL REFERENCES categories(id) ON DELETE CASCADE,
                title TEXT NOT NULL,
                author_or_source TEXT NOT NULL DEFAULT '',
                year TEXT NOT NULL DEFAULT '',
                description TEXT NOT NULL DEFAULT '',
                features TEXT NOT NULL DEFAULT '',
                url TEXT NOT NULL DEFAULT '',
                tutorial_url TEXT NOT NULL DEFAULT '',
                tags TEXT NOT NULL DEFAULT '',
                telegram_file_id TEXT NOT NULL DEFAULT '',
                file_name TEXT NOT NULL DEFAULT '',
                submitted_by BIGINT,
                status TEXT NOT NULL DEFAULT 'approved',
                is_open_access INTEGER NOT NULL DEFAULT 1,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
            """,
            """
            CREATE TABLE IF NOT EXISTS users (
                user_id BIGINT PRIMARY KEY,
                username TEXT NOT NULL DEFAULT '',
                first_name TEXT NOT NULL DEFAULT '',
                daily_subscribed INTEGER NOT NULL DEFAULT 0,
                daily_last_sent TEXT NOT NULL DEFAULT '',
                joined_at TEXT NOT NULL,
                last_seen_at TEXT NOT NULL
            )
            """,
            """
            CREATE TABLE IF NOT EXISTS bookmarks (
                user_id BIGINT NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
                resource_id INTEGER NOT NULL REFERENCES resources(id) ON DELETE CASCADE,
                created_at TEXT NOT NULL,
                PRIMARY KEY (user_id, resource_id)
            )
            """,
            f"""
            CREATE TABLE IF NOT EXISTS daily_lessons (
                id {pk},
                category TEXT NOT NULL,
                title TEXT NOT NULL,
                content TEXT NOT NULL,
                key_takeaway TEXT NOT NULL DEFAULT '',
                UNIQUE(title)
            )
            """,
            f"""
            CREATE TABLE IF NOT EXISTS search_logs (
                id {pk},
                user_id BIGINT NOT NULL,
                query TEXT NOT NULL,
                source TEXT NOT NULL DEFAULT 'library',
                results_count INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL
            )
            """,
            "CREATE INDEX IF NOT EXISTS idx_resources_type_cat ON resources(resource_type, category_id)",
            "CREATE INDEX IF NOT EXISTS idx_categories_type ON categories(resource_type, sort_order)",
        ]
        with self._lock:
            for stmt in statements:
                self._execute(stmt)
            self._migrate_resources_columns()
            self._conn.commit()

    def _migrate_resources_columns(self) -> None:
        """Safely add upload/moderation columns to existing databases."""
        new_cols = [
            ("telegram_file_id", "TEXT NOT NULL DEFAULT ''"),
            ("file_name", "TEXT NOT NULL DEFAULT ''"),
            ("submitted_by", "BIGINT"),
            ("status", "TEXT NOT NULL DEFAULT 'approved'"),
        ]
        if self.is_postgres:
            for col, ddl in new_cols:
                self._execute(f"ALTER TABLE resources ADD COLUMN IF NOT EXISTS {col} {ddl}")
            return
        existing = {
            row["name"] if isinstance(row, sqlite3.Row) else row[1]
            for row in self._execute("PRAGMA table_info(resources)").fetchall()
        }
        for col, ddl in new_cols:
            if col not in existing:
                self._execute(f"ALTER TABLE resources ADD COLUMN {col} {ddl}")

    # ------------------------------------------------------------------
    # Users & Daily Learning
    # ------------------------------------------------------------------
    def upsert_user(self, user_id: int, username: str | None = "", first_name: str | None = "") -> None:
        now = _utc_now_iso()
        uname = username or ""
        fname = first_name or ""
        with self._lock:
            existing = self._execute("SELECT user_id FROM users WHERE user_id = ?", (user_id,)).fetchone()
            if existing:
                self._execute(
                    "UPDATE users SET username = ?, first_name = ?, last_seen_at = ? WHERE user_id = ?",
                    (uname, fname, now, user_id),
                )
            else:
                self._execute(
                    """
                    INSERT INTO users (user_id, username, first_name, daily_subscribed, daily_last_sent, joined_at, last_seen_at)
                    VALUES (?, ?, ?, 0, '', ?, ?)
                    """,
                    (user_id, uname, fname, now, now),
                )
            self._conn.commit()

    def get_user(self, user_id: int) -> dict[str, Any] | None:
        with self._lock:
            row = self._execute("SELECT * FROM users WHERE user_id = ?", (user_id,)).fetchone()
            return self._row_to_dict(row)

    def set_daily_subscription(self, user_id: int, subscribed: bool) -> None:
        with self._lock:
            self._execute(
                "UPDATE users SET daily_subscribed = ? WHERE user_id = ?",
                (1 if subscribed else 0, user_id),
            )
            self._conn.commit()

    def get_daily_subscribers_due(self, date_str: str | None = None) -> list[dict[str, Any]]:
        target = date_str or _today_utc()
        with self._lock:
            rows = self._execute(
                "SELECT * FROM users WHERE daily_subscribed = 1 AND daily_last_sent <> ?",
                (target,),
            ).fetchall()
            return self._rows_to_dicts(rows)

    def mark_daily_sent(self, user_id: int, date_str: str | None = None) -> None:
        target = date_str or _today_utc()
        with self._lock:
            self._execute(
                "UPDATE users SET daily_last_sent = ? WHERE user_id = ?",
                (target, user_id),
            )
            self._conn.commit()

    def get_daily_lesson_for_date(self, date_str: str | None = None) -> dict[str, Any] | None:
        target = date_str or _today_utc()
        with self._lock:
            lessons = self._rows_to_dicts(
                self._execute("SELECT * FROM daily_lessons ORDER BY id ASC").fetchall()
            )
        if not lessons:
            return None
        try:
            ordinal = datetime.strptime(target, "%Y-%m-%d").toordinal()
        except ValueError:
            ordinal = 0
        return lessons[ordinal % len(lessons)]

    def upsert_daily_lesson(self, category: str, title: str, content: str, key_takeaway: str = "") -> None:
        with self._lock:
            existing = self._execute("SELECT id FROM daily_lessons WHERE title = ?", (title,)).fetchone()
            if existing:
                return
            self._execute(
                "INSERT INTO daily_lessons (category, title, content, key_takeaway) VALUES (?, ?, ?, ?)",
                (category, title, content, key_takeaway),
            )
            self._conn.commit()

    # ------------------------------------------------------------------
    # Categories
    # ------------------------------------------------------------------
    def ensure_category(
        self,
        resource_type: str,
        slug: str,
        name: str,
        description: str = "",
        topic_guide: str = "",
        sort_order: int = 0,
    ) -> int:
        with self._lock:
            row = self._execute(
                "SELECT id FROM categories WHERE resource_type = ? AND slug = ?",
                (resource_type, slug),
            ).fetchone()
            if row:
                cid = row["id"] if isinstance(row, (dict, sqlite3.Row)) else row[0]
                return int(cid)
            if self.is_postgres:
                row = self._execute(
                    """
                    INSERT INTO categories (resource_type, slug, name, description, topic_guide, sort_order)
                    VALUES (?, ?, ?, ?, ?, ?) RETURNING id
                    """,
                    (resource_type, slug, name, description, topic_guide, sort_order),
                ).fetchone()
                self._conn.commit()
                return int(row["id"])
            cur = self._execute(
                """
                INSERT INTO categories (resource_type, slug, name, description, topic_guide, sort_order)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (resource_type, slug, name, description, topic_guide, sort_order),
            )
            self._conn.commit()
            return int(cur.lastrowid)

    def get_categories(self, resource_type: str) -> list[dict[str, Any]]:
        with self._lock:
            rows = self._execute(
                """
                SELECT c.*, COUNT(r.id) AS resource_count
                FROM categories c
                LEFT JOIN resources r ON r.category_id = c.id AND r.status = 'approved'
                WHERE c.resource_type = ?
                GROUP BY c.id
                ORDER BY c.sort_order ASC, c.name ASC
                """,
                (resource_type,),
            ).fetchall()
            return self._rows_to_dicts(rows)

    def get_category(self, category_id: int) -> dict[str, Any] | None:
        with self._lock:
            row = self._execute("SELECT * FROM categories WHERE id = ?", (category_id,)).fetchone()
            return self._row_to_dict(row)

    # ------------------------------------------------------------------
    # Resources CRUD
    # ------------------------------------------------------------------
    def add_resource(
        self,
        *,
        resource_type: str,
        category_id: int,
        title: str,
        author_or_source: str = "",
        year: str = "",
        description: str = "",
        features: str = "",
        url: str = "",
        tutorial_url: str = "",
        tags: str = "",
        telegram_file_id: str = "",
        file_name: str = "",
        submitted_by: int | None = None,
        status: str = "approved",
        is_open_access: bool = True,
    ) -> int:
        now = _utc_now_iso()
        with self._lock:
            if self.is_postgres:
                row = self._execute(
                    """
                    INSERT INTO resources
                    (resource_type, category_id, title, author_or_source, year, description,
                     features, url, tutorial_url, tags, telegram_file_id, file_name,
                     submitted_by, status, is_open_access, created_at, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?) RETURNING id
                    """,
                    (
                        resource_type,
                        category_id,
                        title.strip(),
                        author_or_source.strip(),
                        year.strip(),
                        description.strip(),
                        features.strip(),
                        url.strip(),
                        tutorial_url.strip(),
                        tags.strip(),
                        telegram_file_id.strip(),
                        file_name.strip(),
                        submitted_by,
                        status,
                        1 if is_open_access else 0,
                        now,
                        now,
                    ),
                ).fetchone()
                self._conn.commit()
                return int(row["id"])
            cur = self._execute(
                """
                INSERT INTO resources
                (resource_type, category_id, title, author_or_source, year, description,
                 features, url, tutorial_url, tags, telegram_file_id, file_name,
                 submitted_by, status, is_open_access, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    resource_type,
                    category_id,
                    title.strip(),
                    author_or_source.strip(),
                    year.strip(),
                    description.strip(),
                    features.strip(),
                    url.strip(),
                    tutorial_url.strip(),
                    tags.strip(),
                    telegram_file_id.strip(),
                    file_name.strip(),
                    submitted_by,
                    status,
                    1 if is_open_access else 0,
                    now,
                    now,
                ),
            )
            self._conn.commit()
            return int(cur.lastrowid)

    def resource_exists(self, resource_type: str, category_id: int, title: str) -> bool:
        with self._lock:
            row = self._execute(
                "SELECT 1 FROM resources WHERE resource_type = ? AND category_id = ? AND title = ?",
                (resource_type, category_id, title.strip()),
            ).fetchone()
            return row is not None

    def get_resource(self, resource_id: int) -> dict[str, Any] | None:
        with self._lock:
            row = self._execute(
                """
                SELECT r.*, c.name AS category_name, c.slug AS category_slug
                FROM resources r
                JOIN categories c ON c.id = r.category_id
                WHERE r.id = ?
                """,
                (resource_id,),
            ).fetchone()
            return self._row_to_dict(row)

    def list_resources(
        self,
        *,
        resource_type: str | None = None,
        category_id: int | None = None,
        limit: int = 5,
        offset: int = 0,
        newest_first: bool = False,
    ) -> tuple[list[dict[str, Any]], int]:
        where: list[str] = ["r.status = 'approved'"]
        params: list[Any] = []
        if resource_type:
            where.append("r.resource_type = ?")
            params.append(resource_type)
        if category_id is not None:
            where.append("r.category_id = ?")
            params.append(category_id)
        clause = f"WHERE {' AND '.join(where)}" if where else ""
        order_clause = "ORDER BY r.created_at DESC, r.id DESC" if newest_first else "ORDER BY r.id ASC"
        with self._lock:
            count_row = self._execute(f"SELECT COUNT(*) AS cnt FROM resources r {clause}", tuple(params)).fetchone()
            total = int(count_row["cnt"] if isinstance(count_row, (dict, sqlite3.Row)) else count_row[0])
            rows = self._execute(
                f"""
                SELECT r.*, c.name AS category_name, c.slug AS category_slug
                FROM resources r
                JOIN categories c ON c.id = r.category_id
                {clause}
                {order_clause}
                LIMIT ? OFFSET ?
                """,
                tuple(params) + (limit, offset),
            ).fetchall()
            return self._rows_to_dicts(rows), total

    def get_resource_by_title(self, resource_type: str, title_query: str) -> dict[str, Any] | None:
        pattern = f"%{title_query.strip().lower()}%"
        with self._lock:
            row = self._execute(
                """
                SELECT r.*, c.name AS category_name, c.slug AS category_slug
                FROM resources r
                JOIN categories c ON c.id = r.category_id
                WHERE r.resource_type = ? AND LOWER(r.title) LIKE ?
                ORDER BY r.id ASC
                LIMIT 1
                """,
                (resource_type, pattern),
            ).fetchone()
            return self._row_to_dict(row)

    def update_resource_field(self, resource_id: int, field: str, value: Any) -> bool:
        allowed = {
            "title",
            "author_or_source",
            "year",
            "description",
            "features",
            "url",
            "tutorial_url",
            "tags",
            "category_id",
        }
        if field not in allowed:
            raise ValueError(f"Field '{field}' cannot be updated.")
        now = _utc_now_iso()
        with self._lock:
            cur = self._execute(
                f"UPDATE resources SET {field} = ?, updated_at = ? WHERE id = ?",
                (value, now, resource_id),
            )
            self._conn.commit()
            return cur.rowcount > 0

    def list_pending_resources(self, limit: int = 10, offset: int = 0) -> tuple[list[dict[str, Any]], int]:
        with self._lock:
            count_row = self._execute("SELECT COUNT(*) AS cnt FROM resources WHERE status = 'pending'").fetchone()
            total = int(count_row["cnt"] if isinstance(count_row, (dict, sqlite3.Row)) else count_row[0])
            rows = self._execute(
                """
                SELECT r.*, c.name AS category_name, c.slug AS category_slug
                FROM resources r
                JOIN categories c ON c.id = r.category_id
                WHERE r.status = 'pending'
                ORDER BY r.created_at ASC, r.id ASC
                LIMIT ? OFFSET ?
                """,
                (limit, offset),
            ).fetchall()
            return self._rows_to_dicts(rows), total

    def set_resource_status(self, resource_id: int, status: str) -> bool:
        if status not in {"approved", "pending", "rejected"}:
            raise ValueError(f"Invalid status: {status}")
        with self._lock:
            cur = self._execute(
                "UPDATE resources SET status = ?, updated_at = ? WHERE id = ?",
                (status, _utc_now_iso(), resource_id),
            )
            self._conn.commit()
            return cur.rowcount > 0

    def delete_resource(self, resource_id: int) -> bool:
        with self._lock:
            cur = self._execute("DELETE FROM resources WHERE id = ?", (resource_id,))
            self._conn.commit()
            return cur.rowcount > 0

    # ------------------------------------------------------------------
    # Search
    # ------------------------------------------------------------------
    def search_resources(
        self,
        query: str,
        *,
        resource_type: str | None = None,
        limit: int = 5,
        offset: int = 0,
    ) -> tuple[list[dict[str, Any]], int]:
        cleaned = query.strip().lower()
        if not cleaned:
            return [], 0
        pattern = f"%{cleaned}%"
        where = [
            "r.status = 'approved'",
            "(LOWER(r.title) LIKE ? OR LOWER(r.author_or_source) LIKE ? OR "
            "LOWER(r.description) LIKE ? OR LOWER(r.features) LIKE ? OR "
            "LOWER(r.tags) LIKE ? OR LOWER(c.name) LIKE ?)"
        ]
        params: list[Any] = [pattern, pattern, pattern, pattern, pattern, pattern]
        if resource_type:
            where.append("r.resource_type = ?")
            params.append(resource_type)
        clause = "WHERE " + " AND ".join(where)
        with self._lock:
            count_row = self._execute(
                f"SELECT COUNT(*) AS cnt FROM resources r JOIN categories c ON c.id = r.category_id {clause}",
                tuple(params),
            ).fetchone()
            total = int(count_row["cnt"] if isinstance(count_row, (dict, sqlite3.Row)) else count_row[0])
            rows = self._execute(
                f"""
                SELECT r.*, c.name AS category_name, c.slug AS category_slug
                FROM resources r
                JOIN categories c ON c.id = r.category_id
                {clause}
                ORDER BY
                    CASE WHEN LOWER(r.title) LIKE ? THEN 0 ELSE 1 END,
                    r.title ASC
                LIMIT ? OFFSET ?
                """,
                tuple(params) + (pattern, limit, offset),
            ).fetchall()
            return self._rows_to_dicts(rows), total

    def log_search(self, user_id: int, query: str, source: str, results_count: int) -> None:
        with self._lock:
            self._execute(
                "INSERT INTO search_logs (user_id, query, source, results_count, created_at) VALUES (?, ?, ?, ?, ?)",
                (user_id, query.strip()[:200], source, results_count, _utc_now_iso()),
            )
            self._conn.commit()

    # ------------------------------------------------------------------
    # Bookmarks
    # ------------------------------------------------------------------
    def is_bookmarked(self, user_id: int, resource_id: int) -> bool:
        with self._lock:
            row = self._execute(
                "SELECT 1 FROM bookmarks WHERE user_id = ? AND resource_id = ?",
                (user_id, resource_id),
            ).fetchone()
            return row is not None

    def toggle_bookmark(self, user_id: int, resource_id: int) -> bool:
        """Toggle bookmark and return True if now bookmarked, False if removed."""
        with self._lock:
            existing = self._execute(
                "SELECT 1 FROM bookmarks WHERE user_id = ? AND resource_id = ?",
                (user_id, resource_id),
            ).fetchone()
            if existing:
                self._execute(
                    "DELETE FROM bookmarks WHERE user_id = ? AND resource_id = ?",
                    (user_id, resource_id),
                )
                self._conn.commit()
                return False
            self._execute(
                "INSERT INTO bookmarks (user_id, resource_id, created_at) VALUES (?, ?, ?)",
                (user_id, resource_id, _utc_now_iso()),
            )
            self._conn.commit()
            return True

    def list_bookmarks(self, user_id: int, limit: int = 5, offset: int = 0) -> tuple[list[dict[str, Any]], int]:
        with self._lock:
            count_row = self._execute(
                "SELECT COUNT(*) AS cnt FROM bookmarks WHERE user_id = ?",
                (user_id,),
            ).fetchone()
            total = int(count_row["cnt"] if isinstance(count_row, (dict, sqlite3.Row)) else count_row[0])
            rows = self._execute(
                """
                SELECT r.*, c.name AS category_name, c.slug AS category_slug, b.created_at AS bookmarked_at
                FROM bookmarks b
                JOIN resources r ON r.id = b.resource_id
                JOIN categories c ON c.id = r.category_id
                WHERE b.user_id = ?
                ORDER BY b.created_at DESC
                LIMIT ? OFFSET ?
                """,
                (user_id, limit, offset),
            ).fetchall()
            return self._rows_to_dicts(rows), total

    # ------------------------------------------------------------------
    # Analytics / Admin Stats
    # ------------------------------------------------------------------
    def get_stats(self) -> dict[str, Any]:
        with self._lock:
            def _count(query: str, params: tuple[Any, ...] = ()) -> int:
                row = self._execute(query, params).fetchone()
                return int(list(row.values())[0] if isinstance(row, dict) else row[0])

            by_type_rows = self._execute(
                "SELECT resource_type, COUNT(*) AS cnt FROM resources WHERE status = 'approved' GROUP BY resource_type"
            ).fetchall()
            by_type = {r["resource_type"]: int(r["cnt"]) for r in self._rows_to_dicts(by_type_rows)}
            top_queries_rows = self._execute(
                """
                SELECT query, COUNT(*) AS cnt
                FROM search_logs
                GROUP BY query
                ORDER BY cnt DESC
                LIMIT 5
                """
            ).fetchall()
            return {
                "users": _count("SELECT COUNT(*) FROM users"),
                "daily_subscribers": _count("SELECT COUNT(*) FROM users WHERE daily_subscribed = 1"),
                "bookmarks": _count("SELECT COUNT(*) FROM bookmarks"),
                "searches": _count("SELECT COUNT(*) FROM search_logs"),
                "daily_lessons": _count("SELECT COUNT(*) FROM daily_lessons"),
                "categories": _count("SELECT COUNT(*) FROM categories"),
                "resources_total": sum(by_type.values()),
                "pending_submissions": _count("SELECT COUNT(*) FROM resources WHERE status = 'pending'"),
                "resources_by_type": by_type,
                "top_queries": self._rows_to_dicts(top_queries_rows),
            }
