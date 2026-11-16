#!/usr/bin/env python3
"""Parse OCR JSONL from docx and import into the gaokao database."""
import json
import sys
from pathlib import Path

# Use the existing parse/import logic from ocr_admission_plans
from ocr_admission_plans import (
    parse_all_ocr,
    import_to_database,
    DATA_DIR,
    OCR_CACHE_DIR,
    DB_PATH,
)

# Our docx OCR output
DOCX_OCR_JSONL = OCR_CACHE_DIR / "history_docx_ocr.jsonl"

# Build a config dict compatible with parse_all_ocr
docx_config = {
    "category": "历史类",
    "ocr_json": DOCX_OCR_JSONL,
}

def main():
    print("=" * 60)
    print("Step 1: Parse OCR results into structured records")
    print("=" * 60)

    records = parse_all_ocr(docx_config)
    if not records:
        print("ERROR: No records parsed from OCR output")
        sys.exit(1)

    print(f"\nParsed {len(records)} records")

    # Save parsed records as JSON for inspection
    parsed_json = OCR_CACHE_DIR / "history_docx_parsed.json"
    with parsed_json.open("w", encoding="utf-8") as f:
        json.dump(records, f, ensure_ascii=False, indent=2)
    print(f"Saved parsed records to: {parsed_json}")

    print("\n" + "=" * 60)
    print("Step 2: Import into database")
    print("=" * 60)

    result = import_to_database(records)
    if "error" in result:
        print(f"ERROR: {result['error']}")
        sys.exit(1)

    print(f"\nImport complete!")
    for k, v in result.items():
        print(f"  {k}: {v}")

if __name__ == "__main__":
    main()
