#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ATF Ren'Py Universal Places & Items Harvester + AI Classifier
=============================================================
[RULE_ZERO_HARDCODE & RULE_SYSTEM_PRINCIPLES COMPLIANT]
สกัดผู้สมัครสถานที่ (Places) และไอเทม (Items) จากสคริปต์ Ren'Py จริง (.rpy + tl/*.rpy):
1. UI/String entries (ชื่อห้อง, แผนที่, ร้านค้า, เมนู, ไอเทม)
2. Mid-sentence Capitalized Proper Nouns / Multi-Word Phrases (freq >= 2)
3. Scene/Background tag hints (scene bg <name>)
แล้วส่งให้ ChatGPT Web Bridge คัดกรองและแปลไทยลง tlas_glossary.json["Places"] & ["Items"]
โดยไม่ทับ Characters เดิมที่มีอยู่แล้ว
"""

import hashlib
import json
import os
import re
from collections import Counter, defaultdict
from typing import Any, Dict, List, Set, Tuple

from atf.tools.extract_sfx_and_dic import (
    BRIDGE_URL,
    atomic_write_json,
    call_chatgpt_api,
    extract_json_object,
    load_json_safe,
    trigger_new_chat,
    wait_for_bridge_ready,
)

_MID_CAP_PHRASE_RE = re.compile(
    r"(?<!^)(?<!\. )(?<![!?¿¡] )\b([A-Z\u00C0-\u00D6\u00D8-\u00DE][a-zA-Z\u00C0-\u024F0-9']+(?:\s+[A-Z\u00C0-\u00D6\u00D8-\u00DE][a-zA-Z\u00C0-\u024F0-9']+){0,2})\b"
)
_PLACE_GRAMMAR_RE = re.compile(
    r"\b(?:in|at|to|from|into|inside|outside|near|on)\s+(?:the|a|an|my|our|this|that)\s+"
    r"([a-z][a-z']{2,16}(?:\s+[a-z][a-z']{2,14})?)\b"
)
_ITEM_GRAMMAR_RE = re.compile(
    r"\b(?:buy|bought|use|used|give|gave|take|took|hold|holding|got|find|found|bring|brought|wear|wearing)\s+"
    r"(?:a|an|the|some|two|my|your|his|her)?\s*([a-z][a-z']{2,16}(?:\s+[a-z][a-z']{2,14})?)\b"
)
_SCENE_BG_RE = re.compile(r"^\s*(?:scene|show)\s+(?:bg\s+)?([a-zA-Z0-9_ ]+)", re.MULTILINE)

_STOP_CAP_WORDS = {
    "i", "i'm", "i'll", "i've", "i'd", "the", "a", "an", "this", "that", "these", "those",
    "here", "there", "my", "your", "his", "her", "our", "their", "it", "he", "she", "we",
    "they", "you", "yes", "no", "yeah", "ok", "okay", "oh", "ah", "uh", "um", "well",
    "hey", "wait", "what", "why", "how", "when", "where", "who", "god", "jesus", "man",
    "sir", "ma'am", "mr", "ms", "mrs", "miss", "monday", "tuesday", "wednesday",
    "thursday", "friday", "saturday", "sunday",
}
_TRAILING_PARTICLES = {"out", "off", "up", "down", "back", "away", "in", "on", "over", "around"}


def _collect_scene_bg_hints(game_dir: str) -> Set[str]:
    hints: Set[str] = set()
    if not game_dir or not os.path.isdir(game_dir):
        return hints
    for root, dirs, files in os.walk(game_dir):
        dirs[:] = [d for d in dirs if d.lower() not in ("tl", "cache", "saves", "__pycache__")]
        for fname in files:
            if not fname.lower().endswith(".rpy"):
                continue
            fpath = os.path.join(root, fname)
            try:
                with open(fpath, "r", encoding="utf-8-sig", errors="replace") as f:
                    content = f.read()
                for m in _SCENE_BG_RE.findall(content):
                    cleaned = m.strip().replace("_", " ").lower()
                    if 3 <= len(cleaned) <= 40:
                        hints.add(cleaned)
            except Exception:
                continue
    return hints


def harvest_renpy_place_item_candidates(
    game_dir: str,
    entries: List[Any],
    known_chars_low: Set[str],
    max_candidates: int = 220,
) -> List[Dict[str, Any]]:
    """สกัดผู้สมัคร Places & Items จากสคริปต์ Ren'Py จริง (Zero Hardcode)"""
    bg_hints = _collect_scene_bg_hints(game_dir)
    term_counts: Counter = Counter()
    term_kinds: Dict[str, str] = {}
    term_samples: Dict[str, List[str]] = defaultdict(list)

    for e in entries:
        orig = (getattr(e, "original", "") or "").strip()
        if not orig:
            continue
        etype = getattr(e, "entry_type", "")

        if etype == "string":
            # UI strings (เฉพาะชื่อสถานที่/ไอเทมสั้นๆ 1-3 คำ ไม่เอา Choice ที่ขึ้นต้นด้วยกริยาหรือมีราคา/วงเล็บ)
            if 2 <= len(orig) <= 28 and 1 <= len(orig.split()) <= 3:
                if not any(ch in orig for ch in ("{", "}", "[", "]", "%", "\n", "=", ":", "$", "(", ")", "?", "!")):
                    low = orig.lower()
                    if low not in known_chars_low and low not in _STOP_CAP_WORDS:
                        term_counts[orig] += 2
                        term_kinds[orig] = "ui_label"
                        if len(term_samples[orig]) < 2:
                            term_samples[orig].append(f"[UI] {orig}")
            continue

        for m in _MID_CAP_PHRASE_RE.findall(orig):
            cand = m.strip()
            low = cand.lower()
            if len(cand) < 3 or low in known_chars_low or low in _STOP_CAP_WORDS:
                continue
            if any(w in _STOP_CAP_WORDS for w in low.split() if len(low.split()) == 1):
                continue
            term_counts[cand] += 2 if any(h in low for h in bg_hints) else 1
            term_kinds.setdefault(cand, "proper_noun")
            if len(term_samples[cand]) < 2:
                term_samples[cand].append(orig[:140])

        for rx, kind_tag in ((_PLACE_GRAMMAR_RE, "place_noun"), (_ITEM_GRAMMAR_RE, "item_noun")):
            for m in rx.findall(orig):
                cand = m.strip()
                words = cand.lower().split()
                if words and words[-1] in _TRAILING_PARTICLES:
                    continue
                low = cand.lower()
                if len(cand) < 3 or low in known_chars_low or low in _STOP_CAP_WORDS:
                    continue
                term_counts[cand] += 2 if (kind_tag == "place_noun" and any(h in low for h in bg_hints)) else 1
                term_kinds.setdefault(cand, kind_tag)
                if len(term_samples[cand]) < 2:
                    term_samples[cand].append(orig[:140])

    # Merge case-insensitively keeping most frequent casing
    merged: Dict[str, Dict[str, Any]] = {}
    for term, cnt in term_counts.most_common():
        if cnt < 2 and term_kinds.get(term) != "ui_label":
            continue
        low = term.lower()
        if low in merged:
            merged[low]["frequency"] += cnt
            continue
        merged[low] = {
            "term": term,
            "frequency": cnt,
            "source_kind": term_kinds.get(term, "proper_noun"),
            "samples": term_samples.get(term, [])[:2],
        }

    ranked = sorted(merged.values(), key=lambda x: (-x["frequency"], x["term"]))
    return ranked[:max_candidates]


