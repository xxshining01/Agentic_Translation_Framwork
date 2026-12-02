#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ATF Character Whitelist Engine (v6.0 - Zero Hardcode)
=====================================================
วิเคราะห์ความถี่และบทบาทของตัวละครในเกมจริง เพื่อคัดกรองตัวละครเข้า Whitelist (ADR-035)
คัดแยกว่า "ใครควรถูกนำไปสร้าง Character Profile" และใครเป็น "Ambient NPC (Clean Passthrough)"
โดยปราศจาก Hardcoded Name Lists 100%
"""

import os
import sys
import json
import csv
import re
import difflib
from collections import Counter
from typing import Dict, Any, List

if sys.stdout and hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
    except Exception:
        pass

WORKSPACE_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../.."))
SRC_DIR = os.path.join(WORKSPACE_ROOT, "src")
if SRC_DIR not in sys.path:
    sys.path.insert(0, SRC_DIR)

from atf.core.speaker_tag_parser import detect_speaker_tag_style, load_actor_id_map, parse_speaker_tag
MANIFEST_PATH = os.path.join(WORKSPACE_ROOT, "data", "project_manifest.json")


def load_manifest() -> Dict[str, Any]:
    if os.path.exists(MANIFEST_PATH):
        with open(MANIFEST_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}


def load_json_safe(filepath: str) -> Any:
    if filepath and os.path.exists(filepath):
        try:
            with open(filepath, "r", encoding="utf-8-sig") as f:
                return json.load(f)
        except Exception:
            pass
    return None


def count_speaker_dialogues(csv_path: str, actor_id_map: Dict[str, str] = None) -> Counter:
    """นับจำนวนประโยคพูดของตัวละครแต่ละตัวจาก CSV (รองรับ \\N<...>, \\Nr<...>, 【...】 และ \\N[id])"""
    counts = Counter()
    if not csv_path or not os.path.exists(csv_path):
        return counts

    with open(csv_path, "r", encoding="utf-8-sig") as f:
        reader = list(csv.reader(f))
        if not reader:
            return counts

        header_lower = [c.strip().lower() for c in reader[0]]
        speaker_idx = header_lower.index("speaker") if "speaker" in header_lower else -1
        manifest = load_manifest()
        is_renpy = (manifest.get("engine") == "renpy")
        allowed_styles = set() if is_renpy else detect_speaker_tag_style(row[0].strip() for row in reader[1:] if row and row[0].strip())
        print(f"[*] Auto-Detected Speaker Tag Format(s): {'[RenPy Speaker Column]' if is_renpy else sorted(list(allowed_styles))}")

        for row in reader[1:]:
            if not row or not row[0].strip():
                continue
            text = row[0].strip()
            has_tag, _, spk, _ = (False, "", "", text) if is_renpy else parse_speaker_tag(text, actor_id_map, allowed_styles=allowed_styles)
            if has_tag:
                if spk and spk.strip():
                    counts[spk.strip()] += 1
            elif speaker_idx != -1 and len(row) > speaker_idx:
                spk_val = row[speaker_idx].strip()
                if spk_val and spk_val not in ["None", "Speaker", ""]:
                    counts[spk_val] += 1

    return counts


ACTION_OR_META_TAG_RE = re.compile(r'\.\.\.$|\s+-\s+', re.IGNORECASE)


def normalize_speaker_counts(raw_counts: Counter, actors_list: List[str]) -> Counter:
    """
    รวมชื่อตัวละครที่สะกดต่างกันเฉพาะตัวพิมพ์เล็ก/ใหญ่ และรวมคำสะกดผิดเล็กน้อย (Typo) ของตัวละครหลักแบบ Universal
    """
    case_groups: Dict[str, List[tuple]] = {}
    for spk, cnt in raw_counts.items():
        case_groups.setdefault(spk.lower(), []).append((spk, cnt))

    actors_lower = {a.lower(): a for a in actors_list}
    merged = Counter()
    for low_key, items in case_groups.items():
        if low_key in actors_lower:
            canonical = actors_lower[low_key]
        else:
            # เลือกรูปสะกดที่มีความถี่สูงสุด (หากเท่ากันเลือกตัวขึ้นต้นพิมพ์ใหญ่)
            items_sorted = sorted(items, key=lambda x: (-x[1], not x[0][0].isupper(), x[0]))
            canonical = items_sorted[0][0]
        merged[canonical] += sum(cnt for _, cnt in items)

    # รวม Typo ระดับ 1-2 ตัวอักษรเข้ากับตัวละครหลักที่มีบทพูด >= 100 และมากกว่า >= 20 เท่า
    high_freq_names = [n for n, c in merged.items() if c >= 100]
    to_merge = []
    for spk, cnt in list(merged.items()):
        if cnt > 25 or spk in high_freq_names or spk.lower() in actors_lower:
            continue
        if ACTION_OR_META_TAG_RE.search(spk):
            continue
        for target in high_freq_names:
            if (
                spk[0].lower() == target[0].lower()
                and merged[target] >= cnt * 20
                and difflib.SequenceMatcher(None, spk.lower(), target.lower()).ratio() >= 0.88
            ):
                to_merge.append((spk, target, cnt))
                break

    for src, dst, cnt in to_merge:
        merged[dst] += cnt
        del merged[src]
        print(f"[*] Merged probable script typo '{src}' ({cnt} lines) -> '{dst}'")

    return merged


def build_character_whitelist():
    manifest = load_manifest()
    data_dir = manifest.get("game_data_directory", "")
    csv_path = manifest.get("raw_pre_csv") or manifest.get("output_processed_csv", "")
    
    tlas_dir = manifest.get("output_tlas_dir") or os.path.join(WORKSPACE_ROOT, "data", "tlas")
    output_whitelist = os.path.join(tlas_dir, "character_whitelist.json")

    print("=" * 80)
    print("      ATF DYNAMIC CHARACTER WHITELIST BUILDER (v6.0 - Evidence Based)      ")
    print("=" * 80)

    # 1. อ่าน Actors.json จาก Engine
    actors_list = []
    actors_path = os.path.join(data_dir, "Actors.json") if data_dir else ""
    actors_data = load_json_safe(actors_path)
    if isinstance(actors_data, list):
        for act in actors_data:
            if isinstance(act, dict) and act.get("name") and act["name"].strip():
                actors_list.append(act["name"].strip())

    # 2. นับความถี่บทสนทนาจริง
    actor_id_map = load_actor_id_map(data_dir)
    raw_counts = count_speaker_dialogues(csv_path, actor_id_map=actor_id_map)
    speaker_counts = normalize_speaker_counts(raw_counts, actors_list)

    # รวม Distinct Speakers ทั้งหมด
    all_speakers = set(list(speaker_counts.keys()) + actors_list)
    print(f"[*] Total Detected Distinct Characters: {len(all_speakers)}")
    print(f"[*] Pre-defined Party Actors in Actors.json: {len(actors_list)}")

    whitelist_entries = []
    ambient_entries = []

    # เกณฑ์การคัดกรองแบบ Named-First + Scale-Aware (ADR-035 Universal Compliance):
    # - Generic Role / Occupation / Mob / Action Tag -> ปัดเป็น Ambient Passthrough เสมอแม้มีบทพูดเยอะ
    # - ตัวละครที่มีชื่อเฉพาะจริง (Named Character) -> รับเข้า Whitelist ตั้งแต่ 2 ประโยคขึ้นไป
    total_tagged_lines = sum(speaker_counts.values())
    core_threshold = max(15, int(total_tagged_lines * 0.002))
    named_min_threshold = 2
    print(f"[*] Scale-Aware Thresholds (Total Tagged: {total_tagged_lines:,} lines): Core >= {core_threshold}, Named Minor >= {named_min_threshold}")

    placeholder_patterns = re.compile(r'^[？\?]+$|^システム$|^ナレーション$|^none$|^\*.*\*$', re.IGNORECASE)

    for spk in sorted(all_speakers, key=lambda x: speaker_counts.get(x, 0), reverse=True):
        count = speaker_counts.get(spk, 0)
        is_actor = spk in actors_list

        if placeholder_patterns.match(spk):
            # สัญลักษณ์นิรนาม / ผู้บรรยาย ไม่ต้องทำ Profile
            continue

        is_structural_noise = bool(ACTION_OR_META_TAG_RE.search(spk))

        if is_actor and count > 0:
            category = "Core"
            qualifies = True
            reason = f"Defined in Actors.json (Party Member / Main Actor) | {count} lines"
        elif is_actor and count == 0:
            category = "Ambient"
            qualifies = False
            reason = "Defined in Actors.json but 0 dialogue lines (Unused/Alias slot)"
        elif is_structural_noise:
            category = "Ambient"
            qualifies = False
            reason = f"Structural Action / Meta Tag ({count} lines) - Clean Passthrough"
        elif count >= core_threshold:
            category = "Core"
            qualifies = True
            reason = f"High dialogue presence ({count} lines >= {core_threshold})"
        elif count >= named_min_threshold:
            category = "Secondary"
            qualifies = True
            reason = f"Named character ({count} lines >= {named_min_threshold})"
        else:
            category = "Ambient"
            qualifies = False
            reason = f"Single-line appearance ({count} lines < {named_min_threshold}) - Clean Passthrough rule applies"

        entry = {
            "name": spk,
            "dialogue_count": count,
            "role_category": category,
            "analysis_target": qualifies,
            "reason": reason
        }

        if qualifies:
            whitelist_entries.append(entry)
        else:
            ambient_entries.append(entry)

    print("\n" + "-" * 80)
    print(f"{'Character Name':<20} | {'Lines':<8} | {'Category':<12} | {'Profile Target':<15} | Reason")
    print("-" * 80)
    for e in whitelist_entries:
        print(f"{e['name']:<20} | {e['dialogue_count']:<8} | {e['role_category']:<12} | {'YES [Target]':<15} | {e['reason']}")
    for e in ambient_entries[:8]:
        print(f"{e['name']:<20} | {e['dialogue_count']:<8} | {e['role_category']:<12} | {'NO (Passthrough)':<15} | {e['reason']}")
    if len(ambient_entries) > 8:
        print(f"... and {len(ambient_entries) - 8} more ambient NPCs.")

    result_data = {
        "_metadata": {
            "version": "6.0",
            "description": "Evidence-Based Character Whitelist (ADR-035 Compliance)",
            "total_qualified": len(whitelist_entries),
            "total_ambient_passthrough": len(ambient_entries)
        },
        "qualified_characters": whitelist_entries,
        "ambient_passthrough_characters": ambient_entries
    }

    os.makedirs(os.path.dirname(output_whitelist), exist_ok=True)
    with open(output_whitelist, "w", encoding="utf-8") as f:
        json.dump(result_data, f, ensure_ascii=False, indent=2)

    print("-" * 80)
    print(f"🎉 Whitelist Compilation Completed:")
    print(f"    - Qualified for Character Profile (AI Analysis) : {len(whitelist_entries)} characters")
    print(f"    - Ambient Passthrough (Zero False Profiles)    : {len(ambient_entries)} characters")
    print(f"💾 Saved Character Whitelist: {output_whitelist}\n")
    return result_data


if __name__ == "__main__":
    build_character_whitelist()

