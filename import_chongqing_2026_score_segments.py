#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Import the Chongqing 2026 one-score-one-rank table from the saved article text."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import sqlite3
from datetime import datetime
from pathlib import Path

from score_segments import ensure_score_segment_table, upsert_segments


ARTICLE_URL = "https://mp.weixin.qq.com/s/ojfCVDBYwhJK5b9GYsuV9Q"
SOURCE_TYPE = "公开来源一分一段表（山城学术圈整理，待官方原始表复核）"
DATASET_NAME = "重庆2026一分一段表"


def _number(value: str) -> int:
    match = re.match(r"\d+", value.strip())
    if not match:
        raise ValueError(f"无法解析数字：{value!r}")
    return int(match.group())


def parse_article_text(raw_path: Path) -> dict[str, list[dict[str, int | str]]]:
    lines = raw_path.read_text(encoding="utf-8").splitlines()
    try:
        start = lines.index("684及以上")
        end = lines.index("照顾政策")
    except ValueError as exc:
        raise ValueError("文章正文中未找到完整的一分一段表边界") from exc

    tokens = [
        item.strip()
        for item in lines[start:end]
        if re.fullmatch(r"\d+(?:及以上)?", item.strip())
    ]
    if len(tokens) < 10 or (len(tokens) - 4) % 3:
        raise ValueError(f"表格数字单元格数量异常：{len(tokens)}")

    physical: list[tuple[int, int, int]] = [
        (_number(tokens[0]), _number(tokens[1]), _number(tokens[1]))
    ]
    history: list[tuple[int, int, int]] = [
        (_number(tokens[2]), _number(tokens[3]), _number(tokens[3]))
    ]

    # The article's accessible text occasionally reverses the two visual column
    # groups near the end. Reconstruct each series by cumulative-rank arithmetic,
    # which is invariant to that DOM ordering quirk.
    for offset in range(4, len(tokens), 3):
        triple = tuple(_number(item) for item in tokens[offset : offset + 3])
        score, count, cumulative = triple
        physical_match = score < physical[-1][0] and cumulative - physical[-1][2] == count
        history_match = score < history[-1][0] and cumulative - history[-1][2] == count
        if physical_match == history_match:
            raise ValueError(
                "无法唯一归类表格行："
                f"{triple}，物理类末行={physical[-1]}，历史类末行={history[-1]}"
            )
        (physical if physical_match else history).append(triple)

    expected = {
        "物理类": {"rows": 504, "max_score": 684, "min_score": 180, "final_rank": 135621},
        "历史类": {"rows": 484, "max_score": 663, "min_score": 180, "final_rank": 69810},
    }
    parsed: dict[str, list[dict[str, int | str]]] = {}
    for category, triples in (("物理类", physical), ("历史类", history)):
        rule = expected[category]
        if (
            len(triples) != rule["rows"]
            or triples[0][0] != rule["max_score"]
            or triples[-1][0] != rule["min_score"]
            or triples[-1][2] != rule["final_rank"]
        ):
            raise ValueError(f"{category}表格边界校验失败：{triples[0]} ... {triples[-1]}")

        seen: set[int] = set()
        previous_score = triples[0][0] + 1
        previous_cumulative = 0
        rows: list[dict[str, int | str]] = []
        for index, (score, count, cumulative) in enumerate(triples):
            if score in seen or score >= previous_score:
                raise ValueError(f"{category}分数未严格递减：{score}")
            if cumulative - previous_cumulative != count:
                raise ValueError(f"{category}{score}分累计人数不连续")
            seen.add(score)
            previous_score = score
            previous_cumulative = cumulative
            rows.append(
                {
                    "score": score,
                    "score_label": f"{score}及以上" if index == 0 else str(score),
                    "same_score_count": count,
                    "cumulative_rank": cumulative,
                }
            )
        parsed[category] = rows
    return parsed


