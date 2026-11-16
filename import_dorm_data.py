#!/usr/bin/env python3
"""Import dormitory and campus-facility records from the supplied Excel file."""

from __future__ import annotations

import argparse
import hashlib
import json
import posixpath
import re
import sqlite3
import zipfile
from datetime import datetime
from pathlib import Path
from xml.etree import ElementTree as ET

from decision_engine import (
    canonical_school_alias,
    ensure_decision_schema,
    normalize_school_name_key,
    school_name_lookup_keys,
)

MAIN_NS = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
REL_NS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
PKG_REL_NS = "http://schemas.openxmlformats.org/package/2006/relationships"


def _clean(value: object) -> str:
    return re.sub(r"\s+", " ", str(value or "")).strip()


def _column_index(cell_ref: str) -> int:
    match = re.match(r"[A-Z]+", cell_ref or "A")
    value = 0
    for char in (match.group(0) if match else "A"):
        value = value * 26 + ord(char) - 64
    return value - 1


def _text_nodes(element: ET.Element | None) -> str:
    if element is None:
        return ""
    return "".join(node.text or "" for node in element.iter(f"{{{MAIN_NS}}}t"))


def read_xlsx_rows(path: Path) -> list[tuple[str, list[list[object]]]]:
    """Read worksheet values from XLSX using only the Python standard library."""
    with zipfile.ZipFile(path) as archive:
        names = set(archive.namelist())
        shared_strings: list[str] = []
        if "xl/sharedStrings.xml" in names:
            root = ET.fromstring(archive.read("xl/sharedStrings.xml"))
            shared_strings = [_text_nodes(item) for item in root.findall(f"{{{MAIN_NS}}}si")]

        workbook = ET.fromstring(archive.read("xl/workbook.xml"))
        relationships = ET.fromstring(archive.read("xl/_rels/workbook.xml.rels"))
        rel_targets = {
            rel.attrib["Id"]: rel.attrib.get("Target", "")
            for rel in relationships.findall(f"{{{PKG_REL_NS}}}Relationship")
        }
        result = []
        for sheet in workbook.findall(f".//{{{MAIN_NS}}}sheet"):
            title = sheet.attrib.get("name", "Sheet")
            rel_id = sheet.attrib.get(f"{{{REL_NS}}}id", "")
            target = rel_targets.get(rel_id, "")
            worksheet_path = target.lstrip("/") if target.startswith("/") else posixpath.normpath(posixpath.join("xl", target))
            if worksheet_path not in names:
                raise ValueError(f"工作表文件缺失：{title} -> {worksheet_path}")
            root = ET.fromstring(archive.read(worksheet_path))
            rows: list[list[object]] = []
            for row in root.findall(f".//{{{MAIN_NS}}}sheetData/{{{MAIN_NS}}}row"):
                values: list[object] = []
                for cell in row.findall(f"{{{MAIN_NS}}}c"):
                    index = _column_index(cell.attrib.get("r", "A1"))
                    while len(values) <= index:
                        values.append("")
                    cell_type = cell.attrib.get("t", "n")
                    raw_value = cell.findtext(f"{{{MAIN_NS}}}v")
                    if cell_type == "s" and raw_value is not None:
                        value: object = shared_strings[int(raw_value)]
                    elif cell_type == "inlineStr":
                        value = _text_nodes(cell.find(f"{{{MAIN_NS}}}is"))
                    elif cell_type == "b":
                        value = raw_value == "1"
                    elif raw_value is None:
                        value = ""
                    elif cell_type in {"str", "e"}:
                        value = raw_value
                    else:
                        try:
                            numeric = float(raw_value)
                            value = int(numeric) if numeric.is_integer() else numeric
                        except ValueError:
                            value = raw_value
                    values[index] = value
                while values and values[-1] == "":
                    values.pop()
                rows.append(values)
            result.append((title, rows))
        return result


def normalize_records(sheet_name: str, rows: list[list[object]]) -> list[dict[str, object]]:
    if not rows:
        return []
    expected = ["地区", "一本/二本", "公办/民办", "梯队", "学院名称", "文理推荐", "学校位置", "宿舍条件", "校内设施"]
    header = [_clean(rows[0][index] if index < len(rows[0]) else "") for index in range(9)]
    if header != expected:
        raise ValueError(f"{sheet_name} 表头与预期不一致：{header}")

    records: list[dict[str, object]] = []
    context = {"province": "", "batch_level": "", "public_or_private": "", "gradient": ""}
    current: dict[str, object] | None = None
    for row_number, raw in enumerate(rows[1:], start=2):
        row = [_clean(raw[index] if index < len(raw) else "") for index in range(9)]
        context_changed = False
        for field, index in (("province", 0), ("batch_level", 1), ("public_or_private", 2), ("gradient", 3)):
            if row[index]:
                context[field] = row[index]
                context_changed = True
        if row[4]:
            current = {
                **context,
                "source_sheet": sheet_name,
                "source_row_start": row_number,
                "source_row_end": row_number,
                "source_school_name": row[4],
                "major_parts": [row[5]] if row[5] else [],
                "school_location": row[6],
                "dorm_parts": [row[7]] if row[7] else [],
                "facility_parts": [row[8]] if row[8] else [],
            }
            records.append(current)
            continue
        continuation = any(row[index] for index in range(5, 9))
        if current and continuation:
            if row[5]:
                current["major_parts"].append(row[5])
            if row[6] and not current["school_location"]:
                current["school_location"] = row[6]
            if row[7]:
                current["dorm_parts"].append(row[7])
            if row[8]:
                current["facility_parts"].append(row[8])
            current["source_row_end"] = row_number
        elif context_changed:
            current = None

    output = []
    for record in records:
        dorm_condition = " ".join(record.pop("dorm_parts"))
        if not dorm_condition:
            raise ValueError(f"{sheet_name} 第 {record['source_row_start']} 行缺少宿舍条件")
        record["dorm_condition"] = dorm_condition
        record["major_recommendation"] = "；".join(record.pop("major_parts"))
        record["campus_facilities"] = "；".join(record.pop("facility_parts"))
        output.append(record)
    return output


