#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
OCR pipeline for Chongqing 2026 Admission Plan PDFs (物理类/历史类).

Extracts structured admission plan data from scanned PDF pages using
RapidOCR, then imports into the gaokao decision database.

Usage:
    python ocr_admission_plans.py --phase ocr      # Step 1: OCR all pages
    python ocr_admission_plans.py --phase parse    # Step 2: Parse OCR results
    python ocr_admission_plans.py --phase import   # Step 3: Import to database
    python ocr_admission_plans.py --phase all      # All steps
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sqlite3
import sys
import time
from datetime import datetime
from pathlib import Path

import fitz  # pymupdf

# ─── Configuration ───────────────────────────────────────────────────────────

WORKSPACE = Path(__file__).resolve().parent
DATA_DIR = WORKSPACE.parent / "高考数据"
OCR_CACHE_DIR = WORKSPACE / "ocr_cache"
DB_PATH = WORKSPACE / "admission_clean.db"

PDFS = [
    {
        "category": "历史类",
        "pdf_path": DATA_DIR / "历史类2026重庆 招生计划汇编【历史类】.pdf",
        "ocr_json": OCR_CACHE_DIR / "history_ocr.jsonl",
        "total_pages": None,  # filled at runtime
    },
    {
        "category": "物理类",
        "pdf_path": DATA_DIR / "物理类重庆2026招生计划汇编 物理类.pdf",
        "ocr_json": OCR_CACHE_DIR / "physics_ocr.jsonl",
        "total_pages": None,
    },
]

# ─── Step 1: OCR ─────────────────────────────────────────────────────────────

def run_ocr(pdf_config: dict, dpi: int = 200) -> None:
    """OCR every page of a PDF, saving results as JSONL."""
    from rapidocr_onnxruntime import RapidOCR

    pdf_path = pdf_config["pdf_path"]
    ocr_json = pdf_config["ocr_json"]
    ocr_json.parent.mkdir(parents=True, exist_ok=True)

    doc = fitz.open(str(pdf_path))
    total = len(doc)
    pdf_config["total_pages"] = total
    print(f"\n{'='*60}")
    print(f"OCR: {pdf_path.name} ({total} pages)")
    print(f"Output: {ocr_json}")
    print(f"{'='*60}")

    # Check for resume
    done_pages: set[int] = set()
    if ocr_json.exists():
        with ocr_json.open("r", encoding="utf-8") as f:
            for line in f:
                try:
                    rec = json.loads(line)
                    done_pages.add(rec["page"])
                except (json.JSONDecodeError, KeyError):
                    pass
        print(f"Resuming: {len(done_pages)} pages already OCR'd")

    engine = RapidOCR()
    start_time = time.time()

    with ocr_json.open("a", encoding="utf-8") as out:
        for page_num in range(total):
            if page_num in done_pages:
                continue

            page = doc[page_num]
            pix = page.get_pixmap(dpi=dpi)

            # Save to temp PNG
            tmp_png = OCR_CACHE_DIR / f"_tmp_page.png"
            pix.save(str(tmp_png))

            try:
                result, elapse = engine(str(tmp_png))
            except Exception as e:
                print(f"  Page {page_num+1}: OCR error: {e}")
                result = None

            # result is list of [bbox, text, score]
            items = []
            if result:
                for bbox, text, score in result:
                    # bbox = [[x1,y1],[x2,y2],[x3,y3],[x4,y4]]
                    xs = [p[0] for p in bbox]
                    ys = [p[1] for p in bbox]
                    items.append({
                        "text": text,
                        "score": round(float(score), 3),
                        "x": min(xs),
                        "y": min(ys),
                        "x2": max(xs),
                        "y2": max(ys),
                        "w": max(xs) - min(xs),
                        "h": max(ys) - min(ys),
                    })

            record = {
                "page": page_num,
                "category": pdf_config["category"],
                "items": items,
            }
            out.write(json.dumps(record, ensure_ascii=False) + "\n")
            out.flush()

            elapsed = time.time() - start_time
            done_count = page_num + 1 - len(done_pages)
            remaining = total - page_num - 1
            rate = done_count / elapsed if elapsed > 0 else 0
            eta = remaining / rate if rate > 0 else 0
            print(f"  Page {page_num+1}/{total}: {len(items)} items, "
                  f"{elapsed:.0f}s elapsed, ETA {eta/60:.1f}min")

    # Cleanup temp
    tmp_png = OCR_CACHE_DIR / "_tmp_page.png"
    if tmp_png.exists():
        tmp_png.unlink()

    doc.close()
    print(f"OCR complete: {ocr_json}")


