#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ATF Universal Profile Bio & Relationship Description Enricher
=============================================================
[RULE_ZERO_HARDCODE & RULE_SYSTEM_PRINCIPLES COMPLIANT]
อ่านโปรไฟล์ที่มีอยู่แล้ว + หลักฐานบทสนทนาจริงในเกม (rpgm_scenes_v5.json + triad_resolution_map.json)
แล้วส่งให้ ChatGPT Web Bridge สรุปเป็นคำอธิบายภาษาไทยที่มนุษย์อ่านเข้าใจง่าย:
  1. character_description       : คำอธิบายตัวละคร (บทบาท, นิสัย, วิธีการพูดในเรื่อง)
  2. relationship_description    : คำอธิบายความสัมพันธ์ของแต่ละคู่ใน base_state.relationships
  3. key_discrepancies           : รายงานจุดที่คำอธิบายจากบทสนทนาอาจขัดแย้งกับ Key เดิม (สำหรับ Human Recheck)

ไม่ทับค่า Key เดิม (identity, personality, roles, affinity, intimacy, power_dynamic, speech_style)
รองรับ State Persistence Checkpoint รายตัวละคร, No Timeout, Retry + New Chat และ --audit-only
"""

import os
import re
import sys
import json
import glob
import time
import argparse
from typing import Any, Dict, List, Optional, Set, Tuple

if sys.stdout and hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
    except Exception:
        pass

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
SRC_DIR = os.path.join(BASE_DIR, "src")
if SRC_DIR not in sys.path:
    sys.path.insert(0, SRC_DIR)

from atf.tools.analyze_character_profiles import (
    BRIDGE_URL,
    load_manifest,
    load_json_safe,
    wait_for_bridge_ready,
    trigger_new_chat,
    call_chatgpt_api,
    _sanitize_llm_json_text,
)


def extract_bio_json(text: str) -> Dict[str, Any]:
    """สกัดและซ่อมแซม JSON object จากคำตอบของ ChatGPT อย่างทนทาน"""
    cleaned = _sanitize_llm_json_text(text)
    if "{" not in cleaned:
        raise ValueError("No JSON object '{' found in LLM response.")
    repaired_commas = re.sub(r",\s*([}\]])", r"\1", cleaned)
    decoder = json.JSONDecoder(strict=False)
    for src in (cleaned, repaired_commas):
        pos = 0
        while pos < len(src):
            idx = src.find("{", pos)
            if idx == -1:
                break
            try:
                obj, _ = decoder.raw_decode(src, idx)
                if isinstance(obj, dict) and ("character_description" in obj or "relationship_descriptions" in obj):
                    return obj
            except Exception:
                pass
            pos = idx + 1

    # Fallback: ซ่อม JSON ที่ถูกตัดท้ายเล็กน้อย (ปิดวงเล็บที่ขาด)
    start = repaired_commas.find("{")
    if start != -1:
        frag = repaired_commas[start:]
        for suffix in ("}", '"}', '"}}', '"]}', '""}}'):
            try:
                obj = json.loads(frag + suffix, strict=False)
                if isinstance(obj, dict) and ("character_description" in obj or "relationship_descriptions" in obj):
                    return obj
            except Exception:
                pass
    raise ValueError("Valid bio JSON ('character_description' / 'relationship_descriptions') not found in response.")


def _format_scene_line(dlg: Dict[str, Any], triad_map: Dict[str, Any]) -> str:
    r_k = str(dlg.get("csv_row", dlg.get("row_idx", "")))
    txt = (dlg.get("clean_text") or dlg.get("raw_text") or "").strip()
    tri = triad_map.get(r_k, {}) if triad_map else {}
    spk = (tri.get("speaker") or dlg.get("speaker") or "Narrator").strip()
    lis = (tri.get("listener") or "").strip()
    tp = (tri.get("third_person") or "").strip()
    tp_part = f" [3P:{tp}]" if tp and tp != "None" else ""
    return f"  {spk} -> {lis or '?'}{tp_part}: {txt}"


_NONVERBAL_NOISE_RE = re.compile(
    r"^(?:[\W_]+|"
    r"(?:hmph|huh|eh|uh|um|er|erm|ah+|oh+|ow+|ugh+|ngh+|mm+|mhm|tsk|pff+|heh+|hah+|ha+|wah+|"
    r"kyaa+|haa+|fwa+|aah+|ooh+|eep|ack|gasp|pant|sigh|moan|groan|sniff|sob|gulp|z+)"
    r"(?:[\s\W_]+(?:ah+|oh+|mm+|hh+|uh+|hm+|huh|eh|ha+|ngh+))*[\W_]*)$",
    re.I,
)


def _is_skippable_noise(txt: str) -> bool:
    """
    คัดกรองเฉพาะ Noise ที่ไม่มีคุณค่าทางความหมาย/บุคลิก (เช่น อักษรพิเศษล้วน หรือเสียงคราง/หอบซ้ำๆ)
    แต่ยังคงเก็บคำอุทานที่มีคำศัพท์/คำสบถ (เช่น Fuck, Shit, Damn) ไว้เพื่อวิเคราะห์ Formality & นิสัย
    """
    clean = re.sub(r"\{/?[a-zA-Z0-9_=+-]+\}", "", txt or "")
    clean_no_stage = re.sub(r"\*[^*]+\*", "", clean).strip()
    if not clean_no_stage:
        return True
    if not re.search(r"[a-zA-Z0-9\u0E00-\u0E7F\u3040-\u30FF\u4E00-\u9FFF]", clean_no_stage):
        return True
    return bool(_NONVERBAL_NOISE_RE.match(clean_no_stage))


def build_character_evidence_batches(
    char_name: str,
    aliases: List[str],
    packets: List[Dict[str, Any]],
    triad_map: Dict[str, Any],
    max_batch_chars: int = 24000,
) -> List[str]:
    """
    Zero-Truncation Evidence Builder:
    รวบรวมทุกฉากที่ตัวละครเกี่ยวข้อง 100% (ไม่ตัดเพดานทิ้ง) พร้อมคัดกรอง Noise และลดความซ้ำซ้อนต่อฉาก
    แล้วแบ่งเป็น Batch ขนาดพอดีส่งให้ LLM วิเคราะห์ต่อเนื่องจนจบเรื่อง
    """
    name_set = {char_name.lower()} | {a.lower() for a in aliases if a}
    scene_blocks: List[str] = []

    for pkt in packets:
        scene_file = pkt.get("filename") or ""
        scene_loc = pkt.get("location") or scene_file or "Scene"
        dlgs = pkt.get("dialogues", [])
        if not dlgs:
            continue

        char_indices: List[int] = []
        for idx, dlg in enumerate(dlgs):
            r_k = str(dlg.get("csv_row", dlg.get("row_idx", "")))
            txt = (dlg.get("clean_text") or dlg.get("raw_text") or "").strip()
            if not txt:
                continue
            tri = triad_map.get(r_k, {}) if triad_map else {}
            spk_low = (tri.get("speaker") or dlg.get("speaker") or "").strip().lower()
            lis_low = (tri.get("listener") or "").strip().lower()
            tp_low = (tri.get("third_person") or "").strip().lower()
            mentioned = any(n in txt.lower() for n in name_set if len(n) >= 3)
            if spk_low in name_set or lis_low in name_set or tp_low in name_set or mentioned:
                char_indices.append(idx)

        file_match = char_name.lower() in scene_file.lower()
        if not char_indices and not file_match:
            continue

        selected_idx: Set[int] = set()
        if file_match:
            selected_idx.update(range(min(20, len(dlgs))))
        for idx in char_indices:
            for nb_i in range(max(0, idx - 1), min(len(dlgs), idx + 2)):
                selected_idx.add(nb_i)

        lines_out: List[str] = [f"[Scene: {scene_loc} | File: {scene_file}]"]
        seen_short_in_scene: Set[str] = set()
        for idx in sorted(selected_idx):
            dlg = dlgs[idx]
            txt = (dlg.get("clean_text") or dlg.get("raw_text") or "").strip()
            if not txt or _is_skippable_noise(txt):
                continue
            norm_short = txt.lower()
            if len(norm_short) <= 22:
                if norm_short in seen_short_in_scene:
                    continue
                seen_short_in_scene.add(norm_short)
            lines_out.append(_format_scene_line(dlg, triad_map))

        if len(lines_out) > 1:
            scene_blocks.append("\n".join(lines_out))

    if not scene_blocks:
        return ["(No dialogue lines found)"]

    batches: List[str] = []
    cur_blocks: List[str] = []
    cur_len = 0
    for blk in scene_blocks:
        if len(blk) > max_batch_chars:
            if cur_blocks:
                batches.append("\n\n".join(cur_blocks))
                cur_blocks, cur_len = [], 0
            # Split oversized single scene cleanly by lines
            cur_sub: List[str] = []
            sub_len = 0
            for ln in blk.splitlines():
                if cur_sub and sub_len + len(ln) + 1 > max_batch_chars:
                    batches.append("\n".join(cur_sub))
                    cur_sub, sub_len = [ln], len(ln)
                else:
                    cur_sub.append(ln)
                    sub_len += len(ln) + 1
            if cur_sub:
                batches.append("\n".join(cur_sub))
            continue

        if cur_blocks and cur_len + len(blk) + 2 > max_batch_chars:
            batches.append("\n\n".join(cur_blocks))
            cur_blocks, cur_len = [blk], len(blk)
        else:
            cur_blocks.append(blk)
            cur_len += len(blk) + 2

    if cur_blocks:
        batches.append("\n\n".join(cur_blocks))
    return batches


def build_bio_prompt(
    pdata: Dict[str, Any],
    batch_text: str,
    batch_idx: int = 1,
    total_batches: int = 1,
    running_summary: Optional[Dict[str, Any]] = None,
) -> Tuple[str, str]:
    """สร้าง System Prompt และ User Prompt แบบ Progressive (รองรับ 100% ของทุกฉากโดยไม่ตัดทิ้ง)"""
    char_name = pdata.get("name", "")
    th_name = pdata.get("th_name", char_name)
    ident = pdata.get("identity", {})
    base_style = pdata.get("base_speech_style", {})
    bs = pdata.get("base_state", {})
    per_tags = [p.get("tag", "") for p in bs.get("personality", []) if isinstance(p, dict)]
    rels = bs.get("relationships", [])

    progressive_rule = ""
    if running_summary:
        progressive_rule = (
            "\n6. PROGRESSIVE REFINEMENT: You are reading Batch "
            f"{batch_idx}/{total_batches} of this character's scenes. "
            "Merge & refine the PREVIOUS SUMMARY with new facts, roles, relationships, and discrepancies found in this batch. "
            "Do NOT erase valid story facts discovered in earlier batches!\n"
        )

    system_prompt = (
        "You are an expert narrative analyst & Thai localization editor for video games.\n"
        "Your task is to write concise, accurate, human-readable Thai descriptions for a character profile "
        "so human reviewers can easily verify the character's identity, personality, story role, and relationships "
        "against the structured keys.\n\n"
        "STRICT RULES:\n"
        "1. ZERO HALLUCINATION: Base your descriptions strictly on the provided dialogue/scene evidence. "
        "Do NOT invent story events that are not supported by the text.\n"
        "2. NATURAL THAI PROSE: Write clear, natural Thai sentences (not tag codes).\n"
        "3. MANDATORY COMPLETENESS: In 'relationship_descriptions', you MUST include EVERY single <target_name> "
        "listed under 'Relationships' in CURRENT STRUCTURED KEYS (exact key spelling, no skipping). "
        "If no direct dialogue lines exist for a pair, state clearly in Thai that direct dialogue evidence is absent "
        "or summarize based on general scene context.\n"
        "4. KEY CONSISTENCY CHECK: Compare what happens in the dialogue evidence against the existing structured keys "
        "(gender, age, personality tags, relationship roles, affinity, intimacy, power_dynamic, speech_style). "
        "If any key clearly contradicts the dialogue evidence, list it briefly in 'key_discrepancies'. "
        "If everything matches, return an empty list [].\n"
        "5. Output ONLY a single raw JSON object (no markdown fences, no commentary) with exact schema:\n"
        "{\n"
        '  "character_description": "3-5 ประโยคภาษาไทยอธิบายชัดเจนว่าตัวละครนี้เป็นใคร อาชีพ/สถานะ/บทบาทในเรื่อง นิสัยใจคอ บุคลิก และลักษณะการพูด (อ้างอิงจากชื่อฉาก/บทบรรยาย/บทสนทนาจริง)",\n'
        '  "relationship_descriptions": {\n'
        '    "<target_name>": "1-3 ประโยคภาษาไทยอธิบายความสัมพันธ์ สถานะต่อกัน ความรู้สึก พฤติกรรม และวิธีพูดคุยกับตัวละครนี้"\n'
        "  },\n"
        '  "key_discrepancies": ["(ถ้ามี) จุดที่ Key เดิมขัดแย้งกับบทสนทนาจริง เช่น ..."]\n'
        "}"
        + progressive_rule
    )

    rel_lines = []
    for r in rels:
        t_name = r.get("target_name", "")
        t_th = r.get("target_th_name", t_name)
        sp = r.get("speech_style", {})
        rel_lines.append(
            f"  - {t_name} ({t_th}): roles={r.get('roles', [])}, affinity={r.get('affinity')}, "
            f"intimacy={r.get('intimacy')}, power={r.get('power_dynamic')}, "
            f"pronouns=(self='{sp.get('self_pronoun', '')}', target='{sp.get('target_pronoun', '')}', "
            f"ending='{sp.get('ending_particle', '')}', formality={sp.get('formality_level', '')})"
        )

    prev_block = ""
    if running_summary:
        prev_block = (
            "PREVIOUS RUNNING SUMMARY (refine & enrich with new scenes below):\n"
            + json.dumps(running_summary, ensure_ascii=False, indent=2)
            + "\n\n"
        )

    user_prompt = (
        f"TARGET CHARACTER: {char_name} ({th_name}) | SCENE BATCH {batch_idx}/{total_batches}\n"
        f"CURRENT STRUCTURED KEYS:\n"
        f"- Identity: gender={ident.get('gender')}, age={ident.get('age')}, number={ident.get('number')}\n"
        f"- Personality Tags: {per_tags}\n"
        f"- Base Speech Style: {base_style}\n"
        f"- Relationships ({len(rels)}):\n" + ("\n".join(rel_lines) if rel_lines else "  (None)") + "\n\n"
        + prev_block
        + "DIALOGUE & SCENE EVIDENCE:\n"
        + batch_text
    )
    return system_prompt, user_prompt


def insert_description_keys_cleanly(
    pdata: Dict[str, Any],
    char_desc: str,
    rel_descs: Dict[str, str],
    discrepancies: List[str],
) -> Dict[str, Any]:
    """แทรก character_description และ relationship_description โดยไม่ทับ Key เดิม"""
    new_pdata: Dict[str, Any] = {}
    inserted_char_desc = False
    for k, v in pdata.items():
        new_pdata[k] = v
        if k == "identity" and not inserted_char_desc:
            new_pdata["character_description"] = char_desc
            if discrepancies:
                new_pdata["key_discrepancies"] = discrepancies
            else:
                new_pdata.pop("key_discrepancies", None)
            inserted_char_desc = True
    if not inserted_char_desc:
        new_pdata["character_description"] = char_desc
        if discrepancies:
            new_pdata["key_discrepancies"] = discrepancies

    rels = new_pdata.get("base_state", {}).get("relationships", [])
    rel_descs_clean = {str(k).strip(): str(v).strip() for k, v in (rel_descs or {}).items() if str(v).strip()}
    rel_descs_low = {k.lower(): v for k, v in rel_descs_clean.items()}
    for r in rels:
        if not isinstance(r, dict):
            continue
        t_name = str(r.get("target_name", "")).strip()
        desc = rel_descs_clean.get(t_name) or rel_descs_low.get(t_name.lower(), "")
        if not desc and t_name:
            t_low = t_name.lower()
            for k_low, v in rel_descs_low.items():
                if k_low.startswith(t_low + " ") or k_low.startswith(t_low + "("):
                    desc = v
                    break
        if desc:
            r["relationship_description"] = desc

    return new_pdata


def write_audit_report(profiles_dir: str, out_report_path: str) -> None:
    """สร้างรายงานเปรียบเทียบ Description vs Keys (Human Recheck Markdown)"""
    lines = [
        "# Profile Bio vs Structured Keys Audit Report",
        "",
        "ใช้สำหรับตรวจสอบ Human Recheck ว่า `character_description` และ `relationship_description` ตรงกับ Key ที่ระบบใช้แปลจริงหรือไม่",
        "",
    ]
    disc_total = 0
    for fp in sorted(glob.glob(os.path.join(glob.escape(profiles_dir), "*.json"))):
        d = load_json_safe(fp) or {}
        cname = d.get("name", os.path.splitext(os.path.basename(fp))[0])
        th_name = d.get("th_name", cname)
        ident = d.get("identity", {})
        bs = d.get("base_state", {})
        per_tags = [p.get("tag", "") for p in bs.get("personality", []) if isinstance(p, dict)]
        cdesc = d.get("character_description", "(ยังไม่มี character_description)")
        discs = d.get("key_discrepancies", [])
        disc_total += len(discs)

        lines.append(f"## {cname} ({th_name})")
        lines.append(f"- **Keys:** `{ident.get('gender')}` / `{ident.get('age')}` / `{ident.get('number')}` | Personality: `{', '.join(per_tags)}`")
        lines.append(f"- **Description:** {cdesc}")
        if discs:
            lines.append("- **⚠️ Discrepancies Flagged by AI:**")
            for item in discs:
                lines.append(f"  - {item}")
        rels = bs.get("relationships", [])
        if rels:
            lines.append("- **Relationships:**")
            for r in rels:
                tname = r.get("target_name", "")
                sp = r.get("speech_style", {})
                rdesc = r.get("relationship_description", "(ยังไม่มี relationship_description)")
                pro_str = f"self=`{sp.get('self_pronoun', '')}`"
                if tname != "Self":
                    pro_str += f", target=`{sp.get('target_pronoun', '')}`"
                pro_str += f", end=`{sp.get('ending_particle', '')}`, f={sp.get('formality_level', '')}"
                lines.append(
                    f"  - **{tname}**: `{r.get('affinity')}` / `{r.get('intimacy')}` / `{r.get('power_dynamic')}` ({pro_str}) — {rdesc}"
                )
        lines.append("")

    with open(out_report_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    print(f"📝 บันทึกรายงานเปรียบเทียบ Description vs Keys แล้วที่: {out_report_path} (พบจุดสังเกต {disc_total} รายการ)")


class _BioBlockedError(RuntimeError):
    """Raised when LLM repeatedly refuses/times out on dialogue evidence even after bisect."""


def build_deterministic_keys_bio(pdata: Dict[str, Any]) -> Dict[str, Any]:
    """สร้างคำอธิบายภาษาไทยจาก Structured Keys โดยตรงเมื่อ LLM ปฏิเสธ/ไม่ตอบสนอง"""
    cname = pdata.get("name", "Unknown")
    th_name = pdata.get("th_name", cname)
    ident = pdata.get("identity", {})
    bs = pdata.get("base_state", {})
    per_tags = [p.get("tag", "") for p in bs.get("personality", []) if isinstance(p, dict) and p.get("tag")]
    sp = pdata.get("base_speech_style") or bs.get("speech_style", {})
    char_desc = (
        f"{th_name} ({cname}) — เพศ: {ident.get('gender', 'UNKNOWN')}, "
        f"ช่วงวัย: {ident.get('age', 'UNKNOWN')}, "
        f"บุคลิก: {', '.join(per_tags) if per_tags else 'ไม่ระบุ'}, "
        f"สรรพนามแทนตัว: '{'/'.join(sp.get('self_options') or [sp.get('self_pronoun', '')])}'"
    )
    rel_descs: Dict[str, str] = {}
    for r in bs.get("relationships", []):
        if not isinstance(r, dict):
            continue
        tname = r.get("target_name", "")
        if not tname:
            continue
        rsp = r.get("speech_style", {})
        roles = ", ".join(r.get("roles", [])) or "ไม่ระบุบทบาท"
        contexts = ", ".join(m.get("context", "") for m in r.get("evidence_modes") or []) or "ไม่ระบุ"
        rel_descs[tname] = (
            f"บทบาท: {roles} | บริบทที่พบ: {contexts} "
            f"(แทนตัว '{'/'.join(rsp.get('self_options') or [rsp.get('self_pronoun', '')])}', "
            f"เรียกอีกฝ่าย '{'/'.join(rsp.get('target_options') or [rsp.get('target_pronoun', '')])}')"
        )
    return {
        "character_description": char_desc,
        "relationship_descriptions": rel_descs,
        "key_discrepancies": [
            "[LLM_SAFETY_BLOCKED] สรุปจาก Structured Keys อัตโนมัติเนื่องจาก LLM ไม่ตอบสนอง/ปฏิเสธการประมวลผลบทสนทนา (ควรตรวจทานด้วยตนเอง)"
        ],
    }


def _fallback_keys_only_bio(pdata: Dict[str, Any], bridge_url: str = BRIDGE_URL) -> Dict[str, Any]:
    """ลองสรุปจาก Structured Keys เพียงอย่างเดียว (ไม่ส่งบทสนทนาดิบ) หากไม่ผ่านให้ใช้ Deterministic Fallback"""
    cname = pdata.get("name", "Unknown")
    print(f"    🛡️ [Safety Fallback] กำลังลองสรุป Bio ของ {cname} จาก Structured Keys โดยไม่ส่งบทสนทนาดิบ...")
    sys_prompt, usr_prompt = build_bio_prompt(
        pdata,
        "(Dialogue evidence omitted due to content-filter timeout; summarize strictly from CURRENT STRUCTURED KEYS above.)",
        1,
        1,
    )
    try:
        trigger_new_chat(bridge_url)
        raw = call_chatgpt_api(usr_prompt, system_prompt=sys_prompt, bridge_url=bridge_url, max_retries=1)
        obj = extract_bio_json(raw)
        discs = [str(x).strip() for x in obj.get("key_discrepancies", []) if str(x).strip()]
        discs.append("[LLM_KEYS_ONLY_FALLBACK] สรุปจาก Structured Keys เนื่องจากบทสนทนาดิบถูกปฏิเสธ/หมดเวลา")
        obj["key_discrepancies"] = discs
        return obj
    except Exception as ex:
        print(f"    ⚠️ [Keys-Only Fallback Failed] {cname}: {ex} -> ใช้ Deterministic Keys Summary แทน")
        return build_deterministic_keys_bio(pdata)


def main():
    parser = argparse.ArgumentParser(description="ATF Universal Profile Bio & Relationship Description Enricher")
    parser.add_argument("--dry-run", action="store_true", help="ดูตัวอย่าง Prompt และจำนวนตัวละครโดยไม่เรียก Bridge")
    parser.add_argument("--fresh", action="store_true", help="ล้าง Checkpoint Bio เดิมแล้วสร้าง Description ใหม่ทั้งหมด")
    parser.add_argument("--char", type=str, default="", help="ระบุชื่อตัวละครที่ต้องการรันเฉพาะเจาะจง")
    parser.add_argument("--audit-only", action="store_true", help="สร้างรายงานเปรียบเทียบ Description vs Keys จากไฟล์โปรไฟล์ที่มีอยู่ทันที")
    args = parser.parse_args()

    manifest = load_manifest()
    output_tlas_dir = manifest.get("output_tlas_dir") or os.path.join(BASE_DIR, "data", "tlas")
    profiles_dir = manifest.get("output_profiles_dir") or os.path.join(output_tlas_dir, "profiles")
    scenes_path = manifest.get("output_scenes_json") or os.path.join(output_tlas_dir, "rpgm_scenes_v5.json")
    triad_path = os.path.join(output_tlas_dir, "triad_resolution_map.json")
    ckpt_path = os.path.join(output_tlas_dir, "checkpoints", "profile_bio_checkpoint.json")
    audit_report_path = os.path.join(output_tlas_dir, "profile_bio_vs_keys_audit.md")

    os.makedirs(os.path.dirname(ckpt_path), exist_ok=True)

    if args.audit_only:
        write_audit_report(profiles_dir, audit_report_path)
        return

    profile_files = sorted(glob.glob(os.path.join(glob.escape(profiles_dir), "*.json")))
    if not profile_files:
        print(f"❌ ไม่พบไฟล์โปรไฟล์ใน: {profiles_dir}")
        sys.exit(1)

    scenes_data = load_json_safe(scenes_path) or {}
    packets = scenes_data.get("packets", [])
    triad_map = load_json_safe(triad_path) or {}

    completed_chars: Set[str] = set()
    char_progress: Dict[str, Any] = {}
    if not args.fresh and os.path.exists(ckpt_path):
        cp = load_json_safe(ckpt_path) or {}
        completed_chars = set(cp.get("completed_chars", []))
        char_progress = cp.get("char_progress", {})

    target_files = []
    for fp in profile_files:
        pdata = load_json_safe(fp) or {}
        cname = pdata.get("name", os.path.splitext(os.path.basename(fp))[0])
        if args.char and cname.lower() != args.char.strip().lower():
            continue
        rels_list = pdata.get("base_state", {}).get("relationships", [])
        all_rels_described = all(
            isinstance(r, dict) and bool(str(r.get("relationship_description", "")).strip())
            for r in rels_list
        )
        if not args.char and not args.fresh and cname in completed_chars and pdata.get("character_description") and all_rels_described:
            continue
        target_files.append((fp, pdata, cname))

    print("\n" + "=" * 80)
    print("   ATF PROFILE BIO & RELATIONSHIP DESCRIPTION ENRICHER")
    print("=" * 80)
    print(f"[*] Profiles Directory : {profiles_dir} ({len(profile_files)} total)")
    print(f"[*] Remaining to Enrich: {len(target_files)} character(s)")
    print(f"[*] Checkpoint File    : {ckpt_path}")

    if not target_files:
        print("✅ ทุกโปรไฟล์มี Description ครบแล้ว!")
        write_audit_report(profiles_dir, audit_report_path)
        return

    if args.dry_run:
        fp0, pd0, cn0 = target_files[0]
        batches0 = build_character_evidence_batches(cn0, pd0.get("aliases", []), packets, triad_map)
        sp0, up0 = build_bio_prompt(pd0, batches0[0], 1, len(batches0))
        print(f"\n🔍 [DRY-RUN] ตัวอย่างตัวละครแรก: {cn0} | Total Batches (Zero Truncation): {len(batches0)} | Batch 1 length: {len(sp0) + len(up0):,} chars")
        print(up0[:900] + ("\n..." if len(up0) > 900 else ""))
        return

    wait_for_bridge_ready(BRIDGE_URL)

    def _save_bio_checkpoint():
        tmp_cp = ckpt_path + ".tmp"
        with open(tmp_cp, "w", encoding="utf-8") as cf:
            json.dump(
                {
                    "completed_chars": sorted(list(completed_chars)),
                    "char_progress": char_progress,
                    "last_updated": time.time(),
                },
                cf,
                ensure_ascii=False,
                indent=2,
            )
        os.replace(tmp_cp, ckpt_path)

    total_calls = 0
    for idx, (fp, pdata, cname) in enumerate(target_files, 1):
        batches = build_character_evidence_batches(cname, pdata.get("aliases", []), packets, triad_map)
        prog = char_progress.get(cname, {}) if not args.fresh else {}
        start_batch = int(prog.get("next_batch", 0))
        running_summary = prog.get("running_summary")

        print(f"\n[{idx}/{len(target_files)}] 🧠 กำลังสรุปคำอธิบายตัวละคร: {cname} ({len(batches)} batches, 0 truncated)...")

        def _run_bio_chunk(chunk_text: str, label: str, cur_summary: Optional[Dict[str, Any]], depth: int = 0) -> Dict[str, Any]:
            nonlocal total_calls
            sys_prompt, usr_prompt = build_bio_prompt(
                pdata, chunk_text, b_idx + 1, len(batches), running_summary=cur_summary
            )
            if total_calls == 0 or total_calls % 4 == 0:
                trigger_new_chat(BRIDGE_URL)

            max_attempts = 2
            last_err = None
            raw = ""
            for attempt in range(1, max_attempts + 1):
                try:
                    raw = call_chatgpt_api(usr_prompt, system_prompt=sys_prompt, bridge_url=BRIDGE_URL, max_retries=1)
                    obj = extract_bio_json(raw)
                    total_calls += 1
                    return obj
                except Exception as ex:
                    last_err = ex
                    print(f"    ⚠️ [Attempt {attempt}/{max_attempts}] {cname} {label}: {ex}")
                    if raw:
                        prev = str(raw).replace("\n", "\\n")
                        print(f"       [Raw Preview]: {prev[:180]} ... {prev[-80:] if len(prev) > 180 else ''}")
                    trigger_new_chat(BRIDGE_URL)
                    time.sleep(3)

            # Adaptive Bisect (No-Skip Resilience)
            lines = chunk_text.splitlines()
            if len(lines) > 30 and depth < 2:
                mid = len(lines) // 2
                print(f"    ✂️ [Adaptive Bisect] แบ่ง {cname} {label} ({len(lines)} บรรทัด) เป็น 2 ส่วน...")
                s1 = _run_bio_chunk("\n".join(lines[:mid]), f"{label}a", cur_summary, depth + 1)
                s2 = _run_bio_chunk("\n".join(lines[mid:]), f"{label}b", s1, depth + 1)
                return s2

            raise _BioBlockedError(f"ไม่สามารถสรุป Bio ของ {cname} ({label}): {last_err}")

        try:
            for b_idx in range(start_batch, len(batches)):
                running_summary = _run_bio_chunk(batches[b_idx], f"Batch {b_idx+1}/{len(batches)}", running_summary)
                char_progress[cname] = {"next_batch": b_idx + 1, "running_summary": running_summary}
                _save_bio_checkpoint()
                print(f"    ✅ Batch {b_idx+1}/{len(batches)} สำเร็จ")
        except _BioBlockedError as be:
            print(f"    ⚠️ [Blocked/Timeout] {be}")
            running_summary = _fallback_keys_only_bio(pdata, bridge_url=BRIDGE_URL)

        char_desc = str((running_summary or {}).get("character_description", "")).strip()
        rel_descs = (running_summary or {}).get("relationship_descriptions", {})
        discrepancies = [str(x).strip() for x in (running_summary or {}).get("key_discrepancies", []) if str(x).strip()]

        updated = insert_description_keys_cleanly(pdata, char_desc, rel_descs, discrepancies)
        tmp_fp = fp + ".tmp"
        with open(tmp_fp, "w", encoding="utf-8") as f:
            json.dump(updated, f, ensure_ascii=False, indent=2)
        os.replace(tmp_fp, fp)

        completed_chars.add(cname)
        char_progress.pop(cname, None)
        _save_bio_checkpoint()

        flag_msg = f" | ⚠️ จุดสังเกต Key: {len(discrepancies)}" if discrepancies else " | ✅ Key ตรงกับบริบท"
        print(f"    💾 บันทึก {cname}.json เรียบร้อย ({len(rel_descs)} relationships){flag_msg}")

    write_audit_report(profiles_dir, audit_report_path)
    print("\n🎉 เสร็จสมบูรณ์! สามารถเปิดไฟล์รายงานเปรียบเทียบ Description vs Keys เพื่อทำ Human Recheck ได้เลยครับ")


if __name__ == "__main__":
    main()
