#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ATF Scene-Based Character Profile & Relational Synthesizer (v6.4 - Pure Universal Paradigm)
===========================================================================================
สกัดและวิเคราะห์ Character Profiles & Pairwise Relationships ของตัวละคร Whitelist
โดยส่งบทสนทนาจริงจากทุกฉาก (Exhaustive Scene-Based Batches) ไปให้ LLM (ChatGPT Web Bridge พอร์ต 8765)
เพื่อวิเคราะห์อัตลักษณ์ (Identity), บุคลิกภาพ (Personality), และความสัมพันธ์ (Relationships)
พร้อมระบบ Deterministic Python Pronoun Engine ที่ขับเคลื่อนด้วยข้อมูล Taxonomy บนดิสก์ 100%

สถาปัตยกรรมหลัก (Zero Hardcode & Universal Paradigm Compliant):
1. Zero Hardcode Invariant: ปราศจากพจนานุกรมชื่อตัวละคร หรือการฮาร์ดโค้ดเพศ/วัย/ID ในซอร์สโค้ด 100%
2. Data-Driven ID Generation: สร้าง character_id แบบไดนามิกผ่านแฮชสากลและ slug (รองรับทุกภาษา/ทุกเอนจิน)
3. Evidence-Based Demographics: อัตลักษณ์ (เพศ/วัย) สกัดจากผลวิเคราะห์บทสนทนาจริงของ LLM ร่วมกับฐานข้อมูลเกม (tlas_glossary.json บนดิสก์)
4. Neutral Fallback When Uncertain: หากไม่มีหลักฐานยืนยันเพศ จะคงค่า UNKNOWN และใช้สรรพนามกลางที่ปลอดภัย
5. Taxonomy-Driven Pronoun Resolution: คำนวณสรรพนาม (self, target, third_person, ending) จาก metadata และ taxonomy.json ไร้การเช็คชื่อตัวละคร
6. Per-Batch State Persistence: บันทึก Checkpoint และ Log ทันทีทุก Batch พร้อมเซฟ Profile ลงดิสก์แบบเรียลไทม์
7. Periodic New Chat & Dead Room Escape: ขึ้นแชตใหม่ทุกๆ 8-10 Batch และ Force Navigation เมื่อเกิดข้อผิดพลาด
"""

import os
import sys
import json
import html
import time
import urllib.request
import urllib.error
import hashlib
import re
import statistics
from collections import Counter
from typing import Dict, Any, List, Set, Tuple, Optional

_SRC_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if _SRC_DIR not in sys.path:
    sys.path.insert(0, _SRC_DIR)

from atf.tools.watchdog_telemetry import (
    EXIT_CODE_API_BRIDGE_ERROR,
    EXIT_CODE_SYSTEM_CRASH,
    classify_exception,
    format_exception_detail,
    report_bridge_response,
    report_command_finish,
    report_progress,
)

if sys.stdout and hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
    except Exception:
        pass

WORKSPACE_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../.."))
SRC_DIR = os.path.join(WORKSPACE_ROOT, "src")
if SRC_DIR not in sys.path:
    sys.path.insert(0, SRC_DIR)

from atf.core.taxonomy_pronoun_engine import (
    PERSONALITY_TAGS,
    RELATION_ROLES,
    cast_observations_to_scene_data,
    format_relationship_criteria,
    legacy_vector,
    load_project_taxonomy,
    observation_to_vector,
    resolve_from_vector,
    resolve_pair_from_observations,
)
from atf.core.speaker_tag_parser import load_actor_id_map

from atf.core.manifest_loader import get_manifest_path
MANIFEST_PATH = get_manifest_path(WORKSPACE_ROOT)
BRIDGE_URL = "http://127.0.0.1:8765"


def generate_universal_character_id(name: str) -> str:
    """
    สร้าง Canonical Character ID แบบไดนามิก 100% ไร้การ Hardcode ชื่อใดๆ
    รองรับทั้งชื่อภาษาอังกฤษ (ASCII slug) และชื่อภาษาญี่ปุ่น/จีน/สากล (Deterministic SHA256 Hash)
    """
    latin_slug = re.sub(r'[^A-Za-z0-9]', '', name).upper()
    if len(latin_slug) >= 2:
        return f"CHAR_{latin_slug}"
    # สำหรับชื่อที่ไม่ใช่ตัวอักษรละติน ให้สร้าง Hex Hash 8 หลักที่คงที่และไม่ซ้ำซ้อน
    name_hash = hashlib.sha256(name.encode("utf-8")).hexdigest()[:8].upper()
    return f"CHAR_{name_hash}"


from atf.core.manifest_loader import load_manifest


from atf.core.jsonio import atomic_write_json, load_json_safe


from atf.core.bridge_client import call_chatgpt_api, check_bridge_status, trigger_new_chat, wait_for_bridge_ready











def _sanitize_llm_json_text(text: str) -> str:
    """ทำความสะอาดข้อความดิบจาก ChatGPT Web UI (HTML entities, backslash line breaks, markdown fences, smart quotes)"""
    s = html.unescape(text or "").strip()
    # ลบ backslash ท้ายบรรทัดที่เกิดจาก Markdown hard line break (เช่น "{\\n")
    s = re.sub(r"\\\r?\n", "\n", s)
    s = re.sub(r"^```(?:json)?\s*", "", s, flags=re.MULTILINE)
    s = re.sub(r"\s*```$", "", s, flags=re.MULTILINE)
    s = s.replace("\u201c", '"').replace("\u201d", '"').replace("\u2018", "'").replace("\u2019", "'")
    s = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", s)
    return s


def _normalize_scene_json_root(obj: Dict[str, Any]) -> Dict[str, Any]:
    """รองรับทั้งกรณีที่มีคีย์ 'characters' ครอบอยู่ และกรณีที่ LLM ส่ง map ของตัวละครมาตรงๆ"""
    if "characters" in obj and isinstance(obj["characters"], dict):
        return obj
    # หากทุก value เป็น dict ที่มี identity / relationships / personality_tags -> ครอบด้วย {"characters": obj}
    if obj and all(
        isinstance(v, dict) and any(k in v for k in ("identity", "relationships", "personality_tags"))
        for v in obj.values()
    ):
        return {"characters": obj}
    return obj


def extract_json_object(text: str) -> Dict[str, Any]:
    """
    สกัดและซ่อมแซม JSON object จากข้อความตอบกลับของ LLM อย่างทนทาน 100% (Multi-Stage Adaptive JSON Repair):
    - Stage 0: Unescape HTML entities (เช่น &#x20;), ลบ backslash ท้ายบรรทัด, ลบ markdown fences
    - Stage 1: สแกนด้วย json.JSONDecoder().raw_decode() ทีละ '{' เพื่อแก้ปัญหา Extra data (มีหลาย JSON หรือมีข้อความแทรกก่อน/หลัง)
              แล้วเลือกก้อนที่มีคีย์ "characters" ที่สมบูรณ์และใหญ่ที่สุด
    - Stage 2: ซ่อม trailing commas และปิดวงเล็บที่ขาดท้ายกรณีคำตอบถูกตัดกลางคัน
    """
    cleaned = _sanitize_llm_json_text(text)
    if "{" not in cleaned:
        raise ValueError("No JSON object opening brace '{' found in LLM response.")

    repaired_commas = re.sub(r",\s*([}\]])", r"\1", cleaned)
    decoder = json.JSONDecoder(strict=False)

    # Stage 1: Scan all valid JSON objects via raw_decode (immune to Extra data before/after JSON!)
    found_dicts: List[Dict[str, Any]] = []
    for source_str in (cleaned, repaired_commas):
        pos = 0
        length = len(source_str)
        while pos < length:
            brace_idx = source_str.find("{", pos)
            if brace_idx == -1:
                break
            try:
                obj, end_idx = decoder.raw_decode(source_str, brace_idx)
                if isinstance(obj, dict):
                    norm_obj = _normalize_scene_json_root(obj)
                    found_dicts.append(norm_obj)
                    pos = end_idx
                    continue
            except Exception:
                pass
            pos = brace_idx + 1
        if any("characters" in d and isinstance(d["characters"], dict) for d in found_dicts):
            break

    char_dicts = [d for d in found_dicts if "characters" in d and isinstance(d["characters"], dict)]
    if char_dicts:
        # เลือกก้อนที่มีจำนวนตัวละครและข้อมูลครบถ้วนที่สุด
        return max(char_dicts, key=lambda d: (len(d["characters"]), len(json.dumps(d, ensure_ascii=False))))

    if found_dicts:
        return max(found_dicts, key=lambda d: len(json.dumps(d, ensure_ascii=False)))

    # Stage 2: Close truncated JSON object/array brackets cleanly (anchor near "characters" if present)
    anchor_char = repaired_commas.find('"characters"')
    if anchor_char != -1:
        start_idx = repaired_commas.rfind("{", 0, anchor_char)
        if start_idx == -1:
            start_idx = repaired_commas.find("{")
    else:
        start_idx = repaired_commas.find("{")

    repaired = repaired_commas[start_idx:]
    stack = []
    in_str = False
    esc = False
    for ch in repaired:
        if esc:
            esc = False
            continue
        if ch == "\\" and in_str:
            esc = True
            continue
        if ch == '"':
            in_str = not in_str
            continue
        if not in_str:
            if ch in "{[":
                stack.append("}" if ch == "{" else "]")
            elif ch in "}]" and stack and stack[-1] == ch:
                stack.pop()
    if in_str:
        repaired += '"'
    repaired = re.sub(r",\s*$", "", repaired.rstrip())
    repaired += "".join(reversed(stack))
    repaired = re.sub(r",\s*([}\]])", r"\1", repaired)
    parsed = json.loads(repaired, strict=False)
    if not isinstance(parsed, dict):
        raise ValueError(f"Parsed JSON root is {type(parsed).__name__}, expected dict.")
    return _normalize_scene_json_root(parsed)


def load_active_whitelist_targets(whitelist_data: Dict[str, Any]) -> Tuple[Set[str], Dict[str, List[str]], Dict[str, str], int]:
    """
    โหลดรายชื่อตัวละครเป้าหมายที่ผ่านการคัดกรองจริงจาก character_whitelist.json (Universal Data-Driven):
    - เคารพฟิลด์ analysis_target (ต้องเป็น True) และ role_category (ต้องไม่ใช่ Ambient) อย่างเคร่งครัด
    - รองรับฟิลด์เสริมบนดิสก์: "aliases": [...] และ "merged_into": "<Canonical>" หากผู้ใช้กำหนดเองใน Whitelist
    Returns: (active_names, inline_aliases_by_canon, inline_merged_into, excluded_ambient_count)
    """
    active_names: Set[str] = set()
    inline_aliases: Dict[str, List[str]] = {}
    inline_merged_into: Dict[str, str] = {}
    excluded_count = 0

    if not isinstance(whitelist_data, dict):
        return active_names, inline_aliases, inline_merged_into, excluded_count

    for bucket_key in ("qualified_characters", "ambient_passthrough_characters"):
        entries = whitelist_data.get(bucket_key, [])
        if not isinstance(entries, list):
            continue
        for entry in entries:
            if not isinstance(entry, dict):
                continue
            name = str(entry.get("name", "")).strip()
            if not name:
                continue

            # รองรับ manual merge ใน whitelist เช่น {"name": "AliasTag", "merged_into": "CanonicalName"}
            merged_into = str(entry.get("merged_into", "")).strip()
            if merged_into and merged_into.lower() != name.lower():
                inline_merged_into[name] = merged_into

            raw_aliases = entry.get("aliases", [])
            if isinstance(raw_aliases, list):
                cleaned_a = [str(a).strip() for a in raw_aliases if isinstance(a, str) and str(a).strip() and str(a).strip().lower() != name.lower()]
                if cleaned_a:
                    inline_aliases.setdefault(name, []).extend(cleaned_a)

            role_cat = str(entry.get("role_category", "")).strip().lower()
            is_target = entry.get("analysis_target")
            # ค่า default: qualified_characters -> True, ambient_passthrough_characters -> False
            if is_target is None:
                is_target = (bucket_key == "qualified_characters") and (role_cat != "ambient")

            if bool(is_target) and role_cat != "ambient" and not merged_into:
                active_names.add(name)
            elif bucket_key == "qualified_characters":
                excluded_count += 1

    return active_names, inline_aliases, inline_merged_into, excluded_count


def build_canonical_alias_graph(
    active_whitelist: Set[str],
    inline_aliases: Dict[str, List[str]] = None,
    inline_merged_into: Dict[str, str] = None,
    alias_mapping_data: Dict[str, Any] = None,
    glossary_data: Dict[str, Any] = None,
) -> Tuple[Set[str], Dict[str, str], Dict[str, Dict[str, List[str]]], List[Tuple[str, str]]]:
    """
    สร้างกราฟการยุบรวมชื่อตัวละคร (Universal Transitive Alias Consolidation Graph - Zero Hardcode):
    1. รวบรวม Alias จาก 3 แหล่งข้อมูลจริงบนดิสก์: character_whitelist.json, alias_mapping.json, tlas_glossary.json
    2. ทำ Transitive Folding (เช่น Elongated -> Nickname -> Canonical) แบบป้องกันวงรอบ (Cycle-Safe)
    3. ยุบตัวละครใน active_whitelist ที่เป็น Alias ของตัวละครหลักอีกตัวให้รวมเป็นหนึ่งเดียวโดยอัตโนมัติ

    Returns:
      - canonical_whitelist: ชุดตัวละครหลักสุทธิหลังยุบ Alias ซ้ำซ้อน
      - alias_lower_to_canonical: map lowercase(alias/canonical) -> Canonical Name
      - canonical_alias_details: {Canonical: {"identity": [...], "elongated": [...], "all": [...]}}
      - folded_active_pairs: รายการ (alias_tag, canonical_name) ที่ถูกยุบรวมออกจาก active_whitelist
    """
    inline_aliases = inline_aliases or {}
    inline_merged_into = inline_merged_into or {}
    alias_mapping_data = alias_mapping_data or {}
    glossary_data = glossary_data or {}

    active_by_low = {n.lower(): n for n in active_whitelist}
    # parent_map[low_alias] = (canon_display_name, alias_display_name, alias_type)
    raw_edges: Dict[str, Tuple[str, str, str]] = {}

    def _register_edge(alias_name: str, canon_name: str, a_type: str):
        a_clean = str(alias_name or "").strip()
        c_clean = str(canon_name or "").strip()
        if not a_clean or not c_clean or a_clean.lower() == c_clean.lower():
            return
        # ให้สิทธิ์ manual/explicit สูงกว่า elongated และถ้าปลายทางอยู่ใน active_whitelist ให้ยึดรูปสะกดของ whitelist
        c_norm = active_by_low.get(c_clean.lower(), c_clean)
        low_a = a_clean.lower()
        prev = raw_edges.get(low_a)
        priority = {"merged_speaker": 5, "manual_alias": 4, "nickname": 3, "full_name": 3, "typo": 3, "speaker_tag": 4, "alias": 2, "elongated": 1}
        if prev is None or priority.get(a_type, 2) >= priority.get(prev[2], 2):
            raw_edges[low_a] = (c_norm, a_clean, a_type)

    # Layer 1: tlas_glossary.json (Characters[*].aliases)
    chars_gl = glossary_data.get("Characters", {}) if isinstance(glossary_data, dict) else {}
    if isinstance(chars_gl, dict):
        for c_name, c_info in chars_gl.items():
            if not isinstance(c_info, dict):
                continue
            for al in c_info.get("aliases", []):
                if isinstance(al, dict) and al.get("name"):
                    _register_edge(al["name"], c_name, str(al.get("type", "alias")).lower())
                elif isinstance(al, str) and al.strip():
                    _register_edge(al, c_name, "alias")

    # Layer 2: alias_mapping.json (confirmed_aliases + top-level manual_aliases)
    if isinstance(alias_mapping_data, dict):
        for item in alias_mapping_data.get("confirmed_aliases", []):
            if isinstance(item, dict) and item.get("canonical") and item.get("alias"):
                a_type = str(item.get("type", "alias")).strip().lower()
                if a_type != "reject":
                    _register_edge(item["alias"], item["canonical"], a_type)

        manual_map = alias_mapping_data.get("manual_aliases", {})
        if isinstance(manual_map, dict):
            for c_name, a_entries in manual_map.items():
                if not isinstance(c_name, str) or c_name.startswith("_") or not isinstance(a_entries, list):
                    continue
                for a_ent in a_entries:
                    if isinstance(a_ent, str) and a_ent.strip():
                        _register_edge(a_ent.strip(), c_name.strip(), "manual_alias")
                    elif isinstance(a_ent, dict) and a_ent.get("alias"):
                        a_t = str(a_ent.get("type", "manual_alias")).strip().lower()
                        _register_edge(str(a_ent["alias"]).strip(), c_name.strip(), a_t or "manual_alias")

    # Layer 3: character_whitelist.json inline aliases & merged_into (Highest priority - User curated)
    for c_name, a_list in inline_aliases.items():
        for a_name in a_list:
            _register_edge(a_name, c_name, "manual_alias")
    for src_name, dst_name in inline_merged_into.items():
        _register_edge(src_name, dst_name, "merged_speaker")

    def _resolve_root(name_low: str) -> str:
        cur = name_low
        visited = set()
        while cur in raw_edges and cur not in visited:
            visited.add(cur)
            nxt = raw_edges[cur][0].lower()
            if nxt in visited:
                break
            cur = nxt
        return cur

    # ตรวจสอบว่ามีตัวละครใดใน active_whitelist ที่ยุบรวมเข้ากับตัวละครหลักอีกตัวใน active_whitelist หรือไม่
    folded_active_pairs: List[Tuple[str, str]] = []
    canonical_whitelist: Set[str] = set()
    for name in sorted(active_whitelist):
        root_low = _resolve_root(name.lower())
        if root_low != name.lower() and root_low in active_by_low:
            folded_active_pairs.append((name, active_by_low[root_low]))
        else:
            canonical_whitelist.add(name)

    canon_by_low = {n.lower(): n for n in canonical_whitelist}
    alias_lower_to_canonical: Dict[str, str] = {n.lower(): n for n in canonical_whitelist}
    canonical_alias_details: Dict[str, Dict[str, List[str]]] = {
        n: {"identity": [], "elongated": [], "all": []} for n in canonical_whitelist
    }
    seen_per_canon: Dict[str, Set[str]] = {n: {n.lower()} for n in canonical_whitelist}

    for low_a, (_, orig_alias, a_type) in sorted(raw_edges.items(), key=lambda x: x[1][1].lower()):
        root_low = _resolve_root(low_a)
        if root_low not in canon_by_low:
            continue
        canon_name = canon_by_low[root_low]
        alias_lower_to_canonical[low_a] = canon_name
        if low_a not in seen_per_canon[canon_name]:
            seen_per_canon[canon_name].add(low_a)
            canonical_alias_details[canon_name]["all"].append(orig_alias)
            if a_type == "elongated":
                canonical_alias_details[canon_name]["elongated"].append(orig_alias)
            else:
                canonical_alias_details[canon_name]["identity"].append(orig_alias)

    return canonical_whitelist, alias_lower_to_canonical, canonical_alias_details, folded_active_pairs


_ACTOR_VAR_RE = re.compile(r"\\[Nn]\[(\d+)\]")


def attach_engine_actor_variables(
    manifest: Dict[str, Any],
    scenes_data: Dict[str, Any],
    whitelist_names: Set[str],
    alias_lower_to_canonical: Dict[str, str],
    canonical_alias_details: Dict[str, Dict[str, List[str]]],
) -> Dict[str, str]:
    """
    โหลดแมปตัวแปรชื่อตัวละครของเอนจิน (เช่น \\N[1], \\N[2] จาก Actors.json / registered_database_actors)
    แล้วผูกเข้ากับ Canonical Character Name แบบ Data-Driven 100% (Zero Hardcode)
    """
    raw_actor_map: Dict[str, str] = {}
    if isinstance(scenes_data, dict):
        reg = scenes_data.get("registered_database_actors", {})
        if isinstance(reg, dict):
            for aid, aname in reg.items():
                if str(aid).strip() and str(aname or "").strip():
                    raw_actor_map[str(aid).strip()] = str(aname).strip()

    game_data_dir = manifest.get("game_data_directory", "") if isinstance(manifest, dict) else ""
    if game_data_dir:
        disk_actors = load_actor_id_map(game_data_dir)
        for aid, aname in disk_actors.items():
            if str(aid).strip() and str(aname or "").strip():
                raw_actor_map[str(aid).strip()] = str(aname).strip()

    actor_id_to_canonical: Dict[str, str] = {}
    for aid, aname in sorted(raw_actor_map.items(), key=lambda x: int(x[0]) if x[0].isdigit() else 999999):
        canon = alias_lower_to_canonical.get(aname.lower(), aname)
        actor_id_to_canonical[aid] = canon
        var_tag = f"\\N[{aid}]"
        if canon in whitelist_names:
            alias_lower_to_canonical[var_tag.lower()] = canon
            entry = canonical_alias_details.setdefault(canon, {"identity": [], "elongated": [], "engine_vars": [], "all": []})
            evars = entry.setdefault("engine_vars", [])
            if var_tag not in evars:
                evars.append(var_tag)

    return actor_id_to_canonical


def expand_inline_actor_vars(
    text: str,
    actor_id_to_canonical: Dict[str, str],
    whitelist_names: Set[str],
    row_chars_out: Set[str],
) -> str:
    """แปลงตัวแปรชื่อตัวละครในบทสนทนา (เช่น \\N[1], \\N[2]) เป็นชื่อจริงเพื่อให้ LLM อ่านบริบทได้แม่นยำ 100%"""
    if not text or not actor_id_to_canonical or "\\" not in text:
        return text

    def _repl(m: re.Match) -> str:
        aid = m.group(1)
        canon = actor_id_to_canonical.get(aid)
        if not canon:
            return m.group(0)
        if canon in whitelist_names:
            row_chars_out.add(canon)
        return canon

    return _ACTOR_VAR_RE.sub(_repl, text)


def resolve_entity_token(raw_val: str, alias_lower_to_canonical: Dict[str, str]) -> Tuple[str, str]:
    """แปลงชื่อ/แท็กตัวละครเดียวให้เป็น Canonical Name พร้อมคืนป้ายต้นฉบับหากถูกยุบรวม"""
    clean = (raw_val or "").strip()
    if not clean:
        return "", ""
    canon = alias_lower_to_canonical.get(clean.lower())
    if canon and canon != clean:
        return canon, clean
    return canon or clean, ""


def build_exhaustive_scene_batches(
    scene_packets: List[Dict[str, Any]],
    whitelist_names: Set[str],
    triad_map: Dict[str, Any] = None,
    alias_lower_to_canonical: Dict[str, str] = None,
    actor_id_to_canonical: Dict[str, str] = None,
    max_lines_per_batch: int = 300,
    overlap: int = 15,
) -> List[Dict[str, Any]]:
    """
    สกัดชุดบทสนทนารายซีนแบบเต็ม 100% (Zero Truncation Guarantee + Triad-Enriched + Alias Consolidated + Actor-Var Expanded + Smart Same-Map Packing):
    - แปลงตัวแปรชื่อตัวละคร (เช่น \\N[1], \\N[2]) ในบทสนทนาเป็นชื่อจริงเพื่อให้ LLM อ่านบริบทและความสัมพันธ์ครบ 100%
    - ยุบรวม Alias/Typo Speaker Tags เข้าสู่ Canonical Character Name ในทุกช่อง Triad (Speaker, Listener, 3rd)
    - ผสานข้อมูล Triad ([Row X][Speaker -> Listener | 3rd: ThirdPerson]) ลงในทุกบรรทัดของซีนเมื่อมี triad_map
    - ซีนยาวแบ่งด้วย Sliding Window (overlap 15 บรรทัด) ไม่ตัดบรรทัดใดทิ้ง
    - ซีนสั้นใน Map เดียวกันแพ็กรวมลง Batch เดียวโดยคั่นหัวข้อ === SCENE: ... === ชัดเจนเพื่อประหยัดรอบ Bridge
    """
    triad_map = triad_map or {}
    alias_lower_to_canonical = alias_lower_to_canonical or {n.lower(): n for n in whitelist_names}
    actor_id_to_canonical = actor_id_to_canonical or {}
    single_scene_units: List[Dict[str, Any]] = []

    def _canonicalize_field(field_str: str, row_chars_out: Set[str]) -> str:
        parts = [p.strip() for p in (field_str or "").split(",") if p.strip()]
        if not parts:
            return field_str
        resolved_parts: List[str] = []
        seen_parts: Set[str] = set()
        for p in parts:
            canon, orig_tag = resolve_entity_token(p, alias_lower_to_canonical)
            if canon in whitelist_names:
                row_chars_out.add(canon)
            display = f"{canon} (tag: {orig_tag})" if (orig_tag and canon in whitelist_names) else canon
            key = display.lower()
            if key not in seen_parts:
                seen_parts.add(key)
                resolved_parts.append(display)
        return ", ".join(resolved_parts)

    for pkt in scene_packets:
        if pkt.get("packet_type") == "SYSTEM_DATABASE":
            continue
        pid = pkt.get("packet_id", "")
        fn = pkt.get("filename", "")
        loc = pkt.get("location", fn)
        dlgs = pkt.get("dialogues", [])
        if not dlgs:
            continue

        extracted: List[Tuple[Set[str], str]] = []
        for d in dlgs:
            r_idx = d.get("csv_row")
            spk = (d.get("speaker") or "Untagged").strip()
            clean_t = (d.get("clean_text") or d.get("raw_text") or "").strip().replace("\n", " ")
            if not clean_t:
                continue

            t_info = triad_map.get(str(r_idx)) if r_idx is not None else None
            row_chars = set()
            readable_t = expand_inline_actor_vars(clean_t, actor_id_to_canonical, whitelist_names, row_chars)
            if isinstance(t_info, dict):
                t_spk_raw = (t_info.get("speaker") or spk).strip()
                t_lis_raw = (t_info.get("listener") or "None").strip()
                t_3rd_raw = (t_info.get("third_person") or "None").strip()
                t_spk = _canonicalize_field(t_spk_raw, row_chars)
                t_lis = _canonicalize_field(t_lis_raw, row_chars)
                t_3rd = _canonicalize_field(t_3rd_raw, row_chars)
                third_seg = f" | 3rd: {t_3rd}" if (t_3rd and t_3rd != "None") else ""
                formatted_line = f"[Row {r_idx}][{t_spk} -> {t_lis}{third_seg}]: {readable_t}"
            else:
                disp_spk = _canonicalize_field(spk, row_chars)
                row_tag = f"[Row {r_idx}]" if r_idx is not None else ""
                formatted_line = f"{row_tag}[{disp_spk}]: {readable_t}"

            extracted.append((row_chars, formatted_line))

        if not extracted:
            continue

        scene_chars = set().union(*(rc for rc, _ in extracted))
        if not scene_chars:
            continue

        total_len = len(extracted)
        if total_len <= max_lines_per_batch:
            single_scene_units.append({
                "pid": pid,
                "fn": fn,
                "loc": loc,
                "characters": scene_chars,
                "lines": [f"=== SCENE: {pid} (Location: {loc}) ==="] + [ln for _, ln in extracted],
                "line_count": total_len,
                "is_split": False,
            })
        else:
            step = max(20, max_lines_per_batch - overlap)
            chunk_num = 1
            for start_idx in range(0, total_len, step):
                chunk = extracted[start_idx : start_idx + max_lines_per_batch]
                chunk_chars = set().union(*(rc for rc, _ in chunk))
                if chunk_chars:
                    end_idx = min(start_idx + len(chunk), total_len)
                    header = f"=== SCENE: {pid} Part {chunk_num} (Location: {loc} | Lines {start_idx + 1}-{end_idx}/{total_len}) ==="
                    single_scene_units.append({
                        "pid": f"{pid}_P{chunk_num:02d}",
                        "fn": fn,
                        "loc": loc,
                        "characters": chunk_chars,
                        "lines": [header] + [ln for _, ln in chunk],
                        "line_count": len(chunk),
                        "is_split": True,
                    })
                chunk_num += 1
                if start_idx + max_lines_per_batch >= total_len:
                    break

    # Smart Same-Map Packing: แพ็กซีนสั้นๆ ที่อยู่ใน Map เดียวกัน (ไม่เกิน max_lines_per_batch) เพื่อประหยัดรอบ Bridge โดยไม่สูญเสียขอบเขตซีน
    batches: List[Dict[str, Any]] = []
    pack_counter_by_fn: Dict[str, int] = {}
    cur_pack: Dict[str, Any] = None

    def flush_pack():
        nonlocal cur_pack
        if not cur_pack:
            return
        fn_key = cur_pack["fn"]
        pack_counter_by_fn[fn_key] = pack_counter_by_fn.get(fn_key, 0) + 1
        p_num = pack_counter_by_fn[fn_key]
        pids = cur_pack["pids"]
        b_id = f"SCENE_{pids[0]}" if len(pids) == 1 else f"SCENE_{fn_key}_PACK{p_num:03d}"
        s_label = pids[0] if len(pids) == 1 else f"{fn_key} ({len(pids)} scenes: {pids[0]}..{pids[-1]})"
        batches.append({
            "batch_id": b_id,
            "scene_id": s_label,
            "filename": fn_key,
            "scene_pids": pids,
            "characters": sorted(list(cur_pack["characters"])),
            "dialogues": cur_pack["lines"],
            "dialogue_line_count": cur_pack["line_count"],
        })
        cur_pack = None

    for unit in single_scene_units:
        if unit["is_split"] or unit["line_count"] >= max_lines_per_batch:
            flush_pack()
            batches.append({
                "batch_id": f"SCENE_{unit['pid']}",
                "scene_id": f"{unit['pid']} ({unit['loc']})",
                "filename": unit["fn"],
                "scene_pids": [unit["pid"]],
                "characters": sorted(list(unit["characters"])),
                "dialogues": unit["lines"],
                "dialogue_line_count": unit["line_count"],
            })
            continue

        if (
            cur_pack is not None
            and cur_pack["fn"] == unit["fn"]
            and (cur_pack["line_count"] + unit["line_count"]) <= max_lines_per_batch
        ):
            cur_pack["pids"].append(unit["pid"])
            cur_pack["characters"].update(unit["characters"])
            cur_pack["lines"].append("")
            cur_pack["lines"].extend(unit["lines"])
            cur_pack["line_count"] += unit["line_count"]
        else:
            flush_pack()
            cur_pack = {
                "fn": unit["fn"],
                "pids": [unit["pid"]],
                "characters": set(unit["characters"]),
                "lines": list(unit["lines"]),
                "line_count": unit["line_count"],
            }

    flush_pack()
    return batches


def format_alias_reference_block(
    target_chars: List[str],
    canonical_alias_details: Dict[str, Dict[str, List[str]]] = None,
) -> str:
    """สร้างบล็อกอ้างอิงชื่อเล่น/ชื่อเต็ม/Speaker Tag/ตัวแปรเอนจิน (\\N[id]) เฉพาะตัวละครที่ปรากฏใน Batch นี้"""
    if not canonical_alias_details:
        return ""
    lines = []
    for c in target_chars:
        info = canonical_alias_details.get(c)
        if not info:
            continue
        ident_list = info.get("identity", [])
        elong_list = info.get("elongated", [])
        evar_list = info.get("engine_vars", [])
        if not ident_list and not elong_list and not evar_list:
            continue
        parts = []
        if evar_list:
            parts.append("engine variable tags: " + ", ".join(f'"{v}"' for v in evar_list))
        if ident_list:
            parts.append("aliases/tags: " + ", ".join(f'"{a}"' for a in ident_list))
        if elong_list:
            sample_e = ", ".join(f'"{a}"' for a in elong_list[:4])
            more = f" (+{len(elong_list) - 4} more)" if len(elong_list) > 4 else ""
            parts.append(f"elongated calls: {sample_e}{more}")
        lines.append(f'- "{c}" == SAME PERSON as ' + " | ".join(parts))
    if not lines:
        return ""
    return (
        "\n### CHARACTER ALIASES, ENGINE VARIABLES & IDENTITY EQUIVALENCES (SAME PERSON):\n"
        + "\n".join(lines)
        + "\n"
    )


def build_scene_prompt(
    batch: Dict[str, Any],
    canonical_alias_details: Dict[str, Dict[str, List[str]]] = None,
    taxonomy: Optional[Dict[str, Any]] = None,
) -> Tuple[str, str]:
    """สร้าง System Prompt และ User Prompt สำหรับวิเคราะห์บทสนทนารายซีนแบบเต็ม (Multilingual + Triad-Enriched + Alias-Aware)"""
    scene_id = batch["scene_id"]
    chars = batch["characters"]
    chars_str = ", ".join([f'"{c}"' for c in chars])
    alias_block = format_alias_reference_block(chars, canonical_alias_details)
    dlgs_str = "\n".join(batch["dialogues"])
    criteria_str, rel_schema = format_relationship_criteria(taxonomy or load_project_taxonomy())
    per_tags = ", ".join(f'"{t}"' for t in PERSONALITY_TAGS)
    rel_roles = " | ".join(f'"{r}"' for r in RELATION_ROLES)

    system_prompt = """You are the ATF Lead Narrative Analyst, Character Profiler, and Multilingual Dialogue Sociolinguist.
Your mission is to analyze the complete in-game dialogue scene(s) below — where each line includes its verified Conversational Triad ([Row X][Speaker -> Listener | 3rd: ThirdPerson]) — to extract accurate identity, personality, and interpersonal relationships for ALL listed target characters present.

CRITICAL INVARIANTS (RULE_ZERO_HARDCODE & RULE_ZERO_HALLUCINATION):
1. Grounded In Full-Scene Situational Evidence:
   - Analyze how each character behaves, speaks, and reacts across the full situational context of the scene(s).
2. Alias & Identity Consolidation (MANDATORY):
   - If the prompt provides a CHARACTER ALIASES & IDENTITY EQUIVALENCES section (nicknames, full names, typos, alternate speaker tags, or elongated calls), treat ALL listed aliases/tags as the EXACT SAME PERSON as their canonical character name.
   - Consolidate all behavioral evidence and relationships under the single canonical character name, and NEVER create separate entries or relationships under alias names.
3. Objective Multilingual Gender, Age & Number Evidence:
   - Identify Gender (MALE / FEMALE / NON_BINARY / UNKNOWN), Age (CHILD / TEEN / ADULT / ELDER / UNKNOWN), and Number (SINGULAR / PLURAL) strictly from evidence in the dialogue:
     * First-person pronouns, gendered particles, and speech style across any source language.
     * Second-person vocatives, honorifics, and kinship terms (e.g. English "sir/ma'am/Mr./Mrs./Miss/lady/man/husband/wife", Japanese "奥さん/旦那さん/お姉さん/おじさん/俺/僕/あたし").
     * Third-person references ("he/him/his", "she/her/hers", gendered nouns).
     * Clear physical, anatomical, or narrative action context cues in the scene (e.g. unambiguous gendered physical actions, clothing, or biological/romantic roles).
     * Only output "UNKNOWN" for gender if ZERO linguistic, vocative, or unambiguous physical/narrative context evidence exists in this batch.
4. Bidirectional Pairwise Relationships (MANDATORY):
   - For EVERY pair (A, B) of listed target characters who interact in this scene (speaking to or addressing each other), output relationships for BOTH directions: A -> B under A's entry AND B -> A under B's entry!
   - Target Focus Only: Profile ONLY the listed canonical target characters. Do NOT invent unlisted characters or ambient NPCs.
5. Zero Thai Pronoun Hallucination:
   - Do NOT output Thai pronoun words (no "ฉัน", "ผม", "นาย", etc.). Thai pronouns are synthesized deterministically downstream from taxonomy.json.
6. Observable Relationship Tags (judge ONLY what the lines in THIS scene show, speaker -> target direction):
""" + criteria_str + """
   - If the same pair talks in clearly different contexts within this scene (e.g. at work, then alone), output one relationship entry per context.
   - address_term: copy verbatim the source-language word/title the speaker uses to call the target in this scene (name, title, kinship, nickname); "" if none.
7. Output ONLY a single raw parseable JSON object matching the requested schema (no markdown fences, no commentary)."""

    user_prompt = f"""### SCENE CONTEXT:
Scene Batch: {scene_id}
Target Canonical Characters Present in This Batch: [{chars_str}]{alias_block}
### FULL SCENE IN-GAME DIALOGUE (TRIAD-ENRICHED):
{dlgs_str}

### INSTRUCTIONS:
Analyze every listed canonical target character present in the dialogue above and output a JSON object adhering to this exact schema:

{{
  "characters": {{
    "<EXACT_CANONICAL_NAME_FROM_TARGET_LIST>": {{
      "identity": {{
        "gender": "MALE" | "FEMALE" | "NON_BINARY" | "UNKNOWN",
        "age": "CHILD" | "TEEN" | "ADULT" | "ELDER" | "UNKNOWN",
        "number": "SINGULAR" | "PLURAL",
        "species": "HUMAN",
        "social_role": "<brief description of role/occupation in this scene>"
      }},
      "personality_tags": [{per_tags}],
      "relationships": [
        {{
          "target_name": "<exact canonical name of another listed target character interacted with>",
          "roles": [{rel_roles}],
{rel_schema},
          "address_term": "<verbatim source term or empty>"
        }}
      ]
    }}
  }}
}}

Return ONLY the raw JSON object."""

    return system_prompt, user_prompt


def _clean_address_term(value: Any) -> str:
    """AI บางครั้งตอบคำว่า None/null แทนค่าว่าง: ไม่ใช่คำเรียกขานจริง"""
    term = str(value or "").strip()
    return "" if term.lower() in ("none", "null", "n/a", "-") else term


def merge_scene_results_into_master(
    master_profiles: Dict[str, Any],
    scene_data: Dict[str, Any],
    whitelist_names: Set[str],
    alias_lower_to_canonical: Dict[str, str] = None,
    scene_id: str = "",
    taxonomy: Optional[Dict[str, Any]] = None,
):
    """
    ผสานข้อมูลที่ได้จากการวิเคราะห์ฉากเข้าสู่ Master Database ของตัวละครอย่างเป็นระบบ (Multi-Scene + Alias Consolidation)
    """
    alias_lower_to_canonical = alias_lower_to_canonical or {n.lower(): n for n in whitelist_names}
    chars_data = scene_data.get("characters", {})
    for raw_c_name, c_info in chars_data.items():
        c_name = alias_lower_to_canonical.get(str(raw_c_name).strip().lower(), str(raw_c_name).strip())
        if c_name not in whitelist_names:
            continue

        if c_name not in master_profiles:
            master_profiles[c_name] = {
                "name": c_name,
                "gender_votes": [],
                "age_votes": [],
                "number_votes": [],
                "roles_observed": set(),
                "personality_tag_counts": {},
                "relationships": {}
            }

        prof = master_profiles[c_name]
        prof.setdefault("number_votes", [])
        ident = c_info.get("identity", {}) if isinstance(c_info, dict) else {}
        g = str(ident.get("gender", "")).upper()
        if g in ("MALE", "FEMALE", "NON_BINARY", "UNKNOWN"):
            prof["gender_votes"].append(g)

        a = str(ident.get("age", "")).upper()
        if a in ("CHILD", "TEEN", "ADULT", "ELDER", "UNKNOWN"):
            prof["age_votes"].append(a)

        num = str(ident.get("number", "")).upper()
        if num in ("SINGULAR", "PLURAL"):
            prof["number_votes"].append(num)

        s_role = ident.get("social_role", "")
        if s_role:
            prof["roles_observed"].add(s_role)

        for p_tag in c_info.get("personality_tags", []):
            if isinstance(p_tag, str) and p_tag.startswith("PER_"):
                prof["personality_tag_counts"][p_tag] = prof["personality_tag_counts"].get(p_tag, 0) + 1

        # จัดการความสัมพันธ์ (Relationships Multi-Scene Aggregation + Alias Normalization)
        for rel in c_info.get("relationships", []):
            raw_t_name = str(rel.get("target_name", "")).strip()
            t_name = alias_lower_to_canonical.get(raw_t_name.lower(), raw_t_name)
            if not t_name or t_name == c_name or t_name not in whitelist_names:
                continue

            vec = observation_to_vector(rel, taxonomy)
            new_roles = [r for r in rel.get("roles", []) if isinstance(r, str)]
            entry = prof["relationships"].setdefault(t_name, {"target_name": t_name, "roles": [], "observations": []})
            entry.setdefault("observations", [])
            entry["roles"] = sorted(set(entry.get("roles", [])) | set(new_roles))
            if vec:
                entry["observations"].append({
                    "scene": scene_id,
                    "context": str(rel.get("context") or "CTX_UNSPECIFIED").strip().upper(),
                    "vector": vec,
                    "address_term": _clean_address_term(rel.get("address_term")),
                })


def archive_non_target_profiles(output_profiles_dir: str, active_whitelist: Set[str]) -> int:
    """
    ย้ายไฟล์โปรไฟล์เก่าที่ไม่อยู่ใน active_whitelist (เช่น Ambient ที่คัดออก หรือ Alias ที่ยุบรวมแล้ว)
    ไปเก็บสำรองใน _archived_non_targets/ เพื่อไม่ให้ prepare-matrix ดึงโปรไฟล์ค้างเก่าไปใช้งาน
    """
    if not output_profiles_dir or not os.path.isdir(output_profiles_dir):
        return 0
    archive_dir = os.path.join(output_profiles_dir, "_archived_non_targets")
    archived = 0
    for fname in os.listdir(output_profiles_dir):
        if not fname.endswith(".json"):
            continue
        stem = os.path.splitext(fname)[0]
        if stem not in active_whitelist:
            os.makedirs(archive_dir, exist_ok=True)
            src_p = os.path.join(output_profiles_dir, fname)
            dst_p = os.path.join(archive_dir, fname)
            os.replace(src_p, dst_p)
            archived += 1
    return archived


def collect_characters_with_self(
    triad_map: Dict[str, Any],
    alias_lower_to_canonical: Optional[Dict[str, str]] = None,
    active_leader: str = "",
    min_self_lines: int = 5,
) -> Set[str]:
    """รวบรวมรายชื่อตัวละครที่มีบทพูด/ความคิดกับ Self อย่างมีนัยสำคัญจาก triad_resolution_map.json"""
    alias_map = alias_lower_to_canonical or {}
    counts: Dict[str, int] = {}
    chars_with_self: Set[str] = set()
    if active_leader:
        chars_with_self.add(alias_map.get(active_leader.lower(), active_leader))
    for entry in (triad_map or {}).values():
        if not isinstance(entry, dict):
            continue
        if entry.get("listener") == "Self" or entry.get("role") == "Monologue":
            spk = (entry.get("speaker") or "").strip()
            if spk and spk not in ("Narrator", "System", "Unknown", "???"):
                canon = alias_map.get(spk.lower(), spk)
                counts[canon] = counts.get(canon, 0) + 1
    for canon, cnt in counts.items():
        if cnt >= min_self_lines:
            chars_with_self.add(canon)
    return chars_with_self


_CONTROL_CODE_RE = re.compile(r"\\[A-Za-z]+(?:\[[^\]]*\]|<[^>]*>)?")


def collect_pair_lines(triad_map: Dict[str, Any], alias_lower_to_canonical: Dict[str, str]) -> Dict[Tuple[str, str], List[str]]:
    """(ผู้พูด, ผู้ฟัง) -> บทพูดต้นฉบับจริงจาก triad_resolution_map (ตัด control code) ใช้นับ evidence_cues แบบทำซ้ำได้"""
    out: Dict[Tuple[str, str], List[str]] = {}
    for item in (triad_map or {}).values():
        if not isinstance(item, dict) or not item.get("original"):
            continue
        spk = alias_lower_to_canonical.get(str(item.get("speaker", "")).strip().lower(), str(item.get("speaker", "")).strip())
        text = _CONTROL_CODE_RE.sub("", str(item["original"]))
        for lis in str(item.get("listener", "")).split(","):
            lis = lis.strip()
            lis = alias_lower_to_canonical.get(lis.lower(), lis)
            if spk and lis:
                out.setdefault((spk, lis), []).append(text)
    return out


def relationship_observations(rel_data: Dict[str, Any], taxonomy: Dict[str, Any]) -> List[Dict[str, Any]]:
    """ข้อสังเกตรายฉากของคู่; checkpoint รุ่นเก่า (formality_levels + AFF/INT/DYN) แปลงผ่าน legacy_tag_vectors"""
    if rel_data.get("observations"):
        return rel_data["observations"]
    tags = [rel_data.get("affinity"), rel_data.get("intimacy"), rel_data.get("power_dynamic")] + list(rel_data.get("roles") or [])
    levels = rel_data.get("formality_levels") or ([rel_data["formality_level"]] if "formality_level" in rel_data else [])
    return [{"context": "CTX_UNSPECIFIED", "vector": legacy_vector(lv, tags, taxonomy)} for lv in levels]


def record_minor_identities(triad_scenes, glossary: Dict[str, Any], whitelist_names: Set[str],
                            alias_lower_to_canonical: Dict[str, str], taxonomy: Optional[Dict[str, Any]] = None) -> int:
    """Characters below the whitelist get no profile, so the translator knew nothing about them (e.g. calling a
    male driver "เธอ"). Store the triad's majority gender/age on their glossary entry; never overrides a set value."""
    chars = glossary.get("Characters") or {}
    # "???" and similar placeholders stand for different people, so they get no identity
    minor = {n for n in set(chars) - set(whitelist_names) if any(ch.isalpha() for ch in n)}
    votes: Dict[str, Any] = {}
    for scene_id, scene_data in triad_scenes:
        merge_scene_results_into_master(votes, scene_data, minor, alias_lower_to_canonical, scene_id=scene_id, taxonomy=taxonomy)
    changed = 0
    for name, prof in votes.items():
        entry = chars.get(name)
        if not isinstance(entry, dict):
            continue
        for key, vs in (("gender", prof.get("gender_votes", [])), ("age", prof.get("age_votes", []))):
            vs = [v for v in vs if v != "UNKNOWN"]
            if vs and not entry.get(key):
                entry[key] = max(set(vs), key=vs.count)
                changed += 1
    return changed


def synthesize_and_save_profiles(
    master_profiles: Dict[str, Any],
    whitelist_names: Set[str],
    glossary: Dict[str, Any],
    output_profiles_dir: str,
    taxonomy: Dict[str, Any] = None,
    canonical_alias_details: Dict[str, Dict[str, List[str]]] = None,
    chars_with_self: Optional[Set[str]] = None,
    pair_lines: Optional[Dict[Tuple[str, str], List[str]]] = None,
) -> int:
    """
    ประกอบและบันทึก Character Profiles ลงดิสก์แบบ Pure Universal Data-Driven 100%
    ขับเคลื่อนด้วยข้อมูลจริงบนดิสก์ (taxonomy.json + glossary + alias_mapping + ผลวิเคราะห์บทสนทนา) ปราศจาก Hardcode ใดๆ ทั้งสิ้น
    """
    os.makedirs(output_profiles_dir, exist_ok=True)
    if taxonomy is None:
        taxonomy = load_project_taxonomy(load_manifest())
    canonical_alias_details = canonical_alias_details or {}
    chars_glossary = glossary.get("Characters", {})

    # 1. รวบรวมข้อมูลพื้นฐานของทุกตัวละครจากหลักฐานจริงบนดิสก์และคะแนนโหวตจากการวิเคราะห์บทสนทนา
    char_demographics = {}
    for name in whitelist_names:
        prof = master_profiles.get(name, {})
        g_votes = prof.get("gender_votes", [])
        a_votes = prof.get("age_votes", [])

        # กรองเอาเฉพาะผลโหวตที่มีหลักฐานชัดเจน (ตัด UNKNOWN ออกหากมีหลักฐานชี้ชัด)
        valid_g_votes = [v for v in g_votes if v != "UNKNOWN"]
        valid_a_votes = [v for v in a_votes if v != "UNKNOWN"]

        gender = max(set(valid_g_votes), key=valid_g_votes.count) if valid_g_votes else "UNKNOWN"
        age = max(set(valid_a_votes), key=valid_a_votes.count) if valid_a_votes else "ADULT"

        # Grounding เพิ่มเติมจาก Master Glossary บนดิสก์ (ไฟล์ข้อมูลของโปรเจกต์ที่สกัดจาก Game Database)
        gl_entry = chars_glossary.get(name, {})
        gl_gender = gl_entry.get("gender", "")
        if gl_gender in ("ชาย", "male", "MALE"):
            gender = "MALE"
        elif gl_gender in ("หญิง", "female", "FEMALE"):
            gender = "FEMALE"

        # ตรวจสอบพหูพจน์จากผลวิเคราะห์ของ LLM (number_votes) ร่วมกับคำลงท้ายสากล
        n_votes = [v for v in prof.get("number_votes", []) if v in ("SINGULAR", "PLURAL")]
        if n_votes:
            number = max(set(n_votes), key=n_votes.count)
        else:
            is_plural = "たち" in name or "2人" in name or "พวก" in name
            number = "PLURAL" if is_plural else "SINGULAR"

        char_demographics[name] = {
            "gender": gender,
            "age": age,
            "number": number,
            "th_name": gl_entry.get("th", name)
        }

    # 2. สร้างและบันทึก Profile ของแต่ละตัวละคร
    saved_count = 0
    for name in whitelist_names:
        demo = char_demographics[name]
        gender = demo["gender"]
        age = demo["age"]
        number = demo["number"]
        th_name = demo["th_name"]

        prof = master_profiles.get(name, {})
        tag_counts = prof.get("personality_tag_counts", {})
        sorted_tags = sorted(tag_counts.items(), key=lambda x: x[1], reverse=True)
        personality_tags = [t[0] for t in sorted_tags[:3]]
        if not personality_tags:
            personality_tags = ["PER_SOC_CASUAL"]

        pair_lines = pair_lines or {}
        known_rels = prof.get("relationships", {})
        rel_obs = {t: relationship_observations(r, taxonomy) for t, r in known_rels.items() if t in char_demographics}
        all_obs = [dict(ob, context="ALL") for obs in rel_obs.values() for ob in obs]
        speaker_demo = {"speaker_gender": gender, "speaker_age": age}

        # Base Speech Style: ค่ามัธยฐานของทุกข้อสังเกตที่ตัวละครนี้พูดกับคนอื่น (ไม่มีข้อสังเกตเลย -> ใช้บุคลิกเด่นผ่าน legacy_tag_vectors)
        if all_obs:
            base_vec = {d: statistics.median([ob["vector"][d] for ob in all_obs if d in ob["vector"]])
                        for d in sorted({d for ob in all_obs for d in ob["vector"]})}
        else:
            base_vec = legacy_vector(1 if personality_tags[0] in ("PER_SOC_RUDE", "PER_SOC_VULGAR", "PER_SOC_ARROGANT")
                                     else 2 if personality_tags[0] in ("PER_SOC_CASUAL", "PER_VIBE_CHEERFUL", "PER_SOC_PLAYFUL")
                                     else 3, [], taxonomy)
        base_speech = resolve_from_vector(
            base_vec, dict(speaker_demo, target_gender="UNKNOWN", target_age="ADULT", target_number="SINGULAR"), taxonomy)

        rels_output = []
        for target_name, obs in rel_obs.items():
            t_demo = char_demographics[target_name]
            # shortcut: identity.species ถูกเขียนเป็น HUMAN เสมอ (ตัวละครในโปรไฟล์คือผู้พูด); เกมที่มีสัตว์/สิ่งของพูดได้ต้องเก็บ species จาก AI ก่อน
            demo = dict(speaker_demo, target_gender=t_demo["gender"], target_age=t_demo["age"], target_number=t_demo["number"],
                        target_species="HUMAN")
            pair_speech = resolve_pair_from_observations(obs, demo, pair_lines.get((name, target_name), []), taxonomy)
            if not pair_speech:
                continue
            modes = pair_speech.pop("modes", [])
            address = Counter(ob.get("address_term") for ob in obs if ob.get("address_term"))
            rel_out = {
                "target_name": target_name,
                "target_th_name": t_demo["th_name"],
                "roles": known_rels[target_name].get("roles", []),
                "speech_style": pair_speech,
                "evidence_modes": modes,
            }
            if address:
                rel_out["address_terms"] = [t for t, _ in address.most_common(2)]
            rels_output.append(rel_out)

        # ความสัมพันธ์ "Self" เฉพาะตัวละครที่มีบทพูด/ความคิดกับตัวเองจริง: สนิทสุด ไม่มีลำดับชั้น ไม่สุภาพเกินกว่าปกติของตัวเอง
        should_have_self = (name in chars_with_self) if chars_with_self is not None else False
        if should_have_self and not any(r.get("target_name") == "Self" for r in rels_output):
            self_vec = dict(base_vec, closeness=2.0, power=0.0, attitude=0.0,
                            politeness=min(base_vec.get("politeness", 0.0), -0.5))
            self_speech = resolve_from_vector(self_vec, dict(speaker_demo, target_gender=gender, target_age=age, target_number="SINGULAR"),
                                              taxonomy, is_self=True)
            rels_output.append({
                "target_name": "Self",
                "target_th_name": "ตัวเอง",
                "roles": ["ROLE_SELF"],
                "speech_style": self_speech,
            })

        # Universal Deterministic Character ID
        char_id = generate_universal_character_id(name)

        # รวม Aliases ทั้งหมดของตัวละครนี้ (ไม่ซ้ำซ้อน) ลงใน Profile
        alias_info = canonical_alias_details.get(name, {})
        merged_aliases = [name]
        seen_al = {name.lower()}
        for a_item in alias_info.get("identity", []) + alias_info.get("elongated", []):
            if a_item.lower() not in seen_al:
                merged_aliases.append(a_item)
                seen_al.add(a_item.lower())

        final_profile_json = {
            "character_id": char_id,
            "name": name,
            "th_name": th_name,
            "aliases": merged_aliases,
            "identity": {
                "gender": gender,
                "age": age,
                "species": "HUMAN",
                "number": number
            },
            "base_speech_style": {
                "self_pronoun": base_speech["self_pronoun"],
                "self_options": base_speech["self_options"],
                "ending_particle": base_speech["ending_particle"],
                "formality_level": base_speech["formality_level"]
            },
            "base_state": {
                "personality": [
                    {"tag": tag, "weight": 70, "description": "Derived from scene evidence"}
                    for tag in personality_tags
                ],
                "relationships": rels_output
            }
        }

        out_path = os.path.join(output_profiles_dir, f"{name}.json")
        old_profile = load_json_safe(out_path) or {}
        for key in ("character_description", "key_discrepancies"):  # ผลของ enrich-profiles ไม่ถูกทับเมื่อสังเคราะห์ใหม่
            if key in old_profile:
                final_profile_json[key] = old_profile[key]
        old_rel_desc = {r.get("target_name"): r.get("relationship_description")
                        for r in (old_profile.get("base_state") or {}).get("relationships", []) if isinstance(r, dict)}
        for r in rels_output:
            if old_rel_desc.get(r["target_name"]):
                r["relationship_description"] = old_rel_desc[r["target_name"]]
        with open(out_path, "w", encoding="utf-8") as f:
            json.dump(final_profile_json, f, ensure_ascii=False, indent=2)

        saved_count += 1

    return saved_count


def load_triad_cast_scenes(log_path: str, completed_batches: List[str]) -> Optional[List[Tuple[str, Dict[str, Any]]]]:
    """ข้อสังเกตตัวละครรายฉากที่ prepare-triad เก็บไว้ (คีย์ "cast" ใน triad_resolution.jsonl) -> [(batch_id, scene_data)]
    คืน None ถ้ายังมี batch ที่ทำไว้ก่อนมีระบบนี้ (ต้องใช้ AI pass ของ prepare-profiles หรือรัน prepare-triad --fresh)"""
    if not completed_batches or not os.path.exists(log_path):
        return None
    latest: Dict[str, Dict[str, Any]] = {}
    with open(log_path, "r", encoding="utf-8") as f:
        for line in f:
            try:
                entry = json.loads(line)
            except ValueError:
                continue
            if isinstance(entry, dict) and entry.get("batch_id"):
                latest[str(entry["batch_id"])] = entry  # รายการหลังสุดของ batch เดียวกันชนะ (รันซ้ำ/--fresh)
    out = []
    for b_id in dict.fromkeys(completed_batches):  # checkpoint รุ่นก่อนอาจมี batch ซ้ำจาก --recheck-masked
        entry = latest.get(str(b_id))
        if entry is None or "cast" not in entry:
            return None
        out.append((str(b_id), cast_observations_to_scene_data(entry["cast"])))
    return out


def _chain_bio_enrichment() -> None:
    print("\n📝 [Auto-Chain Stage 3d-3] กำลังสรุป character_description / relationship_description และตรวจเทียบ Key...")
    from atf.tools.enrich_profile_bios import main as enrich_bios_main
    orig_argv = sys.argv
    try:
        sys.argv = ["enrich_profile_bios.py"]
        enrich_bios_main()
    finally:
        sys.argv = orig_argv


def main():
    print("=" * 80)
    print("   ATF UNIFIED FULL-SCENE CHARACTER PROFILER & RELATIONAL SYNTHESIZER (v7.1)")
    print("   (Filtered Whitelist + Alias Consolidation + 300-Line Batches + Zero Truncation)")
    print("=" * 80)

    manifest = load_manifest()
    output_dir = manifest.get("output_dir", "")
    output_tlas_dir = manifest.get("output_tlas_dir", os.path.join(output_dir, "tlas"))
    scenes_path = manifest.get("output_scenes_json", os.path.join(output_tlas_dir, "rpgm_scenes_v5.json"))
    whitelist_path = os.path.join(output_tlas_dir, "character_whitelist.json")
    glossary_path = manifest.get("output_glossary_json", os.path.join(output_tlas_dir, "tlas_glossary.json"))
    alias_mapping_path = manifest.get("output_alias_mapping_json", os.path.join(output_tlas_dir, "alias_mapping.json"))
    profiles_dir = manifest.get("output_profiles_dir", os.path.join(output_tlas_dir, "profiles"))

    checkpoints_dir = os.path.join(output_tlas_dir, "checkpoints")
    logs_dir = os.path.join(output_tlas_dir, "logs")
    os.makedirs(checkpoints_dir, exist_ok=True)
    os.makedirs(logs_dir, exist_ok=True)

    checkpoint_file = os.path.join(checkpoints_dir, "profile_analysis_checkpoint.json")
    log_file = os.path.join(logs_dir, "profile_analysis_log.jsonl")

    scenes_data = load_json_safe(scenes_path)
    whitelist_data = load_json_safe(whitelist_path)
    glossary_data = load_json_safe(glossary_path) or {}
    alias_mapping_data = load_json_safe(alias_mapping_path) or {}
    taxonomy_data = load_project_taxonomy(manifest)
    tax_opts = taxonomy_data.get("pronoun_options", {})
    print(f"[*] Loaded Taxonomy JSON : {taxonomy_data.get('_loaded_from', 'N/A')}")
    print(f"    - Allowed self ({len(tax_opts.get('self', []))}) / target ({len(tax_opts.get('target', []))}) / ending ({len(tax_opts.get('ending', []))}) | setting: {taxonomy_data.get('setting', 'modern')} | pronoun_space dims: {list((taxonomy_data.get('pronoun_space') or {}).get('dimensions', {}))}")

    if not scenes_data or "packets" not in scenes_data:
        print(f"❌ [Error] ไม่พบไฟล์ Scene Packets: {scenes_path}")
        print("   👉 กรุณารันคำสั่ง: python atf.py prepare-scenes ก่อน")
        return

    raw_active_names, inline_aliases, inline_merged_into, excluded_ambient_count = load_active_whitelist_targets(whitelist_data)
    if not raw_active_names:
        print(f"❌ [Error] ไม่พบตัวละครเป้าหมาย (analysis_target=true) ใน: {whitelist_path}")
        print("   👉 กรุณารันคำสั่ง: python atf.py prepare-whitelist หรือตรวจสอบค่า analysis_target ในไฟล์")
        return

    whitelist_names, alias_lower_to_canonical, canonical_alias_details, folded_active_pairs = build_canonical_alias_graph(
        raw_active_names,
        inline_aliases=inline_aliases,
        inline_merged_into=inline_merged_into,
        alias_mapping_data=alias_mapping_data,
        glossary_data=glossary_data,
    )
    actor_id_to_canonical = attach_engine_actor_variables(
        manifest,
        scenes_data,
        whitelist_names,
        alias_lower_to_canonical,
        canonical_alias_details,
    )

    print(f"[*] Whitelist Filtering  : ใช้งานจริง {len(whitelist_names)} ตัวละครหลัก (คัด Ambient/false ออก {excluded_ambient_count} | ยุบรวม Alias {len(folded_active_pairs)})")
    print(f"    {', '.join(sorted(whitelist_names))}")
    if folded_active_pairs:
        folded_str = ", ".join(f"{src} -> {dst}" for src, dst in folded_active_pairs)
        print(f"[*] Folded Active Tags   : {folded_str}")
    chars_with_aliases = [
        c for c in sorted(whitelist_names)
        if canonical_alias_details.get(c, {}).get("all") or canonical_alias_details.get(c, {}).get("engine_vars")
    ]
    if chars_with_aliases:
        print(f"[*] Identity & Var Map   : Loaded for {len(chars_with_aliases)} character(s) from Actors.json / {os.path.basename(alias_mapping_path)} / glossary / whitelist:")
        for c in chars_with_aliases:
            info = canonical_alias_details[c]
            ev_part = ", ".join(info.get("engine_vars", []))
            id_part = ", ".join(info.get("identity", []))
            el_part = f" (+{len(info.get('elongated', []))} elongated)" if info.get("elongated") else ""
            segs = []
            if ev_part:
                segs.append(f"vars: {ev_part}")
            if id_part:
                segs.append(f"aliases: {id_part}")
            print(f"    - {c:18} <= [{' | '.join(segs) if segs else '-'}]{el_part}")
    print()

    # 1. ตรวจสอบว่ามีข้อมูล Triad Resolution จาก Stage 1 หรือไม่ (Two-Stage Decoupled Engine)
    triad_map_path = os.path.join(output_tlas_dir, "triad_resolution_map.json")
    triad_ckpt_path = os.path.join(checkpoints_dir, "triad_resolution_checkpoint.json")
    triad_map = {}
    if os.path.exists(triad_map_path):
        triad_map = load_json_safe(triad_map_path) or {}
    elif os.path.exists(triad_ckpt_path):
        ckpt_t = load_json_safe(triad_ckpt_path) or {}
        triad_map = ckpt_t.get("resolved_triads", {})

    import argparse
    parser = argparse.ArgumentParser(description="ATF Unified Triad-Enriched Exhaustive Full-Scene Character Profiler (v7.1)")
    parser.add_argument("--resynthesize-only", action="store_true", help="Re-synthesize profiles from existing checkpoint + taxonomy.json without calling Bridge")
    parser.add_argument("--dry-run", action="store_true", help="Preview filtered whitelist, alias consolidation map, and planned batch count without calling Bridge")
    parser.add_argument("--fresh", "--reset-checkpoint", dest="fresh", action="store_true", help="Backup existing checkpoint and restart v7.1 analysis from batch 1")
    parser.add_argument("--max-lines", type=int, default=300, help="Max dialogue lines per full-scene batch (default: 300, zero truncation)")
    parser.add_argument("--ai-pass", action="store_true", help="บังคับวิเคราะห์รายฉากด้วย AI อีกรอบ แม้ prepare-triad จะเก็บข้อสังเกตตัวละครไว้แล้ว")
    parser.add_argument("--skip-bio", action="store_true", help="Skip automatic Stage 3d-3 bio & relationship description enrichment after profile synthesis")
    cli_args, _ = parser.parse_known_args()

    max_lines_cfg = max(40, cli_args.max_lines)
    overlap_cfg = min(15, max(5, max_lines_cfg // 20))

    # 2. สร้างแผน Full-Scene Batches แบบ Zero Truncation (ผสาน Triad + ยุบรวม Alias + แปลง \\N[id] เป็นชื่อจริงทุกบรรทัด)
    scene_batches = build_exhaustive_scene_batches(
        scenes_data["packets"],
        whitelist_names,
        triad_map=triad_map,
        alias_lower_to_canonical=alias_lower_to_canonical,
        actor_id_to_canonical=actor_id_to_canonical,
        max_lines_per_batch=max_lines_cfg,
        overlap=overlap_cfg,
    )
    total_covered_lines = sum(b.get("dialogue_line_count", len(b["dialogues"])) for b in scene_batches)
    triad_status = f"Triad-Enriched ({len(triad_map):,} rows)" if triad_map else "Scene-Only (No triad_resolution_map.json)"
    print(f"[*] Analysis Mode        : Unified Full-Scene Exhaustive (v7.1 | max {max_lines_cfg} lines/batch, overlap {overlap_cfg}) | {triad_status}")
    print(f"[*] Planned Scene Batches: {len(scene_batches):,} batches ({total_covered_lines:,} dialogue lines covered, 0 truncated)")

    if cli_args.dry_run:
        print("\n" + "-" * 80)
        print("🔍 [DRY-RUN PREVIEW] ตัวอย่าง 10 Batch แรก (ไม่เรียก Bridge และไม่เขียนทับ Checkpoint):")
        print("-" * 80)
        for i, b in enumerate(scene_batches[:10], start=1):
            print(f"  [{i:03d}/{len(scene_batches):03d}] {b['scene_id']} | {b['dialogue_line_count']} lines | Chars ({len(b['characters'])}): {b['characters']}")
        if len(scene_batches) > 10:
            print(f"  ... และอีก {len(scene_batches) - 10} batches")
        print("-" * 80)
        sample_alias_blk = format_alias_reference_block(sorted(list(whitelist_names)), canonical_alias_details)
        if sample_alias_blk:
            print(sample_alias_blk.strip())
        print("\n✅ [Dry-Run Done] พร้อมรันจริงด้วยคำสั่ง: python atf.py prepare-profiles")
        return

    # 3. ตรวจสอบสถานะ Checkpoint เดิมเพื่อ Resume งานทันที (หรือรีเซ็ตสะอาดเมื่ออัปเกรดเป็น v7.1 / สั่ง --fresh)
    CHECKPOINT_VERSION = "8.0"  # 8.0: ข้อสังเกตรายฉากแบบแท็ก pronoun_space (7.1 ใช้ได้กับ --resynthesize-only ผ่าน legacy_tag_vectors)
    master_profiles: Dict[str, Any] = {}
    completed_batch_ids = set()

    if os.path.exists(checkpoint_file):
        try:
            cp_data = load_json_safe(checkpoint_file) or {}
            cp_ver = str(cp_data.get("version", ""))
            cp_max_lines = cp_data.get("max_lines_per_batch")
            raw_completed = set(cp_data.get("completed_batch_ids", []))
            raw_master = cp_data.get("master_profiles", {})

            needs_reset = (
                cli_args.fresh
                or (cp_ver != CHECKPOINT_VERSION and not cli_args.resynthesize_only)
                or (cp_ver == CHECKPOINT_VERSION and cp_max_lines is not None and int(cp_max_lines) != max_lines_cfg and not cli_args.resynthesize_only)
            )
            if needs_reset:
                safe_tag = re.sub(r"[^A-Za-z0-9_.-]", "_", cp_ver or "legacy")
                backup_path = os.path.join(checkpoints_dir, f"profile_analysis_checkpoint.v{safe_tag}_backup_{int(time.time())}.json")
                with open(backup_path, "w", encoding="utf-8") as bf:
                    json.dump(cp_data, bf, ensure_ascii=False, indent=2)
                reason_str = "สั่ง --fresh" if cli_args.fresh else f"อัปเกรดจาก v{cp_ver or 'legacy'} (max_lines={cp_max_lines}) -> v{CHECKPOINT_VERSION} (max_lines={max_lines_cfg})"
                print(f"📦 [Clean Reset -> v{CHECKPOINT_VERSION}] ({reason_str}) สำรอง Checkpoint เดิมไปที่: {backup_path}")
                print("   👉 เริ่มวิเคราะห์ใหม่สะอาด 100% ด้วย Whitelist ที่คัดกรองแล้ว + Alias Consolidation!")
            else:
                completed_batch_ids = raw_completed
                for c_name, c_data in raw_master.items():
                    canon_c = alias_lower_to_canonical.get(c_name.lower(), c_name)
                    if canon_c not in whitelist_names:
                        continue
                    master_profiles[canon_c] = {
                        "name": canon_c,
                        "gender_votes": c_data.get("gender_votes", []),
                        "age_votes": c_data.get("age_votes", []),
                        "number_votes": c_data.get("number_votes", []),
                        "roles_observed": set(c_data.get("roles_observed", [])),
                        "personality_tag_counts": c_data.get("personality_tag_counts", {}),
                        "relationships": c_data.get("relationships", {})
                    }
                if completed_batch_ids:
                    print(f"📂 [Checkpoint Resumed] ตรวจพบประวัติการวิเคราะห์เดิม (v{cp_ver}): ผ่านแล้ว {len(completed_batch_ids)} Batches")
        except Exception as e:
            print(f"⚠️ [Checkpoint Warning] ไม่สามารถโหลด checkpoint เดิมได้: {e}")

    # ย้ายไฟล์โปรไฟล์เก่าที่ไม่ใช่เป้าหมายแล้ว (เช่น Ambient ที่คัดออก หรือ Alias ที่ยุบรวมแล้ว) ไปเก็บสำรอง
    archived_old = archive_non_target_profiles(profiles_dir, whitelist_names)
    if archived_old > 0:
        print(f"🧹 [Profile Cleanup] ย้ายไฟล์โปรไฟล์เก่าที่ไม่อยู่ใน Active Whitelist ({archived_old} ไฟล์) ไปเก็บที่ _archived_non_targets/")

    def save_checkpoint_atomic():
        serializable_master = {
            c: {
                "name": d["name"],
                "gender_votes": d["gender_votes"],
                "age_votes": d["age_votes"],
                "number_votes": d.get("number_votes", []),
                "roles_observed": list(d["roles_observed"]),
                "personality_tag_counts": d["personality_tag_counts"],
                "relationships": d["relationships"]
            } for c, d in master_profiles.items()
        }
        tmp_cp = checkpoint_file + ".tmp"
        with open(tmp_cp, "w", encoding="utf-8") as cf:
            json.dump({
                "version": CHECKPOINT_VERSION,
                "max_lines_per_batch": max_lines_cfg,
                "active_whitelist_count": len(whitelist_names),
                "last_updated": time.time(),
                "completed_batch_ids": sorted(list(completed_batch_ids)),
                "master_profiles": serializable_master
            }, cf, ensure_ascii=False, indent=2)
        os.replace(tmp_cp, checkpoint_file)

    pair_lines = collect_pair_lines(triad_map, alias_lower_to_canonical)
    chars_with_self = collect_characters_with_self(
        triad_map,
        alias_lower_to_canonical=alias_lower_to_canonical,
        active_leader=scenes_data.get("active_party_leader", ""),
    )

    # ข้อสังเกตที่ prepare-triad เก็บมาพร้อมกันแล้ว: รวมผลได้เลยโดยไม่เรียก AI ซ้ำ (ใช้ AI pass เดิมด้วย --ai-pass)
    triad_ckpt = load_json_safe(triad_ckpt_path) or {}
    triad_scenes = None if (cli_args.ai_pass or cli_args.resynthesize_only) else load_triad_cast_scenes(
        os.path.join(logs_dir, "triad_resolution.jsonl"), triad_ckpt.get("completed_batches") or [])
    if triad_scenes is not None:
        master_profiles = {}
        for scene_id, scene_data in triad_scenes:
            merge_scene_results_into_master(master_profiles, scene_data, whitelist_names, alias_lower_to_canonical,
                                            scene_id=scene_id, taxonomy=taxonomy_data)
        completed_batch_ids = set()
        save_checkpoint_atomic()  # ให้ --resynthesize-only ใช้ผลชุดนี้ต่อได้
        n_id = record_minor_identities(triad_scenes, glossary_data, set(whitelist_names), alias_lower_to_canonical, taxonomy_data)
        if n_id:
            atomic_write_json(glossary_path, glossary_data)
            print(f"🧬 [Identity] เพศ/วัยจาก triad ของตัวละครที่ไม่มี profile -> glossary: {n_id} ตัว")
        saved_count = synthesize_and_save_profiles(
            master_profiles,
            whitelist_names,
            glossary_data,
            profiles_dir,
            taxonomy=taxonomy_data,
            canonical_alias_details=canonical_alias_details,
            chars_with_self=chars_with_self,
            pair_lines=pair_lines,
        )
        print(f"🎉 [Stage 2 Complete] สร้าง {saved_count} โปรไฟล์จากข้อสังเกตของ prepare-triad ({len(triad_scenes)} batches) โดยไม่เรียก AI ซ้ำ")
        print(f"   - Profiles Directory : {profiles_dir}\n")
        if not cli_args.skip_bio:
            _chain_bio_enrichment()
        return
    if not cli_args.ai_pass and not cli_args.resynthesize_only:
        print("ℹ️ [Profiles] ผล prepare-triad ยังไม่มีข้อสังเกตตัวละคร (ทำไว้ก่อนมีระบบนี้) -> ใช้ AI pass ของ prepare-profiles")

    # หากสั่ง --resynthesize-only หรือทำครบทุก Scene Batch แล้ว ให้สังเคราะห์ลงดิสก์ทันทีโดยไม่ต้องเปิด Bridge
    pending_batches = [b for b in scene_batches if b["batch_id"] not in completed_batch_ids]
    if cli_args.resynthesize_only or (not pending_batches and master_profiles):
        print("✅ [All Scene Batches Complete] สังเคราะห์และบันทึก Character Profiles จาก Checkpoint + taxonomy.json ทันที...")
        saved_count = synthesize_and_save_profiles(
            master_profiles,
            whitelist_names,
            glossary_data,
            profiles_dir,
            taxonomy=taxonomy_data,
            canonical_alias_details=canonical_alias_details,
            chars_with_self=chars_with_self,
            pair_lines=pair_lines,
        )
        print(f"🎉 [Stage 2 Complete] สังเคราะห์ Character Profiles สำเร็จ {saved_count} โปรไฟล์!")
        print(f"   - Profiles Directory : {profiles_dir}\n")
        return

    # 4. ตรวจสอบและรอ Bridge Server ให้พร้อม 100%
    wait_for_bridge_ready(BRIDGE_URL)

    batches_since_new_chat = 0

    def process_batch_no_skip(batch: Dict[str, Any], depth: int = 0) -> None:
        """
        ประมวลผล 1 Scene Batch ด้วยหลัก Adaptive Resilience & No-Skip Guarantee:
        - ลองสูงสุด 3 ครั้งพร้อมซ่อมแซม JSON อัตโนมัติและสลับ New Chat เมื่อเกิดข้อผิดพลาด
        - หากยังล้มเหลวและมีขนาด > 25 บรรทัด จะแบ่งครึ่ง (Bisect) ส่งวิเคราะห์ทั้งสองครึ่งอัตโนมัติ (ห้าม Skip เด็ดขาด!)
        """
        nonlocal batches_since_new_chat
        b_id = batch["batch_id"]
        max_attempts = 3
        last_err = None

        for attempt in range(1, max_attempts + 1):
            if batches_since_new_chat == 0 or batches_since_new_chat >= 8:
                print("    [🔄] Context Refresh: สั่งเปิด New Chat เพื่อสุขอนามัยของ Context Window...")
                trigger_new_chat(BRIDGE_URL)
                batches_since_new_chat = 0

            sys_prompt, usr_prompt = build_scene_prompt(batch, canonical_alias_details=canonical_alias_details, taxonomy=taxonomy_data)
            try:
                raw_response = call_chatgpt_api(usr_prompt, system_prompt=sys_prompt, bridge_url=BRIDGE_URL)
                report_bridge_response(raw_response, batch_id=b_id, command="prepare-profiles")
                scene_result = extract_json_object(raw_response)
                if not isinstance(scene_result.get("characters"), dict):
                    raise ValueError("Missing 'characters' object in JSON response.")

                merge_scene_results_into_master(
                    master_profiles,
                    scene_result,
                    whitelist_names,
                    alias_lower_to_canonical=alias_lower_to_canonical,
                    scene_id=batch["scene_id"],
                    taxonomy=taxonomy_data,
                )
                batches_since_new_chat += 1

                log_entry = {
                    "timestamp": time.time(),
                    "batch_id": b_id,
                    "scene_id": batch["scene_id"],
                    "characters": batch["characters"],
                    "line_count": len(batch["dialogues"]),
                    "raw_response": raw_response,
                }
                with open(log_file, "a", encoding="utf-8") as lf:
                    lf.write(json.dumps(log_entry, ensure_ascii=False) + "\n")
                return
            except Exception as ex:
                last_err = ex
                print(f"    ⚠️ [Attempt {attempt}/{max_attempts} Failed for {b_id}]: {ex}")
                if "raw_response" in locals() and raw_response:
                    preview = str(raw_response).replace("\n", "\\n")
                    print(f"       [Raw Preview]: {preview[:180]} ... {preview[-80:] if len(preview) > 180 else ''}")
                trigger_new_chat(BRIDGE_URL)
                batches_since_new_chat = 0
                time.sleep(3)

        # Adaptive Bisection (ห้าม Skip เด็ดขาดตาม [RULE_SYSTEM_PRINCIPLES])
        dlgs = batch["dialogues"]
        if len(dlgs) > 25 and depth < 4:
            mid = len(dlgs) // 2
            print(f"    ✂️ [Adaptive Bisect] แบ่ง {b_id} ({len(dlgs)} บรรทัด) เป็น 2 ส่วนย่อยเพื่อไม่ให้ข้ามข้อมูล...")
            half1 = dict(batch, batch_id=f"{b_id}_a", scene_id=f"{batch['scene_id']} [Part A]", dialogues=dlgs[:mid])
            half2 = dict(batch, batch_id=f"{b_id}_b", scene_id=f"{batch['scene_id']} [Part B]", dialogues=dlgs[mid:])
            process_batch_no_skip(half1, depth=depth + 1)
            process_batch_no_skip(half2, depth=depth + 1)
            return

        raise RuntimeError(f"Unrecoverable failure on batch {b_id} after retries & bisection: {last_err}")

    print("\n" + "=" * 80)
    print(f"🎬 [STAGE 2 ACTIVE] เริ่มวิเคราะห์บทสนทนารายซีนเต็มรูปแบบ ({len(pending_batches)}/{len(scene_batches)} Batches คงเหลือ)")
    print("=" * 80)

    for idx, batch in enumerate(scene_batches, start=1):
        b_id = batch["batch_id"]
        if b_id in completed_batch_ids:
            continue

        print(f"\n[{idx:03d}/{len(scene_batches):03d}] 🎬 กำลังวิเคราะห์ฉาก: {batch['scene_id']} ({batch.get('dialogue_line_count', len(batch['dialogues']))} บรรทัด)")
        print(f"    ตัวละครในฉากนี้ ({len(batch['characters'])}): {batch['characters']}")

        try:
            process_batch_no_skip(batch)
            completed_batch_ids.add(b_id)
            save_checkpoint_atomic()
            saved_count = synthesize_and_save_profiles(
                master_profiles,
                whitelist_names,
                glossary_data,
                profiles_dir,
                taxonomy=taxonomy_data,
                canonical_alias_details=canonical_alias_details,
                chars_with_self=chars_with_self,
                pair_lines=pair_lines,
            )
            print(f"    ✅ [Scene OK] บันทึก Checkpoint & อัปเดตโปรไฟล์เรียบร้อย ({saved_count} ตัวละคร | เสร็จแล้ว {len(completed_batch_ids)}/{len(scene_batches)})")
            report_progress(batches_done=len(completed_batch_ids), batch_id=b_id, command="prepare-profiles")
        except Exception as fatal_err:
            cat = classify_exception(fatal_err)
            print(f"\n❌ [ABORT - NO SKIP GUARANTEE] หยุดทำงานเพื่อป้องกันการข้ามข้อมูลที่ฉาก {b_id}: {fatal_err}")
            print(f"   💾 ความคืบหน้าก่อนหน้าทั้งหมดถูกบันทึกไว้แล้วที่: {checkpoint_file}")
            print("   👉 สามารถสั่งรัน 'python atf.py prepare-profiles' ซ้ำเพื่อ Resume ต่อจากจุดนี้ได้ทันที")
            report_command_finish(
                status=cat,
                error_category=cat,
                error_detail=format_exception_detail(fatal_err),
                command="prepare-profiles",
            )
            sys.exit(EXIT_CODE_API_BRIDGE_ERROR if cat == "api_bridge_error" else EXIT_CODE_SYSTEM_CRASH)

    print("\n" + "=" * 80)
    print("🎉 [Analysis Completed] วิเคราะห์บทสนทนาครบทุกซีน (Zero Truncation) และสังเคราะห์ Character Profiles สำเร็จ 100%!")
    print(f"   - Total Scene Batches: {len(scene_batches)}")
    print(f"   - Profiles Directory : {profiles_dir}")
    print(f"   - Checkpoint File    : {checkpoint_file}")
    print(f"   - Analysis Log File  : {log_file}")
    print("=" * 80)

    if not cli_args.skip_bio:
        _chain_bio_enrichment()


if __name__ == "__main__":
    main()