# ─── Step 2: Parse OCR results into structured records ───────────────────────

def classify_page(items: list[dict]) -> str:
    """Determine if a page is a cover, index, or data page."""
    texts = " ".join(it["text"] for it in items)
    if not texts.strip():
        return "blank"
    if "招生计划汇编" in texts and len(items) < 20:
        return "cover"
    # Index pages have lots of "XX页" references and school codes
    page_refs = len(re.findall(r"\d+页", texts))
    if page_refs > 20 and "计划招生" not in texts:
        return "index"
    if "计划招生" in texts or "院校代码" in texts:
        return "data"
    # Check for batch headers like 【历史】本科批
    if re.search(r"【(历史|物理)】", texts):
        return "data"
    if page_refs > 10:
        return "index"
    return "unknown"


def detect_batch(texts: str) -> str:
    """Extract batch name from page text."""
    # Patterns like 【历史】本科提前批B段, 【物理】本科批, etc.
    m = re.search(r"【(?:历史|物理)】(本科提前批[A-Z]段|本科批|专科批|本科提前批|专科提前批)", texts)
    if m:
        return m.group(1)
    return "本科批"  # default


def parse_data_page(items: list[dict], category: str, page_num: int) -> list[dict]:
    """Parse a data page's OCR items into structured admission plan records.

    Uses bounding box positions to reconstruct table rows.
    The page is two-column; we split by x-coordinate midpoint.
    Within each column, group items by y-position into rows.
    """
    if not items:
        return []

    # Determine page width for column split
    max_x = max(it["x2"] for it in items)
    mid_x = max_x / 2

    # Split into left and right columns
    # An item belongs to left if its center x < mid_x
    left_items = [it for it in items if (it["x"] + it["x2"]) / 2 < mid_x]
    right_items = [it for it in items if (it["x"] + it["x2"]) / 2 >= mid_x]

    records = []
    for col_name, col_items in [("left", left_items), ("right", right_items)]:
        if not col_items:
            continue
        col_records = parse_column(col_items, category, page_num, col_name)
        records.extend(col_records)

    return records


