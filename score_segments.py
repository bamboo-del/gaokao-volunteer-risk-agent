#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Local one-score-one-section table support."""
from __future__ import annotations

import os
import sqlite3
from datetime import datetime
from typing import Any


DEFAULT_SOURCE_TYPE = "官方一分一段表"


def ensure_score_segment_table(conn: sqlite3.Connection) -> None:
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS score_segments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            province TEXT NOT NULL,
            year INTEGER NOT NULL,
            category TEXT NOT NULL,
            score INTEGER NOT NULL,
            same_score_count INTEGER,
            cumulative_rank INTEGER NOT NULL,
            source_file TEXT,
            source_url TEXT,
            source_type TEXT DEFAULT '官方一分一段表',
            updated_at TEXT,
            UNIQUE(province, year, category, score)
        )
        """
    )
    conn.execute(
        "CREATE INDEX IF NOT EXISTS idx_score_segments_lookup "
        "ON score_segments(province, year, category, score)"
    )
    conn.execute(
        "CREATE INDEX IF NOT EXISTS idx_score_segments_province_score "
        "ON score_segments(province, score)"
    )


def ensure_score_segment_db(db_path: str) -> None:
    if not os.path.exists(db_path):
        return
    conn = sqlite3.connect(db_path)
    try:
        ensure_score_segment_table(conn)
        conn.commit()
    finally:
        conn.close()


def _to_int(value: Any) -> int | None:
    if value is None:
        return None
    if isinstance(value, str):
        value = value.strip().replace(",", "")
        if not value:
            return None
    try:
        number = int(float(value))
    except (TypeError, ValueError):
        return None
    return number


def category_candidates(category: str = "") -> list[str]:
    raw = (category or "").strip()
    candidates: list[str] = []

    def add(value: str) -> None:
        if value and value not in candidates:
            candidates.append(value)

    add(raw)
    if not raw:
        add("全体")
        add("综合")
        add("普通类")
    if "综合" in raw:
        add("全体")
        add("综合")
    if "物理" in raw:
        add("物理类")
        add("选考物理")
        add("全体")
    if "历史" in raw:
        add("历史类")
        add("选考历史")
        add("全体")
    if "化学" in raw:
        add("选考化学")
        add("全体")
    if "生物" in raw:
        add("选考生物")
        add("全体")
    if "政治" in raw or "思想政治" in raw:
        add("选考思想政治")
        add("全体")
    if "地理" in raw:
        add("选考地理")
        add("全体")
    if "理科" in raw:
        add("理科")
    if "文科" in raw:
        add("文科")
    add("综合")
    add("普通类")
    add("全体")
    return candidates


def row_to_segment(row: sqlite3.Row | tuple[Any, ...]) -> dict[str, Any]:
    if not isinstance(row, sqlite3.Row):
        keys = [
            "province",
            "year",
            "category",
            "score",
            "same_score_count",
            "cumulative_rank",
            "source_file",
            "source_url",
            "source_type",
            "updated_at",
        ]
        row = dict(zip(keys, row))
    same_count = _to_int(row["same_score_count"]) or 0
    cumulative = _to_int(row["cumulative_rank"]) or 0
    rank_start = max(1, cumulative - same_count + 1) if cumulative and same_count else cumulative
    return {
        "province": row["province"],
        "year": row["year"],
        "category": row["category"],
        "score": row["score"],
        "same_score_count": same_count,
        "cumulative_rank": cumulative,
        "rank_start": rank_start,
        "rank_end": cumulative,
        "source_file": row["source_file"],
        "source_url": row["source_url"],
        "source_type": row["source_type"] or DEFAULT_SOURCE_TYPE,
        "updated_at": row["updated_at"],
        "note": "同分考生内部排序无法仅靠一分一段表确定，系统采用累计人数作为保守位次。",
    }


def lookup_score_segment(
    db_path: str,
    province: str,
    score: int,
    category: str = "",
    year: int | None = None,
) -> dict[str, Any] | None:
    if not os.path.exists(db_path) or not province or not score:
        return None
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    try:
        ensure_score_segment_table(conn)
        years: list[int]
        if year:
            years = [year]
        else:
            years = [
                row[0]
                for row in conn.execute(
                    "SELECT DISTINCT year FROM score_segments WHERE province LIKE ? ORDER BY year DESC",
                    (f"%{province}%",),
                ).fetchall()
            ]
        for target_year in years:
            for target_category in category_candidates(category):
                row = conn.execute(
                    """
                    SELECT province, year, category, score, same_score_count, cumulative_rank,
                           source_file, source_url, source_type, updated_at
                    FROM score_segments
                    WHERE province LIKE ? AND year=? AND category=? AND score=?
                    LIMIT 1
                    """,
                    (f"%{province}%", target_year, target_category, score),
                ).fetchone()
                if not row:
                    # Some published tables group all top scores into one row,
                    # such as "684及以上". The database stores that lower bound
                    # as score=684, so a higher submitted score should resolve to
                    # the same top bucket instead of being reported as missing.
                    row = conn.execute(
                        """
                        SELECT province, year, category, score, same_score_count, cumulative_rank,
                               source_file, source_url, source_type, updated_at
                        FROM score_segments
                        WHERE province LIKE ? AND year=? AND category=?
                          AND score=(
                              SELECT MAX(score) FROM score_segments
                              WHERE province LIKE ? AND year=? AND category=?
                          )
                          AND ? > score
                        LIMIT 1
                        """,
                        (
                            f"%{province}%",
                            target_year,
                            target_category,
                            f"%{province}%",
                            target_year,
                            target_category,
                            score,
                        ),
                    ).fetchone()
                if row:
                    return row_to_segment(row)
        return None
    finally:
        conn.close()


def score_segment_summary(db_path: str) -> dict[str, Any]:
    if not os.path.exists(db_path):
        return {"total": 0, "provinces": [], "years": []}
    conn = sqlite3.connect(db_path)
    try:
        ensure_score_segment_table(conn)
        total = conn.execute("SELECT COUNT(*) FROM score_segments").fetchone()[0]
        provinces = [r[0] for r in conn.execute("SELECT DISTINCT province FROM score_segments ORDER BY province").fetchall()]
        years = [r[0] for r in conn.execute("SELECT DISTINCT year FROM score_segments ORDER BY year DESC").fetchall()]
        categories = [
            {"province": r[0], "year": r[1], "category": r[2], "count": r[3]}
            for r in conn.execute(
                "SELECT province, year, category, COUNT(*) FROM score_segments "
                "GROUP BY province, year, category ORDER BY province, year DESC, category"
            ).fetchall()
        ]
        return {"total": total, "provinces": provinces, "years": years, "categories": categories}
    finally:
        conn.close()


def upsert_segments(conn: sqlite3.Connection, rows: list[dict[str, Any]]) -> int:
    ensure_score_segment_table(conn)
    payload = []
    now = datetime.now().strftime("%Y-%m-%d")
    for row in rows:
        score = _to_int(row.get("score"))
        cumulative_rank = _to_int(row.get("cumulative_rank"))
        if score is None or cumulative_rank is None:
            continue
        payload.append(
            (
                row["province"],
                int(row["year"]),
                row["category"],
                score,
                _to_int(row.get("same_score_count")) or 0,
                cumulative_rank,
                row.get("source_file") or "",
                row.get("source_url") or "",
                row.get("source_type") or DEFAULT_SOURCE_TYPE,
                row.get("updated_at") or now,
            )
        )
    conn.executemany(
        """
        INSERT INTO score_segments (
            province, year, category, score, same_score_count, cumulative_rank,
            source_file, source_url, source_type, updated_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(province, year, category, score) DO UPDATE SET
            same_score_count=excluded.same_score_count,
            cumulative_rank=excluded.cumulative_rank,
            source_file=excluded.source_file,
            source_url=excluded.source_url,
            source_type=excluded.source_type,
            updated_at=excluded.updated_at
        """,
        payload,
    )
    return len(payload)