def resolve_canonical_name(source_name: str, known_names: dict[str, str]) -> tuple[str, str]:
    for candidate in school_name_lookup_keys(source_name):
        if candidate in known_names:
            return known_names[candidate], "existing_school"
    alias = canonical_school_alias(source_name)
    alias_key = normalize_school_name_key(alias)
    if alias_key in known_names:
        return known_names[alias_key], "renamed_school"
    candidates = school_name_lookup_keys(source_name)
    return alias or (candidates[-1] if candidates else source_name), "source_only"


def _canonical_name_quality(value: str) -> tuple[int, int]:
    penalty = 0
    if "专业组" in value:
        penalty += 100
    if "[" in value:
        penalty += 50
    if "(" in value or "（" in value:
        penalty += 10
    return penalty, len(value)


def import_records(xlsx_path: Path, db_path: Path) -> dict[str, object]:
    ensure_decision_schema(str(db_path))
    worksheets = read_xlsx_rows(xlsx_path)
    records = [record for sheet_name, rows in worksheets for record in normalize_records(sheet_name, rows)]
    source_hash = hashlib.sha256(xlsx_path.read_bytes()).hexdigest()
    source_file = xlsx_path.name
    imported_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    connection = sqlite3.connect(db_path)
    try:
        known_names: dict[str, str] = {}
        for (name,) in connection.execute("SELECT school_name FROM school_profile"):
            key = normalize_school_name_key(name)
            current = known_names.get(key)
            if current is None or _canonical_name_quality(name) < _canonical_name_quality(current):
                known_names[key] = name
        resolution_counts = {"existing_school": 0, "renamed_school": 0, "source_only": 0}
        rows_to_insert = []
        unresolved = []
        for record in records:
            canonical_name, resolution = resolve_canonical_name(str(record["source_school_name"]), known_names)
            resolution_counts[resolution] += 1
            if resolution == "source_only":
                unresolved.append(str(record["source_school_name"]))
            rows_to_insert.append(
                {
                    **record,
                    "canonical_school_name": canonical_name,
                    "school_name_key": normalize_school_name_key(canonical_name),
                    "source_file": source_file,
                    "source_hash": source_hash,
                    "imported_at": imported_at,
                }
            )

        with connection:
            connection.execute("DELETE FROM school_living_profile WHERE source_file=?", (source_file,))
            connection.executemany(
                """
                INSERT INTO school_living_profile (
                    source_school_name, canonical_school_name, school_name_key,
                    province, batch_level, public_or_private, gradient,
                    major_recommendation, school_location, dorm_condition, campus_facilities,
                    source_file, source_sheet, source_row_start, source_row_end,
                    source_hash, imported_at
                ) VALUES (
                    :source_school_name, :canonical_school_name, :school_name_key,
                    :province, :batch_level, :public_or_private, :gradient,
                    :major_recommendation, :school_location, :dorm_condition, :campus_facilities,
                    :source_file, :source_sheet, :source_row_start, :source_row_end,
                    :source_hash, :imported_at
                )
                """,
                rows_to_insert,
            )
            detail = json.dumps(
                {"source_file": source_file, "source_hash": source_hash, "record_count": len(rows_to_insert)},
                ensure_ascii=False,
            )
            connection.execute(
                """
                INSERT INTO decision_migrations(name, applied_at, detail)
                VALUES('school_living_import_v1', ?, ?)
                ON CONFLICT(name) DO UPDATE SET applied_at=excluded.applied_at, detail=excluded.detail
                """,
                (imported_at, detail),
            )
        stored_count = connection.execute(
            "SELECT COUNT(*) FROM school_living_profile WHERE source_file=?", (source_file,)
        ).fetchone()[0]
    finally:
        connection.close()

    return {
        "source_file": source_file,
        "source_hash": source_hash,
        "records_parsed": len(records),
        "records_stored": stored_count,
        "resolution": resolution_counts,
        "source_only_schools": sorted(set(unresolved)),
        "imported_at": imported_at,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="导入院校宿舍条件和校内设施到本地数据库")
    parser.add_argument("xlsx", type=Path, help="来源 Excel 文件")
    parser.add_argument("--db", type=Path, default=Path(__file__).with_name("admission_clean.db"), help="目标 SQLite 数据库")
    args = parser.parse_args()
    summary = import_records(args.xlsx.resolve(), args.db.resolve())
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