def parse_column(items: list[dict], category: str, page_num: int, col_name: str) -> list[dict]:
    """Parse items in a single column into structured records."""
    if not items:
        return []

    # Sort by y position
    items_sorted = sorted(items, key=lambda it: it["y"])

    # Group items into rows by y proximity
    rows: list[list[dict]] = []
    current_row: list[dict] = []
    current_y = None
    y_threshold = 15  # pixels

    for it in items_sorted:
        if current_y is None or abs(it["y"] - current_y) <= y_threshold:
            current_row.append(it)
            current_y = it["y"] if current_y is None else (current_y + it["y"]) / 2
        else:
            if current_row:
                rows.append(current_row)
            current_row = [it]
            current_y = it["y"]
    if current_row:
        rows.append(current_row)

    # Now parse rows into school/major records
    # Sort each row's items by x position
    for row in rows:
        row.sort(key=lambda it: it["x"])

    # Join all text for batch detection
    all_text = " ".join(it["text"] for row in rows for it in row)
    batch = detect_batch(all_text)

    records: list[dict] = []
    current_school: dict | None = None

    for row in rows:
        row_text = " ".join(it["text"] for it in row).strip()
        if not row_text:
            continue

        # Check if this row starts a new school (has 4-digit school code)
        school_match = re.match(r"^(\d{4}[A-Z]?)\s*", row_text)

        if school_match:
            # New school
            school_code = school_match.group(1)
            # Extract school name and properties from remaining text
            rest = row_text[school_match.end():].strip()

            # Try to extract school name (before parenthesis or known markers)
            name_match = re.match(r"^(.+?)(?:\((公办|民办|中外合作|独立学院)\))?(.*)$", rest)
            school_name = name_match.group(1).strip() if name_match else rest
            school_type = name_match.group(2) if name_match and name_match.group(2) else ""

            # Look for 计划招生:XX名 and 办学地点:XXX in following rows
            total_plan = None
            location = ""

            current_school = {
                "school_code": school_code,
                "school_name": school_name,
                "school_type": school_type,
                "total_plan": total_plan,
                "location": location,
                "batch": batch,
                "category": category,
                "page": page_num,
            }
            # Try to extract from current row
            plan_m = re.search(r"计划招生[：:](\d+)名", row_text)
            if plan_m:
                current_school["total_plan"] = int(plan_m.group(1))
            loc_m = re.search(r"办学地点[：:](.+?)(?:\[|$)", row_text)
            if loc_m:
                current_school["location"] = loc_m.group(1).strip()
            continue

        # If we have a current school, try to parse as major row
        if current_school:
            # Check for plan/totals/location info
            plan_m = re.search(r"计划招生[：:](\d+)名", row_text)
            if plan_m and not current_school.get("total_plan"):
                current_school["total_plan"] = int(plan_m.group(1))
                continue

            loc_m = re.search(r"办学地点[：:](.+)", row_text)
            if loc_m:
                current_school["location"] = loc_m.group(1).strip()
                continue

            # Check if this is a major row (starts with [xxx] or has 学制/学费/计划数 pattern)
            major = parse_major_row(row_text, current_school, batch, category, page_num)
            if major:
                records.append(major)

    return records


def parse_major_row(text: str, school: dict, batch: str, category: str, page_num: int) -> dict | None:
    """Parse a text line into a major admission plan record."""
    # Major code in brackets like [101], [10X], [1A1]
    code_match = re.match(r"\[([0-9A-Za-z]{2,4})\]\s*(.*)", text)
    if not code_match:
        # Sometimes the OCR merges school header with first major
        # Try to find [xxx] anywhere
        code_match = re.search(r"\[([0-9A-Za-z]{2,4})\]\s*(.*)", text)
        if not code_match:
            return None

    major_code = code_match.group(1)
    rest = code_match.group(2).strip()

    # Extract duration (学制): X年
    duration = None
    dur_m = re.search(r"(\d)年", rest)
    if dur_m:
        duration = int(dur_m.group(1))

    # Extract tuition: XXXX元
    tuition = None
    tui_m = re.search(r"(\d[\d,]*)元", rest)
    if tui_m:
        tuition = float(tui_m.group(1).replace(",", ""))
        if tuition == 0 or "免费" in rest:
            tuition = 0.0

    # Check for 免费 (free)
    if "免费" in rest and tuition is None:
        tuition = 0.0

    # Extract plan count: X名
    plan_count = None
    plan_m = re.search(r"(\d+)\s*名", rest)
    if plan_m:
        plan_count = int(plan_m.group(1))

    # Extract subject requirement
    subject_req = ""
    if "不限" in rest:
        subject_req = "不限"
    elif "思想政治" in rest:
        subject_req = "思想政治"
    elif "物理" in rest and "化学" in rest:
        subject_req = "物理+化学"
    elif "物理" in rest:
        subject_req = "物理"
    elif "化学" in rest:
        subject_req = "化学"
    elif "历史" in rest:
        subject_req = "历史"

    # Major name: everything before the first number pattern (duration/tuition/count)
    # Remove the extracted patterns from rest to get major name
    major_name = rest
    # Remove duration
    major_name = re.sub(r"\d年", "", major_name)
    # Remove tuition
    major_name = re.sub(r"\d[\d,]*元", "", major_name)
    # Remove plan count
    major_name = re.sub(r"\d+\s*名", "", major_name)
    # Remove subject requirement markers
    major_name = major_name.replace("不限", "").replace("思想政治", "")
    # Clean up
    major_name = re.sub(r"\s+", "", major_name).strip("　 \t\n,，。")
    # Remove trailing brackets content that are remarks
    major_name = re.sub(r"[【\[].*$", "", major_name).strip()

    if not major_name:
        return None

    # Extract remarks (notes in brackets)
    remarks = ""
    rem_matches = re.findall(r"[【\[]([^】\]]+)[】\]]", text)
    if rem_matches:
        remarks = "; ".join(rem_matches)

    # Language requirement
    lang_req = ""
    if "只招英语" in text:
        lang_req = "只招英语语种考生"
    elif "只招日语" in text:
        lang_req = "只招日语语种考生"

    return {
        "province": "重庆",
        "year": 2026,
        "category": category,
        "batch": batch,
        "school_code": school["school_code"],
        "school_name": school["school_name"],
        "school_type": school.get("school_type", ""),
        "major_code": major_code,
        "major_name": major_name,
        "plan_count": plan_count,
        "duration": duration,
        "tuition": tuition,
        "subject_requirement": subject_req,
        "foreign_language_requirement": lang_req,
        "campus": school.get("location", ""),
        "major_remark": remarks,
        "source_file": f"重庆2026招生计划汇编({category})",
        "page": page_num,
    }


