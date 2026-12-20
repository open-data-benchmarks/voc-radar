"""Local SQLite store with WAL mode and fingerprint deduplication."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import sqlite3
from typing import Any

from .models import SignalItem

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS signals (
    fingerprint TEXT PRIMARY KEY,
    source TEXT NOT NULL,
    platform TEXT NOT NULL,
    external_id TEXT NOT NULL,
    title TEXT NOT NULL,
    url TEXT NOT NULL,
    author TEXT NOT NULL DEFAULT '',
    published_at TEXT NOT NULL DEFAULT '',
    fetched_at TEXT NOT NULL,
    matched_keyword TEXT NOT NULL DEFAULT '',
    category TEXT NOT NULL DEFAULT 'mention',
    urgency INTEGER NOT NULL DEFAULT 20,
    score INTEGER NOT NULL DEFAULT 0,
    comments_count INTEGER NOT NULL DEFAULT 0,
    snippet TEXT NOT NULL DEFAULT '',
    signals_json TEXT NOT NULL DEFAULT '[]',
    meta_json TEXT NOT NULL DEFAULT '{}'
);

CREATE INDEX IF NOT EXISTS idx_signals_fetched_at ON signals(fetched_at DESC);
CREATE INDEX IF NOT EXISTS idx_signals_urgency ON signals(urgency DESC);

CREATE TABLE IF NOT EXISTS runs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    project TEXT NOT NULL,
    started_at TEXT NOT NULL,
    finished_at TEXT NOT NULL,
    fetched_count INTEGER NOT NULL,
    new_count INTEGER NOT NULL,
    errors_json TEXT NOT NULL DEFAULT '[]'
);
"""


class RadarStore:
    """SQLite persistence layer deduplicating recurring scans."""

    def __init__(self, db_path: str | Path) -> None:
        self.db_path = Path(db_path)
        if str(self.db_path) != ":memory:":
            self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(str(self.db_path))
        self._conn.row_factory = sqlite3.Row
        self._conn.execute("PRAGMA journal_mode=WAL;")
        self._conn.executescript(SCHEMA_SQL)
        self._conn.commit()

    def close(self) -> None:
        self._conn.close()

    def __enter__(self) -> "RadarStore":
        return self

    def __exit__(self, *_: object) -> None:
        self.close()

    def upsert_signals(self, items: list[SignalItem], *, now_iso: str | None = None) -> list[SignalItem]:
        """Insert new signals, refresh engagement counts on existing ones, and return net-new items."""
        stamp = now_iso or datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        net_new: list[SignalItem] = []
        with self._conn:
            for item in items:
                item.ensure_fingerprint()
                exists = self._conn.execute(
                    "SELECT 1 FROM signals WHERE fingerprint = ?", (item.fingerprint,)
                ).fetchone()
                if exists is None:
                    self._conn.execute(
                        """
                        INSERT INTO signals (
                            fingerprint, source, platform, external_id, title, url,
                            author, published_at, fetched_at, matched_keyword, category,
                            urgency, score, comments_count, snippet, signals_json, meta_json
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            item.fingerprint,
                            item.source,
                            item.platform,
                            item.external_id,
                            item.title,
                            item.url,
                            item.author,
                            item.published_at,
                            stamp,
                            item.matched_keyword,
                            item.category,
                            item.urgency,
                            item.score,
                            item.comments_count,
                            item.snippet,
                            json.dumps(item.signals, ensure_ascii=False),
                            json.dumps(item.meta, ensure_ascii=False),
                        ),
                    )
                    net_new.append(item)
                else:
                    self._conn.execute(
                        """
                        UPDATE signals
                        SET score = MAX(score, ?),
                            comments_count = MAX(comments_count, ?),
                            urgency = MAX(urgency, ?),
                            category = CASE WHEN ? != 'mention' THEN ? ELSE category END
                        WHERE fingerprint = ?
                        """,
                        (
                            item.score,
                            item.comments_count,
                            item.urgency,
                            item.category,
                            item.category,
                            item.fingerprint,
                        ),
                    )
        return net_new

    def record_run(
        self,
        *,
        project: str,
        started_at: str,
        finished_at: str,
        fetched_count: int,
        new_count: int,
        errors: list[str],
    ) -> int:
        with self._conn:
            cur = self._conn.execute(
                """
                INSERT INTO runs (project, started_at, finished_at, fetched_count, new_count, errors_json)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    project,
                    started_at,
                    finished_at,
                    fetched_count,
                    new_count,
                    json.dumps(errors, ensure_ascii=False),
                ),
            )
            return int(cur.lastrowid or 0)

    def recent_signals(
        self,
        *,
        hours: int = 72,
        limit: int = 50,
        min_urgency: int = 0,
    ) -> list[SignalItem]:
        cutoff = (datetime.now(timezone.utc) - timedelta(hours=max(1, hours))).strftime(
            "%Y-%m-%dT%H:%M:%SZ"
        )
        rows = self._conn.execute(
            """
            SELECT * FROM signals
            WHERE fetched_at >= ? AND urgency >= ?
            ORDER BY urgency DESC, comments_count DESC, fetched_at DESC
            LIMIT ?
            """,
            (cutoff, min_urgency, max(1, limit)),
        ).fetchall()
        out: list[SignalItem] = []
        for r in rows:
            out.append(
                SignalItem(
                    source=r["source"],
                    platform=r["platform"],
                    external_id=r["external_id"],
                    title=r["title"],
                    url=r["url"],
                    author=r["author"],
                    published_at=r["published_at"],
                    snippet=r["snippet"],
                    matched_keyword=r["matched_keyword"],
                    score=r["score"],
                    comments_count=r["comments_count"],
                    category=r["category"],
                    urgency=r["urgency"],
                    signals=json.loads(r["signals_json"] or "[]"),
                    meta=json.loads(r["meta_json"] or "{}"),
                    fingerprint=r["fingerprint"],
                )
            )
        return out

    def stats(self) -> dict[str, Any]:
        total = self._conn.execute("SELECT COUNT(*) FROM signals").fetchone()[0]
        by_cat = {
            r[0]: r[1]
            for r in self._conn.execute(
                "SELECT category, COUNT(*) FROM signals GROUP BY category ORDER BY COUNT(*) DESC"
            ).fetchall()
        }
        by_source = {
            r[0]: r[1]
            for r in self._conn.execute(
                "SELECT source, COUNT(*) FROM signals GROUP BY source ORDER BY COUNT(*) DESC"
            ).fetchall()
        }
        last_run_row = self._conn.execute(
            "SELECT project, started_at, finished_at, fetched_count, new_count, errors_json FROM runs ORDER BY id DESC LIMIT 1"
        ).fetchone()
        last_run = None
        if last_run_row is not None:
            last_run = {
                "project": last_run_row["project"],
                "started_at": last_run_row["started_at"],
                "finished_at": last_run_row["finished_at"],
                "fetched_count": last_run_row["fetched_count"],
                "new_count": last_run_row["new_count"],
                "errors": json.loads(last_run_row["errors_json"] or "[]"),
            }
        return {
            "db_path": str(self.db_path),
            "total_signals": total,
            "by_category": by_cat,
            "by_source": by_source,
            "last_run": last_run,
        }
