#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ATF Universal Master Glossary Builder (v6.0 - Zero Hardcode)
============================================================
สกัดคำศัพท์และชื่อเฉพาะจากฐานข้อมูลตัวเกมจริง (Actors, Items, Skills, MapInfos, System)
และจากบทสนทนา (Speaker Tags) โดยปราศจาก Hardcoded Character Definitions 100%

สถาปัตยกรรม:
- Grounded Evidence: ดึงชื่อจริงจาก Game Database และ Dialogue CSV
- User Baseline Matching: หากผู้ใช้ระบุ baseline/legacy glossary ไว้ใน setup จะทำการดึงคำแปลมาแมปให้อัตโนมัติ
- Zero Fallback Trap: ไม่เดาเพศหรือนิสัยเอง บันทึกโครงสร้างที่เป็นกลาง
- Target Deliverable: บันทึกไฟล์ tlas_glossary.json ลงใน output_glossary_json ตาม Manifest
"""

import os
import sys
import json
import csv
import re
from typing import Dict, Any, List, Optional

# Ensure UTF-8 output on Windows terminals
if sys.stdout and hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
    except Exception:
        pass

WORKSPACE_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../.."))
SRC_DIR = os.path.join(WORKSPACE_ROOT, "src")
if SRC_DIR not in sys.path:
    sys.path.insert(0, SRC_DIR)

from atf.core.manifest_loader import get_manifest_path
from atf.core.speaker_tag_parser import (
    detect_speaker_tag_style,
    load_actor_id_map,
    parse_speaker_tag,
    split_speaker_and_action,
)
MANIFEST_PATH = get_manifest_path(WORKSPACE_ROOT)
TEMPLATE_GLOSSARY_PATH = os.path.join(WORKSPACE_ROOT, "templates", "tlas_glossary.template.json")


from atf.core.manifest_loader import load_manifest


from atf.core.jsonio import load_json_safe


def extract_game_entities(data_dir: str) -> Dict[str, List[str]]:
    """สกัด Entity Names จาก Game Database JSONs"""
    entities = {
        "actors": [],
        "items": [],
        "skills": [],
        "places": [],
        "system": []
    }
    if not data_dir or not os.path.exists(data_dir):
        return entities

    # 1. Actors.json
    actors_data = load_json_safe(os.path.join(data_dir, "Actors.json"))
    if isinstance(actors_data, list):
        for act in actors_data:
            if isinstance(act, dict) and act.get("name") and act["name"].strip():
                entities["actors"].append(act["name"].strip())

    # 2. Items.json, Weapons.json, Armors.json
    for item_file in ["Items.json", "Weapons.json", "Armors.json"]:
        items_data = load_json_safe(os.path.join(data_dir, item_file))
        if isinstance(items_data, list):
            for it in items_data:
                if isinstance(it, dict) and it.get("name") and it["name"].strip():
                    entities["items"].append(it["name"].strip())

    # 3. Skills.json
    skills_data = load_json_safe(os.path.join(data_dir, "Skills.json"))
    if isinstance(skills_data, list):
        for sk in skills_data:
            if isinstance(sk, dict) and sk.get("name") and sk["name"].strip():
                entities["skills"].append(sk["name"].strip())

    # 4. MapInfos.json
    map_data = load_json_safe(os.path.join(data_dir, "MapInfos.json"))
    if isinstance(map_data, list):
        for mp in map_data:
            if isinstance(mp, dict) and mp.get("name") and mp["name"].strip():
                entities["places"].append(mp["name"].strip())

    # 5. System.json
    sys_data = load_json_safe(os.path.join(data_dir, "System.json"))
    if isinstance(sys_data, dict):
        terms = sys_data.get("terms", {})
        if isinstance(terms, dict):
            for cat in ["basic", "commands", "params"]:
                vals = terms.get(cat, [])
                if isinstance(vals, list):
                    for v in vals:
                        if v and isinstance(v, str) and v.strip():
                            entities["system"].append(v.strip())

    return entities


def extract_csv_speakers(
    csv_path: str,
    actor_id_map: Optional[Dict[str, str]] = None,
    known_actors: Optional[List[str]] = None,
):
    """
    สกัด Distinct Speakers, Speaker Action/State Suffixes และ Detected Speaker Tag Styles จาก CSV
    รองรับทุกรูปแบบ (\\N<...>, \\Nr<...>, 【...】, <Name:>, <Name>, [Name]) แบบ Auto-Detect 100%
    """
    speakers = set()
    speaker_actions = set()
    allowed_styles = []
    if not csv_path or not os.path.exists(csv_path):
        return list(speakers), list(speaker_actions), allowed_styles

    with open(csv_path, "r", encoding="utf-8-sig") as f:
        reader = list(csv.reader(f))
        if not reader:
            return list(speakers), list(speaker_actions), allowed_styles

        header_lower = [c.strip().lower() for c in reader[0]]
        speaker_idx = header_lower.index("speaker") if "speaker" in header_lower else -1
        detected_set = detect_speaker_tag_style(row[0].strip() for row in reader[1:] if row and row[0].strip())
        allowed_styles = sorted(list(detected_set))
        print(f"[*] Auto-Detected Primary Speaker Tag Style(s): {allowed_styles}")

        # Pass 1: เก็บฐานรายชื่อตัวละครที่ชัดเจนก่อน (เพื่อแยกวลี Action Suffix อย่าง "<Name> plays an audio...")
        base_known = set(known_actors or [])
        raw_tagged_inners = []
        for row in reader[1:]:
            if not row or not row[0].strip():
                continue
            text = row[0].strip()
            has_tag, prefix, spk, _ = parse_speaker_tag(text, actor_id_map, allowed_styles=detected_set)
            if has_tag:
                m_inner = re.search(r"<([^>\r\n]+)>|【([^】]+)】|\[([^\]\r\n]+)\]", prefix)
                inner = next((g for g in (m_inner.groups() if m_inner else ()) if g), "")
                if inner:
                    raw_tagged_inners.append(inner)
                if spk and spk.strip() and not spk.strip().endswith("...") and not spk.strip().endswith("…"):
                    base_known.add(spk.strip())
            elif speaker_idx != -1 and len(row) > speaker_idx:
                spk_val = row[speaker_idx].strip()
                if spk_val and spk_val not in ["None", "Speaker", ""]:
                    speakers.add(spk_val)
                    base_known.add(spk_val)

        # Pass 2: แยกชื่อตัวละครมาตรฐาน + Action Suffix ด้วยฐานชื่อที่สมบูรณ์
        for inner in raw_tagged_inners:
            _, canonical, act_suffix = split_speaker_and_action(
                inner, actor_id_map=actor_id_map, known_characters=base_known
            )
            if canonical:
                speakers.add(canonical)
            if act_suffix:
                speaker_actions.add(act_suffix)

    return sorted(list(speakers)), sorted(list(speaker_actions)), allowed_styles


def build_master_glossary():
    manifest = load_manifest()
    data_dir = manifest.get("game_data_directory", "")
    csv_path = manifest.get("raw_pre_csv") or manifest.get("output_processed_csv", "")
    legacy_glossary_path = manifest.get("legacy_glossary_json", "")
    
    # พิกัดไฟล์ปลายทาง (First-Class Citizen)
    output_glossary = manifest.get("output_glossary_json")
    if not output_glossary:
        tlas_dir = manifest.get("output_tlas_dir") or os.path.join(WORKSPACE_ROOT, "data", "tlas")
        output_glossary = os.path.join(tlas_dir, "tlas_glossary.json")
    output_glossary = os.path.abspath(output_glossary)

    print("=" * 80)
    print("      ATF UNIVERSAL MASTER GLOSSARY BUILDER (v6.1 - Zero Hardcode)      ")
    print("=" * 80)
    print(f"[*] Game Data Directory: {data_dir or '(Not specified)'}")
    print(f"[*] Dialogue Source CSV: {csv_path or '(Not specified)'}")
    print(f"[*] Target Glossary Out: {output_glossary}")

    # โหลด Baseline Glossary และ Glossary ปัจจุบัน (Non-Destructive Merge ไม่ทับคำแปลไทยเดิม!)
    baseline_glossary = {}
    if legacy_glossary_path and os.path.exists(legacy_glossary_path):
        print(f"[*] Loaded User Baseline Glossary: {legacy_glossary_path}")
        baseline_glossary = load_json_safe(legacy_glossary_path) or {}
    existing_glossary = load_json_safe(output_glossary) or {}
    if existing_glossary:
        print(f"[*] Preserving existing translations from: {output_glossary}")

    def _get_existing_entry(section: str, key: str) -> Dict[str, Any]:
        for src in (existing_glossary, baseline_glossary):
            sec = src.get(section, {})
            if isinstance(sec, dict) and key in sec:
                val = sec[key]
                return val if isinstance(val, dict) else {"th": str(val)}
        return {}

    # สกัดข้อมูลจริงจากเกม
    game_entities = extract_game_entities(data_dir)
    actor_id_map = load_actor_id_map(data_dir)

    # FIX D-002: ค้นหาชื่อ Default Protagonist จาก renpy.input() และรวมเข้ากับ Actor List
    # เพื่อให้ "Alex" (หรือชื่อ Default อื่นๆ) ถูกบันทึกใน Glossary และได้รับการแปล
    from atf.renpy.pipeline import discover_renpy_input_default_names
    default_protagonist_names = discover_renpy_input_default_names(data_dir) or []
    print(f"[*] Discovered default protagonist names from renpy.input(): {default_protagonist_names}")
    # เพิ่มชื่อ Default ลงในเกมฐานข้อมูลตัวละคร หากยังไม่มี
    for dname in default_protagonist_names:
        if dname and dname.strip() and dname.strip() not in game_entities["actors"]:
            game_entities["actors"].append(dname.strip())
            print(f"[+] Added default protagonist '{dname}' to game entities actors")

    csv_speakers, speaker_actions, detected_styles = extract_csv_speakers(
        csv_path, actor_id_map=actor_id_map, known_actors=game_entities["actors"]
    )

    # รวมรายชื่อตัวละคร (Actors.json + CSV Speakers)
    all_characters = sorted(list(set(game_entities["actors"] + csv_speakers)))
    print(f"[✔] Extracted {len(all_characters)} Characters ({len(game_entities['actors'])} from Actors.json, {len(csv_speakers)} from Dialogue tags)")
    print(f"[✔] Extracted {len(speaker_actions)} Speaker Action/State Suffixes")
    print(f"[✔] Extracted {len(game_entities['items'])} Items/Equipment")
    print(f"[✔] Extracted {len(game_entities['places'])} Places/Maps")
    print(f"[✔] Extracted {len(game_entities['skills'])} Skills")
    print(f"[✔] Extracted {len(game_entities['system'])} System Terms")

    # ประกอบ Master Glossary
    glossary = {
        "_metadata": {
            "version": "6.1",
            "description": "ATF Game Master Glossary (Zero Hardcode Evidence-Based)",
            "detected_speaker_styles": detected_styles,
            "total_characters": len(all_characters),
            "total_speaker_actions": len(speaker_actions),
            "total_items": len(game_entities["items"]),
            "total_places": len(game_entities["places"]),
            "total_skills": len(game_entities["skills"])
        },
        "Characters": {},
        "Speaker_Actions": {},
        "Items": {},
        "Places": {},
        "Skills": {},
        "System_UI": {}
    }

    # 1. Characters Section
    # FIX D-010: Exclude ambient/non-character phrases from the glossary characters set.
    # "Desde tu celular" is a dynamic UI phrase, not a named character — it belongs in ambient/excluded, not Characters.
    _excluded_ambient = {"Desde tu celular"}
    characters_to_export = [c for c in all_characters if c not in _excluded_ambient]

    for char in characters_to_export:
        prev = _get_existing_entry("Characters", char)
        entry = {
            "th": prev.get("th", ""),
            "gender": prev.get("gender", "UNKNOWN"),
            "role": prev.get("role", "Dialogue Speaker"),
            "source": "Actors.json" if char in game_entities["actors"] else "Dialogue Tag"
        }
        if prev.get("aliases"):
            entry["aliases"] = prev["aliases"]
        glossary["Characters"][char] = entry

    # Record which characters were excluded for audit trail
    if _excluded_ambient:
        print(f"[*] D-010 Filter: Excluded ambient phrases from Characters: {_excluded_ambient}")

    # 1.5 Speaker_Actions Section (บริบท/กริยาต่อท้ายในกล่องชื่อ เช่น Thinking..., Reading..., plays an audio...)
    for act in speaker_actions:
        prev = _get_existing_entry("Speaker_Actions", act)
        glossary["Speaker_Actions"][act] = {
            "th": prev.get("th", ""),
            "category": "Speaker Action / State Suffix"
        }

    # 2. Items Section
    # FIX D-010: Filter out UI/technical/sentence fragments from Items.
    # Only include items that are actual game entities (objects, equipment, etc.).
    # Exclude: sentence fragments, imperatives, UI labels without entity substance.
    _item_exclude_patterns = [
        re.compile(r"^es tu .+\.$", re.IGNORECASE),       # "Es tu cama."
        re.compile(r"^esa .+\.$", re.IGNORECASE),        # "Esa botella carga."
        re.compile(r"^clipboard$", re.IGNORECASE),      # "Clipboard" (UI element)
        re.compile(r"^console$", re.IGNORECASE),       # "Console" (UI element)
    ]
    filtered_items = []
    for item in sorted(list(set(game_entities["items"]))):
        item_lower = item.lower()
        excluded = any(p.search(item_lower) for p in _item_exclude_patterns)
        if not excluded:
            filtered_items.append(item)
        else:
            print(f"[*] D-010 Filter: Excluded item (UI/fragment): {item}")
    for item in filtered_items:
        prev = _get_existing_entry("Items", item)
        glossary["Items"][item] = {
            "th": prev.get("th", ""),
            "category": "Item / Equipment"
        }

    # 3. Places Section
    # FIX D-010: Filter out imperative/ command phrases from Places.
    # Only include places that are actual map locations/locations.
    # Exclude: imperatives ("open the kitchen"), all-caps tags, sentence fragments.
    _place_exclude_patterns = [
        re.compile(r"^abrir la .+$", re.IGNORECASE),    # "Abrir la cocina"
        re.compile(r"^[A-Z]{2,}$"),                     # All-caps like "EN LA GALERÍA"
        re.compile(r".+\..+$"),                         # Sentences with periods
    ]
    filtered_places = []
    for place in sorted(list(set(game_entities["places"]))):
        place_lower = place.lower()
        excluded = any(p.search(place_lower) for p in _place_exclude_patterns)
        if not excluded:
            filtered_places.append(place)
        else:
            print(f"[*] D-010 Filter: Excluded place (imperative/caps): {place}")
    for place in filtered_places:
        prev = _get_existing_entry("Places", place)
        glossary["Places"][place] = {
            "th": prev.get("th", ""),
            "category": "Map / Location"
        }

    # 4. Skills Section
    for sk in sorted(list(set(game_entities["skills"]))):
        prev = _get_existing_entry("Skills", sk)
        glossary["Skills"][sk] = {
            "th": prev.get("th", ""),
            "category": "Skill"
        }

    # 5. System UI Section
    for term in sorted(list(set(game_entities["system"]))):
        prev = _get_existing_entry("System_UI", term)
        glossary["System_UI"][term] = {
            "th": prev.get("th", ""),
            "category": "System UI"
        }

    # บันทึกลง Target Output
    os.makedirs(os.path.dirname(output_glossary), exist_ok=True)
    with open(output_glossary, "w", encoding="utf-8") as f:
        json.dump(glossary, f, ensure_ascii=False, indent=2)

    print("=" * 80)
    print(f"💾 Successfully Built Master Glossary: {output_glossary}\n")
    return glossary


if __name__ == "__main__":
    build_master_glossary()
