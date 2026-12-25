#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ATF Universal Scene-Bounded AI Triad Resolver (Stage 1)
======================================================
[RULE_UNIVERSAL_PARADIGM & RULE_ZERO_HARDCODE COMPLIANT]
Resolves the Conversational Triad (Speaker, Listener, Third_Person, Role)
with 100% precision via ChatGPT Web Bridge.

Core Architectural Directives:
1. Strict Scene Isolation (ซีนใครซีนมัน):
   - Characters present are bounded strictly to the physical scene presence.
   - Listener and Third_Person MUST ONLY be chosen from entities present in that scene,
     or "Self" (monologue), "Player" (game prompt/system), or "None".
   - Entities outside the scene are strictly prohibited from leaking as listeners.
2. Contiguous Multi-Batch Context Memory:
   - When a scene exceeds the batch limit (~45-50 lines), it is split cleanly into parts.
   - Subsequent parts receive the preceding dialogue lines of the SAME scene as:
     [PREVIOUS CONTEXT IN THIS SCENE - FOR REFERENCE ONLY, DO NOT RE-ANALYZE].
   - Dialogues from different scenes are strictly prohibited from mixing.
3. State Persistence & Adaptive Resume:
   - Saves progress per batch / per scene into checkpoints/triad_resolution_checkpoint.json
   - Streams JSONL logs into logs/triad_resolution.jsonl
   - Resumeable at any time without data loss or re-analysis.
4. Bridge Rate-Limit Guard & Periodic New Chat:
   - Resets context every 8-10 turns to avoid token saturation and model drift.
