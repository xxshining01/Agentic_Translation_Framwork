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
import unicodedata
from atf.core.speaker_tag_parser import is_masked_speaker
import csv
import re
import difflib
from collections import Counter
from typing import Dict, Any, List, Set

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
from atf.core.speaker_tag_parser import detect_speaker_tag_style, load_actor_id_map, parse_speaker_tag
MANIFEST_PATH = get_manifest_path(WORKSPACE_ROOT)


from atf.core.manifest_loader import load_manifest


from atf.core.jsonio import load_json_safe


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


def count_speakers_from_scene_packets(scenes_path: str) -> Counter:
    """นับจำนวนประโยคพูดของตัวละครจาก scene_packets.json / rpgm_scenes_v5.json (กรณี Ren'Py ที่ยังไม่ถึง Stage 3g)"""
    counts = Counter()
    data = load_json_safe(scenes_path)
    if not data:
        return counts
    packets = data.get("packets", []) if isinstance(data, dict) else (data if isinstance(data, list) else [])
    for pkt in packets:
        if not isinstance(pkt, dict):
            continue
        for dlg in pkt.get("dialogues", []):
            if not isinstance(dlg, dict):
                continue
            spk = (dlg.get("speaker") or "").strip()
            if spk and spk not in ("None", "Speaker", ""):
                counts[spk] += 1
    return counts


def count_speakers_from_glossary(glossary_path: str) -> Counter:
    """Fallback: ดึงจำนวนประโยคพูดของตัวละครจาก tlas_glossary.json['Characters']"""
    counts = Counter()
    data = load_json_safe(glossary_path)
    if not isinstance(data, dict):
        return counts
    chars = data.get("Characters", {})
    if isinstance(chars, dict):
        for name, info in chars.items():
            spk = (name or "").strip()
            if not spk:
                continue
            cnt = int(info.get("dialogue_count", 0)) if isinstance(info, dict) else 0
            if cnt > 0:
                counts[spk] = cnt
    return counts


def count_packet_spread(scenes_path: str) -> Counter:
    """จำนวน Scene Packet ที่ผู้พูดแต่ละคนปรากฏ: แยกตัวละครที่กลับมาซ้ำออกจากตัวประกอบที่โผล่ฉากเดียว"""
    spread = Counter()
    data = load_json_safe(scenes_path)
    packets = data.get("packets", []) if isinstance(data, dict) else []
    for pkt in packets:
        if isinstance(pkt, dict):
            spread.update({(d.get("speaker") or "").strip() for d in pkt.get("dialogues", []) if isinstance(d, dict)})
    return spread


def load_alias_to_canonical(alias_path: str) -> Dict[str, str]:
    """alias -> canonical จาก alias_mapping.json (manual_aliases + confirmed_aliases)"""
    amap = load_json_safe(alias_path) or {}
    out: Dict[str, str] = {}
    for canon, aliases in (amap.get("manual_aliases") or {}).items():
        for a in (aliases if isinstance(aliases, list) else [aliases]):
            if str(a).strip() and str(a).strip() != canon:
                out[str(a).strip()] = canon
    for item in amap.get("confirmed_aliases") or []:
        if isinstance(item, dict) and item.get("alias") and item.get("canonical"):
            out.setdefault(item["alias"].strip(), item["canonical"].strip())
    return out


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


# a story character: has own lines to learn their voice from, others talk to/about them, and plot summaries name them
MIN_OWN_LINES, MIN_ENGAGED, MIN_SUMMARIES = 5, 10, 1
OVERRIDES_FILE = "character_overrides.json"


# "Guy A", "Girl 2", "Thug #3", "村人Ａ": a word plus a one-letter/number tag that tells same-scene extras apart
_SUFFIX_RE = re.compile(r"^(?P<base>.+?)(?:[\s_\-]+#?|#|(?<=[^\x00-\x7F]))(?P<tag>[A-Z]|\d{1,3})$")


def extra_bases(names) -> Set[str]:
    """Bases used with >= 2 different tags in this game (Guy A, Guy B ...) are numbered extras, not names.
    A lone "Agent 47" or "R2" has no siblings and is left alone."""
    tags: Dict[str, Set[str]] = {}
    for n in names:
        m = _SUFFIX_RE.match(unicodedata.normalize("NFKC", str(n)).strip())
        if m:
            tags.setdefault(m["base"].strip().casefold(), set()).add(m["tag"])
    return {b for b, t in tags.items() if len(t) >= 2}


