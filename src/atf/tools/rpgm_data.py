#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ATF RPG Maker Native Data CLI (ADR-038 ขั้น 6) — เรียกผ่าน `python atf.py rpgm ...`

  extract      www/data/*.json -> CSV 5 คอลัมน์ (ใช้เป็น raw_pre_csv แทน Translator++)
  inject       CSV ที่แปลแล้ว -> JSON ชุดใหม่ใน <output_dir>/patch/www/data (ไม่แตะเกมต้นฉบับ)
  export-lang  CSV ที่แปลแล้ว -> ตารางภาษาของเกม (เช่น www/data/lang/th.json) ใน <output_dir>/patch
               --with-credits = แสดงภาพเครดิต/Donate ตอนเปิดเกม (ใช้เมื่อพร้อมเผยแพร่)
  package      export-lang แล้วแพ็กเป็น .zip พร้อม Thai_mod_Uninstall.exe
               --orig-dir = เกมที่แตกใหม่ ยังไม่เคยเปิด (ให้ตัวถอนรู้จักไฟล์ที่เกมสร้างตอนเล่น)
"""
import argparse
import os
import sys

_SRC = os.path.abspath(os.path.join(os.path.dirname(__file__), "../.."))
if _SRC not in sys.path:
    sys.path.insert(0, _SRC)

from atf.core.jsonio import load_json_safe
from atf.core.manifest_loader import load_manifest
from atf.rpgm import data_layer, lang_table


def rules_path(manifest):
    p = manifest.get("rpgm_display_rules") or os.path.join(manifest.get("output_tlas_dir") or "", "rpgm_display_rules.json")
    return p if p and os.path.exists(p) else None


def main():
    manifest = load_manifest()
    out_dir = manifest.get("output_dir") or ""
    ap = argparse.ArgumentParser(prog="python atf.py rpgm")
    ap.add_argument("action", choices=["extract", "inject", "export-lang", "package"])
    ap.add_argument("--data-dir", default=manifest.get("game_data_directory"), help="www/data ต้นฉบับ (ยังไม่แปล)")
    ap.add_argument("--csv", nargs="*", default=None, help="CSV คำแปล (ค่าเริ่มต้น output_enriched_csv)")
    ap.add_argument("--out", default=None, help="ไฟล์/โฟลเดอร์ปลายทาง")
    ap.add_argument("--with-credits", "--credits", action="store_true", help="export-lang: แสดงภาพเครดิต/Donate ตอนเปิดเกม (ใช้เมื่อพร้อมเผยแพร่)")
    ap.add_argument("--orig-dir", default=None, help="package: โฟลเดอร์เกมต้นฉบับที่ยังไม่เคยเปิด/ลงแพตช์")
    a = ap.parse_args()
    credits_image = os.path.join(os.path.dirname(_SRC), "CoffeeMe_Donation.jpg") if a.with_credits else ""
    if credits_image and not os.path.exists(credits_image):
        sys.exit(f"❌ ไม่พบภาพเครดิต: {credits_image}")
    if not a.data_dir or not os.path.isdir(a.data_dir):
        sys.exit(f"❌ ไม่พบ game_data_directory: {a.data_dir!r} (รัน python atf.py setup)")
    rp = rules_path(manifest)
    rules = data_layer.DisplayRules(rp)
    print(f"📐 Display rules: {rp or 'มาตรฐานเอนจินเท่านั้น (ยังไม่มี rpgm_display_rules.json)'}")
    csvs = a.csv or [p for p in [manifest.get("output_enriched_csv")] if p]

    if a.action == "extract":
        out = a.out or os.path.join(out_dir, "rpgm_raw.csv")
        n = data_layer.extract(a.data_dir, out, rules)
        print(f"✅ ถอด {n:,} แถว -> {out}")
        print("👉 ตั้ง raw_pre_csv / output_processed_csv เป็นไฟล์นี้ด้วย python atf.py setup แล้วจึง prepare-all")
        return
    if not csvs or not all(os.path.exists(p) for p in csvs):
        sys.exit(f"❌ ไม่พบ CSV คำแปล: {csvs} (ระบุ --csv หรือรัน prepare-table ก่อน)")
    if a.action == "inject":
        out = a.out or os.path.join(out_dir, "patch", "www", "data")
        done = data_layer.inject(a.data_dir, csvs, out, rules)
        print(f"✅ เขียน JSON ที่แปลแล้ว {sum(done.values()):,} แถวใน {len(done)} ไฟล์ -> {out}")
        return
    settings = (load_json_safe(rp) or {}).get("lang_table", {}) if rp else {}
    if settings.get("format", "mveelang") != "mveelang":
        sys.exit(f"❌ ยังไม่รองรับ lang_table.format = {settings.get('format')!r}")
    extra = [p for p in [manifest.get("output_plugins_csv")] if p and os.path.exists(p)]
    table, stats = lang_table.build_mveelang(a.data_dir, rules, csvs, extra, settings.get("lang", "th"), settings)
    from atf.rpgm.image_localizer import embedded_image_map, lang_image_map
    images = lang_image_map(os.path.dirname(os.path.abspath(a.data_dir)), os.path.join(out_dir, "patch"), settings.get("lang", "th"))
    if images:
        table["images"] = images  # ภาพที่แก้แล้ว (atf.py images --push): แสดงเฉพาะเมื่อเลือกภาษาไทย
        stats["images"] = len(images)
    embedded = embedded_image_map(out_dir, settings.get("lang", "th"))
    if embedded:
        table["embedded"] = embedded  # ภาพที่ฝังใน data/**/*.json: ATF_ThaiSupport.js สลับให้
        stats["embedded"] = len(embedded)
    out = a.out or os.path.join(out_dir, "patch", settings.get("output", os.path.join("www", "data", "lang", "th.json")))
    tlas = manifest.get("output_tlas_dir") or ""
    keep = lang_table.glossary_words([os.path.join(tlas, n) for n in ("tlas_glossary.json", "dic_glossary.json")])
    if not lang_table.add_thai_word_breaks(table, keep):
        print("⚠️ ไม่มี pythainlp: ตัดบรรทัดได้เฉพาะตรงช่องว่าง (pip install pythainlp เพื่อตัดตรงรอยต่อคำไทย)")
    lang_table.write_table(table, out)
    print(f"✅ {stats} -> {out}")
    plugin_js, plugins_js = lang_table.write_runtime_plugin(
        manifest.get("game_plugins_js") or "", os.path.join(out_dir, "patch"), settings, credits_image)
    print("✅ ฝังเครดิต: แสดงตอนเปิดเกม" if credits_image else "ℹ️ โหมดทดสอบ (ไม่ฝังเครดิต — ใส่ --with-credits เมื่อพร้อมเผยแพร่)")
    print(f"✅ ปลั๊กอินภาษาไทย -> {plugin_js}")
    print(f"✅ plugins.js (เพิ่ม ATF_ThaiSupport ต่อท้ายรายการ) -> {plugins_js}")
    if a.action == "package":
        from atf.rpgm.mod_packager import build_rpgm_mod_package
        build_rpgm_mod_package(manifest, settings.get("lang", "th"), settings.get("font_file", "ATFThai.ttf"), a.orig_dir)
        print("👉 ติดตั้ง: แตก .zip ทับโฟลเดอร์เกม | ถอน: เปิด Thai_mod_Uninstall.exe ในโฟลเดอร์เกม")
    else:
        print("👉 คัดลอกทุกอย่างใน patch/www ไปทับ www ของเกม หรือรัน python atf.py rpgm package เพื่อทำ .zip พร้อมตัวถอน")
    if stats["mismatch"]:
        print(f"⚠️ {stats['mismatch']} แถวใน CSV ไม่ตรงกับ data ปัจจุบัน (ถูกข้าม) — CSV อาจมาจาก Translator++ หรือเกมเวอร์ชันอื่น")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, FileExistsError, FileNotFoundError, RuntimeError) as e:  # ข้อผิดพลาดที่ตั้งใจหยุดงาน: แสดงข้อความ ไม่ต้อง traceback
        sys.exit(f"❌ {e}")
