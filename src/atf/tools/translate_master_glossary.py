#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ATF Master Glossary Translator (v6.0 - Live ChatGPT Web Bridge)
================================================================
ส่งรายชื่อตัวละคร (Characters), สถานที่ (Places), ไอเทม (Items), สกิล (Skills), 
และคำสั่งระบบ (System_UI) ใน tlas_glossary.json ที่ยังว่างอยู่
ไปให้ ChatGPT แปลและแปลทับศัพท์เป็นภาษาไทยระดับวรรณกรรมเกมอย่างเป็นทางการ

สถาปัตยกรรม:
- Bridge Transport: ส่งผ่าน http://127.0.0.1:8765 (/v1/chat/completions)
- Role-Aware Localization: แปลตามบทบาท (เช่น 夫 -> สามี, 凛 -> ริน, 遠藤 -> เอนโด, 受付のおばあさん -> คุณยายพนักงานต้อนรับ)
- In-Place Glossary Update: อัปเดตฟิลด์ "th" ใน tlas_glossary.json ทันที
- Zero Hallucination: คงชื่อคีย์เดิมของภาษาญี่ปุ่นไว้ 100% แก้เฉพาะคำแปลไทย
"""

import os
import sys
import json
import time
import urllib.request
import urllib.error
import re
from typing import Dict, Any, List, Tuple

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
BRIDGE_URL = "http://127.0.0.1:8765"


from atf.core.manifest_loader import load_manifest


from atf.core.jsonio import load_json_safe


from atf.core.bridge_client import call_chatgpt_api, check_bridge_status, wait_for_bridge_ready








def extract_json_object(text: str) -> Dict[str, Any]:
    text = text.strip()
    clean_text = re.sub(r'^```(?:json)?\s*', '', text, flags=re.MULTILINE)
    clean_text = re.sub(r'\s*```$', '', clean_text, flags=re.MULTILINE)
    match = re.search(r'\{.*\}', clean_text, re.DOTALL)
    if match:
        return json.loads(match.group(0))
    return json.loads(clean_text)


GLOSSARY_SECTIONS: List[Tuple[str, str, str]] = [
    ("Characters", "Character", "Characters"),
    ("Places", "Location / Map", "Places"),
    ("Items", "Item / Equipment", "Items"),
    ("Skills", "Skill / Ability", "Skills"),
    ("System_UI", "Game System UI", "System UI"),
    ("Speaker_Actions", "Speaker Namebox Action/State Suffix", "Speaker Actions"),
    ("Terms", "Game Term / Lore", "Terms"),
]
BATCH_SIZE = 50


def save_json_atomic(filepath: str, data: Dict[str, Any]) -> None:
    """Atomically write JSON data to disk."""
    temp_path = filepath + ".tmp"
    with open(temp_path, "w", encoding="utf-8") as fp:
        json.dump(data, fp, ensure_ascii=False, indent=2)
    os.replace(temp_path, filepath)


def build_glossary_prompts(user_payload: Dict[str, Dict[str, str]]) -> Tuple[str, str]:
    """Build system and user prompts for a glossary translation batch."""
    system_prompt = """You are an elite video game localization linguist and narrative editor specializing in Thai localization.
Your mission is to provide accurate, natural, and authentic Thai localization for video game entity names, items, skills, speaker action suffixes, and system terms from any source language.

LOCALIZATION GUIDELINES:
1. Characters:
   - Proper names: Transliterate into natural, consistent Thai phonetics matching the character's linguistic origin.
   - Relational/Descriptive role titles (kinship terms, occupations, numbered NPCs): Translate semantically into natural Thai according to their narrative role.
2. Places:
   - Localize naturally for maximum narrative immersion, balancing semantic translation for common place nouns and clean transliteration for proper location names.
3. Items:
   - Translate consumables, key items, equipment, and collectibles into natural, concise Thai RPG/game terminology.
4. Skills:
   - Translate combat/passive skills and abilities into impactful, concise Thai game terminology matching the tone.
5. System_UI:
   - Use standard, concise Thai gaming UI terminology suitable for menus, buttons, and HUD labels.
6. Speaker_Actions:
   - Brief action/state suffixes displayed next to a character's name inside a dialogue namebox (e.g., thinking, writing, reading, yelling, playing audio).
   - Translate concisely into natural Thai namebox suffixes (keep any trailing '...' if present in the source). Fix obvious source typos semantically.
7. Terms:
   - Localize lore/worldbuilding terms consistently into natural Thai.
8. Output Schema:
   - Return STRICTLY a valid JSON object matching ONLY the sections and keys provided in the input:
     {
       "<Section>": {"<Original_Key>": "<Thai_Translation>", ...}
     }
   - Every input key MUST be present with a non-empty Thai translation.
   - No conversational text, no markdown preamble."""

    user_prompt = f"""Please localize all the following video game entities into authentic Thai:

{json.dumps(user_payload, ensure_ascii=False, indent=2)}

