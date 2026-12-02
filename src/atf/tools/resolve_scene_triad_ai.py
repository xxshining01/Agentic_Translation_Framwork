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
from typing import Dict, List, Any, Optional, Tuple

WORKSPACE_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../.."))
if WORKSPACE_ROOT not in sys.path:
    sys.path.insert(0, WORKSPACE_ROOT)

MANIFEST_PATH = os.path.join(WORKSPACE_ROOT, "data", "project_manifest.json")
BRIDGE_URL = "http://127.0.0.1:8765"


def load_manifest() -> Dict[str, Any]:
    if os.path.exists(MANIFEST_PATH):
        try:
            with open(MANIFEST_PATH, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return {}


def check_bridge_status(bridge_url: str = BRIDGE_URL) -> Tuple[bool, bool]:
    """ตรวจสอบสถานะ Bridge Server และ Userscript"""
    try:
        req = urllib.request.Request(f"{bridge_url}/bridge/status")
        with urllib.request.urlopen(req, timeout=3) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            is_server = data.get("status") == "online"
            is_script = bool(data.get("userscript_connected"))
            return is_server, is_script
    except Exception:
        return False, False


def wait_for_bridge_ready(bridge_url: str = BRIDGE_URL) -> bool:
    """ตรวจสอบและรอความพร้อมของ ChatGPT Web Bridge (Port 8765)"""
    first_notify = True
    while True:
        server_ok, script_ok = check_bridge_status(bridge_url)
        if server_ok and script_ok:
            print(f"🌐 [ChatGPT Bridge Online] พอร์ต 8765 ({bridge_url}) พร้อมวิเคราะห์ Triad 100%!\n")
            return True

        if first_notify:
            print("\n" + "=" * 80)
            if not server_ok:
                print("⏳ [Waiting for ChatGPT Bridge Server]")
                print(f"   ไม่พบ Bridge Server ที่ทำงานบน {bridge_url}")
                print("   👉 กรุณาเปิด Terminal อีกหน้าต่าง แล้วรันคำสั่ง:")
                print("      python atf.py bridge")
                print("   👉 จากนั้นเปิดเบราว์เซอร์ไปที่ https://chatgpt.com")
            else:
                print("⏳ [Waiting for ChatGPT Userscript Connection]")
                print(f"   Bridge Server บนพอร์ต 8765 ทำงานแล้ว แต่ยังไม่พบการเชื่อมต่อจากหน้าเว็บ ChatGPT")
                print("   👉 กรุณาเปิดเบราว์เซอร์ไปที่ https://chatgpt.com")
                print("   👉 ตรวจสอบว่าเปิดใช้งาน Tampermonkey Userscript (ATF ChatGPT Web Bridge)")
            print("   (ระบบกำลังรอสัญญาณ Heartbeat จากเบราว์เซอร์อัตโนมัติ...)")
            print("=" * 80 + "\n")
            first_notify = False

        time.sleep(2.0)


def trigger_new_chat(bridge_url: str = BRIDGE_URL):
    """สั่งเปิด New Chat บน ChatGPT Web UI เพื่อล้าง Context เก่า ป้องกัน Attention Decay"""
    try:
        req = urllib.request.Request(
            f"{bridge_url}/bridge/new_chat",
            data=b"{}",
            headers={"Content-Type": "application/json"}
        )
        with urllib.request.urlopen(req, timeout=25) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            print("🔄 [Bridge] สั่งเปิด New Chat สำเร็จเรียบร้อย (Fresh Context Created)")
    except Exception as e:
        print(f"⚠️ [Bridge] แจ้งเปิด New Chat ไม่สำเร็จ (จะดำเนินการต่อตามปกติ): {e}")


def call_chatgpt_api(system_prompt: str, user_prompt: str, bridge_url: str = BRIDGE_URL, max_retries: int = 5) -> str:
    """ส่งคำสั่งวิเคราะห์ไปยัง ChatGPT Bridge ผ่าน /v1/chat/completions"""
    payload = {
        "model": "chatgpt-web",
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ],
        "temperature": 0.1
    }
    data_bytes = json.dumps(payload, ensure_ascii=False).encode("utf-8")

    for attempt in range(1, max_retries + 1):
        try:
            if attempt == 1:
                print("    📤 กำลังส่งพร็อมพ์ไปยัง ChatGPT และรอการวิเคราะห์...")
            else:
                print(f"    📤 กำลังส่งพร็อมพ์ซ้ำไปยังห้องแชตใหม่ (รอบที่ {attempt}/{max_retries}) และรอการวิเคราะห์...")

            req = urllib.request.Request(
                f"{bridge_url}/v1/chat/completions",
                data=data_bytes,
                headers={"Content-Type": "application/json"}
            )
            with urllib.request.urlopen(req, timeout=None) as resp:
                result = json.loads(resp.read().decode("utf-8"))
                content = result.get("choices", [{}])[0].get("message", {}).get("content", "")

                # หากตรวจพบ Message Limit / Context Full ในรอบนี้ ให้สั่ง New Chat ล่วงหน้าสำหรับรอบถัดไปทันที
                if result.get("chat_limit_reached"):
                    print("🔄 [Bridge] ตรวจพบการแจ้งเตือน Message Limit/บริบทเต็ม -> สั่งเปิด New Chat ล่วงหน้าสำหรับรอบถัดไป...")
                    trigger_new_chat(bridge_url)

                if content.strip():
                    return content
                else:
                    raise ValueError("ChatGPT ส่งกลับข้อความว่างเปล่า")
        except Exception as e:
            err_msg = str(e)
            if hasattr(e, "read"):
                try:
                    err_body = json.loads(e.read().decode("utf-8"))
                    err_info = err_body.get("error", {})
                    err_msg = err_info.get("message", str(e))
                except Exception:
                    pass

            print(f"⚠️ [API Call Error] พยายามครั้งที่ {attempt}/{max_retries} ล้มเหลว: {err_msg}")
            if attempt < max_retries:
                # สั่ง Emergency New Chat เสมอเมื่อเกิด Error เพื่อป้องกันการวนซ้ำในห้องเดิมที่ตายหรือค้าง
                print("   👉 สั่ง Emergency New Chat เพื่อเปลี่ยนห้องแชตใหม่ ป้องกันการติดค้างในห้องเดิม...")
                trigger_new_chat(bridge_url)
                wait_time = attempt * 4
                print(f"   ⏳ กำลังรอ {wait_time} วินาทีก่อนลองใหม่...")
                time.sleep(wait_time)
            else:
                raise RuntimeError(f"❌ ChatGPT Web Bridge ไม่สามารถส่งคำตอบได้หลังจากลอง {max_retries} ครั้ง ({err_msg})")

    return ""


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
    """ตรวจสอบและจัดรูปแบบ listener โดยรองรับทั้งตัวละครเดี่ยว, หลายคนคั่นด้วยจุลภาค, Group, Self, Player, None"""
    raw = (lis or "").strip()
    special_vals = ("Self", "Player", "None", "Group")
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

    if valid_parts:
        return ", ".join(valid_parts)

    rem = [c for c in presence if c != spk]
    return rem[0] if rem else "Self"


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
      2. หากมีสรรพนามบุรุษที่ 1 (I/my/me/I'm) -> ("POV_MONOLOGUE", pov_character or "Protagonist", "Self")
      3. หากเป็นคำบรรยายมุมมองบุคคลที่ 3 -> ("NARRATION_3RD", "Narrator", "None")
    """
    clean = (text or "").strip()
    if not clean:
        return "NARRATION_3RD", "Narrator", "None"

    if _QUOTED_SPEECH_RE.match(clean):
        return "AMBIGUOUS_DIALOGUE", "", ""

    outside_quotes = re.sub(r'["“「『][^"”」』]*["”」』]', "", clean)
    if _FIRST_PERSON_RE.search(outside_quotes):
        return "POV_MONOLOGUE", (pov_character or "Protagonist"), "Self"

    return "NARRATION_3RD", "Narrator", "None"


def enforce_triad_guardrails(
    target_dialogues: List[Dict[str, Any]],
    batch_results: Dict[str, Dict[str, Any]],
    resolved_triads: Dict[str, Dict[str, Any]],
    active_leader: str = "",
) -> None:
    """
    Post-LLM Logical Fact Guardrail (ไม่ใช้ Regex ทับการตีความ POV/บทสนทนาของ LLM):
      1. แถวที่มีชื่อตัวละครชัดเจนจาก Engine (orig_spk ไม่อยู่ใน mystery_tags) -> ล็อก Speaker ตาม Engine 100%
      2. แถวไร้ชื่อ/แท็กปริศนา ("", "Untagged", "???", "? ? ?") -> เคารพการวิเคราะห์เชิงความหมายของ LLM
         (ไม่บังคับทับด้วย active_leader หรือ Narrator เพื่อรองรับฉากสลับ POV และบทพูดที่ละประธาน)
      3. Disjointness & Self-Equality -> ห้าม Listener == Third_Person และห้าม Speaker == Listener (ที่ไม่ใช่ Self)
    """
    mystery_tags = {"", "Untagged", "Choice", "System", "???", "? ? ?"}
    for d in target_dialogues:
        r_k = str(d.get("csv_row", d.get("row_idx", "")))
        entry = batch_results.get(r_k)
        if not entry:
            continue
        orig_spk = (d.get("speaker") or "").strip()

        if orig_spk not in mystery_tags and entry.get("speaker") != orig_spk:
            entry["speaker"] = orig_spk

        if entry.get("listener") not in ("None", "") and entry.get("listener") == entry.get("third_person"):
            entry["third_person"] = "None"
        if entry.get("speaker") == entry.get("listener") and entry.get("listener") not in ("Self", "None", ""):
            entry["listener"] = "Self"

        resolved_triads[r_k] = entry


def build_triad_batches_from_packets(
    packets: List[Dict[str, Any]],
    active_leader: str = "",
    max_batch_size: int = 40,
    context_overlap: int = 8,
    glossary_chars: Optional[List[str]] = None,
    actor_id_map: Optional[Dict[str, str]] = None,
    pre_resolved_out: Optional[Dict[str, Dict[str, Any]]] = None,
    sample_only: bool = False,
    max_scenes_per_char: int = 3,
) -> List[Dict[str, Any]]:
    """
    จัดกลุ่มบทสนทนาเป็น Scene Batches ตามความต่อเนื่องของฉาก (ซีนใครซีนมัน):
    1. Scene Isolation: กักบริเวณตัวละครเฉพาะที่อยู่ในฉากนั้นเท่านั้น
    2. Deterministic Pre-Resolution: แยกแยะประโยคไร้ Speaker เป็น 1st-Person POV (Self)
       หรือ 3rd-Person Narrator โดยตรง และข้ามฉากบรรยายล้วนที่ไม่มีบทสนทนา (ประหยัด Token 100%)
    3. Sample-Only Mode: เลือกเฉพาะฉากที่มีบทสนทนาตัวละคร (สูงสุด N ฉากต่อตัวละคร) เพื่อสร้าง Profile
    """
    batches = []
    glossary_list = glossary_chars or []
    actor_id_map = {str(k): str(v).strip() for k, v in (actor_id_map or {}).items() if str(v or "").strip()}
    char_scene_counts: Dict[str, int] = {}
    skipped_narration_scenes = 0

    for pkt in packets:
        packet_id = pkt.get("packet_id", "Unknown")
        filename = pkt.get("filename", "")
        event_ctx = pkt.get("event_context") or "Scene"
        dialogues = pkt.get("dialogues", [])
        explicit_spks = pkt.get("explicit_speakers") or pkt.get("speakers") or []

        if not dialogues:
            continue

        # หากไม่มีบทพูดของตัวละครเลย (System/Items/Noise/Narration) ให้จำแนกและข้ามถ้าไม่กำกวม
        if not explicit_spks and all(d.get("speaker") in ("Untagged", "Choice", "System", "", None) for d in dialogues):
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
                        "reason": f"Deterministic {kind}",
                    }
            if all_deterministic:
                if pre_resolved_out is not None:
                    pre_resolved_out.update(scene_det_map)
                skipped_narration_scenes += 1
                continue

        # โหมด --sample-only: ข้ามฉากที่ตัวละครหลักในฉากถูกเก็บตัวอย่างครบโควต้าแล้ว
        if sample_only and explicit_spks:
            needs_sample = any(char_scene_counts.get(s, 0) < max_scenes_per_char for s in explicit_spks)
            if not needs_sample:
                continue
            for s in explicit_spks:
                char_scene_counts[s] = char_scene_counts.get(s, 0) + 1

        # เสริมตัวละครประกอบจาก Master Glossary และ Engine Actor Variables (\N[id]) ที่ถูกกล่าวถึงในบทสนทนาของฉากนี้
        mentioned_in_scene = []
        combined_scene_text = "\n".join(
            f"{d.get('raw_text', '')} {d.get('clean_text', '')} {d.get('text', '')}" for d in dialogues
        )
        if actor_id_map and "\\" in combined_scene_text:
            for aid in _TRIAD_ACTOR_VAR_RE.findall(combined_scene_text):
                a_name = actor_id_map.get(aid)
                if a_name and a_name not in mentioned_in_scene:
                    mentioned_in_scene.append(a_name)
        if glossary_list:
            for g_name in glossary_list:
                if g_name and g_name in combined_scene_text and g_name not in mentioned_in_scene:
                    mentioned_in_scene.append(g_name)

        # สมาชิกที่ปรากฏตัวในฉากนี้จริง (Physical Scene Presence Set)
        scene_presence = list(dict.fromkeys(
            explicit_spks + ([active_leader] if active_leader else []) + mentioned_in_scene
        ))

        loc_name = pkt.get("location") or filename
        sw_name = pkt.get("story_switch") or ""
        ev_name = pkt.get("event_name") or pkt.get("event_context") or ""
        
        loc_desc_parts = [loc_name]
        if ev_name and ev_name != loc_name:
            loc_desc_parts.append(f"Event: {ev_name}")
        if sw_name and sw_name not in ("Default", "Ambient"):
            loc_desc_parts.append(f"Switch: {sw_name}")
        scene_location_desc = " | ".join(loc_desc_parts)

        total_lines = len(dialogues)
        if total_lines <= max_batch_size:
            batches.append({
                "batch_id": f"{packet_id}",
                "scene_id": packet_id,
                "location": scene_location_desc,
                "scene_presence": scene_presence,
                "active_leader": active_leader,
                "actor_id_map": actor_id_map,
                "previous_context": [],
                "target_dialogues": dialogues,
                "range_desc": f"Rows {dialogues[0].get('csv_row', dialogues[0].get('row_idx', '?'))}..{dialogues[-1].get('csv_row', dialogues[-1].get('row_idx', '?'))} ({total_lines} lines)"
            })
        else:
            # ฉากยาว -> แบ่งเป็นหลาย Batch พร้อมแนบบริบทก่อนหน้าของซีนเดียวกัน
            num_chunks = (total_lines + max_batch_size - 1) // max_batch_size
            for chunk_idx in range(num_chunks):
                start = chunk_idx * max_batch_size
                end = min(start + max_batch_size, total_lines)
                chunk_dlgs = dialogues[start:end]

                # บริบทก่อนหน้า (เฉพาะของซีนเดียวกันนี้เท่านั้น!)
                prev_ctx = []
                if start > 0:
                    ctx_start = max(0, start - context_overlap)
                    prev_ctx = dialogues[ctx_start:start]

                batches.append({
                    "batch_id": f"{packet_id}_Part{chunk_idx + 1:02d}",
                    "scene_id": packet_id,
                    "location": f"{scene_location_desc} (Part {chunk_idx + 1}/{num_chunks})",
                    "scene_presence": scene_presence,
                    "active_leader": active_leader,
                    "actor_id_map": actor_id_map,
                    "previous_context": prev_ctx,
                    "target_dialogues": chunk_dlgs,
                    "range_desc": f"Rows {chunk_dlgs[0].get('csv_row', chunk_dlgs[0].get('row_idx', '?'))}..{chunk_dlgs[-1].get('csv_row', chunk_dlgs[-1].get('row_idx', '?'))} (Lines {start+1}..{end} of {total_lines})"
                })

    if skipped_narration_scenes > 0:
        print(f"⚡ [Smart Scene Filter] ข้ามฉากบรรยาย/ความคิดล้วนที่ไม่ต้องใช้ AI: {skipped_narration_scenes} ฉาก")
    return batches


def build_triad_prompt(batch: Dict[str, Any]) -> Tuple[str, str]:
    """สร้างคำสั่ง System Prompt และ User Prompt สำหรับวิเคราะห์ Triad อย่างแม่นยำ"""
    scene_id = batch["scene_id"]
    location = batch["location"]
    presence = batch["scene_presence"]
    presence_str = ", ".join([f'"{c}"' for c in presence])
    prev_ctx = batch["previous_context"]
    target_dlgs = batch["target_dialogues"]

    system_prompt = f"""You are the ATF Expert Conversational Triad Resolver & Japanese Dialogue Pragmatic Analyst.
Your mission is to resolve the Conversational Triad for each in-game dialogue row:
- Speaker: The character actually uttering the line.
- Listener: The intended recipient of the dialogue (who is being spoken to).
- Third_Person: Any entity explicitly talked ABOUT or inquired about who is NEITHER the Speaker NOR the Listener.
- Role: 'Dialogue' (speaking to another character), 'Monologue' (thinking/talking to self), or 'System' (system description/choice).

🏛️ STRICT SCENE ISOLATION & MULTI-PARTY RULES (RULE_ZERO_HALLUCINATION):
1. Physical Scene Presence Boundary:
   The characters physically present in this scene (including supporting/background NPCs) are:
   [{presence_str}]
2. Listener Candidate Invariant (Single or Multi-Listener):
   - The 'listener' MUST be chosen from [{presence_str}], OR 'Group' (speaking to multiple/all present characters), OR 'Self' (monologue/thought/soliloquy), OR 'Player' (system/choice/inspection), OR 'None'.
   - Multi-Listener Support: If the speaker is addressing TWO or more specific characters at once, list them comma-separated (e.g. "CharA, CharB") or use "Group" for a whole crowd.
   - Do NOT restrict to main characters only; include supporting/background NPCs (e.g. receptionist, shopkeeper, child, passerby) whenever they are the actual speaker or addressee!
   - UNDER NO CIRCUMSTANCES can you invent a character from another scene/map as a listener.
3. Multi-Party Addressee Pragmatics (3+ Characters in Scene):
   - When 3 or more characters are present, do NOT blindly assume the listener is always the same person.
   - Look at vocative direct address (calling someone's name/title e.g. "佐藤様", "先生", "ママ", "由美"), question-answer adjacency pairs, and emotional reactions to determine who is actually being addressed.
   - When a character turns to greet or speak to someone else (e.g. "あ、どうも！", "新婚旅行とかですか？"), identify the new interlocutor immediately.
4. Untagged, Masked & POV-Narration Resolution:
   - First-Person POV Narration ('I/my/me' outside quotes): Identify the TRUE POV narrator of THIS scene from scene context and 'scene_presence' (usually the active protagonist if present, OR another character if the scene switches POV). NEVER blindly attribute 1st-person narration to a bystander/NPC in the scene!
   - First-Person Action Narration vs Spoken Dialogue: If an unattributed 1st-person line describes the narrator's own physical action or inner thought involving another character (e.g. "I nudge [k] to get her to hold back a little bit."), that character is 'third_person' (NOT 'listener'), and 'listener' is 'Self' (or 'None'), 'role' is 'Monologue'. Only set 'listener' to another character when the line is actually SPOKEN TO them.
   - Third-Person Narration vs Omitted-Subject Dialogue: An unattributed line without 'I/my/me' can still be spoken dialogue if the subject is omitted (e.g. "Seriously?", "Wait..."). Use conversational flow and adjacency pairs to distinguish 'Narrator' (3rd-person description, listener='None'/'Player') from spoken dialogue.
   - Punctuation, Moans, Interjections & Sound-Only Lines: Lines consisting solely of punctuation ("...", "?!"), moans/panting ("Haa...", "Nghh~"), stage-action cues ("*gulp*"), or isolated exclamations ("Ah!", "Huh?") are NOT communicative dialogue and NOT 'Self' monologues. Keep 'speaker' as the character making the sound, and set 'listener' = "None", 'third_person' = "None".
   - If 'Unknown' / '???' (masked/anonymous speaker tag): Check 'candidate_speakers' and surrounding conversation. If evidence confirms a character's identity (e.g. Kanade), resolve 'speaker' to that canonical character name so their profile applies; otherwise keep 'Unknown'/'???'. NEVER attribute an in-story speaker to an out-of-universe meta/developer tag or 'System'!
   - Out-of-universe meta / fourth-wall / developer notes addressing the player directly ALWAYS have listener='Player' and role='System'; they are NEVER in-story conversation partners of characters.
   - If multiple characters speak in unison, 'speaker' may also be comma-separated (e.g. "CharA, CharB").
5. Third Person Disambiguation (Single or Multi-Entity):
   - If one or more entities are inquired about or discussed (e.g. "由美が...", "奥さんの...", "赤ちゃん..."), those entities CANNOT be the listener of that statement; list them in 'third_person' (comma-separated if multiple, e.g. "CharA, CharB"). If no third person is mentioned, set 'third_person' to "None".
6. Format: Output ONLY a raw JSON array of objects starting with [ and ending with ]. Do NOT wrap in markdown code blocks (no triple backticks) and no conversational commentary."""

    user_lines = []
    actor_id_map = batch.get("actor_id_map") or {}

    if prev_ctx:
        user_lines.append("=== PREVIOUS CONTEXT IN THIS SAME SCENE (FOR REFERENCE ONLY - DO NOT RE-ANALYZE) ===")
        for d in prev_ctx:
            spk = d.get("speaker", "Untagged")
            txt = _expand_triad_actor_vars(d.get("clean_text", "").replace("\n", " "), actor_id_map)
            user_lines.append(f"[Ref Row {d.get('csv_row')}][{spk}]: {txt}")
        user_lines.append("=== END OF PREVIOUS CONTEXT ===\n")

    user_lines.append("=== DIALOGUES TO ANALYZE IN THIS BATCH ===")
    for d in target_dlgs:
        r_idx = d.get("csv_row")
        spk = d.get("speaker", "Untagged")
        txt = _expand_triad_actor_vars(d.get("clean_text", "").replace("\n", " "), actor_id_map)
        encl = d.get("syntax_enclosure", "none")
        row_obj = {"csv_row": r_idx, "tagged_speaker": spk, "enclosure": encl, "text": txt}
        cand_spks = d.get("candidate_speakers")
        if cand_spks:
            row_obj["candidate_speakers"] = cand_spks
        user_lines.append(json.dumps(row_obj, ensure_ascii=False))

    user_lines.append("""
=== REQUIRED OUTPUT FORMAT ===
Output ONLY a raw JSON array of objects (NO ```json markdown fences, NO backticks, NO extra text) with this EXACT structure for every dialogue row in this batch:
[
  {
    "csv_row": <int>,
    "speaker": "<resolved character name(s), comma-separated if unison>",
    "listener": "<resolved name(s) from scene presence (comma-separated if multiple), or 'Group', 'Self', 'Player', 'None'>",
    "third_person": "<referenced entity name(s) (comma-separated if multiple), or 'None'>",
    "role": "Dialogue" | "Monologue" | "System",
    "reasoning": "<brief explanation of why this listener/speaker was chosen>"
  }
]""")

    user_prompt = f"### SCENE LOCATION: {location}\n### CHARACTERS PRESENT: [{presence_str}]\n\n" + "\n".join(user_lines)
    return system_prompt, user_prompt


def _ingest_parsed_triad_items(
    parsed_items: List[Dict[str, Any]],
    presence: List[str],
    glossary_chars_set: set,
    batch_results: Dict[str, Dict[str, Any]],
    resolved_triads: Dict[str, Dict[str, Any]],
) -> None:
    """Normalize and store parsed triad items into batch_results and resolved_triads."""
    for item in parsed_items:
        if not isinstance(item, dict):
            continue
        try:
            r_idx = int(item.get("csv_row"))
        except (ValueError, TypeError):
            continue
        if r_idx:
            spk = str(item.get("speaker") or "").strip()
            lis = normalize_triad_listener(
                str(item.get("listener") or ""),
                spk,
                presence,
                glossary_chars_set=glossary_chars_set,
            )
            third = str(item.get("third_person") or "None").strip()
            role = str(item.get("role") or "Dialogue").strip()
            entry = {
                "csv_row": r_idx,
                "speaker": spk,
                "listener": lis,
                "third_person": third,
                "role": role,
                "reasoning": str(item.get("reasoning") or ""),
            }
            batch_results[str(r_idx)] = entry
            resolved_triads[str(r_idx)] = entry


def _run_triad_batch_with_bisect(
    batch: Dict[str, Any],
    bridge_url: str,
    depth: int = 0,
    max_depth: int = 3,
) -> List[Dict[str, Any]]:
    """
    Execute a triad batch with JSON recovery, New Chat retry, and Adaptive Bisecting.
    If LLM returns malformed/truncated JSON on a large batch, splits it in half and retries automatically.
    """
    sys_prompt, usr_prompt = build_triad_prompt(batch)
    last_err: Optional[Exception] = None

    for attempt in range(1, 3):
        try:
            raw_resp = call_chatgpt_api(sys_prompt, usr_prompt, bridge_url=bridge_url, max_retries=3)
            report_bridge_response(raw_resp, batch_id=batch.get("batch_id"), command="prepare-triad")
            parsed_items = clean_json_response(raw_resp)
            if isinstance(parsed_items, list) and len(parsed_items) > 0:
                return parsed_items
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
        b1 = dict(batch, batch_id=f"{batch['batch_id']}_a", target_dialogues=dlgs[:mid])
        b2 = dict(batch, batch_id=f"{batch['batch_id']}_b", target_dialogues=dlgs[mid:])
        trigger_new_chat(bridge_url)
        wait_for_bridge_ready(bridge_url)
        res1 = _run_triad_batch_with_bisect(b1, bridge_url, depth=depth + 1, max_depth=max_depth)
        res2 = _run_triad_batch_with_bisect(b2, bridge_url, depth=depth + 1, max_depth=max_depth)
        return res1 + res2

    raise RuntimeError(f"ไม่สามารถวิเคราะห์/กู้คืน JSON ใน Batch {batch['batch_id']} ได้: {last_err}")


def _save_triad_checkpoint(
    checkpoint_file: str,
    completed_batches: List[str],
    resolved_triads: Dict[str, Dict[str, Any]],
) -> None:
    """Atomically save triad checkpoint so interruptions never corrupt progress."""
    tmp_path = checkpoint_file + ".tmp"
    with open(tmp_path, "w", encoding="utf-8") as f_ckpt:
        json.dump(
            {
                "framework": "ATF Universal Triad Resolver",
                "version": "1.1",
                "timestamp": time.strftime("%Y-%m-%dT%H:%M:%S"),
                "completed_batches": completed_batches,
                "total_resolved_rows": len(resolved_triads),
                "resolved_triads": resolved_triads,
            },
            f_ckpt,
            ensure_ascii=False,
            indent=2,
        )
    os.replace(tmp_path, checkpoint_file)


def resolve_scene_triads(
    scenes_json_path: Optional[str] = None,
    output_dir: Optional[str] = None,
    bridge_url: str = BRIDGE_URL,
    max_batches: int = 0,
    dry_run: bool = False,
    sample_only: bool = False,
    max_scenes_per_char: int = 3,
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

    # โหลด Checkpoint เดิม (ถ้ามี)
    resolved_triads: Dict[str, Dict[str, Any]] = {}
    completed_batches: List[str] = []
    if os.path.exists(checkpoint_file):
        try:
            with open(checkpoint_file, "r", encoding="utf-8") as f:
                ckpt = json.load(f)
                resolved_triads = {str(k): v for k, v in ckpt.get("resolved_triads", {}).items()}
                completed_batches = ckpt.get("completed_batches", [])
                print(f"🔄 [Resume Checkpoint] โหลดข้อมูลเดิมสำเร็จ: วิเคราะห์เสร็จแล้ว {len(completed_batches)} Batches ({len(resolved_triads)} แถว)")
        except Exception as e:
            print(f"⚠️ ไม่สามารถอ่าน Checkpoint ได้ เริ่มต้นใหม่: {e}")

    # เตรียม Batches
    actor_id_map = scenes_data.get("registered_database_actors", {})
    batches = build_triad_batches_from_packets(
        packets,
        active_leader=active_leader,
        max_batch_size=40,
        glossary_chars=glossary_chars,
        actor_id_map=actor_id_map,
        pre_resolved_out=resolved_triads,
        sample_only=sample_only,
        max_scenes_per_char=max_scenes_per_char,
    )
    print(f"[*] Coherent Dialogue Batches to Process: {len(batches)} batches")

    # กรองเฉพาะ Batch ที่ยังไม่ได้ทำ
    remaining_batches = [b for b in batches if b["batch_id"] not in completed_batches]
    print(f"[*] Remaining Batches to Analyze       : {len(remaining_batches)} batches\n")

    if not remaining_batches:
        print("✅ [Complete] ทุก Scene ได้รับการวิเคราะห์ Triad ครบ 100% แล้ว!")
        # บันทึกไฟล์ผลลัพธ์สุดท้าย
        with open(final_map_file, "w", encoding="utf-8") as f:
            json.dump({str(k): v for k, v in resolved_triads.items()}, f, ensure_ascii=False, indent=2)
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

        print(f"[{idx}/{len(remaining_batches)}] 🎬 วิเคราะห์ฉาก: {b_id} | {loc} | {r_desc}")
        print(f"    👥 สมาชิกในฉาก: {presence}")

        if dry_run:
            # โหมดจำลองผลลัพธ์ออฟไลน์
            for d in batch["target_dialogues"]:
                r_idx = d["csv_row"]
                spk = d.get("speaker", "Untagged")
                if spk == "Untagged":
                    spk = active_leader
                other_spks = [s for s in presence if s != spk]
                lis = other_spks[0] if other_spks else "Self"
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

        # รีเซ็ต New Chat ทุกๆ 3 Batches (รวมถึง Batch แรกของการรัน) เพื่อป้องกันการส่งต่อในห้องแชตเก่าที่ค้างอยู่และลดความหน่วงของโหมดคิด (Thinking Mode)
        batch_counter += 1
        if (batch_counter - 1) % 3 == 0:
            print("🔄 [Context Guard] สั่งเปิด New Chat ที่สะอาด (ทุกๆ 3 Batches) เพื่อล้างความจำสะสม ป้องกันห้องแชตหน่วง/เต็ม...")
            trigger_new_chat(bridge_url)
            time.sleep(2.0)

        max_batch_auto_resumes = 4
        batch_done = False
        for resume_try in range(1, max_batch_auto_resumes + 1):
            try:
                parsed_items = _run_triad_batch_with_bisect(batch, bridge_url=bridge_url)

                batch_results: Dict[str, Dict[str, Any]] = {}
                _ingest_parsed_triad_items(parsed_items, presence, glossary_chars_set, batch_results, resolved_triads)

                # [RULE_SYSTEM_PRINCIPLES]: ตรวจสอบการตกหล่นและ Auto-Repair ทุกแถวใน Batch (No-Skip Guarantee)
                missing_dlgs = [d for d in batch["target_dialogues"] if str(d["csv_row"]) not in batch_results]
                if len(missing_dlgs) > 2:
                    print(f"    🔧 [Auto-Repair] พบแถวตกหล่น {len(missing_dlgs)} แถว -> ส่งวิเคราะห์ซ่อมเฉพาะส่วนที่ขาด...")
                    mini_batch = dict(batch)
                    mini_batch["target_dialogues"] = missing_dlgs
                    try:
                        m_items = _run_triad_batch_with_bisect(mini_batch, bridge_url=bridge_url, depth=1, max_depth=3)
                        _ingest_parsed_triad_items(m_items, presence, glossary_chars_set, batch_results, resolved_triads)
                    except Exception as rep_err:
                        print(f"    ⚠️ [Auto-Repair] ซ่อมด้วย AI ไม่สำเร็จ ใช้ Scene Context Fallback แทน: {rep_err}")

                for d in batch["target_dialogues"]:
                    r_k = str(d["csv_row"])
                    if r_k not in batch_results:
                        spk = d.get("speaker") or active_leader
                        if spk == "Untagged":
                            spk = active_leader
                        rem = [c for c in presence if c != spk]
                        lis = rem[0] if rem else "Self"
                        repair_entry = {
                            "csv_row": d["csv_row"],
                            "speaker": spk,
                            "listener": lis,
                            "third_person": "None",
                            "role": "Dialogue" if lis != "Self" else "Monologue",
                            "reasoning": "Auto-repaired: Omitted from model response",
                        }
                        batch_results[r_k] = repair_entry
                        resolved_triads[r_k] = repair_entry

                enforce_triad_guardrails(batch["target_dialogues"], batch_results, resolved_triads, active_leader=active_leader)

                # บันทึกลง JSONL Log
                with open(log_file, "a", encoding="utf-8") as f_log:
                    log_entry = {
                        "batch_id": b_id,
                        "location": loc,
                        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%S"),
                        "resolved_count": len(batch_results),
                        "items": list(batch_results.values()),
                    }
                    f_log.write(json.dumps(log_entry, ensure_ascii=False) + "\n")

                completed_batches.append(b_id)
                processed_count += 1

                # State Persistence Checkpoint แบบ Atomic
                _save_triad_checkpoint(checkpoint_file, completed_batches, resolved_triads)
                report_progress(batches_done=len(completed_batches), batch_id=b_id, command="prepare-triad")

                print(f"    ✅ สำเร็จ: สรุป Triad ได้ {len(batch_results)} แถว (รวมสะสม: {len(resolved_triads)} แถว)")
                batch_done = True
                break

            except Exception as e:
                print(f"    ❌ ล้มเหลวใน Batch {b_id} (ครั้งที่ {resume_try}/{max_batch_auto_resumes}): {e}")
                _save_triad_checkpoint(checkpoint_file, completed_batches, resolved_triads)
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
        with open(final_map_file, "w", encoding="utf-8") as f:
            json.dump({str(k): v for k, v in resolved_triads.items()}, f, ensure_ascii=False, indent=2)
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
    args = parser.parse_args()

    def _triad_excepthook(exc_type, exc_val, exc_tb):
        import traceback as _tb
        cat = classify_exception(exc_val)
        detail = "".join(_tb.format_exception(exc_type, exc_val, exc_tb))
        report_command_finish(status=cat, error_category=cat, error_detail=detail, command="prepare-triad")
        sys.__excepthook__(exc_type, exc_val, exc_tb)
        sys.exit(EXIT_CODE_API_BRIDGE_ERROR if cat == "api_bridge_error" else EXIT_CODE_SYSTEM_CRASH)

    sys.excepthook = _triad_excepthook

    resolve_scene_triads(
        scenes_json_path=args.scenes or None,
        max_batches=args.batches,
        dry_run=args.dry_run,
        sample_only=args.sample_only,
        max_scenes_per_char=args.max_scenes_per_char,
    )
    report_command_finish(status="completed", command="prepare-triad")

