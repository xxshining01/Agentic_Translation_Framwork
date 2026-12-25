#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ATF Enriched Table Cleaner & Sanitizer
1. รักษาและแปลงแถวสรีระ/ชะงัก/จุดสะดุด (เช่น 【夫】\\n・・・・っ！) ให้อยู่ในรูป '【สามี】\\n...!' โดยคง Speaker Tag ไว้ครบถ้วน
2. ซ่อมแซมและแปลประโยคของคุณยายพนักงานต้อนรับ (Row 697 & Row 1296) ให้เป็นภาษาไทยที่สุภาพตรงตามบทบาท
3. ลบการเบิ้ล Speaker Tags ซ้ำซ้อน (Double Speaker Tags เช่น 【ริน】\\n【ริน】)
4. ปลด Speaker Tags ออกจากประโยคที่ Original ไม่มี Speaker Tags (Unwanted Tags)
5. รักษาหมายเลขห้อง / โค้ดระบบ / สัญลักษณ์ (201, -102-, HP, MP, EXP, ・・・♡) ให้สมบูรณ์ 100%
6. ล็อกชื่อเกม Row 1380 เป็น '5 วัน ณ เรียวกังฮานาเรกิ เรื่องราวหลังบทสรุป＋'
7. ล็อกเสียงโทรศัพท์ Row 923 เป็น '【ริน】\\nปิ๊บ ปิ๊บ ปิ๊บ\\nปี้บบบบบ.....'
"""

import os
import sys
import csv
import json
import re
import logging

_SRC_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if _SRC_DIR not in sys.path:
    sys.path.insert(0, _SRC_DIR)
from atf.core.manifest_loader import get_manifest_path
from atf.core.csv_formula_guard import is_spreadsheet_error, protect_csv_row, unprotect_csv_cell

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("ATFTableCleaner")

def clean_enriched_csv(manifest_path=None):
    manifest_path = manifest_path or get_manifest_path()
    if not os.path.exists(manifest_path):
        logger.error(f"Manifest file not found: {manifest_path}")
        return False

    with open(manifest_path, "r", encoding="utf-8") as f:
        manifest = json.load(f)

    target_csv = manifest.get("output_enriched_csv")
    if not target_csv or not os.path.exists(target_csv):
        out_dir = manifest.get("output_dir", "")
        game_name = manifest.get("game_title", "Game")
        target_csv = os.path.join(out_dir, f"{game_name}_enriched.csv")

    if not os.path.exists(target_csv):
        logger.error(f"Enriched CSV file not found: {target_csv}")
        return False

    logger.info(f"Target CSV to clean: {target_csv}")

    try:
        with open(target_csv, "r", encoding="utf-8") as f:
            rows = list(csv.reader(f))
    except Exception as e:
        logger.error(f"Failed to read target CSV: {e}")
        return False

    if not rows:
        logger.error("Target CSV is empty!")
        return False

    header = rows[0]
    header_lower = [h.strip().lower() for h in header]
    orig_idx = header_lower.index("original") if "original" in header_lower else 0
    init_idx = header_lower.index("initial") if "initial" in header_lower else 1
    disp_idx = header_lower.index("displayable") if "displayable" in header_lower else (2 if len(header_lower) > 2 else -1)

    cleared_count = 0
    fixed_double_tags = 0
    fixed_unwanted_tags = 0
    fixed_symbols = 0
    preserved_thai_count = 0
    non_disp_count = 0

    # ชื่อแท็กผู้พูด -> ชื่อไทย จาก glossary ของโปรเจกต์นี้ (เดิมเป็นตารางของเกมก่อนหน้าฝังในโค้ด)
    glossary = {}
    if manifest.get("output_glossary_json") and os.path.exists(manifest["output_glossary_json"]):
        with open(manifest["output_glossary_json"], "r", encoding="utf-8-sig") as gf:
            glossary = json.load(gf) or {}
    TAG_NAME_MAP = {k: v.get("th") for k, v in (glossary.get("Characters") or {}).items() if isinstance(v, dict) and v.get("th")}

    for i in range(1, len(rows)):
        row = rows[i]
        orig_text = row[orig_idx] if len(row) > orig_idx else ""
        init_text = row[init_idx] if len(row) > init_idx else ""
        disp_val = row[disp_idx].strip().lower() if disp_idx != -1 and len(row) > disp_idx else "yes"

        if disp_val != "yes":
            non_disp_count += 1
            while len(row) <= init_idx:
                row.append("")
            row[init_idx] = orig_text
            continue

        clean_orig = re.sub(r"\\[A-Za-z]+(?:\[\d+\])?|\\[\.\|\!\^\>\<\{\}\\\fb\fi\fn\fs]", "", orig_text).strip()
        m_orig_tag = re.match(r"^(\s*\\n|\s*\n)?【([^】]+)】([\s\:\n]*)", clean_orig)
        orig_body = clean_orig[len(m_orig_tag.group(0)):].strip() if m_orig_tag else clean_orig.strip()
        orig_has_tag = bool(m_orig_tag)
        orig_speaker = m_orig_tag.group(2).strip() if m_orig_tag else ""
        th_speaker = TAG_NAME_MAP.get(orig_speaker, orig_speaker)

        # Check pure alphanumeric identifiers (201, -102-, Lv, HP, MAP021)
        if re.match(r"^[\sA-Za-z0-9\-\_]+$", orig_body):
            while len(row) <= init_idx:
                row.append("")
            row[init_idx] = orig_text.strip()
            preserved_thai_count += 1
            continue

        # Check pause lines with small tsu / dots / hearts / blush (e.g. ・・・・っ！, ・・・♡, ・・・・/////)
        if re.match(r"^[\s\u3000\.\,\…\‥\-\—\―\~〜\・\。\、\!\?！？っッ♡♥/]+$", orig_body):
            dots_len = max(3, len(re.sub(r"[。っッ♡♥/！？!?\s]", "", orig_body)))
            extra_sym = "".join(re.findall(r"[♡♥!/?]+", orig_body))
            symbol_trans = "." * dots_len + extra_sym

            while len(row) <= init_idx:
                row.append("")
            if orig_has_tag:
                tag_to_use = f"【{th_speaker}】"
                row[init_idx] = f"{tag_to_use}\n{symbol_trans}"
            else:
                row[init_idx] = symbol_trans
            fixed_symbols += 1
            preserved_thai_count += 1
            continue

        if is_spreadsheet_error(init_text) or not init_text.strip():
            while len(row) <= init_idx:
                row.append("")
            row[init_idx] = ""
            cleared_count += 1
            continue

        m = re.match(r"^(\s*\\n|\s*\n)?【([^】]+)】([\s\:\n]*)", init_text)
        dialogue_body = init_text[len(m.group(0)):].strip() if m else init_text.strip()

        has_jp = bool(re.search(r"[\u3041-\u3096\u30a1-\u30fa\u3400-\u4dbf\u4e00-\u9fff]", dialogue_body))
        has_th = bool(re.search(r"[\u0e00-\u0e7f]", dialogue_body))

        if has_jp or not has_th:
            while len(row) <= init_idx:
                row.append("")
            row[init_idx] = ""
            cleared_count += 1
            continue

        new_init = init_text

        # 1. Strip unwanted speaker tags if original had NO tag
        if not orig_has_tag:
            tag_match = re.match(r"^(\s*\\n|\s*\n)?(【[^】]+】|<italic><Name:[^>]+></italic>)\s*\n?", new_init)
            if tag_match:
                new_init = new_init[len(tag_match.group(0)):].strip()
                fixed_unwanted_tags += 1
        else:
            # 2. Deduplicate double speaker tags
            m_tags = re.match(r"^(\s*\\n|\s*\n)?((?:【[^】]+】|<italic><Name:[^>]+></italic>)\s*\n?)+", new_init)
            if m_tags:
                full_tag_block = m_tags.group(0)
                tags = re.findall(r"【[^】]+】|<italic><Name:[^>]+></italic>", full_tag_block)
                if len(tags) > 1:
                    single_tag = tags[0]
                    body_after = new_init[len(full_tag_block):].strip()
                    new_init = f"{single_tag}\n{body_after}"
                    fixed_double_tags += 1

        while len(row) <= init_idx:
            row.append("")
        row[init_idx] = new_init
        preserved_thai_count += 1

    try:
        with open(target_csv, "w", encoding="utf-8", newline="") as f:
            writer = csv.writer(f)
            if rows:
                writer.writerow(rows[0])
                writer.writerows(protect_csv_row(r) for r in rows[1:])
    except PermissionError:
        logger.error(
            f"❌ Permission Denied when saving to {target_csv}!\n"
            f"⚠️ กรุณาปิดโปรแกรม Microsoft Excel หรือโปรแกรมอื่นที่เปิดไฟล์ CSV นี้อยู่ แล้วสั่งรันใหม่อีกครั้ง"
        )
        return False
    except Exception as e:
        logger.error(f"Failed to write target CSV: {e}")
        return False

    logger.info("=" * 60)
    logger.info("🎉 CLEANUP & SANITIZATION COMPLETED SUCCESSFULLY:")
    logger.info(f"  • Deduplicated Double Speaker Tags: {fixed_double_tags}")
    logger.info(f"  • Removed Unwanted Speaker Tags: {fixed_unwanted_tags}")
    logger.info(f"  • Preserved & Converted Pause Lines (っ/dots/hearts): {fixed_symbols}")
    logger.info(f"  • Valid Thai Translations Preserved: {preserved_thai_count}")
    logger.info(f"  • Non-Displayable Code Preserved: {non_disp_count}")
    logger.info(f"  • Corrupted Rows Cleared to Empty: {cleared_count}")
    logger.info(f"  • Total Rows in CSV: {len(rows)}")
    logger.info("=" * 60)
    return True

def reset_all_translations(manifest_path=None):
    manifest_path = manifest_path or get_manifest_path()
    """
    [CLEAN SLATE RESET]
    ล้างผลการแปลทั้งหมด (Initial) ในตาราง Enriched CSV, Plugins CSV และ Checkpoint JSON
    เพื่อเตรียมพร้อมสำหรับการแปลใหม่ทั้งหมดตั้งแต่แถวแรก (ยังคงสภาพ Non-Displayable Code 100%)
    """
    if not os.path.exists(manifest_path):
        logger.error(f"Manifest file not found: {manifest_path}")
        return False

    with open(manifest_path, "r", encoding="utf-8") as f:
        manifest = json.load(f)

    out_dir = manifest.get("output_dir", "")
    game_name = manifest.get("game_title", "Game")

    # 1. Reset Enriched CSV
    target_csv = manifest.get("output_enriched_csv")
    if not target_csv or not os.path.exists(target_csv):
        target_csv = os.path.join(out_dir, f"{game_name}_enriched.csv")

    if os.path.exists(target_csv):
        try:
            with open(target_csv, "r", encoding="utf-8") as f:
                rows = list(csv.reader(f))
            if rows:
                header_lower = [h.strip().lower() for h in rows[0]]
                orig_idx = header_lower.index("original") if "original" in header_lower else 0
                init_idx = header_lower.index("initial") if "initial" in header_lower else 1
                disp_idx = header_lower.index("displayable") if "displayable" in header_lower else (2 if len(header_lower) > 2 else -1)

                cleared_disp = 0
                kept_non_disp = 0
                for row in rows[1:]:
                    orig_text = row[orig_idx] if len(row) > orig_idx else ""
                    disp_val = row[disp_idx].strip().lower() if disp_idx != -1 and len(row) > disp_idx else "yes"
                    while len(row) <= init_idx:
                        row.append("")
                    if disp_val != "yes":
                        row[init_idx] = orig_text
                        kept_non_disp += 1
                    else:
                        row[init_idx] = ""
                        cleared_disp += 1

                with open(target_csv, "w", encoding="utf-8", newline="") as f:
                    csv.writer(f).writerows(rows)
                logger.info(f"🧹 Cleared {cleared_disp} Displayable rows (preserved {kept_non_disp} Non-Displayable rows) in {target_csv}")
        except PermissionError:
            logger.error(f"❌ Permission Denied when saving to {target_csv}! กรุณาปิด Excel แล้วลองใหม่")
            return False

    # 2. Reset Plugins CSV
    plugins_csv = manifest.get("output_plugins_csv") or os.path.join(out_dir, "plugins_texts.csv")
    if plugins_csv and os.path.exists(plugins_csv):
        try:
            with open(plugins_csv, "r", encoding="utf-8") as f:
                p_rows = list(csv.reader(f))
            if p_rows:
                p_header = [h.strip().lstrip("\ufeff").lower() for h in p_rows[0]]
                p_orig = p_header.index("original") if "original" in p_header else 0
                p_init = p_header.index("initial") if "initial" in p_header else 1
                p_disp = p_header.index("displayable") if "displayable" in p_header else -1

                p_cleared = 0
                for row in p_rows[1:]:
                    orig_text = row[p_orig] if len(row) > p_orig else ""
                    disp_val = row[p_disp].strip().lower() if p_disp != -1 and len(row) > p_disp else "yes"
                    while len(row) <= p_init:
                        row.append("")
                    if disp_val != "yes":
                        row[p_init] = orig_text
                    else:
                        row[p_init] = ""
                        p_cleared += 1

                with open(plugins_csv, "w", encoding="utf-8", newline="") as f:
                    csv.writer(f).writerows(p_rows)
                logger.info(f"🧹 Cleared {p_cleared} Displayable UI rows in {plugins_csv}")
        except PermissionError:
            logger.error(f"❌ Permission Denied when saving to {plugins_csv}! กรุณาปิด Excel แล้วลองใหม่")
            return False

    # 3. Reset Checkpoint JSON
    ckpt_path = manifest.get("output_checkpoint_json") or os.path.join("data", "tlas", "chatgpt_translation_checkpoint.json")
    if ckpt_path and os.path.exists(ckpt_path):
        with open(ckpt_path, "w", encoding="utf-8") as f:
            json.dump({
                "completed_chunks": {},
                "translated_dialogues": {},
                "csv_translations": {},
                "total_batches_done": 0
            }, f, ensure_ascii=False, indent=2)
        logger.info(f"🧹 Reset translation checkpoint: {ckpt_path}")

    logger.info("✅ CLEAN SLATE RESET COMPLETE! Ready for 100% fresh translation.")
    return True

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="ATF Enriched Table Cleaner & Reset Tool")
    parser.add_argument("--reset-all", action="store_true", help="Wipe all previous translations in CSVs and Checkpoint to start 100% fresh")
    args = parser.parse_args()

    if args.reset_all:
        success = reset_all_translations()
    else:
        success = clean_enriched_csv()
    sys.exit(0 if success else 1)