def is_numbered_extra(name: str, bases: Set[str]) -> bool:
    m = _SUFFIX_RE.match(unicodedata.normalize("NFKC", str(name)).strip())
    return bool(m) and m["base"].strip().casefold() in bases


def load_overrides(tlas_dir: str) -> Dict[str, Set[str]]:
    """tlas/character_overrides.json: {"include": [...], "exclude": [...]} — the user's word beats every threshold."""
    try:
        with open(os.path.join(tlas_dir, OVERRIDES_FILE), encoding="utf-8") as f:
            data = json.load(f) or {}
    except (OSError, ValueError):
        data = {}
    return {k: {str(n).strip() for n in (data.get(k) or []) if str(n).strip()} for k in ("include", "exclude")}


def player_facing_voices(sig: Dict[str, Counter]) -> List[str]:
    """Voices that talk but that no character ever addresses or mentions: outside the story (author notes, tips,
    disclaimers), so their 'you' is the player."""
    if not sig:
        return []
    # not: several characters speaking at once ("A, B") or a hidden in-story character (???, Unknown)
    return sorted(n for n, c in sig["speaks"].items() if c >= MIN_OWN_LINES and not sig["engaged"].get(n)
                  and not re.search(r"[,&/]", n) and not is_masked_speaker(n))


def story_signals(ckpt_path: str, alias_to_canon: Dict[str, str]) -> Dict[str, Counter]:
    """How much the story itself involves each character, from prepare-triad's output (no AI call):
    speaks = lines triad attributes to them (masked "???" lines resolved), engaged = times others address or
    mention them, summary = scene summaries naming them. Empty when triad has not run yet."""
    try:
        with open(ckpt_path, encoding="utf-8") as f:
            ck = json.load(f) or {}
    except (OSError, ValueError):
        return {}
    canon = lambda n: alias_to_canon.get(n, n)
    sig = {k: Counter() for k in ("speaks", "engaged", "summary")}
    for t in (ck.get("resolved_triads") or {}).values():
        spk = canon(str(t.get("speaker") or "").strip())
        sig["speaks"][spk] += 1
        for key in ("listener", "third_person"):
            for p in str(t.get(key) or "").split(","):
                p = canon(p.strip())
                if p and p != spk:
                    sig["engaged"][p] += 1
    names = [n for n in set(sig["speaks"]) | set(sig["engaged"]) if any(c.isalpha() for c in n)]
    for text in (ck.get("running_summaries") or {}).values():
        text = str(text)
        for n in names:
            # ASCII names need word edges ("Kai" in "Kaito"); CJK text has no spaces, so plain containment
            if (re.search(r"(?<!\w)" + re.escape(n) + r"(?!\w)", text) if n.isascii() else n in text):
                sig["summary"][n] += 1
    return sig if sig["speaks"] else {}