def parse_all_ocr(pdf_config: dict) -> list[dict]:
    """Parse all OCR results from a JSONL file into structured records."""
    ocr_json = pdf_config["ocr_json"]
    if not ocr_json.exists():
        print(f"OCR file not found: {ocr_json}")
        return []

    records: list[dict] = []
    page_types: dict[str, int] = {}

    with ocr_json.open("r", encoding="utf-8") as f:
        for line in f:
            try:
                rec = json.loads(line)
            except json.JSONDecodeError:
                continue

            items = rec.get("items", [])
            page_num = rec.get("page", 0)
            category = rec.get("category", "")

            ptype = classify_page(items)
            page_types[ptype] = page_types.get(ptype, 0) + 1

            if ptype == "data":
                page_records = parse_data_page(items, category, page_num)
                records.extend(page_records)

    print(f"\nParse results for {pdf_config['category']}:")
    print(f"  Page types: {page_types}")
    print(f"  Total records: {len(records)}")
    if records:
        # Show sample
        schools = set(r["school_name"] for r in records)
        print(f"  Unique schools: {len(schools)}")
        print(f"  Sample records:")
        for r in records[:3]:
            print(f"    {r['school_code']} {r['school_name']} [{r['major_code']}] "
                  f"{r['major_name']} 计划:{r['plan_count']} 学费:{r['tuition']}")

    return records


# ─── Step 3: Import to database ──────────────────────────────────────────────

DATASET_NAME_HISTORY = "重庆2026招生计划(历史类)"
DATASET_NAME_PHYSICS = "重庆2026招生计划(物理类)"


