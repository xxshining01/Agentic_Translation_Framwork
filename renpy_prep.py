#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Standalone Ren'Py Pre-Localization Utility (Universal ATF Tool)
===============================================================
เครื่องมือ Standalone สำหรับเตรียมความพร้อมเกม Ren'Py (ขั้นตอนที่ 2–3 ก่อนสั่ง Generate Translations):
  1. แทรกเมนูเปลี่ยนภาษา Original / Thai ลงใน screen preferences()
  2. สแกนและครอบ _() ให้ข้อความ Displayable แบบปลอดภัย 2 ระดับ:
     - Tier 1 (Auto-Wrap ปลอดภัย 100%): Character(), Screen UI, renpy.input/notify, Confirm
     - Tier 2 (Candidate Review): สตริงในบล็อก Python (เช่น Item("...", ...)) ออกรายงาน CSV ให้ตรวจสอบ
  3. รองรับโหมด Dry-Run (เริ่มต้น) และโหมด Apply พร้อมสร้างโฟลเดอร์ Backup อัตโนมัติ

ตัวอย่างการใช้งาน:
  python renpy_prep.py                                             # โหมด Interactive ถาม-ตอบ
  python renpy_prep.py --game-dir "Example Ren'Py Game"            # โหมด Dry-Run Preview
  python renpy_prep.py --game-dir "Example Ren'Py Game" --apply    # แก้ไขไฟล์จริง (พร้อม Backup)
