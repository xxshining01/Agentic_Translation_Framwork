#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ATF Universal Ren'Py UI Image-Button Localizer
==============================================
แปลปุ่มรูปภาพ (imagebutton) ในเกม Ren'Py โดยสร้างภาพภาษาไทยไว้ที่ `game/tl/<lang>/images/`
(Ren'Py จะโหลดภาพใน `game/tl/<lang>/images/` ทับ `game/images/` อัตโนมัติเมื่อเลือกภาษาไทย
โดยไม่แตะต้องไฟล์ภาพต้นฉบับภาษาอังกฤษ)
"""

import argparse
import csv
import json
import os
import re
import sys
from typing import Dict, Optional, Tuple

from PIL import Image, ImageDraw, ImageFont

WORKSPACE_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../.."))
SRC_DIR = os.path.join(WORKSPACE_ROOT, "src")
if SRC_DIR not in sys.path:
    sys.path.insert(0, SRC_DIR)
from atf.core.manifest_loader import get_manifest_path
MANIFEST_PATH = get_manifest_path(WORKSPACE_ROOT)


def _find_thai_font(tl_dir: str) -> str:
    fonts_dir = os.path.join(tl_dir, "fonts")
    if os.path.isdir(fonts_dir):
        for fn in sorted(os.listdir(fonts_dir)):
            if fn.lower().endswith((".ttf", ".otf")):
                return os.path.join(fonts_dir, fn)
    for cand in (
        r"C:\Windows\Fonts\LeelawUI.ttf",
        r"C:\Windows\Fonts\leelawdb.ttf",
        r"C:\Windows\Fonts\tahomabd.ttf",
        r"C:\Windows\Fonts\tahoma.ttf",
    ):
        if os.path.exists(cand):
            return cand
    raise FileNotFoundError("ไม่พบฟอนต์ภาษาไทยสำหรับเรนเดอร์ปุ่ม UI")


def _fit_font(draw: ImageDraw.ImageDraw, text: str, font_path: str, max_w: int, max_h: int) -> ImageFont.FreeTypeFont:
    size = max(12, int(max_h * 0.72))
    while size >= 12:
        font = ImageFont.truetype(font_path, size=size)
        bbox = draw.textbbox((0, 0), text, font=font)
        tw = bbox[2] - bbox[0]
        th = bbox[3] - bbox[1]
        if tw <= max_w and th <= max_h:
            return font
        size -= 2
    return ImageFont.truetype(font_path, size=12)


def localize_button_pair(
    src_path: str,
    dst_path: str,
    thai_text: str,
    font_path: str,
    is_hover: bool,
) -> None:
    """ล้างข้อความเดิมบนปุ่มโดยเก็บขอบและ Gradient เดิมไว้ 100% แล้ววาดข้อความไทยกึ่งกลาง"""
    img = Image.open(src_path).convert("RGBA")
    w, h = img.size
    px = img.load()

    # ตรวจความหนาขอบ (ประมาณ 8-12% ของความสูง) และแถวตัวอย่างที่ไม่มีตัวอักษร
    pad_x = max(8, int(w * 0.04))
    pad_y = max(6, int(h * 0.14))
    sample_y_top = max(4, min(pad_y - 1, h // 6))
    sample_y_bot = min(h - 5, max(h - pad_y, (h * 5) // 6))

    # เติมสี Gradient เดิมจากแถวตัวอย่างบน-ล่างทับเฉพาะพื้นที่ด้านในปุ่ม (คงขอบโค้งไว้ครบ)
    for x in range(pad_x, w - pad_x):
        c1 = px[x, sample_y_top]
        c2 = px[x, sample_y_bot]
        for y in range(pad_y, h - pad_y):
            t = (y - pad_y) / max(1, (h - 2 * pad_y - 1))
            r = int(c1[0] * (1 - t) + c2[0] * t)
            g = int(c1[1] * (1 - t) + c2[1] * t)
            b = int(c1[2] * (1 - t) + c2[2] * t)
            a = int(c1[3] * (1 - t) + c2[3] * t)
            px[x, y] = (r, g, b, a)

    draw = ImageDraw.Draw(img)
    font = _fit_font(draw, thai_text, font_path, max_w=int(w * 0.84), max_h=int(h * 0.70))
    bbox = draw.textbbox((0, 0), thai_text, font=font)
    tw = bbox[2] - bbox[0]
    th = bbox[3] - bbox[1]
    tx = (w - tw) / 2 - bbox[0]
    ty = (h - th) / 2 - bbox[1]

    text_color: Tuple[int, int, int, int] = (255, 255, 255, 255) if is_hover else (0, 0, 0, 255)
    draw.text((tx, ty), thai_text, font=font, fill=text_color)

    os.makedirs(os.path.dirname(dst_path), exist_ok=True)
    img.save(dst_path, "PNG")


def auto_discover_button_labels(game_dir: str, csv_path: str = "", glossary_path: str = "") -> Dict[str, str]:
    """
    ค้นหาคู่ปุ่มภาพ `*_idle.png` / `*_hover.png` ใน game/images/ แบบอัตโนมัติด้วย OCR (ImageTextDetector)
    และจับคู่คำแปลภาษาไทยจาก CSV / Master Glossary โดยไม่ต้องฮาร์ดโค้ดชื่อปุ่ม
    """
    from atf.core.image_text_detector import ImageTextDetector

    trans_lookup: Dict[str, str] = {}
    if glossary_path and os.path.exists(glossary_path):
        try:
            with open(glossary_path, "r", encoding="utf-8") as gf:
                gdoc = json.load(gf)
            for sec in ("Characters", "Places", "Items", "Terms"):
                for k, v in (gdoc.get(sec) or {}).items():
                    if isinstance(v, dict) and v.get("th"):
                        trans_lookup[k.strip().lower()] = str(v["th"]).strip()
        except Exception:
            pass

    if csv_path and os.path.exists(csv_path):
        try:
            with open(csv_path, "r", encoding="utf-8-sig", errors="ignore") as cf:
                rows = list(csv.reader(cf))
            if len(rows) > 1:
                hdr = [c.strip().lower() for c in rows[0]]
                o_i = hdr.index("original") if "original" in hdr else 0
                t_i = hdr.index("initial") if "initial" in hdr else 1
                for r in rows[1:]:
                    if len(r) > max(o_i, t_i):
                        o_s, t_s = r[o_i].strip(), r[t_i].strip()
                        if o_s and t_s and o_s != t_s:
                            trans_lookup[o_s.lower()] = t_s
        except Exception:
            pass

    src_images_dir = os.path.join(game_dir, "images")
    if not os.path.isdir(src_images_dir):
        return {}

    discovered: Dict[str, str] = {}
    for fn in sorted(os.listdir(src_images_dir)):
        if not fn.lower().endswith("_idle.png"):
            continue
        key = fn[:-len("_idle.png")]
        hover_p = os.path.join(src_images_dir, f"{key}_hover.png")
        idle_p = os.path.join(src_images_dir, fn)
        if not os.path.exists(hover_p):
            continue
        ocr_res = ImageTextDetector.detect_text(idle_p, min_score=0.6, engine="auto")
        lines = [ln.get("text", "").strip() for ln in (ocr_res.get("lines") or []) if ln.get("text", "").strip()]
        ocr_txt = " ".join(lines).strip()
        if not ocr_txt:
            continue
        th_hit = trans_lookup.get(ocr_txt.lower()) or trans_lookup.get(key.lower())
        if th_hit:
            discovered[key] = th_hit
    return discovered


def run_localize_buttons(
    game_dir: str,
    tl_dir: str,
    labels: Optional[Dict[str, str]] = None,
    csv_path: str = "",
    glossary_path: str = "",
) -> int:
    src_images_dir = os.path.join(game_dir, "images")
    dst_images_dir = os.path.join(tl_dir, "images")
    font_path = _find_thai_font(tl_dir)
    mapping = labels or auto_discover_button_labels(game_dir, csv_path=csv_path, glossary_path=glossary_path)
    if not mapping:
        print("ℹ️ [UI Button] ไม่พบปุ่มคู่ *_idle.png/*_hover.png ที่มีคำแปลตรงในคลัง (สามารถใช้ `python atf.py images --scan/--push` หรือระบุ `--labels-json`)")
        return 0

    count = 0
    for key, thai_text in mapping.items():
        for state in ("idle", "hover"):
            fn = f"{key}_{state}.png"
            src_p = os.path.join(src_images_dir, fn)
            if not os.path.exists(src_p):
                continue
            dst_p = os.path.join(dst_images_dir, fn)
            localize_button_pair(
                src_path=src_p,
                dst_path=dst_p,
                thai_text=thai_text,
                font_path=font_path,
                is_hover=(state == "hover"),
            )
            count += 1
            print(f"✅ [UI Button] {fn} -> '{thai_text}' ({dst_p})")
    return count


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="ATF Universal Ren'Py UI Image-Button Localizer")
    parser.add_argument("--labels-json", type=str, default=None, help="ไฟล์ JSON จับคู่ชื่อปุ่ม -> คำแปลภาษาไทย")
    args = parser.parse_args()

    with open(MANIFEST_PATH, "r", encoding="utf-8") as f:
        manifest = json.load(f)
    g_dir = manifest["renpy_game_dir"]
    t_dir = manifest["renpy_tl_dir"]
    o_dir = manifest.get("output_dir", "")
    json_path = args.labels_json or (os.path.join(o_dir, "ui_button_labels.json") if o_dir else "")
    loaded_labels: Dict[str, str] = {}
    if json_path and os.path.exists(json_path):
        with open(json_path, "r", encoding="utf-8") as jf:
            loaded_labels = json.load(jf)
    total = run_localize_buttons(
        g_dir,
        t_dir,
        labels=loaded_labels,
        csv_path=manifest.get("output_processed_csv", ""),
        glossary_path=manifest.get("output_glossary_json", ""),
    )
    print(f"🎉 สร้างปุ่ม UI ภาษาไทยสำเร็จทั้งหมด {total} ไฟล์ -> {os.path.join(t_dir, 'images')}")