"""

import os
import sys
import json
import hashlib
import time
import html
import urllib.request
import urllib.error

SRC_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if SRC_DIR not in sys.path:
    sys.path.insert(0, SRC_DIR)

from atf.tools.watchdog_telemetry import (
    EXIT_CODE_API_BRIDGE_ERROR,
    EXIT_CODE_SYSTEM_CRASH,
    classify_exception,
    report_bridge_response,
    report_command_finish,
    report_progress,
)
import re
import unicodedata
from typing import Dict, List, Any, Optional, Tuple
from collections import Counter, defaultdict

WORKSPACE_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../.."))
if WORKSPACE_ROOT not in sys.path:
    sys.path.insert(0, WORKSPACE_ROOT)

from atf.core.manifest_loader import get_manifest_path
MANIFEST_PATH = get_manifest_path(WORKSPACE_ROOT)
BRIDGE_URL = "http://127.0.0.1:8765"


from atf.core.manifest_loader import load_manifest


from atf.core.taxonomy_pronoun_engine import (
    PERSONALITY_TAGS,
    RELATION_ROLES,
    format_relationship_criteria,
    load_project_taxonomy,
)
from atf.core import text_conventions as tconv
from atf.core.bridge_client import call_chatgpt_api, check_bridge_status, trigger_new_chat, wait_for_bridge_ready











def _unwrap_json_payload(data: Any) -> Optional[List[Dict[str, Any]]]:
    """Normalize parsed JSON into a list of triad item dicts when possible."""
    if isinstance(data, list):
        return [it for it in data if isinstance(it, dict)]
    if isinstance(data, dict):
        if "csv_row" in data:
            return [data]
        for key in ("items", "results", "data", "dialogues", "triads"):
            val = data.get(key)
            if isinstance(val, list):
                return [it for it in val if isinstance(it, dict)]
    return None


def _sanitize_json_candidate(text: str) -> str:
    """Clean markdown wrappers, HTML entities, smart quotes, and trailing commas."""
    clean = html.unescape(text.strip())
    fence_match = re.search(r"```(?:json)?\s*([\s\S]*?)```", clean, re.IGNORECASE)
    if fence_match:
        clean = fence_match.group(1).strip()
    else:
        clean = re.sub(r"^```(?:json)?\s*", "", clean, flags=re.IGNORECASE)
        clean = re.sub(r"\s*```$", "", clean)

    clean = clean.replace("\u00a0", " ")
    clean = re.sub(r"\\\s*\r?\n", "\n", clean)
    # Remove trailing commas before } or ]
    clean = re.sub(r",\s*([\]}])", r"\1", clean)
    return clean.strip()


def _regex_rescue_triad_objects(text: str) -> List[Dict[str, Any]]:
    """Last-resort field-by-field rescue when LLM breaks JSON quotes/newlines inside reasoning."""
    matches = list(re.finditer(r'"csv_row"\s*:\s*(\d+)', text))
    if not matches:
        return []

    rescued: List[Dict[str, Any]] = []
    seen_rows = set()
    for idx, m in enumerate(matches):
        r_num = int(m.group(1))
        if r_num in seen_rows:
            continue
        start = m.start()
        end = matches[idx + 1].start() if idx + 1 < len(matches) else len(text)
        chunk = text[start:end]

        def _extract_str_field(field_name: str, default_val: str = "") -> str:
            fm = re.search(rf'"{field_name}"\s*:\s*"((?:\\.|[^"\\])*)"', chunk)
            if fm:
                try:
                    return json.loads(f'"{fm.group(1)}"', strict=False)
                except Exception:
                    return fm.group(1)
            return default_val

        spk = _extract_str_field("speaker")
        lis = _extract_str_field("listener")
        if spk or lis:
            seen_rows.add(r_num)
            rescued.append({
                "csv_row": r_num,
                "speaker": spk,
                "listener": lis,
                "third_person": _extract_str_field("third_person", "None"),
                "role": _extract_str_field("role", "Dialogue"),
                "reasoning": _extract_str_field("reasoning", "Recovered via structural regex parser"),
            })
    return rescued


def clean_json_response_with_summary(raw_text: str) -> Tuple[List[Dict[str, Any]], str]:
    """ทำความสะอาดและกู้คืน (triads_list, scene_summary) จากคำตอบของ LLM ด้วย Progressive Recovery"""
    if not raw_text or not raw_text.strip():
        raise ValueError("ได้รับข้อความว่างเปล่าจาก LLM")

    clean = _sanitize_json_candidate(raw_text)
    summary_text = ""

    # ดึง scene_summary ล่วงหน้า (เผื่อ JSON ด้านล่างถูกตัดทอน)
    sm = re.search(r'"scene_summary"\s*:\s*"((?:\\.|[^"\\])*)"', clean)
    if sm:
        try:
            summary_text = json.loads(f'"{sm.group(1)}"', strict=False).strip()
        except Exception:
            summary_text = sm.group(1).strip()

    # Stage 1: Direct strict=False parse (รองรับทั้ง {"scene_summary": ..., "triads": [...]} และ [...])
    try:
        parsed = json.loads(clean, strict=False)
        if isinstance(parsed, dict) and isinstance(parsed.get("scene_summary"), str):
            summary_text = parsed["scene_summary"].strip()
        unwrapped = _unwrap_json_payload(parsed)
        if unwrapped is not None and len(unwrapped) > 0:
            return unwrapped, summary_text
    except Exception:
        pass

    return clean_json_response(raw_text), summary_text


def extract_cast(raw_text: str) -> List[Dict[str, Any]]:
    """ดึง "cast" (ข้อสังเกตตัวละคร/ความสัมพันธ์รายฉาก) จากคำตอบ: ถ้า JSON ไม่สมบูรณ์คืน [] (prepare-profiles จะใช้ AI pass แทนสำหรับฉากนั้น)"""
    try:
        parsed = json.loads(_sanitize_json_candidate(raw_text or ""), strict=False)
    except Exception:
        return []
    cast = parsed.get("cast") if isinstance(parsed, dict) else None
    return [c for c in cast if isinstance(c, dict)] if isinstance(cast, list) else []


def clean_json_response(raw_text: str) -> List[Dict[str, Any]]:
    """ทำความสะอาดและกู้คืน JSON Array จากคำตอบของ LLM ด้วย Progressive Recovery 6 ขั้น"""
    if not raw_text or not raw_text.strip():
        raise ValueError("ได้รับข้อความว่างเปล่าจาก LLM")

    clean = _sanitize_json_candidate(raw_text)

    # Stage 1: Direct strict=False parse
    try:
        unwrapped = _unwrap_json_payload(json.loads(clean, strict=False))
        if unwrapped is not None and len(unwrapped) > 0:
            return unwrapped
    except Exception:
        pass

    # Stage 2: Extract [...] slice (or close truncated array)
    first_arr = clean.find("[")
    if first_arr != -1:
        last_arr = clean.rfind("]")
        arr_slice = clean[first_arr:last_arr + 1] if last_arr > first_arr else clean[first_arr:] + "]"
        arr_slice = re.sub(r",\s*([\]}])", r"\1", arr_slice)
        try:
            unwrapped = _unwrap_json_payload(json.loads(arr_slice, strict=False))
            if unwrapped is not None and len(unwrapped) > 0:
                return unwrapped
        except Exception:
            pass

    # Stage 3: Incremental JSONDecoder.raw_decode scan for individual { ... } objects
    decoder = json.JSONDecoder(strict=False)
    decoded_items: List[Dict[str, Any]] = []
    pos = 0
    while pos < len(clean):
        brace_idx = clean.find("{", pos)
        if brace_idx == -1:
            break
        try:
            obj, end_idx = decoder.raw_decode(clean, brace_idx)
            if isinstance(obj, dict) and "csv_row" in obj:
                decoded_items.append(obj)
            pos = end_idx
        except Exception:
            pos = brace_idx + 1

    if decoded_items:
        return decoded_items

    # Stage 4: Field-by-field regex rescue (survives unescaped quotes inside reasoning)
    rescued = _regex_rescue_triad_objects(clean)
    if rescued:
        print(f"    🛠️ [JSON Recovery] กู้คืนข้อมูลจาก JSON ที่ผิดรูปแบบได้ {len(rescued)} แถว!")
        return rescued

    raise ValueError(f"ไม่สามารถแปลงผลลัพธ์เป็น JSON ได้:\n{raw_text[:300]}...")


def load_glossary_characters(manifest: Dict[str, Any], output_dir: Optional[str] = None) -> List[str]:
    """โหลดรายชื่อตัวละครทั้งหมด (รวมตัวประกอบ) จาก tlas_glossary.json"""
    candidates = [
        manifest.get("output_glossary_json"),
        os.path.join(output_dir, "tlas_glossary.json") if output_dir else None,
        os.path.join(WORKSPACE_ROOT, "data", "tlas", "tlas_glossary.json"),
    ]
    for path in candidates:
        if path and os.path.exists(path):
            try:
                with open(path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                char_dict = data.get("Characters") or data.get("characters") or {}
                if isinstance(char_dict, dict):
                    return [str(k).strip() for k in char_dict.keys() if str(k).strip()]
            except Exception:
                pass
    return []


def normalize_triad_listener(
    lis: str,
    spk: str,
    presence: List[str],
    glossary_chars_set: Optional[set] = None
) -> str:
    """ตรวจสอบและจัดรูปแบบ listener โดยรองรับทั้งตัวละครเดี่ยว, หลายคนคั่นด้วยจุลภาค, Group, Self, Protagonist, Player, None"""
    raw = (lis or "").strip()
    special_vals = ("Self", "Player", "Protagonist", "None", "Group", "Other")
    if raw in special_vals:
        return raw

    allowed = set(presence)
    if glossary_chars_set:
        allowed.update(glossary_chars_set)

    parts = [p.strip() for p in raw.split(",") if p.strip()]
    valid_parts = []
    for p in parts:
        if p in allowed or p in special_vals:
            if p not in valid_parts:
                valid_parts.append(p)

    if len(valid_parts) > 1:
        valid_parts = [p for p in valid_parts if p != "None"] or ["None"]  # ส่วนอุทานไม่เพิ่มผู้รับสาร
    if valid_parts:
        return ", ".join(valid_parts)

    # Missing or invalid listener evidence must stay unknown. Picking the first
    # present character invents a relationship and can select the wrong pronouns.
    return "None"


_TRIAD_ACTOR_VAR_RE = re.compile(r"\\[Nn]\[(\d+)\]")


def _expand_triad_actor_vars(text: str, actor_id_map: Dict[str, str]) -> str:
    """แปลงตัวแปร \\N[id] ในบทสนทนาเป็นชื่อจริงเพื่อให้ LLM วิเคราะห์ผู้ฟัง/บุคคลที่ 3 ได้แม่นยำ 100%"""
    if not text or not actor_id_map or "\\" not in text:
        return text
    return _TRIAD_ACTOR_VAR_RE.sub(lambda m: actor_id_map.get(m.group(1), m.group(0)), text)


_FIRST_PERSON_RE = re.compile(r"\b(?:I|I'm|I've|I'll|I'd|my|mine|me|myself)\b")
_QUOTED_SPEECH_RE = re.compile(r'^["“「『].+["”」』][.!?~…]*$')


def classify_unattributed_line(text: str, pov_character: str = "") -> Tuple[str, str, str]:
    """
    จำแนกประโยคที่ไม่มี Speaker Tag (Unknown / "") แบบสากล:
      1. หากเป็นคำพูดในเครื่องหมายคำพูด ("..." / 「...」) -> ("AMBIGUOUS_DIALOGUE", "", "")
      2. หากมี marker บุรุษที่ 1 ที่รู้จัก (ปัจจุบันรวมรูปอังกฤษ) -> ("POV_MONOLOGUE", pov_character or "Protagonist", "Self")
      3. หากไม่มีหลักฐานภาษา/มุมมองชัด ให้คืน ambiguous เพื่อให้ triad AI วิเคราะห์ ไม่อนุมาน Narrator จากการไม่พบคำอังกฤษ
    """
    clean = (text or "").strip()
    if not clean:
        return "NARRATION_3RD", "Narrator", "None"

    if _QUOTED_SPEECH_RE.match(clean):
        return "AMBIGUOUS_DIALOGUE", "", ""

    outside_quotes = re.sub(r'["“「『][^"”」』]*["”」』]', "", clean)
    if _FIRST_PERSON_RE.search(outside_quotes):
        return "POV_MONOLOGUE", (pov_character or "Protagonist"), "Self"

    return "AMBIGUOUS_DIALOGUE", "", ""


from atf.core.speaker_tag_parser import _MYSTERY_SPEAKER_TAGS, is_masked_speaker  # noqa: E402
_RESERVED_SPEAKERS = {"Narrator", "System", "Protagonist", "Player", "Unknown", "Group"}


def is_locked_speaker(d: Dict[str, Any]) -> bool:
    """แถวที่ Engine ระบุชื่อผู้พูดชัดเจน: Speaker ถูกล็อกตาม Engine, AI ตัดสินแค่ Listener/Third_Person"""
    return d.get("speaker_locked") is not False and not is_masked_speaker(d.get("speaker") or "")


def map_protagonist(entry: Dict[str, Any], active_leader: str) -> None:
    """เกมที่รู้ตัวเอกแล้ว: "Protagonist" คือคนเดียวกับ active_leader (พูดกับตัวเอง -> Self)"""
    if not active_leader:
        return
    for key in ("speaker", "listener"):
        if entry.get(key) == "Protagonist":
            entry[key] = active_leader
    if entry.get("speaker") == entry.get("listener") == active_leader:
        entry["listener"] = "Self"


def enforce_triad_guardrails(
    target_dialogues: List[Dict[str, Any]],
    batch_results: Dict[str, Dict[str, Any]],
    resolved_triads: Dict[str, Dict[str, Any]],
    active_leader: str = "",
    locks: Optional[Dict[str, Dict[str, Any]]] = None,
    conventions: Optional[Dict[str, Dict[str, Any]]] = None,
    cast: Optional[List[str]] = None,
) -> None:
    """
    Post-LLM Logical Fact Guardrail (ไม่ใช้ Regex ทับการตีความ POV/บทสนทนาของ LLM):
      1. แถวที่มีชื่อตัวละครชัดเจนจาก Engine (orig_spk ไม่อยู่ใน mystery_tags) -> ล็อก Speaker ตาม Engine 100%
      2. แถวไร้ชื่อ/แท็กปริศนา ("", "Untagged", "???", "? ? ?") -> เคารพการวิเคราะห์เชิงความหมายของ LLM
         (ไม่บังคับทับด้วย active_leader หรือ Narrator เพื่อรองรับฉากสลับ POV และบทพูดที่ละประธาน)
      3. Disjointness & Self-Equality -> ห้าม Listener == Third_Person และห้าม Speaker == Listener (ที่ไม่ใช่ Self)
    """
    for d in target_dialogues:
        r_k = str(d.get("csv_row", d.get("row_idx", "")))
        entry = batch_results.get(r_k)
        if not entry:
            continue
        orig_spk = (d.get("speaker") or "").strip()
        orig_txt = str(d.get("clean_text") or d.get("raw_text") or d.get("text") or "").strip()

        if is_locked_speaker(d):
            if entry.get("speaker") != orig_spk:
                entry["speaker"] = orig_spk

        map_protagonist(entry, active_leader)

        if entry.get("speaker") == "Narrator":
            entry["listener"] = "None"
            if entry.get("role") == "Dialogue":
                entry["role"] = "Monologue"
        elif entry.get("speaker") == "System" and entry.get("listener") not in ("Player", "None", ""):
            # ข้อความระบบตัวจริงต้องไม่คุยกับตัวละครในเรื่อง (ถ้า Listener เป็นตัวละคร แสดงว่าไม่ใช่ System)
            if entry.get("role") == "System":
                entry["listener"] = "Player"
        elif entry.get("listener") == "Player" and entry.get("speaker") not in ("System", "Developer", "None", ""):
            entry["listener"] = active_leader or "Protagonist"

        if entry.get("listener") not in ("None", "") and entry.get("listener") == entry.get("third_person"):
            entry["third_person"] = "None"
        if entry.get("speaker") == entry.get("listener") and entry.get("listener") not in ("Self", "None", ""):
            entry["listener"] = "Self"
        # ธรรมเนียมที่เรียนจากเกมนี้เอง (ความหมายมั่นใจสูง ครอบทั้งบรรทัด): ความคิดในใจ = Self, ช่องทาง (SMS/โทรศัพท์...) ติดให้
        if conventions and orig_spk and entry.get("speaker") not in ("Narrator", "System"):
            for mk, meaning, conf in tconv.marker_meanings(d, conventions, cast or []):
                if conf != "high" or mk.startswith(("inner:", "prefix:")) and meaning == "inner_thought":
                    continue
                if meaning == "inner_thought":
                    entry["listener"], entry["role"] = "Self", "Monologue"
                elif meaning in tconv.CHANNEL_MEANINGS and not entry.get("channel"):
                    entry["channel"] = meaning
        # บรรทัดไร้คำ (มีแต่ …/！/？/สัญลักษณ์) ไม่ได้สื่อสารกับใคร: นิยามตายตัว ไม่ให้ LLM สุ่ม Self/คู่สนทนา
        if orig_spk and entry.get("speaker") not in ("Narrator", "System") and _line_body(orig_txt) and not re.search(r"[^\W\d_]", _line_body(orig_txt)):
            entry["listener"], entry["role"] = "None", "Monologue"
        if entry.get("listener") == "Self" and entry.get("role") == "Dialogue":
            entry["role"] = "Monologue"
        # แถวที่คนตรวจแล้ว: ใช้ค่าที่ล็อกไว้เสมอ (รวม --fresh) ตราบใดที่ข้อความแถวนั้นยังเหมือนเดิม
        lk = (locks or {}).get(r_k)
        if lk and lk.get("original") == orig_txt:
            entry.update({f: lk[f] for f in LOCK_FIELDS if f in lk})

        # [ADR-020] บันทึก Content-Key (original + tl_file) กำกับไว้ทุกแถวเพื่อป้องกัน Row-Shift Corruption 100%
        tl_f = str(d.get("tl_file") or "").replace("\\", "/")
        if orig_txt:
            entry["original"] = orig_txt
        if tl_f:
            entry["tl_file"] = tl_f

        resolved_triads[r_k] = entry


def build_triad_batches_from_packets(
    packets: List[Dict[str, Any]],
    active_leader: str = "",
    max_batch_size: int = 120,
    context_overlap: int = 6,
    glossary_chars: Optional[List[str]] = None,
    actor_id_map: Optional[Dict[str, str]] = None,
    pre_resolved_out: Optional[Dict[str, Dict[str, Any]]] = None,
    sample_only: bool = False,
    max_scenes_per_char: int = 3,
    conventions: Optional[Dict[str, Dict[str, Any]]] = None,
) -> List[Dict[str, Any]]:
    """
    จัดกลุ่มบทสนทนาเป็น Scene Batches อย่างกระชับและต่อเนื่อง (v2.0):
    1. Same-File Smart Packing: รวมฉากสั้นที่เรียงต่อกันในไฟล์เดียวกันเข้าเป็น Batch เดียว (สูงสุด max_batch_size บรรทัด)
       โดยคั่นด้วยหัวข้อ `--- SCENE: ... ---` ชัดเจน ลดจำนวนรอบยิง API ลง 60-75% โดยไม่เสียขอบเขตฉาก
    2. Story Group Tracking: ผูก `story_group` (โฟลเดอร์/ไฟล์) เพื่อส่งต่อ `scene_summary` ระหว่าง Batch ต่อเนื่อง
    3. Deterministic Pre-Resolution: ข้ามเฉพาะฉาก System/บรรยายล้วนที่ไม่มีบทสนทนาและไม่กำกวม
    """
    raw_scenes: List[Dict[str, Any]] = []
    glossary_list = glossary_chars or []
    actor_id_map = {str(k): str(v).strip() for k, v in (actor_id_map or {}).items() if str(v or "").strip()}
    char_scene_counts: Dict[str, int] = {}
    skipped_narration_scenes = 0
    nearby_of = nearby_speakers(packets, leader=active_leader)
    portrait_owner = learn_portrait_owners(packets)
    if conventions is None:  # ไม่มีไฟล์ธรรมเนียม: รู้แค่ว่ามีเครื่องหมายอะไร ความหมายให้ LLM อนุมานเอง
        conventions = {mk: {"count": v["count"], "meaning": ""} for mk, v in tconv.discover_markers(packets, glossary_list).items()}
    note_freq = Counter(n for p in packets for d in p.get("dialogues", [])
                        for n in (d.get("notes_before") or []) + (d.get("notes_after") or []))
    boilerplate = {n for n, c in note_freq.items() if c >= 20}  # โน้ตแม่แบบที่ซ้ำทั้งเกม ไม่ใช่ข้อมูลฉาก
    if portrait_owner:
        print(f"🖼️  [Stage] เรียนรู้ภาพตัวละครจากเกม: {len(portrait_owner)} ภาพ -> {len(set(portrait_owner.values()))} ตัวละคร")

    for pkt in packets:
        packet_id = pkt.get("packet_id", "Unknown")
        filename = (pkt.get("filename", "") or "").replace("\\", "/")
        dialogues = pkt.get("dialogues", [])
        explicit_spks = pkt.get("explicit_speakers") or pkt.get("speakers") or []

        if not dialogues:
            continue

        if pkt.get("is_system_data") or pkt.get("packet_type") == "SYSTEM_DATABASE":
            # ชื่อ/คำอธิบายจากฐานข้อมูล (ไอเทม, เมนู, แกลเลอรี): System -> Player เสมอ ไม่มีบทสนทนาให้วิเคราะห์
            if pre_resolved_out is not None:
                for d in dialogues:
                    row_id = str(d.get("csv_row", d.get("row_idx", "")))
                    if row_id:
                        pre_resolved_out[row_id] = {
                            "csv_row": d.get("csv_row"), "speaker": "System", "listener": "Player",
                            "third_person": "None", "role": "System",
                            "original": str(d.get("clean_text") or d.get("raw_text") or "").strip(),
                        }
            skipped_narration_scenes += 1
            continue

        combined_scene_text = "\n".join(
            f"{d.get('raw_text', '')} {d.get('clean_text', '')} {d.get('text', '')}" for d in dialogues
        )
        is_carried_tl = os.path.basename(filename).startswith("atf_carried_")
        has_glossary_mention = bool(glossary_list and any(len(g_name) >= 2 and g_name in combined_scene_text for g_name in glossary_list))
        has_dialogue_cues = any(ch in combined_scene_text for ch in ("?", "!", "¿", "¡", "—", "「", "」", "『", "』"))

        # ข้ามเฉพาะฉากที่ไม่มีบทพูดของตัวละครเลย ไม่มีชื่อตัวละคร ไม่มีเครื่องหมายบทสนทนา และไม่กำกวม
        if (
            not is_carried_tl
            and not has_glossary_mention
            and not has_dialogue_cues
            and not explicit_spks
            and all(d.get("speaker") in ("Untagged", "Choice", "System", "", None) for d in dialogues)
        ):
            all_deterministic = True
            scene_det_map: Dict[str, Dict[str, Any]] = {}
            for d in dialogues:
                row_id = str(d.get("csv_row", d.get("row_idx", "")))
                txt = d.get("raw_text") or d.get("clean_text") or d.get("text") or ""
                kind, det_spk, det_lst = classify_unattributed_line(txt, pov_character=active_leader)
                if kind == "AMBIGUOUS_DIALOGUE":
                    all_deterministic = False
                    break
                if row_id:
                    scene_det_map[row_id] = {
                        "speaker": det_spk,
                        "listener": det_lst,
                        "third_person": "None",
                        "role": "Monologue" if det_lst == "Self" else "System",
                    }
            if all_deterministic:
                if pre_resolved_out is not None:
                    pre_resolved_out.update(scene_det_map)
                skipped_narration_scenes += 1
                continue

        if sample_only and explicit_spks:
            needs_sample = any(char_scene_counts.get(s, 0) < max_scenes_per_char for s in explicit_spks)
            if not needs_sample:
                continue
            for s in explicit_spks:
                char_scene_counts[s] = char_scene_counts.get(s, 0) + 1

        mentioned_in_scene = []
        if actor_id_map and "\\" in combined_scene_text:
            for aid in _TRIAD_ACTOR_VAR_RE.findall(combined_scene_text):
                a_name = actor_id_map.get(aid)
                if a_name and a_name not in mentioned_in_scene:
                    mentioned_in_scene.append(a_name)
        if glossary_list:
            for g_name in glossary_list:
                if len(g_name) >= 2 and g_name in combined_scene_text and g_name not in mentioned_in_scene:
                    mentioned_in_scene.append(g_name)

        scene_presence = list(dict.fromkeys(
            explicit_spks + ([active_leader] if active_leader else []) + mentioned_in_scene
        ))
        # คนที่เกมวาง/แสดงในฉากแม้ไม่พูด: จากภาพตัวละครบนจอ และคำสั่งจัดฉากที่มีชื่อตัวละคร
        scene_notes = " ".join(n for d in dialogues for n in (d.get("notes_before") or []) + (d.get("notes_after") or []))
        on_stage = [portrait_owner[img] for img in re.findall(r"\\[A-Za-z]+\d+\[([^\]]+)\]", combined_scene_text) if img in portrait_owner]
        on_stage += [g for g in glossary_list if len(g) >= 2 and g in scene_notes]
        on_stage = [c for c in dict.fromkeys(on_stage) if c not in scene_presence]
        scene_presence += on_stage

        loc_name = pkt.get("location") or filename
        sw_name = pkt.get("story_switch") or ""
        ev_name = pkt.get("event_name") or pkt.get("event_context") or ""
        loc_desc_parts = [loc_name]
        if ev_name and ev_name != loc_name:
            loc_desc_parts.append(ev_name)
        if sw_name and sw_name not in ("Default", "Ambient", "Sequential"):
            loc_desc_parts.append(f"Switch: {sw_name}")
        scene_location_desc = " | ".join(loc_desc_parts)
        story_group = os.path.dirname(filename) or filename

        raw_scenes.append({
            "packet_id": packet_id,
            "nearby": nearby_of.get(packet_id, []),
            "filename": filename,
            "story_group": story_group,
            "location": scene_location_desc,
            "presence": scene_presence,
            "on_stage": on_stage,
            "dialogues": dialogues,
        })

    # Smart Packing: รวมฉากสั้นในไฟล์เดียวกัน (และแบ่งฉากยาวเกิน max_batch_size พร้อม overlap)
    batches: List[Dict[str, Any]] = []
    pack_buf: List[Dict[str, Any]] = []
    pack_lines = 0
    pack_file = ""

    def _flush_pack() -> None:
        nonlocal pack_buf, pack_lines, pack_file
        if not pack_buf:
            return
        all_dlgs: List[Dict[str, Any]] = []
        merged_presence: List[str] = []
        for seg in pack_buf:
            all_dlgs.extend(seg["dialogues"])
            for c in seg["presence"] + seg.get("nearby", []):  # ชื่อ Nearby ใช้เป็นผู้ฟังได้
                if c not in merged_presence:
                    merged_presence.append(c)
        first_seg, last_seg = pack_buf[0], pack_buf[-1]
        b_id = first_seg["packet_id"] if len(pack_buf) == 1 else f"{first_seg['packet_id']}..{last_seg['packet_id'].split('__')[-1]}"
        loc_lbl = first_seg["location"] if len(pack_buf) == 1 else f"{os.path.basename(pack_file) or first_seg['location']} ({len(pack_buf)} scenes)"
        batches.append({
            "batch_id": b_id,
            "scene_id": first_seg["packet_id"],
            "story_group": first_seg["story_group"],
            "location": loc_lbl,
            "scene_presence": merged_presence,
            "known_cast": glossary_list,
            "active_leader": active_leader,
            "actor_id_map": actor_id_map,
            "previous_context": [],
            "scene_segments": list(pack_buf),
            "target_dialogues": all_dlgs,
            "conventions": conventions,
            "boilerplate_notes": boilerplate,
            "range_desc": f"Rows {all_dlgs[0].get('csv_row', '?')}..{all_dlgs[-1].get('csv_row', '?')} ({len(all_dlgs)} lines)",
        })
        pack_buf = []
        pack_lines = 0
        pack_file = ""

    for sc in raw_scenes:
        sc_len = len(sc["dialogues"])
        if sc_len > max_batch_size:
            _flush_pack()
            num_chunks = (sc_len + max_batch_size - 1) // max_batch_size
            for chunk_idx in range(num_chunks):
                start = chunk_idx * max_batch_size
                end = min(start + max_batch_size, sc_len)
                chunk_dlgs = sc["dialogues"][start:end]
                prev_ctx = sc["dialogues"][max(0, start - context_overlap):start] if start > 0 else []
                seg = dict(sc, dialogues=chunk_dlgs)
                batches.append({
                    "batch_id": f"{sc['packet_id']}_Part{chunk_idx + 1:02d}",
                    "scene_id": sc["packet_id"],
                    "story_group": sc["story_group"],
                    "location": f"{sc['location']} (Part {chunk_idx + 1}/{num_chunks})",
                    "scene_presence": sc["presence"] + sc.get("nearby", []),
                    "known_cast": glossary_list,
                    "active_leader": active_leader,
                    "actor_id_map": actor_id_map,
                    "previous_context": prev_ctx,
                    "scene_segments": [seg],
                    "target_dialogues": chunk_dlgs,
                    "conventions": conventions,
                    "boilerplate_notes": boilerplate,
                    "range_desc": f"Rows {chunk_dlgs[0].get('csv_row', '?')}..{chunk_dlgs[-1].get('csv_row', '?')} (Lines {start+1}..{end}/{sc_len})",
                })
        else:
            # 1 ฉาก = 1 batch (ไม่ให้ LLM ต้องแยกหลายเหตุการณ์ในคำถามเดียว); รวมได้เฉพาะฉากสั้นมาก (บทพูดลอยของ NPC)
            if pack_buf and (sc["filename"] != pack_file or pack_lines + sc_len > max_batch_size
                             or sc_len > 3 or pack_lines > 3 * len(pack_buf)):
                _flush_pack()
            pack_buf.append(sc)
            pack_lines += sc_len
            pack_file = sc["filename"]

    _flush_pack()

    if skipped_narration_scenes > 0:
        print(f"⚡ [Smart Scene Filter] ข้ามฉากบรรยาย/ความคิดล้วนที่ไม่ต้องใช้ AI: {skipped_narration_scenes} ฉาก")
    return batches


def nearby_speakers(packets: List[Dict[str, Any]], radius: int = 2, leader: str = "") -> Dict[str, List[str]]:
    """packet_id -> ผู้พูดของอีเวนต์อื่นในแมพเดียวกันที่วางห่างไม่เกิน radius ช่อง (NPC ที่นั่ง/ยืนอยู่ด้วยกัน คุยกันเองได้)
    เฉพาะอีเวนต์ที่ NPC ตัวเดียวพูด (ไม่ใช่ตัวเอก) — ฉากเนื้อเรื่องหลายคนมีผู้ฟังอยู่ในฉากแล้ว
    ใช้ได้เฉพาะ engine ที่มีพิกัดอีเวนต์ (RPGM x,y); ไม่มีพิกัด = ไม่มีรายการ"""
    placed = [p for p in packets if isinstance(p.get("x"), int) and isinstance(p.get("y"), int)
              and [n for n in (p.get("explicit_speakers") or []) if n != leader]]
    out: Dict[str, List[str]] = {}
    for p in placed:
        own = set(p["explicit_speakers"])
        if len(own) != 1 or leader in own:
            continue
        names: List[str] = []
        for q in placed:
            if (q.get("filename") == p.get("filename") and q.get("event_id") != p.get("event_id")
                    and max(abs(q["x"] - p["x"]), abs(q["y"] - p["y"])) <= radius):
                names.extend(n for n in q["explicit_speakers"] if n not in own and n != leader and n not in names)
        if names:
            out[p["packet_id"]] = names
    return out


def batch_segments(batch: Dict[str, Any], dlgs: Optional[List[Dict[str, Any]]] = None) -> List[Dict[str, Any]]:
    """ฉากของ batch (เฉพาะบรรทัดใน dlgs ถ้าระบุ) — ใช้ตอนแบ่งครึ่ง/ซ่อม เพื่อไม่ให้ฉากหลายฉากถูกรวมเป็นก้อนเดียว"""
    segs = batch.get("scene_segments") or [{
        "packet_id": batch.get("scene_id", ""), "location": batch.get("location", "Scene"),
        "presence": batch.get("scene_presence", []), "dialogues": batch.get("target_dialogues", []),
    }]
    if dlgs is None:
        return segs
    keep = {str(d.get("csv_row")) for d in dlgs}
    out = []
    for seg in segs:
        part = [d for d in seg.get("dialogues", []) if str(d.get("csv_row")) in keep]
        if part:
            out.append(dict(seg, dialogues=part))
    return out


def extract_scene_summaries(raw_text: str, batch: Dict[str, Any]) -> Dict[str, str]:
    """{packet_id: สรุป} จาก "scene_summaries" (ป้าย S1, S2… ตามลำดับฉากใน prompt);
    คำตอบรูปแบบเก่าที่มีแค่ "scene_summary" ก้อนเดียว ใช้ได้เฉพาะ batch ที่มีฉากเดียว"""
    pids = [seg.get("packet_id") or batch.get("scene_id", "") for seg in batch_segments(batch)]
    try:
        parsed = json.loads(_sanitize_json_candidate(raw_text or ""), strict=False)
    except Exception:
        parsed = None
    out: Dict[str, str] = {}
    if isinstance(parsed, dict):
        for it in parsed.get("scene_summaries") or []:
            if not isinstance(it, dict):
                continue
            m = re.fullmatch(r"S(\d+)", str(it.get("scene") or "").strip())
            text = str(it.get("summary") or "").strip()
            if m and text and 1 <= int(m.group(1)) <= len(pids):
                out[pids[int(m.group(1)) - 1]] = text
        legacy = str(parsed.get("scene_summary") or "").strip()
        if not out and legacy and len(set(pids)) == 1:
            out[pids[0]] = legacy
    return out


_TAXONOMY_CACHE: Dict[str, Any] = {}


def _triad_taxonomy() -> Dict[str, Any]:
    if not _TAXONOMY_CACHE:
        _TAXONOMY_CACHE.update(load_project_taxonomy())
    return _TAXONOMY_CACHE


_THOUGHT_BRACKET_RE = re.compile(r"^\s*[（(][^（）()]+[）)]\s*$", re.S)


def thought_marker_hint(dialogues: List[Dict[str, Any]]) -> str:
    """เกมที่เขียนความคิดในใจไว้ใน （…） (นับจากบรรทัดของผู้พูดที่มีชื่อในชุดนี้ >= 2 บรรทัด):
    บอก LLM ว่าบรรทัดที่ไม่มีวงเล็บคือพูดออกเสียง — ไม่งั้นมันเดาว่าประโยคบุรุษที่ 1 เป็นความคิด (Self)"""
    n = 0
    for d in dialogues:
        txt = re.sub(r"\\[A-Za-z]+\d*(?:\[[^\]]*\]|<[^>]*>)?", "", str(d.get("clean_text") or d.get("raw_text") or ""))
        if (d.get("speaker") or "").strip() and _THOUGHT_BRACKET_RE.match(txt):
            n += 1
    if n < 2:
        return ""
    return (" In THIS game a character's inner thoughts are written inside brackets like （…） or (…); "
            "a named character's line WITHOUT such brackets is spoken aloud (bracketed sound effects excepted).")


LOCK_FIELDS = ("speaker", "listener", "third_person", "role")
_CTRL_RE = re.compile(r"\\[A-Za-z]+\d*(?:\[[^\]]*\]|<[^>]*>)?")
_NON_SPEAKERS = ("", "Untagged", "System", "Choice", "Narrator", "None")


def _line_body(text: Any) -> str:
    return _CTRL_RE.sub("", str(text or "")).strip()


def _named_lines(packets: List[Dict[str, Any]]):
    for p in packets:
        for d in p.get("dialogues", []):
            if (d.get("speaker") or "").strip() not in _NON_SPEAKERS:
                yield d


def learn_portrait_owners(packets: List[Dict[str, Any]], min_lines: int = 30, min_purity: float = 0.9) -> Dict[str, str]:
    """เรียนรู้จากตัวเกมเองว่าภาพตัวละคร (โค้ดแบบ \\X<n>[ภาพ]) เป็นของใคร:
    หาโค้ดที่ชี้ช่องภาพของผู้พูด (\\Y[n]) จากสถิติ ช่องไหนตรงกับชื่อผู้พูดสม่ำเสมอที่สุด (ไม่ผูกชื่อโค้ดของปลั๊กอินใด)"""
    img_re, num_re = re.compile(r"\\([A-Za-z]+)(\d+)\[([^\]]+)\]"), re.compile(r"\\([A-Za-z]+)\[(\d+)\]")
    fam: Dict[Tuple[str, str], Dict[str, Counter]] = defaultdict(lambda: defaultdict(Counter))
    for d in _named_lines(packets):
        t = str(d.get("clean_text") or "")
        slots = {(c, n): img for c, n, img in img_re.findall(t)}
        for code, n in num_re.findall(t):
            for (c, sn), img in slots.items():
                if sn == n:
                    fam[(code, c)][img][d["speaker"].strip()] += 1
    best = None
    for m in fam.values():
        hits = sum(sum(c.values()) for c in m.values())
        pure = sum(c.most_common(1)[0][1] for c in m.values())
        if hits >= min_lines and pure / hits >= min_purity and (best is None or hits > best[0]):
            best = (hits, m)
    if not best:
        return {}
    return {img: c.most_common(1)[0][0] for img, c in best[1].items()
            if sum(c.values()) >= 2 and c.most_common(1)[0][1] / sum(c.values()) >= 0.8}


def _norm_listener(e: Dict[str, Any]) -> Tuple[str, str]:
    body = _line_body(e.get("original"))
    if body and not re.search(r"[^\W\d_]", body) and e.get("speaker") not in ("Narrator", "System"):
        return ("None", "Monologue")  # นิยามบรรทัดไร้คำ ใช้กับทุกฝั่ง
    return (str(e.get("listener")), str(e.get("role")))


def _same_listener(a: str, b: str) -> bool:
    # ผู้ฟังหลายคน: ลำดับไม่สำคัญ และ 'Group' เท่ากับผู้ฟังตั้งแต่ 2 คนขึ้นไป
    sa, sb = ({x.strip() for x in v.split(",") if x.strip()} for v in (a, b))
    return sa == sb or ("Group" in sa | sb and len(sa | sb - {"Group"}) >= 2 and len(sa) + len(sb) >= 3)


def disagreeing_rows(runs: List[Dict[str, Dict[str, Any]]]) -> set:
    """แถวที่รอบต่างๆ ตอบผู้ฟังไม่ตรงกัน -> ถามซ้ำเฉพาะแถวเหล่านี้แล้วใช้เสียงข้างมาก"""
    keys = set().union(*runs) if runs else set()
    return {k for k in keys if len({frozenset(x.strip() for x in _norm_listener(r[k])[0].split(",")) for r in runs if isinstance(r.get(k), dict)}) > 1}


def majority_entry(cands: List[Dict[str, Any]]) -> Dict[str, Any]:
    """เลือกคำตอบที่ผู้ฟังซ้ำมากที่สุด; เสมอ -> คำตอบล่าสุด (ตัวสุดท้ายในรายการ)"""
    keyed = [(frozenset(x.strip() for x in _norm_listener(c)[0].split(",")), c) for c in cands if isinstance(c, dict)]
    count = Counter(k for k, _ in keyed)
    best = max(count.values())
    return [c for k, c in keyed if count[k] == best][-1]


def score_triad_eval(map_path: str, gold_path: str, report_path: str) -> Dict[str, Any]:
    """เทียบผล Triad รอบทดสอบกับเฉลยที่คนตรวจแล้ว (triad_locks.json) และกับรอบทดสอบอื่นในโฟลเดอร์เดียวกัน"""
    with open(map_path, encoding="utf-8") as f:
        got = json.load(f)
    with open(gold_path, encoding="utf-8") as f:
        gold = json.load(f)

    alias = {}  # ชื่อแฝงที่ยืนยันแล้ว (alias_mapping.json) นับเป็นคนเดียวกับชื่อหลัก
    try:
        with open(os.path.join(os.path.dirname(gold_path), "alias_mapping.json"), encoding="utf-8") as f:
            am = json.load(f)
        alias.update({a: c for c, al in (am.get("manual_aliases") or {}).items() for a in al})
        alias.update({x["alias"]: x["canonical"] for x in am.get("confirmed_aliases") or [] if x.get("alias")})
    except (OSError, ValueError):
        pass

    def norm(e: Dict[str, Any]) -> Tuple[str, str]:
        lis, role = _norm_listener(e)
        return (", ".join(alias.get(x.strip(), x.strip()) for x in lis.split(",")), role)
    same = _same_listener
    rows = [k for k, g in gold.items() if g.get("role") != "System" and g.get("speaker") not in ("System",)
            and isinstance(got.get(k), dict)]
    miss = [{"row": int(k), "text": _line_body(gold[k].get("original"))[:60], "speaker": gold[k].get("speaker"),
             "gold": norm(gold[k])[0], "got": norm(got[k])[0], "evidence": got[k].get("reasoning", "")}
            for k in rows if not same(norm(gold[k])[0], norm(got[k])[0])]
    report: Dict[str, Any] = {"rows": len(rows), "listener_correct": len(rows) - len(miss),
                              "accuracy": round(1 - len(miss) / max(1, len(rows)), 4),
                              "extras": {f: sum(1 for k in rows if got[k].get(f)) for f in ("parts", "quotes", "group", "listener_desc", "channel", "speaker_fix")},
                              "mismatches": sorted(miss, key=lambda m: m["row"])}
    ev_dir = os.path.dirname(map_path)
    for other in sorted(os.listdir(ev_dir)):
        op = os.path.join(ev_dir, other)
        if other.endswith("_map.json") and os.path.abspath(op) != os.path.abspath(map_path):
            with open(op, encoding="utf-8") as f:
                o = json.load(f)
            both = [k for k in rows if isinstance(o.get(k), dict)]
            agree = sum(same(norm(o[k])[0], norm(got[k])[0]) for k in both)
            report.setdefault("agreement_with_other_runs", {})[other] = round(agree / max(1, len(both)), 4)
    with open(report_path, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=1)
    print(f"📏 [Eval] ผู้ฟังถูกตามเฉลย {report['listener_correct']}/{report['rows']} = {report['accuracy']:.2%} | ผิด {len(miss)} แถว")
    for name, agr in (report.get("agreement_with_other_runs") or {}).items():
        print(f"📏 [Eval] ตรงกับรอบ {name}: {agr:.2%}")
    print(f"📄 [Eval] รายงาน: {report_path}")
    return report


def build_triad_locks(resolved: Dict[str, Dict[str, Any]], rows: str) -> Dict[str, Dict[str, Any]]:
    """ล็อกผล Triad ปัจจุบันของแถวที่ตรวจแล้ว (rows = 'all' หรือ '12,15,20') ผูกกับข้อความต้นฉบับกันแถวเลื่อน"""
    want = None if rows.strip().lower() == "all" else {r.strip() for r in rows.split(",") if r.strip()}
    return {k: dict({f: e.get(f) for f in LOCK_FIELDS}, original=e["original"])
            for k, e in resolved.items()
            if isinstance(e, dict) and e.get("original") and (want is None or k in want)}


def spoken_self_rows(batch: Dict[str, Any], resolved: Dict[str, Dict[str, Any]]) -> set:
    """แถวที่ผลเดิมเป็น Self แต่ผู้พูดมีชื่อและบรรทัดไม่ได้อยู่ในวงเล็บความคิดทั้งบรรทัด (เป้าหมายของ --recheck-self)"""
    out = set()
    for d in batch.get("target_dialogues", []):
        k = str(d.get("csv_row", d.get("row_idx", "")))
        txt = re.sub(r"\\[A-Za-z]+\d*(?:\[[^\]]*\]|<[^>]*>)?", "", str(d.get("clean_text") or ""))
        if (resolved.get(k) or {}).get("listener") == "Self" and (d.get("speaker") or "").strip() and not _THOUGHT_BRACKET_RE.match(txt):
            out.add(k)
    return out


def build_triad_prompt(batch: Dict[str, Any], prior_summary: str = "", taxonomy: Optional[Dict[str, Any]] = None) -> Tuple[str, str]:
    """สร้าง System Prompt ที่กระชับและ User Prompt แบบบทละคร (Screenplay) พร้อมบริบทก่อนหน้า"""
    presence = batch["scene_presence"]
    presence_str = ", ".join(presence)
    known_cast = [c for c in (batch.get("known_cast") or []) if c]
    cast_line = f"\nKnown Cast (from game glossary): [{', '.join(known_cast)}]" if known_cast else ""
    active_leader = (batch.get("active_leader") or "").strip()
    prev_ctx = batch.get("previous_context") or []
    actor_id_map = batch.get("actor_id_map") or {}
    segments = batch_segments(batch)
    thought_hint = tconv.conventions_prompt(batch["conventions"]) if batch.get("conventions") else ""

    pov_hint = (
        f"Default POV character (when untagged lines reflect inner thoughts or 1st-person scene observations, even if 'I' is omitted): {active_leader} (switch if scene context clearly shows another POV or objective 3rd-person Narrator)."
        if active_leader else
        "For (untagged) lines: analyze turn-taking, scene header, pronouns, and dialogue cues to identify WHICH character from Present or Known Cast is speaking (or 'Protagonist' for unnamed 1st-person POV). Use 'Narrator' ONLY for objective 3rd-person narration, and 'System' ONLY for genuine UI/menu/system messages—NEVER leave speaker as '(untagged)' or default spoken dialogue to 'System'."
    )

    criteria_str, rel_schema = format_relationship_criteria(taxonomy or _triad_taxonomy())
    rel_schema = " ".join(line.strip() for line in rel_schema.splitlines())
    per_tags = "|".join(PERSONALITY_TAGS)
    rel_roles = "|".join(RELATION_ROLES)

    system_prompt = f"""You are a Dialogue Pragmatics & Conversational Triad Analyst for narrative games.