def import_to_database(all_records: list[dict]) -> dict:
    """Import parsed records into admission_plans and current_plan_2026 tables."""
    if not all_records:
        return {"error": "no records to import"}
    if not DB_PATH.exists():
        return {"error": f"database not found: {DB_PATH}"}

    conn = sqlite3.connect(str(DB_PATH))
    try:
        # Ensure tables exist
        conn.execute("""
            CREATE TABLE IF NOT EXISTS admission_plans (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                province TEXT NOT NULL,
                year INTEGER NOT NULL,
                category TEXT,
                batch TEXT,
                school_name TEXT NOT NULL,
                major_name TEXT,
                quota INTEGER,
                source_file TEXT,
                UNIQUE(province, year, category, batch, school_name, major_name, source_file)
            )
        """)

        # Ensure current_plan_2026 has the columns we need
        plan_cols = {row[1] for row in conn.execute("PRAGMA table_info(current_plan_2026)")}
        for col, coltype in {
            "school_code": "TEXT",
            "major_code": "TEXT",
            "duration": "INTEGER",
            "school_type": "TEXT",
        }.items():
            if col not in plan_cols:
                try:
                    conn.execute(f"ALTER TABLE current_plan_2026 ADD COLUMN {col} {coltype}")
                except sqlite3.OperationalError:
                    pass  # already exists

        # Ensure local_dataset_catalog exists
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
                verified_at TEXT NOT NULL
            )
        """)

        now = datetime.now().isoformat(timespec="seconds")

        # Import into admission_plans
        ap_payload = []
        cp_payload = []
        for r in all_records:
            # admission_plans
            ap_payload.append((
                r["province"], r["year"], r["category"], r["batch"],
                r["school_name"], r["major_name"], r.get("plan_count"),
                r.get("source_file", ""),
            ))
            # current_plan_2026
            cp_payload.append((
                r["year"], r["province"], r["batch"],
                r.get("school_code"), r["school_name"],
                r.get("major_code"), r["major_name"],
                r.get("plan_count"), r.get("tuition"),
                r.get("campus"), "",  # school_location, campus
                r.get("subject_requirement"), "",  # physical_exam_requirement
                r.get("foreign_language_requirement"),
                1 if r.get("school_type") == "中外合作" else 0,
                1 if r.get("school_type") == "民办" else 0,
                "",  # source_url
                "A",  # source_level
                2026,  # source_year
                now,   # updated_at
                "",    # single_subject_requirement
                r.get("major_remark", ""),
            ))

        # Upsert admission_plans
        conn.executemany("""
            INSERT INTO admission_plans (province, year, category, batch, school_name, major_name, quota, source_file)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(province, year, category, batch, school_name, major_name, source_file)
            DO UPDATE SET quota=excluded.quota
        """, ap_payload)

        # Upsert current_plan_2026
        conn.executemany("""
            INSERT INTO current_plan_2026 (
                year, province, batch, school_code, school_name, major_code, major_name,
                plan_count, tuition, campus, school_location, subject_requirement,
                physical_exam_requirement, foreign_language_requirement,
                is_sino_foreign, is_private, source_url, source_level, source_year,
                updated_at, single_subject_requirement, major_remark
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(year, province, batch, school_name, major_name)
            DO UPDATE SET
                school_code=COALESCE(excluded.school_code, current_plan_2026.school_code),
                major_code=COALESCE(excluded.major_code, current_plan_2026.major_code),
                plan_count=COALESCE(excluded.plan_count, current_plan_2026.plan_count),
                tuition=COALESCE(excluded.tuition, current_plan_2026.tuition),
                campus=CASE WHEN excluded.campus<>'' THEN excluded.campus ELSE current_plan_2026.campus END,
                subject_requirement=CASE WHEN excluded.subject_requirement<>'' THEN excluded.subject_requirement ELSE current_plan_2026.subject_requirement END,
                foreign_language_requirement=CASE WHEN excluded.foreign_language_requirement<>'' THEN excluded.foreign_language_requirement ELSE current_plan_2026.foreign_language_requirement END,
                is_sino_foreign=excluded.is_sino_foreign,
                is_private=excluded.is_private,
                source_level=CASE WHEN excluded.source_level<>'' THEN excluded.source_level ELSE current_plan_2026.source_level END,
                source_year=MAX(current_plan_2026.source_year, excluded.source_year),
                updated_at=excluded.updated_at,
                major_remark=CASE WHEN excluded.major_remark<>'' THEN excluded.major_remark ELSE current_plan_2026.major_remark END
        """, cp_payload)

        # Update catalog
        for config in PDFS:
            cat = config["category"]
            ds_name = DATASET_NAME_HISTORY if cat == "历史类" else DATASET_NAME_PHYSICS
            cat_records = [r for r in all_records if r["category"] == cat]
            if not cat_records:
                continue
            conn.execute("DELETE FROM local_dataset_catalog WHERE dataset_name=?", (ds_name,))
            conn.execute("""
                INSERT INTO local_dataset_catalog (
                    dataset_name, province, data_year, data_scope, row_count,
                    usable_rank_rows, source_file, source_hash, verified_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                ds_name, "重庆", 2026,
                f"重庆2026{cat}招生计划(院校代码/专业代码/计划数/学费/选科要求)",
                len(cat_records), len(cat_records),
                config["pdf_path"].name,
                "",  # no hash for now
                now,
            ))

        conn.commit()

        # Verify
        ap_count = conn.execute("SELECT COUNT(*) FROM admission_plans WHERE province='重庆' AND year=2026").fetchone()[0]
        cp_count = conn.execute("SELECT COUNT(*) FROM current_plan_2026 WHERE province='重庆' AND year=2026").fetchone()[0]
        schools = conn.execute("SELECT COUNT(DISTINCT school_name) FROM current_plan_2026 WHERE province='重庆' AND year=2026").fetchone()[0]

        result = {
            "admission_plans_2026": ap_count,
            "current_plan_2026": cp_count,
            "unique_schools": schools,
            "imported_records": len(all_records),
        }
        print(f"\nImport complete: {result}")
        return result
    finally:
        conn.close()