def _build_entity_prompt(chunk: List[Dict[str, Any]]) -> Tuple[str, str]:
    sys_prompt = (
        "You are an expert video game localization lexicographer.\n"
        "Classify the candidate terms extracted from a game script into ONLY:\n"
        "1. 'Places': Real in-game locations, buildings, rooms, shops, schools, stations, towns, or map areas.\n"
        "2. 'Items': Real in-game physical objects, key items, gifts, tools, devices, consumables, or outfits.\n\n"
        "STRICT RULES:\n"
        "- NEVER include full action sentences, menu choices (e.g. 'Buy condoms ($20)'), or phrasal/undressing fragments "
        "(e.g. 'shirt off', 'pant off', 'cock out', 'dick out')!\n"
        "- STRICTLY EXCLUDE body parts / anatomy (e.g. cock, dick, pussy, tits, hand, mouth, face, hair, body) — those are NOT Items!\n"
        "- For 'Items', keep ONLY real standalone physical objects, consumables, gifts, tickets, tools, or key items "
        "(e.g. condom, hot dog, ticket, phone, key, coffee, uniform).\n"
        "- For 'Places', keep ONLY real locations, rooms, buildings, shops, or map areas (e.g. classroom, rooftop, bathroom, maid cafe, Superland).\n"
        "- DISCARD ordinary verbs, adjectives, UI buttons (Save/Load/Back/Yes/No), character names, or abstract words.\n"
        "- Provide natural, accurate Thai translations ('th') suitable for consistent game glossary locking.\n"
        "- Output ONLY a raw JSON object with exact schema (no markdown fences):\n"
        '{"Places": {"<term>": {"th": "<คำแปลไทย>"}}, "Items": {"<term>": {"th": "<คำแปลไทย>"}}}'
    )
    lines = []
    for c in chunk:
        smp = " | ".join(c.get("samples", []))
        lines.append(f"- {c['term']} [{c['source_kind']}, freq={c['frequency']}]: {smp}")
    usr_prompt = "CANDIDATE TERMS FROM GAME SCRIPT:\n" + "\n".join(lines)
    return sys_prompt, usr_prompt