Treat speaker_locked=true Ren'Py tag evidence and Python evidence marked locked=true as direct speaker evidence. Unknown Ren'Py say identifiers, unlocked Python/table defaults, source_ref, and table_key are clues only; do not promote them to a confirmed speaker without dialogue evidence.
If locked evidence conflicts, keep the speaker unresolved rather than choosing the first candidate.
Each `--- SCENE Sn ---` block is a SEPARATE event with its own time, place and situation. Analyse each block on its own: read its lines sequentially and use surrounding lines IN THE SAME BLOCK, turn-taking, questions/answers, emotional reactions, and PRIOR CONTEXT to understand WHO is communicating WHAT to WHOM. Never carry speakers, listeners, mood or events from one block into another.{cast_line}

For each line [row_id], resolve:
- speaker: Who speaks/thinks/narrates the line. Keep named speakers as-is. For masked speakers ('???'/'Unknown'/etc.) or '(untagged)' lines, use any [var=..., image=...] hint, scene header, Known Cast, or dialogue/turn-taking clues to resolve the true speaker (e.g., from Present or Known Cast, or 'Protagonist' if unnamed 1st-person POV). Use 'Narrator' for 2nd/3rd-person narration and 'System' only for UI/meta. Use comma-separated names if speaking in unison.
- listener: Who is being addressed—choose from the scene's Present list or Known Cast (or a newly resolved speaker in this scene), or 'Protagonist' (when a character speaks in-story to the unnamed player character / 2nd-person 'you' without addressing another cast member), 'Group' (multiple/crowd), 'Self' (inner thought/POV observation/soliloquy), 'Player' (out-of-story UI/menu prompt), 'Other' (a receiver who is NOT a named cast member: an unnamed phone caller, the dead, an imagined person, an animal, an object—then give listener_desc). A text message, letter or call to a named cast member has that member as listener (plus channel), even when they are elsewhere, or 'None' (no receiver: pure sound, interjection, Narrator narration). Comma-separate if addressing 2+ specific people.
- third_person: Any entity talked ABOUT or asked about who is NEITHER speaker NOR listener (comma-separated if multiple), else 'None'.
- role: 'Dialogue' (communicating to another character/Protagonist), 'Monologue' (inner thought/POV/Narrator narration), or 'System' (UI/choice/meta).
- channel (optional, omit for ordinary face-to-face speech or thought): text_message | phone | written | broadcast | off_screen_voice.
- parts (ONLY when one line addresses different people in different parts): [{{"src":"<exact source substring>","to":"<listener>"}}] in order; interjection parts are left out.
- quotes (ONLY when the line quotes or imitates someone else's words, real or imagined): [{{"src":"<exact source substring of the quoted words>","voice":"<whose words/voice>"}}].
- group (ONLY when listener='Group'): {{"who":"<who the group is, e.g. audience, citizens, students, gym members>","gender":"MALE|FEMALE|MIXED|UNKNOWN","stance":"respect|polite|senior|close|rough"}} — the speaker's stance toward that group (respect=honouring, senior=elder/teacher to juniors, close=friends/peers, rough=contempt or coarse).
- listener_desc (ONLY when listener='Other'): who receives it, max 6 words.
- speaker_fix (RARE, only when the text clearly cannot be the tagged speaker, e.g. a male first-person narration under a female name tag): {{"name":"<cast name>","evidence":"<max 12 words>"}}. Keep speaker as tagged.
- evidence: for EVERY line, max 12 words naming what decides speaker/listener (e.g. "next line B answers", "note: watches from entrance", "bracketed thought", "vocative ○○さん"). Write it before choosing.

Indented `(note: …)` lines are the game developer's own stage directions and staging commands for the lines around them (who is where, who faces or watches whom, phone calls, what happens). Treat them as facts; never output triads for them. `On stage` names characters the game shows or places in the scene even if they never speak: they can be listeners or hidden observers.

Names: copy character names EXACTLY as written in the Present list / Known Cast / script (original script and spelling, never translated or romanized). Any other name is rejected.

Key Principles:
1. {pov_hint}
2. Inner thoughts and silent observations (even ones describing another character) have listener='Self', role='Monologue', and that character in third_person—NOT listener. But a line SPOKEN ALOUD during an exchange is Dialogue to the person in that exchange even when it is about the speaker's own feelings, plans or body ("I thought I had let you down", "I can't keep up", "I'm out of confidence"): evidence = the other person answers or reacts to it next, it continues the speaker's own previous line to them, or it uses a vocative/2nd person/question aimed at them. Reactions spoken aloud to someone who is physically there and engaged with the speaker right now (not someone who only sent a message or photo)—to what that person just said, did, served or showed (tasting the tea they made, struggling while they teach, getting nervous while they explain, a remark meant to pressure them)—are Dialogue to that person, not 'Self'. Use 'Self' for spoken lines only when clearly a mutter or aside the others are not meant to hear. Balance: a listener needs a RECEIVER who is actually there (present, on stage, on the phone/message) AND evidence (an answer, a vocative, 2nd person, a request/question to them, or continuing a reply). A character alone, or remarks nobody answers and that are not aimed at anyone (e.g. a housewife commenting on her chores while her husband is elsewhere), stay 'Self'. Words to an absent/dead/imagined person are 'Other' with listener_desc—never re-target them to someone present.{thought_hint}
2b. Listener = who RECEIVES a message, so judge each part of a line separately: pure vocalizations with no message (panting, gasps, grunts and effort sounds like 'よいしょ', moans, laughter, and climax cries such as 'イク'/'出る'/'くる' even when they are words—they address nobody, not even the speaker) and standalone interjections or curses ('くそっ', 'ちくしょう', 'やばっ', 'あっ', 'えっ') have NO receiver—a line made only of these has listener='None', role='Monologue'. Parts with real sentence structure that address someone set the listener. If one line addresses several people in turn (e.g. "Damn—I never meant that, A. You get it too, right, B?"), listener = all of them comma-separated ("A, B"); never add 'None' to a list—an interjection part simply adds nobody.
3. A block where one NPC speaks alone is usually a bark heard when the protagonist walks up: listener = the protagonist only if the line addresses the person approaching; if it clearly talks to or answers someone in that block's `Nearby` list (NPCs placed right next to this one), use that NPC; a mutter to nobody = 'Self'. For 'listener', never guess an absent cast member when the speaker is actually talking to the unnamed 2nd-person player character—use 'Protagonist' instead. For 'Narrator', ALWAYS set listener='None' and role='Monologue'. A line that is only a sound effect or onomatopoeia (often bracketed, often untagged) has listener='None', role='Monologue'—never 'Self'; its speaker is the character whose voice or body MAKES the sound (panting, a kiss, a body's fluids or movement → that character, judged from the surrounding lines and notes); only sounds with no character source (objects, weather, animals off-stage, ambience) use speaker='Narrator'. Choice lines: if the option is something a character SAYS in the story (e.g. a question or remark to someone), set speaker = the character choosing (usually the POV/protagonist character) and the listener from context, role='Dialogue'; only menu/meta options (yes/no, cancel, actions like 'go home') are System→Player. Never set listener == third_person or speaker == listener (use 'Self' instead).
4. First write "scene_summaries": exactly one entry per SCENE block, labelled with that block's tag (S1, S2, …), 1-2 sentences on that block's situation, who is physically present, and who is talking to whom—describe ONLY that block, never events of other blocks. Then output "triads" for EVERY [row_id] in order.
5. Last, "cast": one entry per NAMED character who speaks in these lines (not Narrator/System/Protagonist/Group). Judge only what THESE lines show. gender/age/number from linguistic evidence (pronouns, particles, vocatives, kinship/honorifics), UNKNOWN if none. personality: 0-3 of {per_tags}. relations: one per (speaker -> character they address) direction seen here; roles from {rel_roles}; tags:
{criteria_str}
   address_term = the verbatim source-language word the speaker uses to call that character ("" if none). Never output Thai pronouns.

