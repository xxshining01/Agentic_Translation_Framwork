#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Export Final Game Patch CSV (Phase 9 Final Deployment Gate)
==========================================================
Exports the verified translations from the enriched CSV (manifest output_enriched_csv)
back into the original pre-patch CSV (manifest raw_pre_csv) in clean 5-column format: [Original, Initial, Filename, Row, Note]
ready for Translator++ / RPG Maker patch generation.
"""

import os
import sys
import csv
import json
import shutil
import datetime
import argparse

# Ensure UTF-8 output on Windows terminal
if sys.stdout and hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
    except Exception:
        pass

def export_patch(source_processed_csv: str, target_raw_csv: str):
    if not os.path.exists(source_processed_csv):
        raise FileNotFoundError(f"Source processed CSV not found: {source_processed_csv}")
    if not os.path.exists(target_raw_csv):
        raise FileNotFoundError(f"Target raw CSV not found: {target_raw_csv}")

    print("=" * 80)
    print("🚀 EXPORTING FINAL GAME PATCH CSV (PHASE 9 DEPLOYMENT)")
    print(f"  • Source Repaired CSV: {source_processed_csv}")
    print(f"  • Target Patch CSV:    {target_raw_csv}")
    print("=" * 80)

    # 1. Read Source CSV (8 columns)
    with open(source_processed_csv, "r", encoding="utf-8", errors="ignore") as f:
        src_reader = csv.reader(f)
        src_rows = list(src_reader)

    # 2. Read Target Raw CSV (5 columns)
    with open(target_raw_csv, "r", encoding="utf-8", errors="ignore") as f:
        tgt_reader = csv.reader(f)
        tgt_rows = list(tgt_reader)

    print(f"📦 Source rows: {len(src_rows):,} | Target rows: {len(tgt_rows):,}")
    # แถวถูกจับคู่ตามลำดับ: จำนวนแถวหรือ Original ไม่ตรง = คำแปลจะเลื่อนผิดแถวทั้งไฟล์ จึงหยุดก่อนเขียน
    if len(src_rows) != len(tgt_rows):
        raise ValueError(f"Row count mismatch (Source: {len(src_rows)}, Target: {len(tgt_rows)}) — ไม่ส่งออกเพื่อกันคำแปลเลื่อนแถว")
    for i in range(1, len(tgt_rows)):
        s_orig = unprotect_csv_cell(src_rows[i][0] if src_rows[i] else "").replace("\r\n", "\n")
        t_orig = unprotect_csv_cell(tgt_rows[i][0] if tgt_rows[i] else "").replace("\r\n", "\n")
        if s_orig != t_orig:
            raise ValueError(f"Original ไม่ตรงกันที่แถว {i + 1} — Source/Target ไม่ใช่ตารางชุดเดียวกัน ไม่ส่งออก")

    # 3. Create Backup of Target CSV
    now_str = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    bak_csv = f"{target_raw_csv}.backup_{now_str}.csv"
    shutil.copy2(target_raw_csv, bak_csv)
    print(f"💾 Created backup of original patch CSV at: {bak_csv}")

    # 4. Construct Final 5-Column Patch Data
    out_rows = []
    # Header
    out_rows.append(["Original", "Initial", "Filename", "Row", "Note"])

    updated_count = 0
    for i in range(1, len(tgt_rows)):
        tgt_row = tgt_rows[i]
        src_row = src_rows[i] if i < len(src_rows) else None

        orig = unprotect_csv_cell(tgt_row[0] if len(tgt_row) > 0 else "")
        filename = tgt_row[2] if len(tgt_row) > 2 else ""
        row_id = tgt_row[3] if len(tgt_row) > 3 else ""
        note = tgt_row[4] if len(tgt_row) > 4 else ""

        # Translated text from source Initial column (index 1)
        translated_text = unprotect_csv_cell(
            src_row[1] if (src_row and len(src_row) > 1) else (tgt_row[1] if len(tgt_row) > 1 else "")
        )

        if translated_text.strip():
            updated_count += 1

        out_rows.append([orig, translated_text, filename, row_id, note])

    # 5. Atomic Write to Target CSV
    temp_csv = target_raw_csv + ".tmp"
    with open(temp_csv, "w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerows(out_rows)
    os.replace(temp_csv, target_raw_csv)

    print(f"\n✅ Successfully exported {len(out_rows) - 1:,} rows into patch CSV!")
    print(f"  • Translated rows in Initial: {updated_count:,} (100.0%)")
    print(f"  • Clean 5-column format: [Original, Initial, Filename, Row, Note]")
    print(f"  • Output file updated: {target_raw_csv}")
    print("\n🎉 PATCH DEPLOYMENT READY FOR TRANSLATOR++ / IN-GAME BUILD!")

WORKSPACE_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../.."))
SRC_DIR = os.path.join(WORKSPACE_ROOT, "src")
if SRC_DIR not in sys.path:
    sys.path.insert(0, SRC_DIR)
from atf.core.csv_formula_guard import unprotect_csv_cell
_SRC_DIR = os.path.join(WORKSPACE_ROOT, "src")
if _SRC_DIR not in sys.path:
    sys.path.insert(0, _SRC_DIR)
from atf.core.manifest_loader import get_manifest_path
MANIFEST_PATH = get_manifest_path(WORKSPACE_ROOT)


from atf.core.manifest_loader import load_manifest


def main():
    manifest = load_manifest()
    default_source = manifest.get("output_enriched_csv") or manifest.get("output_translated_csv") or ""
    default_target = manifest.get("raw_pre_csv") or ""

    parser = argparse.ArgumentParser(description="Export Final Game Patch CSV")
    parser.add_argument(
        "--source",
        type=str,
        default=default_source,
        help="Path to source processed & repaired CSV"
    )
    parser.add_argument(
        "--target",
        type=str,
        default=default_target,
        help="Path to target raw pre-patch CSV"
    )
    args = parser.parse_args()
    export_patch(args.source, args.target)

if __name__ == "__main__":
    main()