def build_character_whitelist():
    manifest = load_manifest()
    data_dir = manifest.get("game_data_directory", "")
    csv_path = manifest.get("raw_pre_csv") or manifest.get("output_processed_csv", "")
    
    tlas_dir = manifest.get("output_tlas_dir") or os.path.join(WORKSPACE_ROOT, "data", "tlas")
    output_whitelist = os.path.join(tlas_dir, "character_whitelist.json")

    print("=" * 80)
    print("      ATF DYNAMIC CHARACTER WHITELIST BUILDER (v6.1 - Evidence Based)      ")
    print("=" * 80)

    # 1. อ่าน Actors.json จาก Engine
    actors_list = []
    actors_path = os.path.join(data_dir, "Actors.json") if data_dir else ""
    actors_data = load_json_safe(actors_path)
    if isinstance(actors_data, list):
        for act in actors_data:
            if isinstance(act, dict) and act.get("name") and act["name"].strip():
                actors_list.append(act["name"].strip())

    # FIX D-006: ค้นหาชื่อ Default Protagonist จาก renpy.input() และรวมเข้ากับ Actor List
    # เพื่อให้ "Alex" (หรือชื่อ Default อื่นๆ) ถูกบันทึกใน Whitelist และได้รับ Profile/Pair Rules
    from atf.renpy.pipeline import discover_renpy_input_default_names
    default_protagonist_names = discover_renpy_input_default_names(data_dir) or []
    print(f"[*] Discovered default protagonist names from renpy.input(): {default_protagonist_names}")
    for dname in default_protagonist_names:
        dname_stripped = dname.strip()
        if dname_stripped and dname_stripped not in actors_list:
            actors_list.append(dname_stripped)
            print(f"[+] Added default protagonist '{dname_stripped}' to Actors list")

    # 2. นับความถี่บทสนทนาจริง (Single Source of Truth Alignment):
    # - สำหรับ Ren'Py: อ่านจาก scene_packets.json + tlas_glossary.json (ซึ่งสกัดตรงจาก tl/<lang> + prepare-audit)
    #   เพื่อไม่ให้ไปอ่าน processed_dialogues_v3.csv เก่าที่ค้างอยู่ก่อนรัน prepare-scenes/glossary ใหม่
    # - สำหรับ RPGM: อ่านจาก raw_pre_csv -> scene_packets.json -> tlas_glossary.json
    engine = (manifest.get("engine") or "rpgm").lower()
    scenes_path = manifest.get("output_scenes_json") or os.path.join(tlas_dir, "scene_packets.json")
    glossary_path = manifest.get("output_glossary_json") or os.path.join(tlas_dir, "tlas_glossary.json")
    actor_id_map = load_actor_id_map(data_dir)

    raw_counts = Counter()
    if engine == "renpy" and scenes_path and os.path.exists(scenes_path):
        print(f"[*] [Single Source] นับความถี่ผู้พูดจาก Scene Packets: {os.path.basename(scenes_path)}")
        raw_counts = count_speakers_from_scene_packets(scenes_path)
    if not raw_counts and csv_path and os.path.exists(csv_path):
        raw_counts = count_speaker_dialogues(csv_path, actor_id_map=actor_id_map)
    if not raw_counts and scenes_path and os.path.exists(scenes_path):
        print(f"[*] CSV ยังไม่ถูกสร้างในขั้นตอนนี้ -> กำลังนับความถี่ผู้พูดจาก Scene Packets: {os.path.basename(scenes_path)}")
        raw_counts = count_speakers_from_scene_packets(scenes_path)
    if not raw_counts and glossary_path and os.path.exists(glossary_path):
        print(f"[*] กำลังนับความถี่ผู้พูดจาก Master Glossary: {os.path.basename(glossary_path)}")
        raw_counts = count_speakers_from_glossary(glossary_path)
    speaker_counts = normalize_speaker_counts(raw_counts, actors_list)

    # ผสานรายชื่อตัวละครจาก tlas_glossary.json['Characters'] ให้สอดคล้อง 100% กับ Stage 3b
    glossary_char_counts = count_speakers_from_glossary(glossary_path)
    for g_spk, g_cnt in glossary_char_counts.items():
        if g_spk not in speaker_counts:
            speaker_counts[g_spk] = g_cnt

    # รวมนามแฝงเข้าตัวจริงก่อนคัด (ชื่อเดียวกันที่สะกดต่างกันต้องไม่ถูกนับแยกจนตกเกณฑ์ หรือได้ Profile ซ้ำ)
    alias_to_canon = load_alias_to_canonical(manifest.get("output_alias_mapping_json") or os.path.join(tlas_dir, "alias_mapping.json"))
    packet_spread = count_packet_spread(scenes_path) if scenes_path and os.path.exists(scenes_path) else Counter()
    merged_alias_entries = []
    for alias, canon in alias_to_canon.items():
        if alias in speaker_counts and alias != canon:
            moved = speaker_counts.pop(alias)
            speaker_counts[canon] += moved
            packet_spread[canon] += packet_spread.pop(alias, 0)
            merged_alias_entries.append({"name": alias, "merged_into": canon, "dialogue_count": moved,
                                         "role_category": "Ambient", "analysis_target": False,
                                         "reason": f"Alias of {canon} (alias_mapping.json) — counted under {canon}"})
            print(f"[*] Merged alias '{alias}' ({moved} lines) -> '{canon}'")

    # รวม Distinct Speakers ทั้งหมด
    all_speakers = set(list(speaker_counts.keys()) + actors_list) - set(alias_to_canon)
    print(f"[*] Total Detected Distinct Characters: {len(all_speakers)}")
    print(f"[*] Pre-defined Party Actors in Actors.json: {len(actors_list)}")

    whitelist_entries = []
    ambient_entries = []

    placeholder_patterns = re.compile(
        r'^[？\?]+$|^システム$|^ナレーション$|^\*.*\*$|'
        r'^(?:none|system|narrator|protagonist|group|self|player|unknown|anonymous|stranger|masked|untagged|choice|speaker)$|'
        r'^\{[^}]+\}$|^\[[^\]]+\]$',
        re.IGNORECASE,
    )

    # เกณฑ์ Scale-Aware + Recurrence (ADR-035):
    # - Core      = Actor ที่มีบทพูด หรือมีบทพูด >= 5% ของบทพูดที่ระบุผู้พูดทั้งเกม (ตัวละครที่แบกเนื้อเรื่อง)
    # - Secondary = บทพูด >= max(5, 0.2%) และกลับมาพูดในฉากอย่างน้อย 2 ฉาก (ต้องคุมน้ำเสียงให้คงที่ข้ามฉาก)
    # - นอกนั้น Ambient: ตัวประกอบฉากเดียว/ไม่กี่ประโยค แปลตามบริบทฉากได้โดยไม่ต้องมี Profile
    total_tagged_lines = sum(c for n, c in speaker_counts.items() if not placeholder_patterns.match(n))
    core_threshold = max(15, int(total_tagged_lines * 0.05))
    named_min_threshold = max(5, int(total_tagged_lines * 0.002))
    min_packet_spread = 2 if packet_spread else 0  # ไม่มี Scene Packets ให้นับ -> ใช้จำนวนบรรทัดอย่างเดียว
    print(f"[*] Scale-Aware Thresholds (Total Tagged: {total_tagged_lines:,} lines): Core >= {core_threshold}, Secondary >= {named_min_threshold} lines in >= {min_packet_spread} scenes")

    from atf.core import pronoun_locks
    locked_speakers = set(pronoun_locks.load(tlas_dir))  # ตัวละครที่มี profile ในแพตช์ก่อน: คงไว้ให้สรรพนามตรงกับงานเดิม
    overrides = load_overrides(tlas_dir)
    sig = story_signals(os.path.join(tlas_dir, "checkpoints", "triad_resolution_checkpoint.json"), alias_to_canon)
    if sig:
        print(f"[*] Story Evidence      : prepare-triad output (Secondary = >= {MIN_OWN_LINES} own lines, "
              f">= {MIN_ENGAGED} addressed/mentioned, >= {MIN_SUMMARIES} scene summary)")
    # ตัวละครที่พูดใต้ชื่ออื่น (เช่น "???") นับบรรทัดได้ 0 แต่ triad รู้ว่าเป็นใคร
    all_speakers |= (set(overrides["include"]) | {n for n, c in (sig.get("speaks") or {}).items() if c >= MIN_OWN_LINES}) - set(alias_to_canon)
    numbered_extras = extra_bases(all_speakers)

    for spk in sorted(all_speakers, key=lambda x: speaker_counts.get(x, 0), reverse=True):
        count = speaker_counts.get(spk, 0)
        is_actor = spk in actors_list

        if placeholder_patterns.match(spk) or "," in spk:
            # สัญลักษณ์นิรนาม / บทบาท Triad (Narrator/System/Group/Protagonist) / ตัวแปร {var} / ผู้พูดควบ ไม่ใช่ชื่อตัวละครเฉพาะ
            continue

        is_structural_noise = bool(ACTION_OR_META_TAG_RE.search(spk))
        own, engaged, summ = ((sig[k].get(spk, 0) for k in ("speaks", "engaged", "summary")) if sig else (0, 0, 0))

        if spk in overrides["exclude"]:
            category = "Ambient"
            qualifies = False
            reason = f"Excluded in {OVERRIDES_FILE} | {count} lines"
        elif spk in overrides["include"]:
            category = "Secondary"
            qualifies = True
            reason = f"Included in {OVERRIDES_FILE} | {count} lines"
        elif is_actor and count > 0:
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
        elif is_numbered_extra(spk, numbered_extras):
            category = "Ambient"
            qualifies = False
            reason = f"Numbered extra (same name with several A/B/1/2 tags) | {count} lines - gender from triad is enough"
        elif sig and own >= MIN_OWN_LINES and engaged >= MIN_ENGAGED and summ >= MIN_SUMMARIES:
            # ดูว่าเรื่องเกี่ยวกับตัวละครนี้แค่ไหน ไม่ใช่สัดส่วนบทพูด: ตัวละครที่เพิ่งเริ่มมีบทก็ผ่านได้
            category = "Secondary"
            qualifies = True
            reason = f"Story character ({own} own lines, addressed/mentioned {engaged}x, in {summ} scene summaries)"
        elif not sig and count >= named_min_threshold and packet_spread.get(spk, 0) >= min_packet_spread:
            category = "Secondary"
            qualifies = True
            reason = f"Recurring character ({count} lines >= {named_min_threshold}, {packet_spread.get(spk, 0)} scenes)"
        elif spk in locked_speakers and count > 0:
            category = "Secondary"
            qualifies = True
            reason = f"Has a profile in the previous patch (pronoun lock) | {count} lines"
        else:
            category = "Ambient"
            qualifies = False
            reason = (f"Not a story character yet ({own} own lines, addressed/mentioned {engaged}x, in {summ} scene summaries; "
                      f"needs >= {MIN_OWN_LINES}/{MIN_ENGAGED}/{MIN_SUMMARIES})" if sig else
                      f"Minor appearance ({count} lines, {packet_spread.get(spk, 0)} scenes; needs >= {named_min_threshold} lines "
                      f"in >= {min_packet_spread} scenes) - Clean Passthrough rule applies")

        entry = {
            "name": spk,
            "dialogue_count": count,
            "scene_count": packet_spread.get(spk, 0),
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
            "version": "6.1",
            "description": "Evidence-Based Character Whitelist (ADR-035 Compliance)",
            "total_qualified": len(whitelist_entries),
            "total_ambient_passthrough": len(ambient_entries)
        },
        "qualified_characters": whitelist_entries,
        "ambient_passthrough_characters": ambient_entries + merged_alias_entries,
        "player_facing_voices": [n for n in player_facing_voices(sig) if n not in {e["name"] for e in whitelist_entries}],
    }

    os.makedirs(os.path.dirname(output_whitelist), exist_ok=True)
    with open(output_whitelist, "w", encoding="utf-8") as f:
        json.dump(result_data, f, ensure_ascii=False, indent=2)

    # [Invariant: Glossary >= Whitelist] หากพบตัวละครจริงใน Whitelist ที่ยังไม่มีใน tlas_glossary.json ให้เติมเข้า Glossary อัตโนมัติ
    glossary_path = manifest.get("output_glossary_json") or os.path.join(tlas_dir, "tlas_glossary.json")
    g_data = load_json_safe(glossary_path)
    if isinstance(g_data, dict):
        chars_map = g_data.setdefault("Characters", {})
        added_to_glossary = 0
        for item in whitelist_entries:
            cname = item.get("name", "").strip()
            if cname and cname not in chars_map:
                chars_map[cname] = {
                    "th": "",
                    "type": "ProperNoun",
                    "role_category": item.get("role_category", "Secondary"),
                    "analysis_target": bool(item.get("analysis_target", True)),
                    "enforce": True,
                    "dialogue_count": int(item.get("dialogue_count", 0)),
                    "aliases": [],
                    "reason": f"Synced from Whitelist ({item.get('reason', 'Dialogue Presence')})",
                }
                added_to_glossary += 1
        if added_to_glossary > 0:
            with open(glossary_path, "w", encoding="utf-8") as gf:
                json.dump(g_data, gf, ensure_ascii=False, indent=2)
            print(f"📖 [Glossary Sync] เติมตัวละครจาก Whitelist เข้าสู่ tlas_glossary.json: +{added_to_glossary} ตัว")

    print("-" * 80)
    print(f"🎉 Whitelist Compilation Completed:")
    print(f"    - Qualified for Character Profile (AI Analysis) : {len(whitelist_entries)} characters")
    print(f"    - Ambient Passthrough (Zero False Profiles)    : {len(ambient_entries)} characters")
    print(f"💾 Saved Character Whitelist: {output_whitelist}\n")
    return result_data


if __name__ == "__main__":
    build_character_whitelist()