def run_renpy_extract_places_items(
    manifest: Dict[str, Any],
    entries: List[Any],
    glossary_payload: Dict[str, Any],
    out_glossary: str,
    fresh: bool = False,
) -> Tuple[int, int]:
    """คัดกรองและแปล Places & Items ผ่าน ChatGPT Web Bridge ลง tlas_glossary.json (ไม่ทับ Characters เดิม)"""
    game_dir = manifest.get("renpy_game_dir") or manifest.get("game_data_directory") or manifest.get("game_directory")
    tlas_dir = manifest.get("output_tlas_dir") or os.path.dirname(out_glossary)
    ckpt_path = os.path.join(tlas_dir, "checkpoints", "renpy_places_items_checkpoint.json")

    if fresh:
        glossary_payload["Places"] = {
            k: v for k, v in (glossary_payload.get("Places") or {}).items()
            if isinstance(v, dict) and v.get("manual")
        }
        glossary_payload["Items"] = {
            k: v for k, v in (glossary_payload.get("Items") or {}).items()
            if isinstance(v, dict) and v.get("manual")
        }
        if os.path.exists(ckpt_path):
            os.remove(ckpt_path)

    chars_dict = glossary_payload.get("Characters", {})
    known_chars_low: Set[str] = set()
    for cname, cinfo in chars_dict.items():
        known_chars_low.add(cname.lower())
        if isinstance(cinfo, dict):
            for al in cinfo.get("aliases", []) or []:
                if isinstance(al, str) and al.strip():
                    known_chars_low.add(al.strip().lower())

    # ข้ามคำศัพท์ที่อยู่ใน dic_glossary.json แล้ว (เช่น คำสแลง/อวัยวะเพศ) ไม่ให้หลุดมาเป็น Item
    dic_doc = load_json_safe(os.path.join(tlas_dir, "dic_glossary.json")) or {}
    for dk in (dic_doc.get("dictionary") or {}):
        if isinstance(dk, str) and dk.strip():
            known_chars_low.add(dk.strip().lower())

    places_dict = glossary_payload.setdefault("Places", {})
    items_dict = glossary_payload.setdefault("Items", {})
    existing_low = {k.lower() for k in places_dict} | {k.lower() for k in items_dict}

    candidates = harvest_renpy_place_item_candidates(game_dir, entries, known_chars_low)
    pending = [c for c in candidates if c["term"].lower() not in existing_low]

    print(f"[*] Ren'Py Places/Items Candidates: {len(candidates)} total | {len(pending)} pending AI classification")
    if not pending:
        return len(places_dict), len(items_dict)

    cp = load_json_safe(ckpt_path) or {}
    completed_batches: Set[str] = set(cp.get("completed_batches", []))
    places_dict.update(cp.get("Places", {}))
    items_dict.update(cp.get("Items", {}))

    batch_size = 75
    chunks = [pending[i : i + batch_size] for i in range(0, len(pending), batch_size)]
    # ชื่อ batch ผูกกับคำในชุด: checkpoint จากรอบก่อน/เวอร์ชันเกมก่อนต้องไม่ทำให้คำชุดใหม่ถูกข้าม
    b_ids = [f"ENT_{i:02d}_" + hashlib.sha1("|".join(sorted(c["term"].lower() for c in ch)).encode("utf-8")).hexdigest()[:8]
             for i, ch in enumerate(chunks, 1)]
    if any(b not in completed_batches for b in b_ids):
        wait_for_bridge_ready(BRIDGE_URL)

    for idx, chunk in enumerate(chunks, 1):
        b_id = b_ids[idx - 1]
        if b_id in completed_batches:
            continue
        print(f"  [{idx}/{len(chunks)}] 🗺️ กำลังคัดกรอง & แปล Places/Items Batch {b_id} ({len(chunk)} terms)...")
        if idx == 1 or (idx - 1) % 4 == 0:
            trigger_new_chat(BRIDGE_URL)

        sys_p, usr_p = _build_entity_prompt(chunk)
        res = None
        for attempt in range(1, 4):
            try:
                raw = call_chatgpt_api(usr_p, system_prompt=sys_p, bridge_url=BRIDGE_URL)
                res = extract_json_object(raw)
                break
            except Exception as ex:
                print(f"    ⚠️ [Attempt {attempt}/3] {b_id}: {ex}")
                trigger_new_chat(BRIDGE_URL)

        if not isinstance(res, dict):
            raise RuntimeError(f"Failed to extract Places/Items in {b_id}")

        lookup = {c["term"].lower(): c for c in chunk}
        for sec_name, target_map, ent_type in (("Places", places_dict, "Place"), ("Items", items_dict, "Item")):
            sec_data = res.get(sec_name, {})
            if not isinstance(sec_data, dict):
                continue
            for k, v in sec_data.items():
                if not isinstance(v, dict) or not v.get("th"):
                    continue
                orig = lookup.get(k.strip().lower())
                canon_k = orig["term"] if orig else k.strip()
                if canon_k in target_map and isinstance(target_map[canon_k], dict) and target_map[canon_k].get("manual"):
                    continue
                target_map[canon_k] = {
                    "th": str(v["th"]).strip(),
                    "type": ent_type,
                    "enforce": True,
                    "frequency": orig["frequency"] if orig else 1,
                }

        completed_batches.add(b_id)
        atomic_write_json(ckpt_path, {
            "completed_batches": sorted(list(completed_batches)),
            "Places": places_dict,
            "Items": items_dict,
        })
        atomic_write_json(out_glossary, glossary_payload)
        print(f"    ✅ อัปเดต Places={len(places_dict)}, Items={len(items_dict)}")

    return len(places_dict), len(items_dict)
