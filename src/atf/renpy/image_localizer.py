#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ATF Universal Ren'Py Image Text Scanner & Bilingual Push Engine
===============================================================
1. `--scan` : ใช้ ImageTextDetector (RapidOCR / Windows OCR) สแกนภาพใน game/ (ยกเว้น game/tl/)
              เพื่อคัดแยกเฉพาะภาพที่มีตัวอักษรจริงออกมาที่ `<output_dir>/images_for_photoshop/`
              (คงโครงสร้างโฟลเดอร์เดิม เช่น images/..., gui/...) เพื่อให้ผู้ใช้แก้ใน Photoshop
2. `--push` : นำภาพที่แก้เป็นภาษาไทยแล้วจาก `<output_dir>/images_for_photoshop/`
              ไปวางใน `game/tl/<lang>/` (เช่น `game/tl/Thai/images/...`)
              ซึ่ง Ren'Py จะสลับโหลดภาพภาษาไทยให้อัตโนมัติเมื่อตั้งค่าเกมเป็นภาษาไทย
              และใช้ภาพต้นฉบับภาษาอังกฤษเมื่อตั้งค่าเป็นภาษาอื่น (Bilingual 100% Universal)
"""

import json
import os
import shutil
import sys
from typing import Any, Dict, List

SRC_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "../.."))
if SRC_DIR not in sys.path:
    sys.path.insert(0, SRC_DIR)

from atf.core.image_text_detector import ImageTextDetector

IMAGE_EXTENSIONS = (".png", ".jpg", ".jpeg", ".webp")


def scan_renpy_images(manifest: Dict[str, Any], min_score: float = 0.65) -> Dict[str, Any]:
    """สแกนหาภาพที่มีตัวอักษรใน Ren'Py game_dir และคัดลอกออกไปเตรียมแก้ใน Photoshop"""
    game_dir = manifest.get("renpy_game_dir") or manifest.get("game_data_directory")
    out_dir = manifest.get("output_dir") or os.path.join(os.path.dirname(SRC_DIR), "data")
    tl_dir = manifest.get("renpy_tl_dir", "")

    if not game_dir or not os.path.isdir(game_dir):
        raise FileNotFoundError(f"ไม่พบ renpy_game_dir: {game_dir}")

    export_img_dir = os.path.join(out_dir, "images_for_photoshop")
    os.makedirs(export_img_dir, exist_ok=True)

    candidates: List[str] = []
    for root, dirs, files in os.walk(game_dir):
        dirs[:] = [d for d in dirs if d.lower() not in ("tl", "cache", "__pycache__", "saves")]
        for fn in files:
            if fn.lower().endswith(IMAGE_EXTENSIONS):
                candidates.append(os.path.join(root, fn))

    print(f"🔍 [Ren'Py Image Scan] กำลังตรวจหาข้อความในภาพทั้งหมด {len(candidates):,} ไฟล์...")
    found_items: List[Dict[str, Any]] = []

    for idx, full_p in enumerate(sorted(candidates), start=1):
        rel_p = os.path.relpath(full_p, game_dir).replace("\\", "/")
        if not ImageTextDetector.is_text_eligible_filename(rel_p):
            continue

        res = ImageTextDetector.detect_text(full_p, min_score=min_score, engine="auto")
        if res.get("has_text") and res.get("lines"):
            texts = [ln.get("text", "").strip() for ln in res["lines"] if ln.get("text", "").strip()]
            if not texts:
                continue
            dst_p = os.path.join(export_img_dir, rel_p.replace("/", os.sep))
            os.makedirs(os.path.dirname(dst_p), exist_ok=True)
            shutil.copy2(full_p, dst_p)

            found_items.append({
                "rel_path": rel_p,
                "detected_texts": texts,
                "photoshop_path": dst_p,
                "target_tl_path": os.path.join(tl_dir, rel_p.replace("/", os.sep)) if tl_dir else "",
            })
            print(f"   🖼️ [{len(found_items)}] {rel_p} -> {texts}")

        if idx % 200 == 0:
            print(f"   ... สแกนแล้ว {idx:,}/{len(candidates):,} ไฟล์ (พบภาพมีข้อความ {len(found_items)} ภาพ)")

    manifest_out = os.path.join(export_img_dir, "image_text_manifest.json")
    with open(manifest_out, "w", encoding="utf-8") as f:
        json.dump(
            {
                "total_scanned": len(candidates),
                "total_with_text": len(found_items),
                "photoshop_dir": export_img_dir,
                "images": found_items,
            },
            f,
            ensure_ascii=False,
            indent=2,
        )

    print("\n" + "=" * 75)
    print(f"✅ [Ren'Py Image Scan Complete] พบภาพที่มีตัวอักษรทั้งหมด {len(found_items):,} ภาพ")
    print(f"📁 โฟลเดอร์สำหรับแก้ใน Photoshop : {export_img_dir}")
    print(f"📄 รายการข้อความ OCR            : {manifest_out}")
    print("💡 หลังแก้ภาพใน Photoshop เสร็จแล้ว (บันทึกทับชื่อเดิม) ให้รัน: python atf.py images --push")
    print("=" * 75)
    return {"scanned": len(candidates), "found": len(found_items), "dir": export_img_dir}


def push_renpy_images(manifest: Dict[str, Any]) -> int:
    """นำภาพที่แก้เป็นภาษาไทยจาก images_for_photoshop/ ไปวางใน game/tl/<lang>/"""
    out_dir = manifest.get("output_dir") or os.path.join(os.path.dirname(SRC_DIR), "data")
    tl_dir = manifest.get("renpy_tl_dir")

    if not tl_dir or not os.path.isdir(tl_dir):
        raise FileNotFoundError(f"ไม่พบ renpy_tl_dir: {tl_dir}")

    export_img_dir = os.path.join(out_dir, "images_for_photoshop")
    if not os.path.isdir(export_img_dir):
        raise FileNotFoundError(f"ไม่พบโฟลเดอร์ {export_img_dir} — กรุณารัน 'python atf.py images --scan' ก่อน")

    pushed = 0
    for root, _, files in os.walk(export_img_dir):
        for fn in files:
            if not fn.lower().endswith(IMAGE_EXTENSIONS):
                continue
            src_p = os.path.join(root, fn)
            rel_p = os.path.relpath(src_p, export_img_dir)
            dst_p = os.path.join(tl_dir, rel_p)
            os.makedirs(os.path.dirname(dst_p), exist_ok=True)
            shutil.copy2(src_p, dst_p)
            pushed += 1
            print(f"   📤 [Push -> Thai] {rel_p.replace(os.sep, '/')}")

    print(f"\n✅ [Ren'Py Image Push Complete] ส่งภาพภาษาไทยเข้า {tl_dir} สำเร็จ {pushed:,} ไฟล์!")
    print("🎮 เมื่อเปิดเกมเป็นภาษาไทย เกมจะโหลดภาพจาก tl/<lang>/ และเมื่อเป็นภาษาอังกฤษจะใช้ภาพต้นฉบับอัตโนมัติ")
    return pushed