"""

import os
import sys
import io
import argparse

# กำหนด Console Encoding ให้รองรับภาษาไทยบน Windows
if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace", line_buffering=True)
        sys.stderr.reconfigure(encoding="utf-8", errors="replace", line_buffering=True)
    except Exception:
        pass
elif sys.stdout and hasattr(sys.stdout, "buffer"):
    try:
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace", line_buffering=True)
        sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace", line_buffering=True)
    except Exception:
        pass

ROOT_DIR = os.path.abspath(os.path.dirname(__file__))
_SRC = os.path.join(ROOT_DIR, "src")
if _SRC not in sys.path:
    sys.path.insert(0, _SRC)

from atf.renpy.prep_engine import find_renpy_game_dir, run_renpy_prep


def main():
    print("\n" + "=" * 78)
    print("🚀 ATF Ren'Py Pre-Localization Tool (Standalone Universal Utility)")
    print("   เครื่องมือแทรกปุ่มเปลี่ยนภาษา & ครอบ _() อัตโนมัติอย่างปลอดภัยก่อน Generate Translations")
    print("=" * 78)

    parser = argparse.ArgumentParser(description="Standalone Ren'Py Pre-Localization Tool")
    parser.add_argument("--game-dir", type=str, default=None, help="โฟลเดอร์เกม Ren'Py (หรือโฟลเดอร์ game/)")
    parser.add_argument("--lang", type=str, default="Thai", help="ชื่อโฟลเดอร์ภาษาใน tl/ (ค่าเริ่มต้น: Thai)")
    parser.add_argument("--apply", action="store_true", help="เขียนการแก้ไขลงไฟล์จริง (หากไม่ระบุจะเป็น Dry-Run)")
    parser.add_argument("--no-lang-menu", action="store_true", help="ข้ามการแทรกปุ่มสลับภาษาใน screen preferences")
    parser.add_argument("--report", type=str, default=None, help="ตำแหน่งบันทึกไฟล์รายงาน CSV (Tier 1 + Tier 2)")
    args = parser.parse_args()

    game_dir = args.game_dir
    interactive_mode = game_dir is None

    while not game_dir:
        prompt_val = input("\n📂 กรุณาระบุโฟลเดอร์เกม Ren'Py (ลากโฟลเดอร์มาวางได้): ").strip()
        if not prompt_val:
            print("⚠️ กรุณาระบุพาธโฟลเดอร์เกม")
            continue
        detected = find_renpy_game_dir(prompt_val)
        if not detected:
            print(f"❌ ไม่พบโฟลเดอร์ game/ ใน: {prompt_val} กรุณาลองใหม่")
            continue
        game_dir = detected

    apply_changes = args.apply
    if interactive_mode:
        mode_in = input("\n🛡️ ต้องการรันโหมดใด? [1 = Dry-Run ตรวจสอบก่อน (แนะนำ), 2 = Apply แก้ไขไฟล์จริงพร้อม Backup] (ค่าเริ่มต้น 1): ").strip()
        apply_changes = (mode_in == "2")

    report_path = args.report
    if not report_path:
        report_path = os.path.join(ROOT_DIR, "output", "renpy_prep_report.csv")

    mode_label = "LIVE APPLY (เขียนไฟล์จริงพร้อม Backup)" if apply_changes else "DRY-RUN PREVIEW (จำลองเท่านั้น ไม่แก้ไฟล์)"
    print(f"\n⚙️ โหมดการทำงาน: {mode_label}")
    print(f"🎯 โฟลเดอร์เป้าหมาย: {find_renpy_game_dir(game_dir)}")
    print(f"📄 ไฟล์รายงาน CSV:  {report_path}")

    summary = run_renpy_prep(
        target_dir=game_dir,
        lang_name=args.lang,
        apply=apply_changes,
        inject_lang_menu=not args.no_lang_menu,
        report_csv=report_path,
    )

    print("\n" + "=" * 78)
    print("📊 สรุปผลการวิเคราะห์และเตรียมความพร้อม Ren'Py")
    print("=" * 78)
    print(f"  • ไฟล์ .rpy ที่สแกนทั้งหมด:             {summary.files_scanned:,} ไฟล์")
    print(f"  • ไฟล์ที่เข้าข่ายแก้ไข (Tier 1):         {summary.files_modified:,} ไฟล์")
    print(f"  • [Tier 1 Auto-Wrap] รายการครอบ _():    {len(summary.tier1_changes):,} จุด")
    print(f"  • [Tier 2 Review]    รายการต้องสงสัย:   {len(summary.tier2_candidates):,} จุด")
    print(f"  • เมนูเปลี่ยนภาษา (Preferences):        {summary.lang_menu_status}")
    if summary.backup_dir:
        print(f"  • โฟลเดอร์ Backup ต้นฉบับ:             {summary.backup_dir}")
    print(f"  • บันทึกรายงานละเอียดที่:                {report_path}")

    if summary.tier1_changes:
        print("\n🔍 ตัวอย่าง Tier 1 Auto-Wrap (10 รายการแรก):")
        for ch in summary.tier1_changes[:10]:
            print(f"  [{ch.category}] {ch.rel_path}:{ch.line_no}")
            print(f"     - เดิม: {ch.line_before.strip()}")
            print(f"     + ใหม่: {ch.line_after.strip()}")

    if summary.tier2_candidates:
        print("\n⚠️ ตัวอย่าง Tier 2 Candidates (ยังไม่ถูกแก้ — ตรวจสอบในไฟล์ CSV ได้):")
        for ch in summary.tier2_candidates[:10]:
            print(f"  [{ch.category}] {ch.rel_path}:{ch.line_no} -> {repr(ch.original_str)}")

    print("\n" + "=" * 78)
    if not apply_changes:
        print("💡 นี่คือโหมด DRY-RUN (ยังไม่มีไฟล์เกมถูกแก้ไข)")
        print("   หากตรวจสอบรายงานแล้วพอใจ สามารถสั่งแก้ไขจริงได้ด้วยแฟล็ก --apply")
    else:
        print("✅ ดำเนินการแก้ไขไฟล์เกมเสร็จสมบูรณ์! ขั้นตอนถัดไป:")
        print(f"   เปิด Ren'Py SDK -> เลือกเกมนี้ -> Generate Translations (ภาษา: {args.lang})")
    print("=" * 78 + "\n")


if __name__ == "__main__":
    main()