Output ONLY valid raw JSON (no markdown fences, no commentary):
{{"scene_summaries":[{{"scene":"S1","summary":"..."}}],"triads":[{{"csv_row":1,"evidence":"...","speaker":"...","listener":"...","third_person":"None","role":"Dialogue"}},{{"csv_row":2,"evidence":"...","speaker":"...","listener":"A, B","third_person":"None","role":"Dialogue","parts":[{{"src":"...","to":"A"}},{{"src":"...","to":"B"}}]}}],
"cast":[{{"name":"...","gender":"MALE|FEMALE|NON_BINARY|UNKNOWN","age":"CHILD|TEEN|ADULT|ELDER|UNKNOWN","number":"SINGULAR|PLURAL","social_role":"...","personality":[],"relations":[{{"to":"...","roles":[], {rel_schema}, "address_term":""}}]}}]}}"""

    user_lines: List[str] = []
    if prior_summary:
        user_lines.append(f"=== EARLIER IN THIS SAME SCENE (Part continuation context) ===\n{prior_summary}\n")

    if prev_ctx:
        user_lines.append("=== RECENT LINES (reference only, DO NOT output triads for these) ===")
        for d in prev_ctx:
            spk = d.get("speaker") or "(untagged)"
            txt = _expand_triad_actor_vars((d.get("clean_text") or "").replace("\n", " "), actor_id_map)
            user_lines.append(f"[Ref {d.get('csv_row')}] {spk}: {txt}")
        user_lines.append("")

    for s_no, seg in enumerate(segments, start=1):
        seg_pres = ", ".join(seg.get("presence") or presence)
        near = seg.get("nearby") or []
        near_str = f" | Nearby: [{', '.join(near)}]" if near else ""
        stage = seg.get("on_stage") or []
        stage_str = f" | On stage (may stay silent): [{', '.join(stage)}]" if stage else ""
        user_lines.append(f"--- SCENE S{s_no}: {seg.get('location', 'Scene')} | Present: [{seg_pres}]{near_str}{stage_str} ---")
        skip_notes = batch.get("boilerplate_notes") or set()
        cast_for_notes = [c for c in (batch.get("known_cast") or []) + list(seg.get("presence") or []) if len(c) >= 2]

        def _notes(lst: List[str]) -> None:
            for n in lst or []:
                if n in skip_notes:
                    continue
                if n.startswith("[cmd] ") and not any(c in n for c in cast_for_notes):
                    continue  # คำสั่งเทคนิคที่ไม่เกี่ยวกับตัวละคร
                user_lines.append(f"    (note: {n.replace(chr(10), ' ')[:180]})")

        for d in seg.get("dialogues", []):
            _notes(d.get("notes_before"))
            r_idx = d.get("csv_row")
            spk = d.get("speaker") or "(untagged)"
            txt = _expand_triad_actor_vars((d.get("clean_text") or "").replace("\n", " "), actor_id_map)
            spk_hint = (d.get("speaker_hint") or "").strip()
            cand_spks = d.get("candidate_speakers")
            tag_evidence = d.get("renpy_speaker_evidence") or {}
            py_evidence = d.get("python_speaker_evidence") or {}
            hint_parts = []
            if spk_hint:
                hint_parts.append(spk_hint)
            if cand_spks:
                hint_parts.append(f"candidates: {', '.join(cand_spks)}")
            if tag_evidence:
                tag_parts = [f"locked={bool(tag_evidence.get('locked'))}"]
                for key in ("speaker", "raw", "source_ref"):
                    value = str(tag_evidence.get(key) or "").strip()
                    if value:
                        tag_parts.append(f"{key}={value}")
                if tag_evidence.get("conflicts_with_python_evidence"):
                    tag_parts.append("conflicts_with_python_evidence=true")
                hint_parts.append("Ren'Py speaker-tag evidence: " + "; ".join(tag_parts))
            if py_evidence:
                py_parts = []
                py_spk = str(py_evidence.get("speaker") or "").strip()
                if py_spk:
                    py_parts.append(f"speaker={py_spk}")
                py_parts.append(f"locked={bool(py_evidence.get('locked'))}")
                for key in ("kind", "source_ref", "table_key", "matched"):
                    value = str(py_evidence.get(key) or "").strip()
                    if value:
                        py_parts.append(f"{key}={value}")
                py_cands = py_evidence.get("candidates") or py_evidence.get("all_speakers") or []
                if py_cands:
                    py_parts.append(f"python_candidates: {', '.join(str(v) for v in py_cands)}")
                hint_parts.append("Python evidence: " + "; ".join(py_parts))
            cand_tag = f" ({'; '.join(hint_parts)})" if hint_parts else ""
            mk_tag = "".join(f"⟨{mk}⟩" for mk in tconv.line_markers(d, batch.get("known_cast") or []) if mk in (batch.get("conventions") or {}) and not mk.startswith("inner:"))
            user_lines.append(f"[{r_idx}] {spk}{cand_tag}{mk_tag}: {txt}")
            _notes(d.get("notes_after"))
        user_lines.append("")

    user_prompt = "\n".join(user_lines).strip()
    return system_prompt, user_prompt


_CHANNELS = {"text_message", "phone", "written", "broadcast", "off_screen_voice"}
_STANCES = {"respect", "polite", "senior", "close", "rough"}


def validate_triad_extras(item: Dict[str, Any], text: str, names: set, listener: str) -> Dict[str, Any]:
    """ช่องเสริม (ADR-040 C): รับเฉพาะค่าที่ตรวจได้ — src ต้องเป็นส่วนหนึ่งของต้นฉบับจริง, ชื่อต้องรู้จัก"""
    out: Dict[str, Any] = {}
    body = _line_body(text)
    flat = re.sub(r"\s+", "", body)
    in_text = lambda src: bool(src) and (not flat or re.sub(r"\s+", "", _line_body(src)) in flat)
    ch = str(item.get("channel") or "").strip()
    if ch in _CHANNELS:
        out["channel"] = ch
    parts = [{"src": str(p.get("src") or ""), "to": str(p.get("to") or "").strip()}
             for p in (item.get("parts") or []) if isinstance(p, dict)]
    parts = [p for p in parts if in_text(p["src"]) and (p["to"] in names or p["to"] in ("Group", "Other", "Protagonist"))]
    if len({p["to"] for p in parts}) >= 2:
        out["parts"] = parts
    quotes = [{"src": str(q.get("src") or ""), "voice": str(q.get("voice") or "").strip()}
              for q in (item.get("quotes") or []) if isinstance(q, dict)]
    quotes = [q for q in quotes if in_text(q["src"]) and q["voice"]]
    if quotes:
        out["quotes"] = quotes
    g = item.get("group")
    if listener == "Group" and isinstance(g, dict) and str(g.get("stance") or "") in _STANCES:
        gender = str(g.get("gender") or "").upper()
        out["group"] = {"who": str(g.get("who") or "")[:60], "stance": g["stance"],
                        "gender": gender if gender in ("MALE", "FEMALE") else ""}
    if listener == "Other" and str(item.get("listener_desc") or "").strip():
        out["listener_desc"] = str(item["listener_desc"]).strip()[:60]
    fx = item.get("speaker_fix")
    if isinstance(fx, dict) and str(fx.get("name") or "").strip() in names:
        out["speaker_fix"] = {"name": fx["name"].strip(), "evidence": str(fx.get("evidence") or "")[:100]}
    return out


def _ingest_parsed_triad_items(
    parsed_items: List[Dict[str, Any]],
    presence: List[str],
    glossary_chars_set: set,
    batch_results: Dict[str, Dict[str, Any]],
    resolved_triads: Dict[str, Dict[str, Any]],
    allowed_row_ids: Optional[set] = None,
    locked_row_ids: Optional[set] = None,
    row_text: Optional[Dict[str, str]] = None,
) -> None:
    """Normalize and store parsed triad items into batch_results and resolved_triads.
    แถวที่ Speaker ไม่ได้ถูกล็อกและ AI ตอบชื่อที่ไม่มีในฉาก/Glossary จะไม่ถูกบันทึก (ถือว่าตกหล่น -> Auto-Repair)"""
    known_names = set(presence) | (glossary_chars_set or set())
    row_text = row_text or {}
    # ชื่อที่ AI ถอดจาก ??? ได้ใช้เป็นผู้ฟังได้ เฉพาะเมื่อเป็นตัวละครที่มีอยู่จริงใน Glossary
    dynamic_presence = list(presence)
    for item in parsed_items:
        if isinstance(item, dict):
            s_nm = str(item.get("speaker") or "").strip()
            if s_nm in known_names and s_nm not in dynamic_presence:
                dynamic_presence.append(s_nm)

    def _speaker_valid(name: str) -> bool:
        parts = [p.strip() for p in name.split(",") if p.strip()]
        return bool(parts) and all(p in known_names or p in _RESERVED_SPEAKERS for p in parts)

    for item in parsed_items:
        if not isinstance(item, dict):
            continue
        try:
            r_idx = int(item.get("csv_row"))
        except (ValueError, TypeError):
            continue
        if allowed_row_ids is not None and str(r_idx) not in allowed_row_ids:
            continue
        if r_idx:
            spk = str(item.get("speaker") or "").strip()
            if not (locked_row_ids and str(r_idx) in locked_row_ids) and not _speaker_valid(spk):
                print(f"    ⚠️ [Triad Guard] แถว {r_idx}: Speaker '{spk}' ไม่อยู่ในฉาก/Glossary -> ส่งวิเคราะห์ซ่อม")
                continue
            lis = normalize_triad_listener(
                str(item.get("listener") or ""),
                spk,
                dynamic_presence,
                glossary_chars_set=glossary_chars_set,
            )
            third = normalize_triad_listener(str(item.get("third_person") or "None"), spk, dynamic_presence,
                                             glossary_chars_set=glossary_chars_set)
            role = str(item.get("role") or "Dialogue").strip()
            entry = {
                "csv_row": r_idx,
                "speaker": spk,
                "listener": lis,
                "third_person": third,
                "role": role,
                "reasoning": str(item.get("reasoning") or item.get("evidence") or ""),
            }
            entry.update(validate_triad_extras(item, row_text.get(str(r_idx), ""), set(dynamic_presence) | (glossary_chars_set or set()), lis))
            batch_results[str(r_idx)] = entry
            resolved_triads[str(r_idx)] = entry


def _run_triad_batch_with_bisect(
    batch: Dict[str, Any],
    bridge_url: str,
    depth: int = 0,
    max_depth: int = 3,
    prior_summary: str = "",
) -> Tuple[List[Dict[str, Any]], Dict[str, str], List[Dict[str, Any]]]:
    """
    Execute a triad batch with JSON recovery, New Chat retry, and Adaptive Bisecting.
    Returns (parsed_triads_list, {packet_id: scene_summary}, cast_observations).
    """
    sys_prompt, usr_prompt = build_triad_prompt(batch, prior_summary=prior_summary)
    last_err: Optional[Exception] = None

    for attempt in range(1, 3):
        try:
            raw_resp = call_chatgpt_api(usr_prompt, system_prompt=sys_prompt, bridge_url=bridge_url, max_retries=3)
            report_bridge_response(raw_resp, batch_id=batch.get("batch_id"), command="prepare-triad")
            parsed_items, _ = clean_json_response_with_summary(raw_resp)
            if isinstance(parsed_items, list) and len(parsed_items) > 0:
                return parsed_items, extract_scene_summaries(raw_resp, batch), extract_cast(raw_resp)
            raise ValueError("LLM ส่งกลับรายการ JSON ว่างเปล่า")
        except Exception as err:
            last_err = err
            print(f"    ⚠️ [JSON/Bridge Recovery Depth {depth} รอบ {attempt}/2] พบปัญหา: {err}")
            if attempt < 2:
                print("    🔄 สั่งเปิด New Chat ที่สะอาดแล้วลองใหม่ทันที...")
                trigger_new_chat(bridge_url)
                wait_for_bridge_ready(bridge_url)
                time.sleep(2.0)

    dlgs = batch.get("target_dialogues", [])
    if len(dlgs) > 4 and depth < max_depth:
        mid = len(dlgs) // 2
        print(f"    ✂️ [Adaptive Bisecting Depth {depth + 1}] หั่นครึ่ง Batch {batch['batch_id']} ({len(dlgs)} -> {mid} + {len(dlgs) - mid} แถว)...")
        b1 = dict(batch, batch_id=f"{batch['batch_id']}_a", target_dialogues=dlgs[:mid], scene_segments=batch_segments(batch, dlgs[:mid]))
        b2 = dict(batch, batch_id=f"{batch['batch_id']}_b", target_dialogues=dlgs[mid:], previous_context=dlgs[max(0, mid - 6):mid], scene_segments=batch_segments(batch, dlgs[mid:]))
        trigger_new_chat(bridge_url)
        wait_for_bridge_ready(bridge_url)
        res1, sum1, cast1 = _run_triad_batch_with_bisect(b1, bridge_url, depth=depth + 1, max_depth=max_depth, prior_summary=prior_summary)
        b2_first = (b2["scene_segments"][0].get("packet_id") if b2["scene_segments"] else "") or ""
        res2, sum2, cast2 = _run_triad_batch_with_bisect(b2, bridge_url, depth=depth + 1, max_depth=max_depth, prior_summary=(sum1.get(b2_first) or prior_summary))
        return res1 + res2, {**sum1, **sum2}, cast1 + cast2

    raise RuntimeError(f"ไม่สามารถวิเคราะห์/กู้คืน JSON ใน Batch {batch['batch_id']} ได้: {last_err}")


# Bump when prompt semantics or deterministic pre-resolution policy changes.
TRIAD_CACHE_SCHEMA_VERSION = 5


def _triad_batch_fingerprint(batch: Dict[str, Any]) -> str:
    """Hash prompt-relevant inputs so unchanged batch IDs cannot hide changed scene data."""
    fingerprint_input = {
        "schema_version": TRIAD_CACHE_SCHEMA_VERSION,
        "scene_id": batch.get("scene_id"),
        "scene_presence": batch.get("scene_presence") or [],
        "known_cast": batch.get("known_cast") or [],
        "active_leader": batch.get("active_leader") or "",
        "actor_id_map": batch.get("actor_id_map") or {},
        "previous_context": batch.get("previous_context") or [],
        "scene_segments": batch.get("scene_segments") or [],
        "target_dialogues": batch.get("target_dialogues") or [],
    }
    encoded = json.dumps(
        fingerprint_input,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
        default=str,
    ).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def _atomic_write_json(path: str, payload: Dict[str, Any]) -> None:
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    tmp_path = path + ".tmp"
    with open(tmp_path, "w", encoding="utf-8") as f_json:
        json.dump(payload, f_json, ensure_ascii=False, indent=2)
    os.replace(tmp_path, path)


def _save_triad_checkpoint(
    checkpoint_file: str,
    completed_batches: List[str],
    resolved_triads: Dict[str, Dict[str, Any]],
    running_summaries: Optional[Dict[str, str]] = None,
    batch_fingerprints: Optional[Dict[str, str]] = None,
) -> None:
    """Atomically save triad checkpoint (including rolling story summaries) so interruptions never corrupt progress."""
    _atomic_write_json(
        checkpoint_file,
        {
            "framework": "ATF Universal Triad Resolver",
            "version": "2.0",
            "schema_version": TRIAD_CACHE_SCHEMA_VERSION,
            "timestamp": time.strftime("%Y-%m-%dT%H:%M:%S"),
            "completed_batches": completed_batches,
            "batch_fingerprints": batch_fingerprints or {},
            "total_resolved_rows": len(resolved_triads),
            "running_summaries": running_summaries or {},
            "resolved_triads": resolved_triads,
        },
    )


def measure_agreement(runs: List[Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]], taxonomy: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """เทียบผลหลายรอบของ batch เดียวกัน: runs = [(triads, cast), ...] -> สัดส่วนที่ทุกรอบตอบตรงกัน
    (แท็กความสัมพันธ์นับเฉพาะคู่/มิติที่ทุกรอบตอบมา และนับแยก "ตรงกันเป๊ะ" กับ "ห่างไม่เกิน 1 ขั้น")"""
    rows: Dict[str, List[Tuple[str, str]]] = {}
    for triads, _ in runs:
        for t in triads:
            rows.setdefault(str(t.get("csv_row")), []).append((str(t.get("speaker")), str(t.get("listener"))))
    full = [v for v in rows.values() if len(v) == len(runs)]
    tags: Dict[Tuple[str, str, str], List[str]] = {}
    for _, cast in runs:
        for c in cast:
            for r in c.get("relations") or []:
                for dim, val in r.items():
                    if dim not in ("to", "roles", "address_term") and isinstance(val, str):
                        tags.setdefault((str(c.get("name")), str(r.get("to")), dim), []).append(val)
    full_tags = [v for v in tags.values() if len(v) == len(runs)]

    dims = ((taxonomy or _triad_taxonomy()).get("pronoun_space") or {}).get("dimensions") or {}
    level_index = {tag: i for levels in dims.values() for i, tag in enumerate(levels)}

    def _near(vals: List[str]) -> bool:
        if len(set(vals)) == 1:
            return True
        levels = [level_index.get(v) for v in vals]  # context ไม่มีลำดับขั้น: ต่างกัน = ไม่ใกล้
        return None not in levels and max(levels) - min(levels) <= 1

    return {
        "rows": len(full),
        "speaker_listener_agree": round(sum(len(set(v)) == 1 for v in full) / len(full), 3) if full else None,
        "relation_tags": len(full_tags),
        "relation_tags_exact": round(sum(len(set(v)) == 1 for v in full_tags) / len(full_tags), 3) if full_tags else None,
        "relation_tags_within_1": round(sum(_near(v) for v in full_tags) / len(full_tags), 3) if full_tags else None,
    }


def run_stability_check(batches: List[Dict[str, Any]], bridge_url: str, sample: int, repeats: int, report_path: str) -> Dict[str, Any]:
    """ถาม batch ตัวอย่างซ้ำ `repeats` รอบ (New Chat ทุกรอบ) แล้ววัดความตรงกัน: ไม่แตะ checkpoint/ผล Triad จริง"""
    step = max(1, len(batches) // max(1, sample))
    picked = batches[::step][:sample]
    report: Dict[str, Any] = {"repeats": repeats, "batches": {}}
    for b in picked:
        runs = []
        for i in range(repeats):
            print(f"🔁 [Stability] {b['batch_id']} รอบ {i + 1}/{repeats}")
            trigger_new_chat(bridge_url)
            wait_for_bridge_ready(bridge_url)
            triads, _, cast = _run_triad_batch_with_bisect(b, bridge_url=bridge_url)
            runs.append((triads, cast))
        report["batches"][b["batch_id"]] = measure_agreement(runs)
        print(f"    -> {report['batches'][b['batch_id']]}")
    _atomic_write_json(report_path, report)
    return report


TRIAD_SIGNATURE_FIELDS = ("speaker", "listener", "third_person", "role", "parts", "quotes", "group", "listener_desc", "channel", "speaker_fix")


def triad_changed_rows(old: Dict[str, Dict[str, Any]], new: Dict[str, Dict[str, Any]]) -> List[str]:
    """แถวที่ป้าย/ช่องเสริมเปลี่ยนจากแผนที่เดิม (ข้อความต้นฉบับเดียวกัน) -> คำแปลเดิมอาจผิดมุมมอง ต้องแปลใหม่"""
    sig = lambda e: json.dumps({f: e.get(f) for f in TRIAD_SIGNATURE_FIELDS if e.get(f) not in (None, "", [], {})}, ensure_ascii=False, sort_keys=True)
    return sorted((k for k, e in new.items() if k in old and old[k].get("original") == e.get("original") and sig(old[k]) != sig(e)), key=int)


def _write_final_map(path: str, resolved_triads: Dict[str, Dict[str, Any]], active_leader: str, track_changes: bool = True) -> None:
    for entry in resolved_triads.values():  # รวมแถวจากรอบก่อนที่ยังไม่ได้แปลง Protagonist
        map_protagonist(entry, active_leader)
    new = {str(k): v for k, v in resolved_triads.items()}
    if track_changes and os.path.exists(path):
        try:
            with open(path, encoding="utf-8") as f:
                changed = triad_changed_rows(json.load(f), new)
            ch_path = os.path.join(os.path.dirname(path), "triad_changed_rows.json")
            prev = json.load(open(ch_path, encoding="utf-8")) if os.path.exists(ch_path) else []
            if changed:
                _atomic_write_json(ch_path, sorted(set(prev) | set(changed), key=int))
                print(f"🔁 [Triad] ป้ายเปลี่ยน {len(changed)} แถว -> triad_changed_rows.json (build-table แล้ว translate --retranslate-triad-changes)")
        except (OSError, ValueError) as err:
            print(f"⚠️ [Triad] เทียบแผนที่เดิมไม่ได้: {err}")
    _atomic_write_json(path, new)


def resolve_scene_triads(
    scenes_json_path: Optional[str] = None,
    output_dir: Optional[str] = None,
    bridge_url: str = BRIDGE_URL,
    max_batches: int = 0,
    dry_run: bool = False,
    sample_only: bool = False,
    max_scenes_per_char: int = 3,
    fresh: bool = False,
    max_lines: int = 40,
    recheck_masked: bool = False,
    recheck_self: bool = False,
    lock_rows: str = "",
    eval_run: str = "",
    relearn_conventions: bool = False,
    vote_from: str = "",
    stability_sample: int = 0,
    stability_repeats: int = 3,
) -> Dict[int, Dict[str, Any]]:
    """
    Main Runner: วิเคราะห์และบันทึก Conversational Triad ทีละ Scene ครบ 100%
    """
    manifest = load_manifest()
    if not scenes_json_path:
        scenes_json_path = manifest.get("output_scenes_json")
        if not scenes_json_path or not os.path.exists(scenes_json_path):
            tlas_dir = manifest.get("output_tlas_dir") or os.path.join(WORKSPACE_ROOT, "data", "tlas")
            scenes_json_path = os.path.join(tlas_dir, "rpgm_scenes_v5.json")

    if not scenes_json_path or not os.path.exists(scenes_json_path):
        print(f"❌ Error: ไม่พบไฟล์ Scene Packets ที่: {scenes_json_path}")
        print("👉 กรุณารัน: python atf.py prepare-scenes ก่อน")
        sys.exit(1)

    if not output_dir:
        output_dir = manifest.get("output_tlas_dir") or os.path.join(WORKSPACE_ROOT, "data", "tlas")

    checkpoints_dir = os.path.join(output_dir, "checkpoints")
    logs_dir = os.path.join(output_dir, "logs")
    os.makedirs(checkpoints_dir, exist_ok=True)
    os.makedirs(logs_dir, exist_ok=True)

    checkpoint_file = os.path.join(checkpoints_dir, "triad_resolution_checkpoint.json")
    log_file = os.path.join(logs_dir, "triad_resolution.jsonl")
    final_map_file = os.path.join(output_dir, "triad_resolution_map.json")
    locks_file = os.path.join(output_dir, "triad_locks.json")
    triad_locks: Dict[str, Dict[str, Any]] = {}
    if os.path.exists(locks_file):
        with open(locks_file, encoding="utf-8") as f_lk:
            triad_locks = json.load(f_lk)
        print(f"🔒 [Locks] แถวที่ตรวจแล้วและล็อกไว้: {len(triad_locks)} แถว (ใช้แม้รัน --fresh)")
    if eval_run:
        # รอบทดสอบ: แยกไฟล์ทั้งหมด ไม่ใช้ล็อก ไม่แตะผลจริง แล้วให้คะแนนเทียบเฉลยตอนจบ
        eval_dir = os.path.join(output_dir, "eval")
        os.makedirs(eval_dir, exist_ok=True)
        checkpoint_file = os.path.join(eval_dir, f"{eval_run}_checkpoint.json")
        log_file = os.path.join(eval_dir, f"{eval_run}_triad.jsonl")
        final_map_file = os.path.join(eval_dir, f"{eval_run}_map.json")
        triad_locks = {}
        print(f"🧪 [Eval] รอบทดสอบ '{eval_run}': ไม่ใช้ล็อก, ผลเขียนที่ {eval_dir}")

    # โหลด Scene Data
    with open(scenes_json_path, "r", encoding="utf-8") as f:
        scenes_data = json.load(f)

    packets = scenes_data.get("packets", [])
    active_leader = scenes_data.get("active_party_leader", "")
    glossary_chars = load_glossary_characters(manifest, output_dir=output_dir)
    glossary_chars_set = set(glossary_chars)

    print("\n" + "=" * 80)
    print("   ATF SCENE-BOUNDED AI TRIAD RESOLVER (STAGE 1 - UNIVERSAL PARADIGM)")
    print("   (Strict Scene Isolation + Contiguous Multi-Batch Context Memory)")
    print("=" * 80)
    print(f"[*] Scene Source File    : {scenes_json_path}")
    print(f"[*] Total Packets        : {len(packets)} packets")
    print(f"[*] Glossary Characters  : {len(glossary_chars)} entities (incl. supporting NPCs)")
    print(f"[*] Active Party Leader  : '{active_leader}'")
    print(f"[*] Checkpoint File      : {checkpoint_file}")

    # โหลด Checkpoint เดิม (ถ้ามี และไม่ได้สั่ง --fresh)
    CURRENT_SCHEMA_VERSION = TRIAD_CACHE_SCHEMA_VERSION
    resolved_triads: Dict[str, Dict[str, Any]] = {}
    completed_batches: List[str] = []
    running_summaries: Dict[str, str] = {}
    batch_fingerprints: Dict[str, str] = {}
    if fresh and os.path.exists(checkpoint_file) and not dry_run:
        bak_ckpt = checkpoint_file + f".bak_{time.strftime('%Y%m%d_%H%M%S')}"
        try:
            os.replace(checkpoint_file, bak_ckpt)
            print(f"🧹 [--fresh] สำรอง Triad Checkpoint เดิมไว้ที่ {bak_ckpt} และเริ่มวิเคราะห์ใหม่ทั้งหมด")
        except Exception:
            pass
    elif not fresh and os.path.exists(checkpoint_file):
        try:
            with open(checkpoint_file, "r", encoding="utf-8") as f:
                ckpt = json.load(f)
            if not isinstance(ckpt, dict):
                raise ValueError("checkpoint root must be an object")
            # ตรวจสอบ schema version กับ fingerprint presence
            ckpt_schema = ckpt.get("schema_version", 0)
            has_fingerprints = isinstance(ckpt.get("batch_fingerprints"), dict)
            resolved_triads = {str(k): v for k, v in ckpt.get("resolved_triads", {}).items()}
            completed_batches = ckpt.get("completed_batches", [])
            running_summaries = dict(ckpt.get("running_summaries") or {})
            batch_fingerprints = dict(ckpt.get("batch_fingerprints") or {})
            print(f"🔄 [Resume Checkpoint] โหลดข้อมูลเดิมสำเร็จ: Schema v{ckpt_schema}, {len(completed_batches)} Batches ({len(resolved_triads)} แถว)")
            # ถ้า schema เก่าหรือไม่มี fingerprint -> รีเซ็ตเริ่มใหม่ทุกบATCH
            if ckpt_schema < CURRENT_SCHEMA_VERSION or not has_fingerprints:
                print(f"[Cache Check] Checkpoint schema v{ckpt_schema} เก่ากว่าหรือไม่มี fingerprint -> รีเซ็ตและเริ่มใหม่ทุก batch")
                resolved_triads = {}
                completed_batches = []
                running_summaries = {}
                batch_fingerprints = {}
        except Exception as e:
            print(f"⚠️ ไม่สามารถอ่าน Checkpoint ได้ เริ่มต้นใหม่: {e}")
            resolved_triads = {}
            completed_batches = []
            running_summaries = {}
            batch_fingerprints = {}

    # ธรรมเนียมการเขียนของเกมนี้ (ADR-040): หาเครื่องหมายด้วยสถิติ แล้วถาม LLM ครั้งเดียวว่าแต่ละอันหมายถึงอะไร
    def _ask_conventions(sys_p: str, usr_p: str) -> str:
        wait_for_bridge_ready(bridge_url)
        trigger_new_chat(bridge_url)
        wait_for_bridge_ready(bridge_url)
        return call_chatgpt_api(usr_p, system_prompt=sys_p, bridge_url=bridge_url, max_retries=3)
    conventions = tconv.load_or_learn(os.path.join(output_dir, "text_conventions.json"), packets, glossary_chars,
                                      ask=None if dry_run else _ask_conventions, relearn=relearn_conventions)
    known_mk = {k: v for k, v in conventions.items() if v.get("meaning")}
    print(f"🔤 [Conventions] เครื่องหมายในเกมนี้: {len(conventions)} แบบ (รู้ความหมายแล้ว {len(known_mk)}) -> text_conventions.json")

    # เตรียม Batches
    actor_id_map = scenes_data.get("registered_database_actors", {})
    batches = build_triad_batches_from_packets(
        packets,
        conventions=conventions,
        active_leader=active_leader,
        max_batch_size=max_lines,
        glossary_chars=glossary_chars,
        actor_id_map=actor_id_map,
        pre_resolved_out=resolved_triads,
        sample_only=sample_only,
        max_scenes_per_char=max_scenes_per_char,
    )
    print(f"[*] Coherent Dialogue Batches to Process: {len(batches)} batches")
    current_batch_fingerprints = {
        str(batch.get("batch_id") or ""): _triad_batch_fingerprint(batch)
        for batch in batches
    }

    if stability_sample > 0:
        report_path = os.path.join(logs_dir, "triad_stability_report.json")
        wait_for_bridge_ready(bridge_url)
        run_stability_check(batches, bridge_url, stability_sample, stability_repeats, report_path)
        print(f"📊 [Stability] รายงาน: {report_path}")
        return {int(k): v for k, v in resolved_triads.items()}

    if lock_rows:
        triad_locks.update(build_triad_locks(resolved_triads, lock_rows))
        if not dry_run:
            with open(locks_file, "w", encoding="utf-8") as f_lk:
                json.dump(triad_locks, f_lk, ensure_ascii=False, indent=1)
        print(f"🔒 [--lock-rows] ล็อกแล้ว {len(triad_locks)} แถว -> {locks_file}")
        return {int(k): v for k, v in resolved_triads.items()}

    # กรองเฉพาะ Batch ที่ยังไม่ได้ทำ (หรือเฉพาะ Batch ที่มี ??? / speaker_hint เมื่อระบุ --recheck-masked)
    if recheck_masked:
        def _has_masked(b: Dict[str, Any]) -> bool:
            for d in b.get("target_dialogues", []):
                sp = (d.get("speaker") or "").strip()
                # เฉพาะชื่อที่ถูกปิดไว้จริง (???, ？？？, Unknown) ไม่รวมบรรทัดที่ไม่มีแท็กชื่อ/ตัวเลือก/ระบบ
                if d.get("speaker_hint") or (is_masked_speaker(sp) and sp not in _MYSTERY_SPEAKER_TAGS):
                    return True
            return False
        remaining_batches = [b for b in batches if _has_masked(b)]
        print(f"🔎 [--recheck-masked] คัดเฉพาะ Batch ที่มีตัวละครพรางตัว (???/Unknown): {len(remaining_batches)} batches")
    elif vote_from:
        # ถามซ้ำเฉพาะแถวที่รอบก่อนๆ ตอบไม่ตรงกัน แล้วเลือกเสียงข้างมาก (ประหยัดกว่ารันทั้งเกมใหม่)
        def _run_map(n: str) -> Dict[str, Dict[str, Any]]:
            p = os.path.join(output_dir, "triad_resolution_map.json") if n == "main" else os.path.join(output_dir, "eval", f"{n}_map.json")
            with open(p, encoding="utf-8") as f_v:
                return json.load(f_v)
        vote_runs = [_run_map(n.strip()) for n in vote_from.split(",") if n.strip()]
        vote_rows = disagreeing_rows(vote_runs)
        recheck_before = dict(vote_runs[0])
        resolved_triads.update({k: v for k, v in recheck_before.items() if k not in resolved_triads})
        remaining_batches = [b for b in batches if any(str(d.get("csv_row")) in vote_rows for d in b.get("target_dialogues", []))
                             and b["batch_id"] not in completed_batches]
        print(f"🗳️ [--vote-from {vote_from}] แถวที่ตอบไม่ตรงกัน {len(vote_rows)} แถว -> ถามซ้ำ {len(remaining_batches)} batches")
    elif recheck_self:
        # บรรทัดที่ผลเดิมเป็น Self แต่ไม่ได้เขียนเป็นความคิด (ไม่มีวงเล็บ): อาจเป็นคำพูดที่ prompt เก่าตีเป็น Self
        recheck_before = dict(resolved_triads)
        remaining_batches = [b for b in batches if spoken_self_rows(b, resolved_triads)]
        print(f"🔎 [--recheck-self] คัดเฉพาะ Batch ที่มีบรรทัดพูดออกเสียงแต่ติด Self: {len(remaining_batches)} batches")
    else:
        summarized = set()  # ฉากที่มีบทสรุปแล้วใน log: batch ที่เสร็จแต่บทสรุปไม่ครบต้องวิเคราะห์ใหม่
        if os.path.exists(log_file):
            with open(log_file, encoding="utf-8") as f_sum:
                for line in f_sum:
                    try:
                        summarized.update(k for k, v in (json.loads(line).get("scene_summaries") or {}).items() if v)
                    except ValueError:
                        continue
        no_summary = {
            b["batch_id"] for b in batches
            if b["batch_id"] in completed_batches
            and any((seg.get("packet_id") or b.get("scene_id", "")) not in summarized for seg in batch_segments(b))
        }
        if no_summary:
            print(f"[Cache Check] {len(no_summary)} completed batches are missing scene summaries and will be reprocessed.")
        remaining_batches = [
            b for b in batches
            if b["batch_id"] not in completed_batches
            or b["batch_id"] in no_summary
            or batch_fingerprints.get(b["batch_id"]) != current_batch_fingerprints.get(b["batch_id"])
        ]
        stale_completed = sum(
            1 for b in batches
            if b["batch_id"] in completed_batches
            and batch_fingerprints.get(b["batch_id"]) != current_batch_fingerprints.get(b["batch_id"])
        )
        if stale_completed:
            print(f"[Cache Check] {stale_completed} completed batches have no matching input fingerprint and will be reprocessed.")
    print(f"[*] Remaining Batches to Analyze       : {len(remaining_batches)} batches\n")

    if not remaining_batches:
        print("✅ [Complete] ทุก Scene ได้รับการวิเคราะห์ Triad ครบ 100% แล้ว!")
        # บันทึกไฟล์ผลลัพธ์สุดท้าย
        if not dry_run:
            _write_final_map(final_map_file, resolved_triads, active_leader, track_changes=not eval_run)
            if eval_run and os.path.exists(locks_file):
                score_triad_eval(final_map_file, locks_file, final_map_file.replace("_map.json", "_report.json"))
        print(f"💾 Triad Resolution Map: {final_map_file}\n")
        return {int(k): v for k, v in resolved_triads.items()}

    # ตรวจสอบการเชื่อมต่อ Bridge
    if not dry_run:
        wait_for_bridge_ready(bridge_url)

    processed_count = 0
    batch_counter = 0

    for idx, batch in enumerate(remaining_batches, 1):
        if max_batches > 0 and processed_count >= max_batches:
            print(f"🛑 ถึงขีดจำกัดการประมวลผลที่กำหนด ({max_batches} Batches)")
            break

        b_id = batch["batch_id"]
        loc = batch["location"]
        r_desc = batch["range_desc"]
        presence = batch["scene_presence"]

        print(f"[{idx}/{len(remaining_batches)}] (รวม {len(batches) - len(remaining_batches) + idx}/{len(batches)}) 🎬 วิเคราะห์ฉาก: {b_id} | {loc} | {r_desc}")
        print(f"    👥 สมาชิกในฉาก: {presence}")

        if dry_run:
            # โหมดจำลองผลลัพธ์ออฟไลน์
            for d in batch["target_dialogues"]:
                r_idx = d["csv_row"]
                spk = d.get("speaker", "Untagged")
                if spk == "Untagged":
                    spk = active_leader
                lis = "None"
                resolved_triads[str(r_idx)] = {
                    "csv_row": r_idx,
                    "speaker": spk,
                    "listener": lis,
                    "third_person": "None",
                    "role": "Dialogue" if lis != "Self" else "Monologue"
                }
            completed_batches.append(b_id)
            processed_count += 1
            continue

        # รีเซ็ต New Chat ทุกๆ 5 Batches (รวมถึง Batch แรกของการรัน) เพื่อล้างความจำสะสมโดยไม่เสียเวลาโหลดบ่อยเกินไป
        batch_counter += 1
        if (batch_counter - 1) % 5 == 0:
            print("🔄 [Context Guard] สั่งเปิด New Chat ที่สะอาด (ทุกๆ 5 Batches)...")
            trigger_new_chat(bridge_url)
            time.sleep(1.5)

        # ส่งต่อ scene_summary เฉพาะเมื่อเป็น Part ต่อเนื่องของ scene_id เดียวกันเท่านั้น (ห้ามข้ามซีน/ข้ามแมพเด็ดขาด)
        same_scene_key = batch.get("scene_id", "")
        is_continuation = bool(batch.get("previous_context"))
        prior_sum = running_summaries.get(same_scene_key, "") if is_continuation else ""

        max_batch_auto_resumes = 4
        batch_done = False
        for resume_try in range(1, max_batch_auto_resumes + 1):
            try:
                parsed_items, scene_sums, batch_cast = _run_triad_batch_with_bisect(
                    batch,
                    bridge_url=bridge_url,
                    prior_summary=prior_sum,
                )
                if scene_sums.get(same_scene_key):
                    running_summaries[same_scene_key] = scene_sums[same_scene_key]

                target_row_ids = {str(d["csv_row"]) for d in batch["target_dialogues"]}
                locked_rows = {str(d["csv_row"]) for d in batch["target_dialogues"] if is_locked_speaker(d)}
                batch_results: Dict[str, Dict[str, Any]] = {}
                _ingest_parsed_triad_items(
                    parsed_items,
                    presence,
                    glossary_chars_set,
                    batch_results,
                    resolved_triads,
                    allowed_row_ids=target_row_ids,
                    locked_row_ids=locked_rows,
                )

                # [RULE_SYSTEM_PRINCIPLES]: ตรวจสอบการตกหล่นและ Auto-Repair ทุกแถวใน Batch (No-Skip Guarantee)
                missing_dlgs = [d for d in batch["target_dialogues"] if str(d["csv_row"]) not in batch_results]
                if missing_dlgs:
                    print(f"    🔧 [Auto-Repair] พบแถวตกหล่น {len(missing_dlgs)} แถว -> ส่งวิเคราะห์ซ่อมเฉพาะส่วนที่ขาด...")
                    mini_batch = dict(batch)
                    mini_batch["target_dialogues"] = missing_dlgs
                    mini_batch["scene_segments"] = batch_segments(batch, missing_dlgs)
                    try:
                        m_items, m_sums, m_cast = _run_triad_batch_with_bisect(
                            mini_batch,
                            bridge_url=bridge_url,
                            depth=1,
                            max_depth=3,
                            prior_summary=prior_sum,
                        )
                        # คำตอบแรกตกทั้งฉาก: บทสรุปและ cast ของฉากนั้นมีแค่ในคำตอบซ่อม
                        for k, v in (m_sums or {}).items():
                            scene_sums.setdefault(k, v)
                        if scene_sums.get(same_scene_key):
                            running_summaries.setdefault(same_scene_key, scene_sums[same_scene_key])
                        batch_cast = batch_cast or m_cast
                        _ingest_parsed_triad_items(
                            m_items,
                            presence,
                            glossary_chars_set,
                            batch_results,
                            resolved_triads,
                            allowed_row_ids={str(d["csv_row"]) for d in missing_dlgs},
                            locked_row_ids=locked_rows,
                        )
                    except Exception as rep_err:
                        print(f"    ⚠️ [Auto-Repair] ซ่อมด้วย AI ไม่สำเร็จ ใช้ Scene Context Fallback แทน: {rep_err}")

                for d in batch["target_dialogues"]:
                    r_k = str(d["csv_row"])
                    if r_k not in batch_results:
                        spk = d.get("speaker") if (d.get("speaker_locked") and d.get("speaker")) else "Unknown"
                        if spk == "Untagged":
                            spk = "Unknown"
                        lis = "None"
                        repair_entry = {
                            "csv_row": d["csv_row"],
                            "speaker": spk,
                            "listener": lis,
                            "third_person": "None",
                            "role": "Dialogue",
                        }
                        batch_results[r_k] = repair_entry
                        resolved_triads[r_k] = repair_entry

                enforce_triad_guardrails(batch["target_dialogues"], batch_results, resolved_triads, active_leader=active_leader, locks=triad_locks,
                                         conventions=batch.get("conventions"), cast=batch.get("known_cast"))
                if vote_from:
                    for d in batch["target_dialogues"]:
                        k = str(d.get("csv_row", d.get("row_idx", "")))
                        if k in vote_rows:
                            resolved_triads[k] = majority_entry([r.get(k) for r in vote_runs] + [resolved_triads.get(k)])
                        elif k in recheck_before:
                            resolved_triads[k] = recheck_before[k]
                if recheck_self:
                    # LLM ตอบไม่นิ่ง: แถวที่ไม่ใช่เป้าหมายคงผลเดิม ไม่งั้นแก้ถูก 1 แถวแต่พังแถวอื่นที่เคยถูก
                    targets = spoken_self_rows(batch, recheck_before)
                    for d in batch["target_dialogues"]:
                        k = str(d.get("csv_row", d.get("row_idx", "")))
                        if k not in targets and k in recheck_before:
                            resolved_triads[k] = recheck_before[k]

                # บันทึกลง JSONL Log
                with open(log_file, "a", encoding="utf-8") as f_log:
                    log_entry = {
                        "batch_id": b_id,
                        "location": loc,
                        "scene_summaries": scene_sums,  # {packet_id: สรุปเฉพาะฉากนั้น}
                        "cast": batch_cast,
                        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%S"),
                        "resolved_count": len(batch_results),
                        "items": list(batch_results.values()),
                    }
                    f_log.write(json.dumps(log_entry, ensure_ascii=False) + "\n")

                if b_id not in completed_batches:  # --recheck-masked ทำ batch เดิมซ้ำ: ห้ามนับซ้ำ
                    completed_batches.append(b_id)
                batch_fingerprints[b_id] = current_batch_fingerprints[b_id]
                processed_count += 1

                # State Persistence Checkpoint แบบ Atomic (รวม running_summaries)
                _save_triad_checkpoint(
                    checkpoint_file,
                    completed_batches,
                    resolved_triads,
                    running_summaries=running_summaries,
                    batch_fingerprints=batch_fingerprints,
                )
                report_progress(batches_done=len(completed_batches), batch_id=b_id, command="prepare-triad")

                print(f"    ✅ สำเร็จ: สรุป Triad ได้ {len(batch_results)} แถว (รวมสะสม: {len(resolved_triads)} แถว)")
                batch_done = True
                break

            except Exception as e:
                print(f"    ❌ ล้มเหลวใน Batch {b_id} (ครั้งที่ {resume_try}/{max_batch_auto_resumes}): {e}")
                _save_triad_checkpoint(
                    checkpoint_file,
                    completed_batches,
                    resolved_triads,
                    running_summaries=running_summaries,
                    batch_fingerprints=batch_fingerprints,
                )
                if resume_try < max_batch_auto_resumes:
                    wait_sec = resume_try * 5
                    print(f"    🔄 [Auto-Resume] บันทึก Checkpoint แล้ว! กำลังเปิด New Chat และเริ่มทำงาน Batch {b_id} ต่ออัตโนมัติใน {wait_sec} วินาที...")
                    trigger_new_chat(bridge_url)
                    wait_for_bridge_ready(bridge_url)
                    time.sleep(wait_sec)
                else:
                    print(f"    🛑 Batch {b_id} ล้มเหลวต่อเนื่อง {max_batch_auto_resumes} รอบ (No-Skip Abort) — สามารถรันคำสั่งซ้ำเพื่อทำงานต่อจาก Checkpoint ได้ทันที")

        if not batch_done:
            report_command_finish(
                status="api_bridge_error",
                error_category="api_bridge_error",
                error_detail=f"Batch {b_id} failed after {max_batch_auto_resumes} attempts (No-Skip Abort)",
                command="prepare-triad",
            )
            sys.exit(EXIT_CODE_API_BRIDGE_ERROR)

    # สรุปผลสุดท้าย
    if not dry_run:
        _write_final_map(final_map_file, resolved_triads, active_leader, track_changes=not eval_run)
        if eval_run and os.path.exists(locks_file):
            score_triad_eval(final_map_file, locks_file, final_map_file.replace("_map.json", "_report.json"))
    else:
        print("🔍 [Dry-Run Mode] จำลองผลการทำงานเรียบร้อย ไม่มีการเขียนทับไฟล์ส่งมอบจริง")

    print("\n" + "=" * 80)
    print("        ATF SCENE-BOUNDED TRIAD RESOLUTION AUDIT REPORT        ")
    print("=" * 80)
    print(f"✅ Total Resolved Dialogue Rows : {len(resolved_triads):,} rows")
    print(f"💾 Checkpoint File Path        : {checkpoint_file}")
    print(f"💾 Triad Map Deliverable Path  : {final_map_file}")
    print("=" * 80 + "\n")

    return {int(k): v for k, v in resolved_triads.items()}


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="ATF Scene-Bounded AI Triad Resolver")
    parser.add_argument("--dry-run", action="store_true", help="จำลองผลลัพธ์ออฟไลน์เพื่อทดสอบระบบ")
    parser.add_argument("--batches", type=int, default=0, help="จำนวน Batch ที่ต้องการรัน (0 = ทั้งหมด)")
    parser.add_argument("--scenes", type=str, default="", help="ระบุตำแหน่งไฟล์ scene_packets.json เอง")
    parser.add_argument("--sample-only", action="store_true", help="วิเคราะห์เฉพาะฉากตัวอย่างที่มีบทสนทนาตัวละคร (เร็วขึ้นมากสำหรับสร้าง Profile)")
    parser.add_argument("--max-scenes-per-char", type=int, default=3, help="จำนวนฉากสูงสุดต่อตัวละครในโหมด --sample-only (ค่าเริ่มต้น: 3)")
    parser.add_argument("--max-lines", type=int, default=40, help="จำนวนบรรทัดสูงสุดต่อ 1 Batch (ค่าเริ่มต้น: 120)")
    parser.add_argument("--fresh", action="store_true", help="สำรอง Checkpoint เดิมและเริ่มวิเคราะห์ Triad ใหม่ทั้งหมด")
    parser.add_argument("--recheck-masked", action="store_true", help="วิเคราะห์ซ้ำเฉพาะ Batch ที่มีตัวละครพรางตัว (???/Unknown) โดยคงผลแถวอื่นไว้ 100%")
    parser.add_argument("--recheck-self", action="store_true", help="วิเคราะห์ซ้ำเฉพาะ Batch ที่มีบรรทัดไม่อยู่ในวงเล็บความคิดแต่ติดผู้ฟัง Self (คงผลแถวอื่นไว้)")
    parser.add_argument("--lock-rows", type=str, default="", metavar="ROWS", help="ล็อกผล Triad ปัจจุบันของแถวที่ตรวจแล้ว ('all' หรือ '12,15') ลง triad_locks.json โดยไม่เรียก AI; รอบต่อไปรวม --fresh จะใช้ค่านี้เสมอ")
    parser.add_argument("--eval-run", type=str, default="", metavar="NAME", help="รอบทดสอบความแม่นยำ: วิเคราะห์ทั้งเกมใหม่โดยไม่ใช้ล็อก เขียนผลแยกใน tlas/eval/NAME_* แล้วให้คะแนนเทียบ triad_locks.json")
    parser.add_argument("--vote-from", type=str, default="", help="ถามซ้ำเฉพาะแถวที่รอบเหล่านี้ตอบไม่ตรงกัน แล้วใช้เสียงข้างมาก เช่น C,D (ชื่อรอบ eval) หรือ main; ใช้คู่กับ --eval-run เพื่อเขียนผลแยก")
    parser.add_argument("--relearn-conventions", action="store_true", help="ให้ LLM ตีความเครื่องหมายการเขียนของเกม (วงเล็บ/สี/คำนำหน้า/ป้ายชื่อ) ใหม่ทั้งหมด ยกเว้นรายการที่ผู้ใช้ตั้ง user_set")
    parser.add_argument("--stability", type=int, default=0, metavar="K", help="ตรวจความนิ่ง: ถาม K batch ตัวอย่างซ้ำหลายรอบแล้วรายงานความตรงกัน (เสียค่า AI, ไม่แก้ผล Triad)")
    parser.add_argument("--repeats", type=int, default=3, help="จำนวนรอบต่อ batch ของ --stability (ค่าเริ่มต้น 3)")
    args = parser.parse_args()

    def _triad_excepthook(exc_type, exc_val, exc_tb):
        import traceback as _tb
        cat = classify_exception(exc_val)
        detail = "".join(_tb.format_exception(exc_type, exc_val, exc_tb))
        report_command_finish(status=cat, error_category=cat, error_detail=detail, command="prepare-triad")
        sys.__excepthook__(exc_type, exc_val, exc_tb)
        sys.exit(EXIT_CODE_API_BRIDGE_ERROR if cat == "api_bridge_error" else EXIT_CODE_SYSTEM_CRASH)

    sys.excepthook = _triad_excepthook

    # --eval-run A,B = รันรอบทดสอบต่อกันในคำสั่งเดียว (ไม่ต้องพึ่งตัวคั่นคำสั่งของแต่ละ shell)
    for eval_name in ([n.strip() for n in args.eval_run.split(",") if n.strip()] or [""]):
      resolve_scene_triads(
        scenes_json_path=args.scenes or None,
        max_batches=args.batches,
        dry_run=args.dry_run,
        sample_only=args.sample_only,
        max_scenes_per_char=args.max_scenes_per_char,
        fresh=args.fresh,
        max_lines=args.max_lines,
        recheck_masked=args.recheck_masked,
        recheck_self=args.recheck_self,
        lock_rows=args.lock_rows,
        eval_run=eval_name,
        relearn_conventions=args.relearn_conventions,
        vote_from=args.vote_from,
        stability_sample=args.stability,
        stability_repeats=args.repeats,
    )
    report_command_finish(status="completed", command="prepare-triad")