Return ONLY the raw JSON object."""
    return system_prompt, user_prompt


def collect_pending_terms(glossary_data: Dict[str, Any]) -> List[Tuple[str, str, str]]:
    """Collect all (section, key, description) entries with empty 'th' across all glossary sections."""
    pending: List[Tuple[str, str, str]] = []
    for section, default_desc, _ in GLOSSARY_SECTIONS:
        sec_dict = glossary_data.get(section)
        if not isinstance(sec_dict, dict):
            continue
        for key, info in sec_dict.items():
            if not isinstance(info, dict):
                continue
            if not (info.get("th") or "").strip():
                desc = info.get("role") or info.get("category") or default_desc
                pending.append((section, key, str(desc)))
    return pending


def translate_batch_with_retry(
    batch_items: List[Tuple[str, str, str]],
    glossary_data: Dict[str, Any],
    output_glossary: str,
    bridge_url: str = BRIDGE_URL,
    max_retries: int = 2,
) -> int:
    """Translate a batch of glossary items, retrying omitted keys and checkpointing atomically."""
    remaining = list(batch_items)
    updated_count = 0

    for attempt in range(max_retries + 1):
        if not remaining:
            break

        payload: Dict[str, Dict[str, str]] = {}
        for section, key, desc in remaining:
            payload.setdefault(section, {})[key] = desc

        system_prompt, user_prompt = build_glossary_prompts(payload)
        raw_resp = call_chatgpt_api(user_prompt, system_prompt=system_prompt, bridge_url=bridge_url)

        try:
            translated_dict = extract_json_object(raw_resp)
        except Exception as e:
            if attempt < max_retries:
                print(f"⚠️ [JSON Parse Warning] Attempt {attempt + 1} failed ({e}). Retrying batch...")
                continue
            print(f"[❌] Error parsing ChatGPT JSON response: {e}")
            print("Raw response:\n", raw_resp)
            sys.exit(1)

        if not isinstance(translated_dict, dict):
            if attempt < max_retries:
                print(f"⚠️ [Schema Warning] Attempt {attempt + 1} returned non-dict. Retrying batch...")
                continue
            print("[❌] ChatGPT response is not a JSON object.")
            sys.exit(1)

        next_remaining: List[Tuple[str, str, str]] = []
        for section, key, desc in remaining:
            sec_trans = translated_dict.get(section)
            th_val = sec_trans.get(key) if isinstance(sec_trans, dict) else None
            th_clean = str(th_val).strip() if th_val is not None else ""
            if th_clean and key in glossary_data.get(section, {}):
                glossary_data[section][key]["th"] = th_clean
                updated_count += 1
                print(f"  [{section:15}] {key:20} -> {th_clean}")
            else:
                next_remaining.append((section, key, desc))

        save_json_atomic(output_glossary, glossary_data)
        remaining = next_remaining
        if remaining and attempt < max_retries:
            print(f"🔁 [Retry] {len(remaining)} term(s) omitted in response. Retrying...")

    if remaining:
        missing_preview = ", ".join(f"{sec}:{k}" for sec, k, _ in remaining[:10])
        raise RuntimeError(
            f"Failed to translate {len(remaining)} glossary term(s) after {max_retries + 1} attempts: {missing_preview}"
        )

    return updated_count


def translate_master_glossary():
    manifest = load_manifest()
    output_glossary = manifest.get("output_glossary_json")
    if not output_glossary:
        tlas_dir = manifest.get("output_tlas_dir") or os.path.join(WORKSPACE_ROOT, "data", "tlas")
        output_glossary = os.path.join(tlas_dir, "tlas_glossary.json")

    print("=" * 80)
    print("      ATF MASTER GLOSSARY TRANSLATOR (v6.0 - Live ChatGPT Bridge)      ")
    print("========================================================================")
    print(f"[*] Target Glossary File: {output_glossary}")

    if not os.path.exists(output_glossary):
        print(f"[❌] Glossary file not found: {output_glossary}")
        print("Please run 'python atf.py prepare-glossary' first.")
        sys.exit(1)

    glossary_data = load_json_safe(output_glossary)
    if not isinstance(glossary_data, dict):
        print("[❌] Invalid glossary JSON format.")
        sys.exit(1)

    pending_items = collect_pending_terms(glossary_data)
    counts_by_section: Dict[str, int] = {}
    for sec, _, _ in pending_items:
        counts_by_section[sec] = counts_by_section.get(sec, 0) + 1

    print(f"[*] Total Terms to Localize: {len(pending_items)} terms")
    for section, _, label in GLOSSARY_SECTIONS:
        cnt = counts_by_section.get(section, 0)
        if section in glossary_data or cnt > 0:
            print(f"    - {label:16}: {cnt} terms")
    print()

    if not pending_items:
        print("🎉 [✔] All terms in tlas_glossary.json are already translated into Thai!")
        return

    # รอการเชื่อมต่อ Bridge
    wait_for_bridge_ready(BRIDGE_URL)

    total_batches = (len(pending_items) + BATCH_SIZE - 1) // BATCH_SIZE
    updated_count = 0
    for idx in range(0, len(pending_items), BATCH_SIZE):
        batch = pending_items[idx : idx + BATCH_SIZE]
        batch_num = (idx // BATCH_SIZE) + 1
        print(f"🚀 Sending Master Glossary batch {batch_num}/{total_batches} ({len(batch)} terms) to ChatGPT Web Bridge...")
        updated_count += translate_batch_with_retry(batch, glossary_data, output_glossary, bridge_url=BRIDGE_URL)

    print("\n" + "=" * 80)
    print(f"🎉 Successfully Translated & Locked {updated_count} Glossary Terms in:")
    print(f"   {output_glossary}")
    print("=" * 80 + "\n")


if __name__ == "__main__":
    translate_master_glossary()