def write_normalized_csv(csv_path: Path, parsed: dict[str, list[dict[str, int | str]]]) -> None:
    csv_path.parent.mkdir(parents=True, exist_ok=True)
    with csv_path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=[
                "province",
                "year",
                "category",
                "score",
                "score_label",
                "same_score_count",
                "cumulative_rank",
                "source_url",
            ],
        )
        writer.writeheader()
        for category, rows in parsed.items():
            for row in rows:
                writer.writerow(
                    {
                        "province": "重庆",
                        "year": 2026,
                        "category": category,
                        **row,
                        "source_url": ARTICLE_URL,
                    }
                )


def _ensure_catalog(conn: sqlite3.Connection) -> None:
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS local_dataset_catalog (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            dataset_name TEXT NOT NULL,
            province TEXT NOT NULL,
            data_year INTEGER NOT NULL,
            data_scope TEXT NOT NULL,
            row_count INTEGER NOT NULL,
            usable_rank_rows INTEGER NOT NULL,
            source_file TEXT NOT NULL,
            source_hash TEXT NOT NULL,
            verified_at TEXT NOT NULL
        )
        """
    )


def import_database(
    db_path: Path,
    raw_path: Path,
    parsed: dict[str, list[dict[str, int | str]]],
    source_hash: str,
) -> dict[str, object]:
    if not db_path.exists():
        raise FileNotFoundError(f"数据库不存在：{db_path}")

    payload: list[dict[str, object]] = []
    updated_at = datetime.now().strftime("%Y-%m-%d")
    for category, rows in parsed.items():
        for row in rows:
            payload.append(
                {
                    "province": "重庆",
                    "year": 2026,
                    "category": category,
                    "score": row["score"],
                    "same_score_count": row["same_score_count"],
                    "cumulative_rank": row["cumulative_rank"],
                    "source_file": raw_path.name,
                    "source_url": ARTICLE_URL,
                    "source_type": SOURCE_TYPE,
                    "updated_at": updated_at,
                }
            )

    conn = sqlite3.connect(db_path)
    try:
        ensure_score_segment_table(conn)
        _ensure_catalog(conn)
        imported = upsert_segments(conn, payload)
        conn.execute("DELETE FROM local_dataset_catalog WHERE dataset_name=?", (DATASET_NAME,))
        conn.execute(
            """
            INSERT INTO local_dataset_catalog (
                dataset_name, province, data_year, data_scope, row_count,
                usable_rank_rows, source_file, source_hash, verified_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                DATASET_NAME,
                "重庆",
                2026,
                "普通类物理类/历史类分数段、人数、累计人数",
                len(payload),
                len(payload),
                raw_path.name,
                source_hash,
                datetime.now().isoformat(timespec="seconds"),
            ),
        )
        conn.commit()
        quick_check = conn.execute("PRAGMA quick_check").fetchone()[0]
        summary = conn.execute(
            """
            SELECT category, COUNT(*), MIN(score), MAX(score), MAX(cumulative_rank)
            FROM score_segments
            WHERE province='重庆' AND year=2026
            GROUP BY category ORDER BY category
            """
        ).fetchall()
    finally:
        conn.close()
    return {"db": str(db_path), "upserted": imported, "quick_check": quick_check, "summary": summary}


def main() -> None:
    app_dir = Path(__file__).resolve().parent
    workspace = app_dir.parent
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--raw",
        type=Path,
        default=workspace / "高考数据" / "重庆2026一分一段表_微信文章原文.txt",
    )
    parser.add_argument(
        "--csv",
        type=Path,
        default=workspace / "高考数据" / "重庆2026一分一段表.csv",
    )
    parser.add_argument("--db", type=Path, action="append")
    args = parser.parse_args()
    db_paths = args.db or [workspace / "高考数据" / "admission_clean.db", app_dir / "admission_clean.db"]

    parsed = parse_article_text(args.raw)
    write_normalized_csv(args.csv, parsed)
    source_hash = hashlib.sha256(args.raw.read_bytes()).hexdigest()
    results = [import_database(path, args.raw, parsed, source_hash) for path in db_paths]
    print(
        json.dumps(
            {
                "source": str(args.raw),
                "csv": str(args.csv),
                "article_url": ARTICLE_URL,
                "categories": {category: len(rows) for category, rows in parsed.items()},
                "databases": results,
            },
            ensure_ascii=False,
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
