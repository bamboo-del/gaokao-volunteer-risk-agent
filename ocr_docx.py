#!/usr/bin/env python3
"""Extract images from docx, run OCR, save JSONL for the existing parse pipeline."""
import json
import os
import sys
import time
import zipfile
from pathlib import Path
from io import BytesIO

import fitz  # pymupdf - for image loading
from rapidocr_onnxruntime import RapidOCR

WORKSPACE = Path(__file__).resolve().parent
DATA_DIR = WORKSPACE.parent / "高考数据"
OCR_CACHE_DIR = WORKSPACE / "ocr_cache"

DOCX_FILES = [
    DATA_DIR / "历史类2026重庆_招生计划汇编_图片版Word.docx",
    DATA_DIR / "历史类2026重庆_招生计划汇编_图片版Word (1).docx",
]

OUTPUT_JSONL = OCR_CACHE_DIR / "history_docx_ocr.jsonl"
CATEGORY = "历史类"

def main():
    OCR_CACHE_DIR.mkdir(parents=True, exist_ok=True)
    ocr = RapidOCR()

    global_page = 0
    total_images = 0

    with OUTPUT_JSONL.open("w", encoding="utf-8") as out:
        for docx_idx, docx_path in enumerate(DOCX_FILES):
            if not docx_path.exists():
                print(f"SKIP (not found): {docx_path}")
                continue

            print(f"\nProcessing: {docx_path.name}")
            with zipfile.ZipFile(docx_path) as z:
                images = sorted(
                    [n for n in z.namelist() if n.startswith("word/media/") and n.endswith(('.jpg', '.jpeg', '.png'))]
                )
                print(f"  {len(images)} images found")

                for img_idx, img_name in enumerate(images):
                    img_data = z.read(img_name)
                    print(f"  [{docx_idx+1}] Page {global_page + 1}: {img_name} ({len(img_data)} bytes)", end=" ... ")

                    # OCR the image
                    result = None
                    try:
                        result, _ = ocr(img_data)
                    except Exception as e:
                        print(f"ERROR: {e}")
                        result = None

                    items = []
                    if result:
                        for bbox, text, score in result:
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
                        "page": global_page,
                        "category": CATEGORY,
                        "items": items,
                        "source": f"{docx_path.name}:{img_name}",
                    }
                    out.write(json.dumps(record, ensure_ascii=False) + "\n")
                    out.flush()

                    print(f"{len(items)} text items")
                    global_page += 1
                    total_images += 1

    print(f"\nDone! {total_images} pages OCR'd -> {OUTPUT_JSONL}")

if __name__ == "__main__":
    main()
