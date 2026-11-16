#!/usr/bin/env python3
"""Verify the Chongqing 2025 major-admission workbook and enrich local DB context.

The admission rows are already part of admission_clean.db. This importer avoids
duplicating them, records the verified dataset in a catalog, and fills the
school province fields needed for region-aware consultation (for example,
长三角 / 江浙沪).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sqlite3
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

from openpyxl import load_workbook


PROVINCE_ALIASES = {
    "上海市": "上海", "江苏省": "江苏", "浙江省": "浙江", "安徽省": "安徽",
    "北京市": "北京", "天津市": "天津", "重庆市": "重庆",
    "内蒙古自治区": "内蒙古", "广西壮族自治区": "广西",
    "宁夏回族自治区": "宁夏", "新疆维吾尔自治区": "新疆",
    "西藏自治区": "西藏", "黑龙江省": "黑龙江",
}


def clean_text(value) -> str:
    return str(value or "").strip()


def normalize_province(value) -> str:
    text = clean_text(value)
    if text in PROVINCE_ALIASES:
        return PROVINCE_ALIASES[text]
    for suffix in ("省", "市"):
        if text.endswith(suffix) and len(text) > 2:
            return text[:-1]
    return text


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def workbook_summary(path: Path) -> dict:
    workbook = load_workbook(path, read_only=True, data_only=True)
    sheet = workbook.active
    iterator = sheet.iter_rows(values_only=True)
    headers = [clean_text(value) for value in next(iterator)]
    indexes = {name: headers.index(name) for name in (
        "年份", "院校名称", "院校代码", "学校所在", "学校性质", "是否985", "是否211"
    )}
    school_values: dict[str, dict[str, Counter]] = defaultdict(lambda: defaultdict(Counter))
    row_count = 0
    usable_rank_rows = 0
    year_index = indexes["年份"]
    rank_index = headers.index("最低位次")
    for row in iterator:
        try:
            year = int(row[year_index])
        except (TypeError, ValueError):
            continue
        if year != 2025:
            continue
        school = clean_text(row[indexes["院校名称"]])
        if not school:
            continue
        row_count += 1
        try:
            usable_rank_rows += int(float(row[rank_index] or 0) > 0)
        except (TypeError, ValueError):
            pass
        values = {
            "province": normalize_province(row[indexes["学校所在"]]),
            "school_code": clean_text(row[indexes["院校代码"]]),
            "public_or_private": clean_text(row[indexes["学校性质"]]),
            "is_985": clean_text(row[indexes["是否985"]]),
            "is_211": clean_text(row[indexes["是否211"]]),
        }
        for field, value in values.items():
            if value:
                school_values[school][field][value] += 1
    workbook.close()

    schools = {}
    conflicts = {}
    for school, fields in school_values.items():
        chosen = {}
        for field, counts in fields.items():
            chosen[field] = counts.most_common(1)[0][0]
            if len(counts) > 1:
                conflicts.setdefault(school, {})[field] = dict(counts)
        tags = []
        if chosen.get("is_985") == "是":
            tags.append("985")
        if chosen.get("is_211") == "是":
            tags.append("211")
        chosen["school_tags"] = ",".join(tags)
        schools[school] = chosen
    return {
        "row_count": row_count,
        "usable_rank_rows": usable_rank_rows,
        "schools": schools,
        "conflicts": conflicts,
    }


def enrich_database(db_path: Path, source_path: Path, summary: dict) -> dict:
    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA busy_timeout=30000")
    before = conn.execute(
        "SELECT COUNT(*) FROM school_profile WHERE province IS NOT NULL AND TRIM(province)<>''"
    ).fetchone()[0]
    db_rows = conn.execute("""
        SELECT COUNT(*), SUM(CASE WHEN rank IS NOT NULL AND rank>0 THEN 1 ELSE 0 END)
        FROM admission
        WHERE province='重庆' AND year=2025
          AND source_file LIKE '%专业录取分数%'
    """).fetchone()
    db_row_count = int(db_rows[0] or 0)
    db_rank_rows = int(db_rows[1] or 0)
    workbook_row_count = int(summary["row_count"])
    row_difference = workbook_row_count - db_row_count
    allowed_difference = max(100, round(workbook_row_count * 0.01))
    if abs(row_difference) > allowed_difference:
        conn.close()
        raise RuntimeError(
            f"Workbook/DB row mismatch for {db_path}: workbook={workbook_row_count}, db={db_row_count}. "
            "Difference exceeds the 1% verification tolerance; refusing to alter the database."
        )

    changed = 0
    inserted = 0
    with conn:
        conn.execute("""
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
                verified_at TEXT NOT NULL,
                UNIQUE(dataset_name, province, data_year)
            )
        """)
        for school, values in summary["schools"].items():
            exists = conn.execute(
                "SELECT 1 FROM school_profile WHERE school_name=?", (school,)
            ).fetchone()
            if not exists:
                conn.execute(
                    "INSERT INTO school_profile (school_name) VALUES (?)", (school,)
                )
                inserted += 1
            cursor = conn.execute("""
                UPDATE school_profile
                SET province=CASE WHEN COALESCE(TRIM(province),'')='' THEN ? ELSE province END,
                    school_code=CASE WHEN COALESCE(TRIM(school_code),'')='' THEN ? ELSE school_code END,
                    public_or_private=CASE WHEN COALESCE(TRIM(public_or_private),'')='' THEN ? ELSE public_or_private END,
                    school_tags=CASE WHEN COALESCE(TRIM(school_tags),'')='' THEN ? ELSE school_tags END
                WHERE school_name=?
                  AND (
                    COALESCE(TRIM(province),'')='' OR COALESCE(TRIM(school_code),'')='' OR
                    COALESCE(TRIM(public_or_private),'')='' OR COALESCE(TRIM(school_tags),'')=''
                  )
            """, (
                values.get("province", ""), values.get("school_code", ""),
                values.get("public_or_private", ""), values.get("school_tags", ""), school,
            ))
            changed += cursor.rowcount
        conn.execute("""
            INSERT INTO local_dataset_catalog (
                dataset_name, province, data_year, data_scope, row_count,
                usable_rank_rows, source_file, source_hash, verified_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(dataset_name, province, data_year) DO UPDATE SET
                data_scope=excluded.data_scope,
                row_count=excluded.row_count,
                usable_rank_rows=excluded.usable_rank_rows,
                source_file=excluded.source_file,
                source_hash=excluded.source_hash,
                verified_at=excluded.verified_at
        """, (
            "重庆2025专业录取分数及位次", "重庆", 2025, "专业级最低分与最低位次",
            db_row_count, db_rank_rows, source_path.name, file_sha256(source_path),
            datetime.now().isoformat(timespec="seconds"),
        ))
    after = conn.execute(
        "SELECT COUNT(*) FROM school_profile WHERE province IS NOT NULL AND TRIM(province)<>''"
    ).fetchone()[0]
    catalog = conn.execute("""
        SELECT dataset_name, province, data_year, data_scope, row_count,
               usable_rank_rows, source_file, verified_at
        FROM local_dataset_catalog
        WHERE dataset_name='重庆2025专业录取分数及位次'
    """).fetchone()
    conn.close()
    return {
        "database": str(db_path),
        "verified_admission_rows": db_row_count,
        "verified_rank_rows": db_rank_rows,
        "workbook_rows": workbook_row_count,
        "row_difference": row_difference,
        "school_profiles_inserted": inserted,
        "school_profiles_updated": changed,
        "profiles_with_province_before": before,
        "profiles_with_province_after": after,
        "catalog": list(catalog) if catalog else None,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("workbook", type=Path)
    parser.add_argument("databases", nargs="+", type=Path)
    args = parser.parse_args()
    summary = workbook_summary(args.workbook)
    results = [enrich_database(path, args.workbook, summary) for path in args.databases]
    print(json.dumps({
        "workbook": str(args.workbook),
        "workbook_2025_rows": summary["row_count"],
        "workbook_2025_rank_rows": summary["usable_rank_rows"],
        "school_count": len(summary["schools"]),
        "conflict_school_count": len(summary["conflicts"]),
        "databases": results,
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