# ─── Main ────────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(description="OCR and import Chongqing 2026 admission plans")
    parser.add_argument("--phase", choices=["ocr", "parse", "import", "all", "test"], default="all")
    parser.add_argument("--pdf", choices=["history", "physics", "both"], default="both")
    parser.add_argument("--dpi", type=int, default=200)
    parser.add_argument("--pages", type=str, default=None,
                        help="Comma-separated page numbers (0-indexed) for testing")
    args = parser.parse_args()

    configs = PDFS
    if args.pdf == "history":
        configs = [PDFS[0]]
    elif args.pdf == "physics":
        configs = [PDFS[1]]

    if args.phase in ("ocr", "all"):
        for config in configs:
            if args.pages:
                # Test mode: only OCR specified pages
                test_ocr_pages(config, args.pages, args.dpi)
            else:
                run_ocr(config, args.dpi)

    if args.phase in ("parse", "all", "test"):
        OCR_CACHE_DIR.mkdir(parents=True, exist_ok=True)
        all_records = []
        for config in configs:
            records = parse_all_ocr(config)
            all_records.extend(records)

        if args.phase in ("import", "all") and all_records:
            import_to_database(all_records)

        # Save parsed records
        parsed_path = OCR_CACHE_DIR / "parsed_records.json"
        with parsed_path.open("w", encoding="utf-8") as f:
            json.dump(all_records, f, ensure_ascii=False, indent=2)
        print(f"\nSaved {len(all_records)} parsed records to {parsed_path}")


def test_ocr_pages(config: dict, pages_str: str, dpi: int):
    """OCR specific pages for testing."""
    from rapidocr_onnxruntime import RapidOCR
    engine = RapidOCR()
    doc = fitz.open(str(config["pdf_path"]))
    pages = [int(p) for p in pages_str.split(",")]
    for p in pages:
        page = doc[p]
        pix = page.get_pixmap(dpi=dpi)
        tmp = OCR_CACHE_DIR / f"_test_{config['category']}_p{p}.png"
        pix.save(str(tmp))
        result, _ = engine(str(tmp))
        items = []
        if result:
            for bbox, text, score in result:
                xs = [pt[0] for pt in bbox]
                ys = [pt[1] for pt in bbox]
                items.append({
                    "text": text, "score": round(float(score), 3),
                    "x": min(xs), "y": min(ys), "x2": max(xs), "y2": max(ys),
                })
        ptype = classify_page(items)
        print(f"\nPage {p+1} ({config['category']}): type={ptype}, {len(items)} items")
        # Parse if data page
        if ptype == "data":
            records = parse_data_page(items, config["category"], p)
            print(f"  Parsed {len(records)} records:")
            for r in records[:5]:
                print(f"    {r['school_code']} {r['school_name']} [{r['major_code']}] "
                      f"{r['major_name']} plan={r['plan_count']} tuition={r['tuition']}")
    doc.close()


if __name__ == "__main__":
    main()
