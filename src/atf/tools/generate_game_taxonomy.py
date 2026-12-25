#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ATF Game Taxonomy Generator (v6.0 - Zero Hardcode)
==================================================
สร้างไฟล์ taxonomy.json ประจำเกมโดยเฉพาะ จากแม่แบบ templates/taxonomy.template.json
โดยเว้นข้อมูลเฉพาะของเกมให้สะอาด พร้อมให้ทีมแปลหรือ AI นำไปใช้งาน

สถาปัตยกรรม:
- Clean Taxonomy: นำเฉพาะหมวดหมู่และนิยามการจัดหมวดหมู่สากล (GND, AGE, PER, REL_ROLE, etc.)
  มาเป็นฐาน ไม่นำแท็กเฉพาะกิจของเกมเก่ามาปะปน
- Target Deliverable: บันทึก taxonomy.json ลงใน output_tlas_dir ของเกมโดยตรง
"""

import os
import sys
import json
from typing import Dict, Any

if sys.stdout and hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
    except Exception:
        pass

WORKSPACE_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../.."))
_SRC_DIR = os.path.join(WORKSPACE_ROOT, "src")
if _SRC_DIR not in sys.path:
    sys.path.insert(0, _SRC_DIR)
from atf.core.manifest_loader import get_manifest_path
MANIFEST_PATH = get_manifest_path(WORKSPACE_ROOT)
TEMPLATE_TAXONOMY_PATH = os.path.join(WORKSPACE_ROOT, "templates", "taxonomy.template.json")


from atf.core.manifest_loader import load_manifest


from atf.core.jsonio import load_json_safe


def generate_game_taxonomy(force: bool = False):
    manifest = load_manifest()
    project_name = manifest.get("project_name", "Game Localization")
    tlas_dir = manifest.get("output_tlas_dir") or os.path.join(WORKSPACE_ROOT, "data", "tlas")
    output_taxonomy_path = manifest.get("output_taxonomy_json") or os.path.join(tlas_dir, "taxonomy.json")

    print("=" * 80)
    print("      ATF GAME-SPECIFIC TAXONOMY GENERATOR (v7.0 - Full Schema Safe)      ")
    print("=" * 80)
    print(f"[*] Template Source: {TEMPLATE_TAXONOMY_PATH}")
    print(f"[*] Target Output:   {output_taxonomy_path}")

    # โหลด Template Taxonomy ฉบับสมบูรณ์ (รวม pronoun_options, formality_levels, pronoun_mapping_rules)
    template_data = load_json_safe(TEMPLATE_TAXONOMY_PATH)
    if not template_data:
        print(f"[ERROR] Template taxonomy not found at: {TEMPLATE_TAXONOMY_PATH}")
        sys.exit(1)

    existing_data = load_json_safe(output_taxonomy_path) or {}
    if existing_data.get("pronoun_options") and not force:
        missing = [k for k in template_data if k not in existing_data]
        if missing:  # อัปเกรดไฟล์เดิมแบบไม่ทับค่าที่ผู้ใช้แก้ไว้: เติมเฉพาะส่วนที่ template รุ่นใหม่เพิ่มมา
            for k in missing:
                existing_data[k] = template_data[k]
            tmp_path = output_taxonomy_path + ".tmp"
            with open(tmp_path, "w", encoding="utf-8") as f:
                json.dump(existing_data, f, ensure_ascii=False, indent=2)
            os.replace(tmp_path, output_taxonomy_path)
            print(f"[✔] เติมส่วนใหม่จากแม่แบบลงไฟล์เดิม: {missing}")
        print(f"ℹ️ [Preserved Existing Taxonomy] คงค่าเดิมใน {output_taxonomy_path} (ใช้ --force หากต้องการรีเซ็ตจากแม่แบบ)")
        print(f"   setting = {existing_data.get('setting', 'modern')} (modern/historical/fantasy: เปิดคำยุคเก่า เช่น ข้า/เจ้า/ขอรับ เมื่อไม่ใช่ modern)")
        return

    # สร้าง/เติมเต็ม Taxonomy เฉพาะเกมโดยคงโครงสร้างครบทุก Section (Non-Destructive Merge)
    game_taxonomy = dict(template_data)
    game_taxonomy["_metadata"] = {
        **(template_data.get("_metadata") if isinstance(template_data.get("_metadata"), dict) else {}),
        "version": "7.0",
        "game_project": project_name,
        "description": "ATF Universal 4D Narrative, Relationship & Pronoun Taxonomy Specification",
    }
    if isinstance(existing_data.get("categories"), dict) and existing_data["categories"]:
        game_taxonomy["categories"] = existing_data["categories"]
    if isinstance(existing_data.get("tags"), dict) and existing_data["tags"]:
        game_taxonomy["tags"] = existing_data["tags"]

    os.makedirs(os.path.dirname(output_taxonomy_path), exist_ok=True)
    tmp_path = output_taxonomy_path + ".tmp"
    with open(tmp_path, "w", encoding="utf-8") as f:
        json.dump(game_taxonomy, f, ensure_ascii=False, indent=2)
    os.replace(tmp_path, output_taxonomy_path)

    po = game_taxonomy.get("pronoun_options", {})
    print(f"[✔] Successfully compiled full Taxonomy ({len(game_taxonomy.get('categories', {}))} Categories | self={len(po.get('self', []))} / target={len(po.get('target', []))} / ending={len(po.get('ending', []))}).")
    print("=" * 80)
    print(f"💾 Saved Game Taxonomy: {output_taxonomy_path}")
    print(f"   setting = {game_taxonomy.get('setting', 'modern')} -> แก้เป็น historical/fantasy ในไฟล์นี้ถ้าเกมเป็นยุคเก่า/แฟนตาซี (ก่อนรัน prepare-profiles)\n")


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="ATF Game-Specific Taxonomy Generator (v7.0)")
    parser.add_argument("--force", action="store_true", help="Overwrite existing taxonomy.json from universal template")
    args = parser.parse_args()
    generate_game_taxonomy(force=args.force)

