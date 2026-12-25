#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ATF Universal Character Alias, Nickname & Typo Discovery Engine (v1.0 - Zero Hardcode)
======================================================================================
ค้นหาชื่อเล่น (Nicknames), ชื่อเต็ม (Full Names), ตัวสะกดผิด (Typos), และชื่อลากเสียง (Elongated Calls)
จากบทสนทนาทั้งเกมแบบ 2-Stage Hybrid Pipeline:
- Stage 1 (Python Statistical Harvester): ใช้คณิตศาสตร์สตริงล้วนๆ (Edit Distance, Prefix,
  Multi-Word Component, Elongated-Letter Folding) สแกนทั้ง Dialogue และ Speaker Tags
  โดยปราศจากลิสต์คำต้องห้ามหรือชื่อเกมแบบ Hardcode 100%
- Stage 2 (1-Shot LLM Verification): ส่งคู่คำ + ประโยคจริง 2-3 ประโยคจากเกมให้ LLM
  ตัดสินจากบริบทภาษาต้นฉบับว่าแต่ละคู่เป็น typo / nickname / full_name / elongated หรือ reject
- Stage 3 (Persistence & Sync): บันทึกลง alias_mapping.json (แบบ Atomic) และซิงค์เข้า
  tlas_glossary.json + profiles/*.json อัตโนมัติ (Non-Destructive Merge)
"""

import argparse
import csv
import difflib
import glob
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from collections import Counter, defaultdict
from typing import Any, Dict, List, Optional, Set, Tuple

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
BRIDGE_URL = "http://127.0.0.1:8765"


from atf.core.manifest_loader import load_manifest


from atf.core.jsonio import atomic_write_json, load_json_safe





def fold_repeated_chars(text: str) -> str:
    """ยุบตัวอักษรซ้ำติดกัน >= 3 ตัวเหลือ 1 ตัว (เช่น 'Aaaaa' -> 'A', 'Bbbbb' -> 'B')"""
    return re.sub(r"(.)\1{2,}", r"\1", text.lower())


def fold_all_double_chars(text: str) -> str:
    """ยุบตัวอักษรซ้ำติดกัน >= 2 ตัวเหลือ 1 ตัว เพื่อจับ Typo ที่พิมพ์ตัวซ้ำตกหรือเกิน"""
    return re.sub(r"(.)\1+", r"\1", text.lower())


from atf.core.bridge_client import call_chatgpt_api, wait_for_bridge_ready





def extract_json_array(text: str) -> List[Dict[str, Any]]:
    clean = text.strip()
    clean = re.sub(r"^```(?:json)?\s*", "", clean, flags=re.MULTILINE)
    clean = re.sub(r"\s*```$", "", clean, flags=re.MULTILINE)
    m = re.search(r"\[.*\]", clean, re.DOTALL)
    raw = m.group(0) if m else clean
    parsed = json.loads(raw)
    return parsed if isinstance(parsed, list) else []


def harvest_engine_portrait_and_scene_candidates(
    data_dir: str,
    scenes_path: str,
    canonical_characters: List[str],
    actor_id_map: Dict[str, str],
    allowed_styles: Set[str],
) -> List[Dict[str, Any]]:
    """
    Universal Engine-Level & Contextual Cross-Speaker Identity Harvester (Zero Hardcode):
    ค้นหาคู่ Speaker Tags ที่สะกดต่างกันสิ้นเชิงแต่เป็นตัวละครเดียวกันจากหลักฐานจริงของเอนจินเกม:
    1. Shared RPG Maker Face Portrait (code 101 faceName + faceIndex เดียวกันแต่ใช้คนละ Speaker Tag)
    2. Self-Introduction / Direct Cross-Speaker Naming ในซีนเดียวกัน (เช่น Speaker Tag A ถูกเรียกชื่อหรือแนะนำตัวด้วยชื่อ B)
    """
    results: List[Dict[str, Any]] = []
    canon_by_low = {c.lower(): c for c in canonical_characters if c and len(c.strip()) >= 2}
    seen_pairs: Set[Tuple[str, str]] = set()

    # 1. สแกน RPG Maker Map*.json & CommonEvents.json เพื่อหาคู่ Speaker Tags ที่ใช้ Face Portrait เดียวกัน
    if data_dir and os.path.isdir(data_dir):
        portrait_to_speakers: Dict[Tuple[str, int], Counter] = defaultdict(Counter)
        portrait_samples: Dict[Tuple[str, int, str], List[str]] = defaultdict(list)

        json_files = sorted(glob.glob(os.path.join(glob.escape(data_dir), "Map[0-9]*.json")))
        ce_file = os.path.join(data_dir, "CommonEvents.json")
        if os.path.exists(ce_file):
            json_files.append(ce_file)

        def _walk_cmd_list(cmd_list):
            if not isinstance(cmd_list, list):
                return
            cur_face = ("", -1)
            for cmd in cmd_list:
                if not isinstance(cmd, dict):
                    continue
                code = cmd.get("code")
                params = cmd.get("parameters", [])
                if code == 101 and len(params) >= 2:
                    fname = str(params[0] or "").strip()
                    try:
                        fidx = int(params[1])
                    except Exception:
                        fidx = -1
                    cur_face = (fname, fidx) if fname else ("", -1)
                    # RPG Maker MZ มี speaker name ใน params[4]
                    if len(params) >= 5 and isinstance(params[4], str) and params[4].strip() and cur_face[0]:
                        spk_mz = params[4].strip()
                        if spk_mz.lower() in canon_by_low:
                            portrait_to_speakers[cur_face][canon_by_low[spk_mz.lower()]] += 1
                elif code == 401 and params and cur_face[0]:
                    line = str(params[0] or "").strip()
                    has_tag, _, spk, _ = parse_speaker_tag(line, actor_id_map=actor_id_map, allowed_styles=allowed_styles)
                    if has_tag and spk and spk.lower() in canon_by_low:
                        c_spk = canon_by_low[spk.lower()]
                        portrait_to_speakers[cur_face][c_spk] += 1
                        key_s = (cur_face[0], cur_face[1], c_spk)
                        if len(portrait_samples[key_s]) < 2:
                            portrait_samples[key_s].append(line[:160])

        for jf in json_files:
            jdata = load_json_safe(jf)
            if isinstance(jdata, dict) and isinstance(jdata.get("events"), list):
                for ev in jdata["events"]:
                    if isinstance(ev, dict):
                        for pg in ev.get("pages", []) or []:
                            if isinstance(pg, dict):
                                _walk_cmd_list(pg.get("list"))
            elif isinstance(jdata, list):
                for ce in jdata:
                    if isinstance(ce, dict):
                        _walk_cmd_list(ce.get("list"))

        for face_key, spk_counter in portrait_to_speakers.items():
            if len(spk_counter) < 2 or len(spk_counter) > 5:
                continue
            ranked = spk_counter.most_common()
            primary_spk = ranked[0][0]
            for other_spk, cnt in ranked[1:]:
                if other_spk.lower() == primary_spk.lower():
                    continue
                pair = (primary_spk, other_spk)
                if pair in seen_pairs or (other_spk, primary_spk) in seen_pairs:
                    continue
                seen_pairs.add(pair)
                samps = (
                    portrait_samples.get((face_key[0], face_key[1], primary_spk), [])[:1]
                    + portrait_samples.get((face_key[0], face_key[1], other_spk), [])[:2]
                )
                results.append({
                    "canonical": primary_spk,
                    "alias": other_spk,
                    "match_reason": f"shared_engine_portrait:{face_key[0]}#{face_key[1]}",
                    "similarity": 0.96,
                    "occurrences": cnt,
                    "vocative_hits": 0,
                    "speaker_tag_hits": cnt,
                    "samples": samps,
                })

    # 2. สแกน Self-Introduction / Explicit Identity Reveal ใน rpgm_scenes_v5.json (เช่น "I'm <Name>", "call me <Name>", "ชื่อ<Name>")
    scenes_doc = load_json_safe(scenes_path) if scenes_path else None
    if isinstance(scenes_doc, dict) and isinstance(scenes_doc.get("packets"), list):
        self_intro_re = re.compile(
            r"(?:(?i:\b(?:i['’]?m|i am|my name is|call me))\s+([A-Z][a-zA-Z-]{2,})\b|"
            r"(?:私は|俺は|僕は|名前は)([\u30A0-\u30FF\u4E00-\u9FFF]{2,6}))"
        )
        intro_evidence: Dict[Tuple[str, str], List[str]] = defaultdict(list)
        for pkt in scenes_doc["packets"]:
            if pkt.get("packet_type") == "SYSTEM_DATABASE":
                continue
            for d in pkt.get("dialogues", []):
                spk = (d.get("speaker") or "").strip()
                txt = (d.get("clean_text") or "").strip()
                if not spk or not txt or spk.lower() not in canon_by_low:
                    continue
                c_spk = canon_by_low[spk.lower()]
                for m in self_intro_re.finditer(txt):
                    intro_name = (m.group(1) or m.group(2) or "").strip()
                    if not intro_name or intro_name.lower() == c_spk.lower():
                        continue
                    if intro_name.lower() in canon_by_low:
                        c_intro = canon_by_low[intro_name.lower()]
                        intro_evidence[(c_intro, c_spk)].append(f"[{c_spk}]: {txt[:150]}")

        for (c_intro, c_spk), samps in intro_evidence.items():
            if (c_intro, c_spk) in seen_pairs or (c_spk, c_intro) in seen_pairs:
                continue
            seen_pairs.add((c_intro, c_spk))
            results.append({
                "canonical": c_intro,
                "alias": c_spk,
                "match_reason": "self_introduction_context",
                "similarity": 0.93,
                "occurrences": len(samps),
                "vocative_hits": len(samps),
                "speaker_tag_hits": len(samps),
                "samples": samps[:3],
            })

    return results


_INDEXED_ENTITY_RE = re.compile(r"(?:\d+$|\s+[A-Z]$)")
_CAMEL_IDENT_RE = re.compile(r"[a-z][A-Z]")


def _is_indexed_entity(name: str) -> bool:
    """ตรวจว่าชื่อตัวละครมีตัวเลขหรือตัวอักษรกำกับลำดับบุคคลหรือไม่ (เช่น X1, X2, X A, X B)"""
    return bool(_INDEXED_ENTITY_RE.search((name or "").strip()))


def _is_plural_mismatch(a: str, b: str) -> bool:
    """ตรวจจับการจับคู่คำเอกพจน์กับพหูพจน์ (ห้ามถือว่าคนคนเดียวกับกลุ่มคนเป็นตัวละครเดียวกัน)"""
    la = (a or "").strip().lower()
    lb = (b or "").strip().lower()
    if not la or not lb or la == lb:
        return False
    for short, long_ in ((la, lb), (lb, la)):
        if long_ in (short + "s", short + "es"):
            return True
        if short.endswith("y") and long_ == short[:-1] + "ies":
            return True
        if long_ in (short + "たち", short + "達", short + "ら"):
            return True
    return False


_KANA_RE = re.compile(r"^[\u3040-\u30ffー]+$")
_KANJI_RE = re.compile(r"[\u4e00-\u9fff]")
_CJK_NAME_RE = re.compile(r"[\u3040-\u30ff\u4e00-\u9fff]")


def _to_katakana(s: str) -> str:
    return "".join(chr(ord(c) + 0x60) if "\u3041" <= c <= "\u3096" else c for c in s)


def _kanji_reading(name: str) -> str:
    """อ่านชื่อคันจิเป็นคาตาคานะ (田中 -> タナカ) ด้วย sudachipy ถ้ามี — ไม่มีคืน '' """
    if not _KANJI_RE.search(name):
        return ""
    try:
        from atf.tools.extract_sfx_and_dic import _sudachi
        tok = _sudachi()
        return "".join(m.reading_form() for m in tok.tokenize(name)) if tok else ""
    except Exception:
        return ""


def japanese_name_link(canonical: str, other: str) -> str:
    """เหตุผลที่ชื่อญี่ปุ่น 2 แบบน่าจะเป็นคนเดียวกัน ('' = ไม่เกี่ยว) ให้ LLM ยืนยันอีกชั้น
    - epithet_suffix: ฉายา + ชื่อ (みんなの人妻ミユキ -> ミユキ)
    - kana_reading: เขียนคานะแทนคันจิ (タナカ -> 田中)"""
    if not (_CJK_NAME_RE.search(canonical) and _CJK_NAME_RE.search(other)) or canonical == other:
        return ""
    if len(canonical) >= 2 and len(other) > len(canonical) and other.endswith(canonical):
        return "epithet_suffix"
    if _KANA_RE.match(other) and _kanji_reading(canonical) == _to_katakana(other):
        return "kana_reading"
    return ""


def harvest_alias_candidates(
    csv_path: str,
    canonical_characters: List[str],
    actor_id_map: Dict[str, str],
    max_samples_per_token: int = 3,
    data_dir: str = "",
    scenes_path: str = "",
) -> List[Dict[str, Any]]:
    """
    Stage 1 (Pure Mathematical + Engine-Level Harvester - Zero Hardcode):
    สแกน CSV ทั้งเกม (ทั้งใน Speaker Tag และเนื้อหา Dialogue) ร่วมกับหลักฐาน Portrait/Scene
    พร้อมเกราะกรองสากล 4 ชั้น:
    - Indexed Entity Guard (ห้ามรวม X1 / X2 / X A / X B เข้าเป็นคนเดียวกัน)
    - Singular/Plural Guard (ห้ามรวมเอกพจน์กับพหูพจน์เป็นคนเดียวกัน)
    - Corpus Case-Ratio Filter (คัดคำสามัญที่ส่วนใหญ่ปรากฏเป็นตัวพิมพ์เล็กออกอัตโนมัติ)
    - CamelCase Identifier Guard (คัดชื่อตัวแปร/Event ID ภายในออก)
    """
    if not canonical_characters:
        return []

    corpus_items: List[Tuple[str, str, str]] = []
    allowed_styles: Set[str] = set()
    # [Single Source] หากมี scene_packets.json ให้ใช้เป็นแหล่งหลักสำหรับเกม Ren'Py (หรือเมื่อยังไม่มี CSV)
    # เพื่อไม่ให้สแกน CSV เก่าหรือพลาด Speaker ที่แยกคอลัมน์ไว้ใน Scene Packets
    use_scenes_first = bool(scenes_path and os.path.exists(scenes_path) and (not csv_path or not os.path.exists(csv_path) or load_manifest().get("engine") == "renpy"))
    if use_scenes_first:
        scenes_doc = load_json_safe(scenes_path)
        packets = scenes_doc.get("packets", []) if isinstance(scenes_doc, dict) else (scenes_doc if isinstance(scenes_doc, list) else [])
        print(f"[*] [Single Source] กำลังสแกนหาชื่อเล่น/คำสะกดผิดจาก Scene Packets: {os.path.basename(scenes_path)}")
        for pkt in packets:
            if not isinstance(pkt, dict) or pkt.get("packet_type") == "SYSTEM_DATABASE":
                continue
            for d in pkt.get("dialogues", []):
                if not isinstance(d, dict):
                    continue
                spk = (d.get("speaker") or "").strip()
                txt = (d.get("clean_text") or d.get("raw_text") or "").strip()
                if not txt:
                    continue
                one_line = (f"[{spk}]: {txt}" if spk else txt).replace("\n", " ")
                corpus_items.append((spk, txt, one_line))
    elif csv_path and os.path.exists(csv_path):
        with open(csv_path, "r", encoding="utf-8-sig", errors="replace") as f:
            rows = list(csv.reader(f))
        if len(rows) > 1:
            allowed_styles = detect_speaker_tag_style(r[0].strip() for r in rows[1:] if r and r[0].strip())
            for row in rows[1:]:
                if not row or not row[0].strip():
                    continue
                raw = row[0].strip()
                one_line = raw.replace("\n", " ")
                has_tag, _, spk_name, body = parse_speaker_tag(raw, actor_id_map=actor_id_map, allowed_styles=allowed_styles)
                corpus_items.append((spk_name if (has_tag and spk_name) else "", body if has_tag else raw, one_line))

    if not corpus_items:
        return []

    canon_clean = [c.strip() for c in canonical_characters if c and len(c.strip()) >= 2]
    canon_lower_map = {c.lower(): c for c in canon_clean}

    token_counts: Counter = Counter()
    lowercase_counts: Counter = Counter()
    vocative_counts: Counter = Counter()
    tag_counts: Counter = Counter()
    token_samples: Dict[str, List[str]] = defaultdict(list)

    # Pattern สำหรับดึง proper-noun-like tokens ทั้งฝั่ง Latin และ CJK (ไม่รวม possessive 's)
    latin_tok_re = re.compile(r"\b([A-Z][a-zA-Z-]{2,})\b")
    lower_word_re = re.compile(r"\b([a-z]{3,})\b")
    cjk_tok_re = re.compile(r"([\u30A0-\u30FF]{2,}|[\u4E00-\u9FFF]{2,4})")
    # โครงสร้างประโยคเรียกขาน (Vocative) เชิงเครื่องหมายวรรคตอนสากล (ไม่ฮาร์ดโค้ดคำศัพท์)
    vocative_punct_re = re.compile(r"(?:,\s*([A-Z][a-zA-Z-]{2,})\b|\b([A-Z][a-zA-Z-]{2,})[!?])")

    for spk_name, body_text, one_line in corpus_items:
        # 1. สแกนภายใน Speaker Tag ด้วย (เผื่อมีชื่อพิมพ์ผิดในกล่องชื่อ)
        if spk_name:
            tag_counts[spk_name] += 1
            token_counts[spk_name] += 1
            if len(token_samples[spk_name]) < max_samples_per_token:
                token_samples[spk_name].append(one_line[:160])

        # 2. สแกนในเนื้อหาบทสนทนา (ลบ Control Codes และ Ren'Py Tags ก่อน)
        clean_body = re.sub(r"\\[A-Za-z]+(?:\[\d+\])?|<[^>]+>|\{[^}]+\}", " ", body_text)

        for lw in lower_word_re.findall(clean_body):
            lowercase_counts[lw] += 1

        seen_in_line = set()
        for tok in latin_tok_re.findall(clean_body):
            token_counts[tok] += 1
            if tok not in seen_in_line:
                seen_in_line.add(tok)
                if len(token_samples[tok]) < max_samples_per_token:
                    token_samples[tok].append(one_line[:160])

        for tok in cjk_tok_re.findall(clean_body):
            token_counts[tok] += 1
            if tok not in seen_in_line:
                seen_in_line.add(tok)
                if len(token_samples[tok]) < max_samples_per_token:
                    token_samples[tok].append(one_line[:160])

        for m in vocative_punct_re.finditer(clean_body):
            vtok = m.group(1) or m.group(2)
            if vtok:
                vocative_counts[vtok] += 1

    def _is_common_lowercase_word(tok: str) -> bool:
        """ตรวจด้วยสถิติ Corpus ว่าคำนี้เป็นคำสามัญ (ปรากฏตัวพิมพ์เล็กบ่อยกว่าตัวพิมพ์ใหญ่) ไม่ใช่ชื่อเฉพาะ"""
        if tag_counts[tok] >= 1:
            return False
        low = tok.lower()
        lc = lowercase_counts[low]
        cap = token_counts[tok]
        return lc >= 3 and lc > cap * 1.5

    def _is_internal_camel_identifier(tok: str) -> bool:
        """ตรวจชื่อตัวแปร/Event Identifier แบบ CamelCase ที่ไม่เคยถูกเรียกในบทสนทนา"""
        if tag_counts[tok] >= 1 or vocative_counts[tok] >= 1:
            return False
        return bool(_CAMEL_IDENT_RE.search(tok)) and token_counts[tok] <= 2

    # จับคู่ Token กับ Canonical Characters ด้วยคณิตศาสตร์สตริง + หลักฐานเอนจิน
    best_match_by_pair: Dict[Tuple[str, str], Dict[str, Any]] = {}

    def _record_candidate(canonical: str, alias_tok: str, reason: str, sim: float, extra_samples: List[str] = None):
        if _is_indexed_entity(canonical) or _is_indexed_entity(alias_tok):
            return
        if _is_plural_mismatch(canonical, alias_tok):
            return
        key = (canonical, alias_tok)
        entry = {
            "canonical": canonical,
            "alias": alias_tok,
            "match_reason": reason,
            "similarity": round(sim, 2),
            "occurrences": token_counts[alias_tok],
            "vocative_hits": vocative_counts[alias_tok],
            "speaker_tag_hits": tag_counts[alias_tok],
            "samples": (extra_samples if extra_samples else token_samples.get(alias_tok, []))[:max_samples_per_token],
        }
        prev = best_match_by_pair.get(key)
        if not prev or sim > prev["similarity"]:
            best_match_by_pair[key] = entry

    # เกณฑ์เอนจิน (Portrait Sharing + Self-Introduction Context)
    for eng_cand in harvest_engine_portrait_and_scene_candidates(
        data_dir=data_dir,
        scenes_path=scenes_path,
        canonical_characters=canon_clean,
        actor_id_map=actor_id_map,
        allowed_styles=allowed_styles,
    ):
        _record_candidate(
            eng_cand["canonical"],
            eng_cand["alias"],
            eng_cand["match_reason"],
            eng_cand["similarity"],
            extra_samples=eng_cand.get("samples"),
        )

    # เกณฑ์เสริม: ตรวจคู่ระหว่าง Canonical ด้วยกันเอง (ชื่อย่อ/ชื่อเต็ม/ตัวสะกดผิด/แท็กหลายคำที่ซ้อนคำกัน)
    def _alnum_skel(s: str) -> str:
        return re.sub(r"[^a-z0-9]", "", s.lower())

    for c1 in canon_clean:
        if _is_indexed_entity(c1):
            continue
        s1 = _alnum_skel(c1)
        for c2 in canon_clean:
            if c1 == c2 or c1.lower() == c2.lower() or _is_indexed_entity(c2):
                continue
            if _is_plural_mismatch(c1, c2):
                continue
            s2 = _alnum_skel(c2)
            jp = japanese_name_link(c1, c2)
            if jp:
                _record_candidate(c1, c2, "glossary_" + jp, 0.9)
                continue
            if " " not in c1 and " " not in c2:
                if len(c1) >= 3 and len(c2) > len(c1) and c2.lower().startswith(c1.lower()):
                    if token_counts[c2] >= token_counts[c1]:
                        _record_candidate(c2, c1, "glossary_prefix_pair", len(c1) / len(c2))
                    else:
                        _record_candidate(c1, c2, "glossary_prefix_pair", len(c1) / len(c2))
                elif len(c1) >= 4 and len(c2) >= 4 and c1[0].lower() == c2[0].lower():
                    sim = difflib.SequenceMatcher(None, c1.lower(), c2.lower()).ratio()
                    is_anagram = sorted(c1.lower()) == sorted(c2.lower())
                    if (sim >= 0.75 or is_anagram) and token_counts[c1] > token_counts[c2] * 3:
                        _record_candidate(c1, c2, "glossary_typo_pair", max(sim, 0.90 if is_anagram else sim))
            elif len(s1) >= 5 and len(s2) >= 5:
                # ตรวจแท็กหลายคำที่มีโครงอักษรร่วมกันสูง (เช่น Pen-name / Meta tag ที่ตัดคำกลางออก)
                if s1 != s2 and s1[:2] == s2[:2] and s1[-4:] == s2[-4:] and difflib.SequenceMatcher(None, s1, s2).ratio() >= 0.55:
                    if token_counts[c1] >= token_counts[c2]:
                        _record_candidate(c1, c2, "multiword_skeleton_overlap", 0.82)
                    else:
                        _record_candidate(c2, c1, "multiword_skeleton_overlap", 0.82)

    # เกณฑ์หลัก: ตรวจทุก Token ในบทสนทนาเทียบกับ Canonical Characters
    for c in canon_clean:
        if _is_indexed_entity(c):
            continue
        c_low = c.lower()
        c_fold = fold_all_double_chars(c)
        c_parts = [p for p in c.split() if len(p) >= 4]

        for tok, cnt in token_counts.items():
            t_low = tok.lower()
            if t_low == c_low or t_low in canon_lower_map:
                continue
            jp = japanese_name_link(c, tok)
            if jp and (tag_counts[tok] >= 1 or jp == "kana_reading"):
                _record_candidate(c, tok, jp, 0.9)
                continue
            if _is_indexed_entity(tok) or _is_plural_mismatch(c, tok):
                continue
            if _is_common_lowercase_word(tok) or _is_internal_camel_identifier(tok):
                continue

            # Rule 1: Multi-word component match (เช่น นามสกุลของชื่อ 2 พยางค์ — ผ่านตัวกรองคำสามัญแล้ว!)
            if len(c_parts) >= 2 and any(t_low == p.lower() for p in c_parts):
                if vocative_counts[tok] >= 1 or cnt >= 3:
                    _record_candidate(c, tok, "multiword_component", 0.90)
                continue

            if " " in c:
                continue

            # Rule 2: Elongated shouting / repeated-char folding
            t_fold = fold_repeated_chars(tok)
            if t_fold != t_low:  # มีตัวอักษรซ้ำ >= 3 ตัว
                if _is_plural_mismatch(c, t_fold):
                    continue
                if fold_all_double_chars(tok) == c_fold or (
                    len(t_fold) >= 3 and t_fold[0] == c_low[0] and difflib.SequenceMatcher(None, t_fold, c_low).ratio() >= 0.85
                ):
                    _record_candidate(c, tok, "elongated_call", 0.95)
                    continue

            # Rule 3: Typo / Spelling distance (same initial char, length >= 4; ผ่อนเกณฑ์เป็น 0.72 หากเป็น Speaker Tag จริง!)
            if len(c) >= 4 and len(tok) >= 4 and t_low[0] == c_low[0]:
                sim = difflib.SequenceMatcher(None, c_low, t_low).ratio()
                is_anagram = sorted(c_low) == sorted(t_low)
                min_sim = 0.72 if tag_counts[tok] >= 1 else 0.80
                if sim >= min_sim or is_anagram or fold_all_double_chars(tok) == c_fold:
                    best_sim = max(sim, 0.92 if (is_anagram or fold_all_double_chars(tok) == c_fold) else sim)
                    _record_candidate(c, tok, "spelling_similarity", best_sim)
                    continue

            # Rule 4: Prefix nickname / full-name expansion (requires vocative or speaker tag signal)
            if len(c) >= 3 and len(tok) >= 3 and t_low[0] == c_low[0]:
                if (t_low.startswith(c_low) or c_low.startswith(t_low)) and (vocative_counts[tok] >= 1 or tag_counts[tok] >= 1):
                    sim = min(len(c), len(tok)) / max(len(c), len(tok))
                    _record_candidate(c, tok, "prefix_vocative", sim)

    # จัดลำดับความน่าเชื่อถือสูงขึ้นก่อน
    candidates = sorted(
        best_match_by_pair.values(),
        key=lambda x: (-x["speaker_tag_hits"], -x["vocative_hits"], -x["similarity"], -x["occurrences"]),
    )
    return candidates


def verify_candidates_with_llm(
    candidates: List[Dict[str, Any]],
    glossary_chars: Dict[str, Any],
    bridge_url: str = BRIDGE_URL,
    batch_size: int = 35,
    actor_id_map: Dict[str, str] = None,
) -> List[Dict[str, Any]]:
    """Stage 2: ส่งคู่ Candidate + ประโยคจริงจากเกมให้ LLM จำแนกจากบริบท (1-Shot / Batched)"""
    if not candidates:
        return []

    actor_id_map = actor_id_map or {}
    actor_var_re = re.compile(r"\\[Nn]\[(\d+)\]")

    def _annotate_sample_vars(s: str) -> str:
        if not actor_id_map or "\\" not in s:
            return s
        return actor_var_re.sub(
            lambda m: f"{actor_id_map[m.group(1)]} ({m.group(0)})" if m.group(1) in actor_id_map else m.group(0),
            s,
        )

    wait_for_bridge_ready(bridge_url)

    system_prompt = """You are an elite multilingual video game localization linguist and entity resolution auditor.
Your task is to inspect candidate character alias pairs harvested mathematically from a game's script, along with real dialogue sentences where each candidate appears.

For EACH candidate item, classify whether the `alias` truly refers to the `canonical` character in the actual game dialogue:
- "typo": An unintentional misspelling of the canonical character's name. Set `th` to the EXACT same Thai name as the canonical character.
- "elongated": An expressive/shouting elongated spelling of the canonical character's name (e.g. stretched vowels). Set `th` to the natural Thai elongated call or canonical Thai name.
- "nickname": An intentional affectionate short name or pet name used for the canonical character. Set `th` to the natural Thai spelling of that nickname.
- "full_name": The formal/full version (or surname) of the canonical character's name. Set `th` to the natural Thai spelling of that full name/surname.
- "role_alias": An alternate title, role tag, or pen-name speaker tag proven by portrait/context/self-introduction to be the EXACT SAME person as the canonical character. Set `th` to the natural Thai translation of that role/title tag.
- "reject": NOT an alias of the canonical character (e.g., an ordinary common word, verb, adjective, or a completely different entity that merely looks similar in spelling).

CRITICAL INVARIANTS:
- Judge strictly from the actual dialogue context sentences provided (`samples`) and canonical character info.
- Do NOT guess without context evidence; if a candidate is clearly an ordinary non-name word in the sample sentences, classify as "reject".
- Output ONLY a raw JSON array (no markdown fences, no commentary) matching this exact schema:
[
  {
    "canonical": "<canonical character name>",
    "alias": "<candidate alias string>",
    "type": "typo" | "elongated" | "nickname" | "full_name" | "role_alias" | "reject",
    "th": "<Thai translation for this alias, or empty string if reject>",
    "reasoning": "<brief evidence-based justification>"
  }
]"""

    verified_all: List[Dict[str, Any]] = []
    total_batches = (len(candidates) + batch_size - 1) // batch_size

    for b_idx in range(total_batches):
        chunk = candidates[b_idx * batch_size : (b_idx + 1) * batch_size]
        payload = []
        for item in chunk:
            c_name = item["canonical"]
            c_info = glossary_chars.get(c_name, {}) if isinstance(glossary_chars, dict) else {}
            payload.append({
                "canonical": c_name,
                "canonical_th": c_info.get("th", "") if isinstance(c_info, dict) else "",
                "canonical_gender": c_info.get("gender", "UNKNOWN") if isinstance(c_info, dict) else "UNKNOWN",
                "alias": item["alias"],
                "match_reason": item["match_reason"],
                "occurrences": item["occurrences"],
                "samples": [_annotate_sample_vars(s) for s in item["samples"]],
            })

        user_prompt = (
            f"Classify all {len(payload)} candidate alias pairs below based on the real game dialogue samples:\n\n"
            + json.dumps(payload, ensure_ascii=False, indent=2)
            + "\n\nReturn ONLY the raw JSON array."
        )

        print(f"🚀 [LLM Alias Verification] Batch {b_idx + 1}/{total_batches} ({len(payload)} candidates)...")
        raw_resp = call_chatgpt_api(user_prompt, system_prompt=system_prompt, bridge_url=bridge_url)
        try:
            parsed = extract_json_array(raw_resp)
        except Exception as ex:
            print(f"❌ [JSON Parse Error] Batch {b_idx + 1}: {ex}")
            print("Raw response preview:", raw_resp[:300])
            sys.exit(1)

        orig_lookup = {(c["canonical"], c["alias"]): c for c in chunk}
        for res in parsed:
            if not isinstance(res, dict):
                continue
            c_name = str(res.get("canonical", "")).strip()
            a_name = str(res.get("alias", "")).strip()
            a_type = str(res.get("type", "reject")).strip().lower()
            th_val = str(res.get("th", "")).strip()
            reason = str(res.get("reasoning", "")).strip()
            orig = orig_lookup.get((c_name, a_name), {})
            verified_all.append({
                "canonical": c_name,
                "alias": a_name,
                "type": a_type,
                "th": th_val,
                "occurrences": orig.get("occurrences", 0),
                "reasoning": reason,
                "samples": orig.get("samples", []),
            })

    return verified_all


def sync_aliases_to_glossary_and_profiles(
    confirmed_aliases: List[Dict[str, Any]],
    glossary_path: str,
    profiles_dir: str,
):
    """ซิงค์ Confirmed Aliases เข้า tlas_glossary.json และ profiles/*.json แบบ Non-Destructive"""
    by_canon: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    for item in confirmed_aliases:
        by_canon[item["canonical"]].append(item)

    # 1. Sync to tlas_glossary.json
    if glossary_path and os.path.exists(glossary_path):
        gdata = load_json_safe(glossary_path) or {}
        chars = gdata.get("Characters", {})
        g_updated = 0
        for canon, items in by_canon.items():
            if canon not in chars or not isinstance(chars[canon], dict):
                continue
            existing = chars[canon].get("aliases", [])
            if not isinstance(existing, list):
                existing = []
            existing_by_low = {}
            for e in existing:
                if isinstance(e, dict) and e.get("name"):
                    existing_by_low[e["name"].lower()] = e
                elif isinstance(e, str) and e.strip():
                    existing_by_low[e.strip().lower()] = {"name": e.strip(), "type": "alias", "th": chars[canon].get("th", "")}

            for it in items:
                a_name = it["alias"]
                if a_name.lower() == canon.lower():
                    continue
                existing_by_low[a_name.lower()] = {
                    "name": a_name,
                    "type": it.get("type", "alias"),
                    "th": it.get("th") or chars[canon].get("th", ""),
                }
                g_updated += 1

            chars[canon]["aliases"] = list(existing_by_low.values())

        if g_updated > 0:
            atomic_write_json(glossary_path, gdata)
            print(f"[✔] Synced {g_updated} alias entries into {glossary_path}")

    # 2. Sync to profiles/*.json
    if profiles_dir and os.path.exists(profiles_dir):
        p_updated = 0
        for pfile in glob.glob(os.path.join(glob.escape(profiles_dir), "*.json")):
            pdata = load_json_safe(pfile)
            if not isinstance(pdata, dict):
                continue
            cname = pdata.get("name") or os.path.splitext(os.path.basename(pfile))[0]
            if cname not in by_canon:
                continue
            cur_aliases = pdata.get("aliases", [cname])
            if not isinstance(cur_aliases, list):
                cur_aliases = [cname]
            seen_low = {str(a).lower() for a in cur_aliases}
            changed = False
            for it in by_canon[cname]:
                if it["alias"].lower() not in seen_low:
                    cur_aliases.append(it["alias"])
                    seen_low.add(it["alias"].lower())
                    changed = True
            if changed:
                pdata["aliases"] = cur_aliases
                atomic_write_json(pfile, pdata)
                p_updated += 1
        if p_updated > 0:
            print(f"[✔] Synced aliases into {p_updated} profile file(s) in {profiles_dir}")


def flatten_manual_aliases(manual_aliases: Dict[str, Any]) -> List[Dict[str, Any]]:
    """แปลงบล็อก manual_aliases ด้านบนของ alias_mapping.json ให้เป็นรายการ Alias มาตรฐานสำหรับซิงค์เข้า Glossary/Profiles"""
    flat: List[Dict[str, Any]] = []
    if not isinstance(manual_aliases, dict):
        return flat
    for canon, entries in manual_aliases.items():
        if not isinstance(canon, str) or canon.startswith("_") or not isinstance(entries, list):
            continue
        c_clean = canon.strip()
        for ent in entries:
            if isinstance(ent, str) and ent.strip():
                flat.append({
                    "canonical": c_clean,
                    "alias": ent.strip(),
                    "type": "manual_alias",
                    "th": "",
                })
            elif isinstance(ent, dict) and ent.get("alias"):
                flat.append({
                    "canonical": c_clean,
                    "alias": str(ent["alias"]).strip(),
                    "type": str(ent.get("type", "manual_alias")).strip().lower() or "manual_alias",
                    "th": str(ent.get("th", "")).strip(),
                })
    return flat


def load_active_whitelist_names(whitelist_path: str) -> Set[str]:
    """โหลดเฉพาะตัวละครเป้าหมาย (analysis_target == True และไม่ใช่ Ambient) จาก character_whitelist.json"""
    wdata = load_json_safe(whitelist_path)
    if not isinstance(wdata, dict):
        return set()
    active: Set[str] = set()
    for bucket in ("qualified_characters", "ambient_passthrough_characters"):
        for entry in wdata.get(bucket, []):
            if not isinstance(entry, dict):
                continue
            name = str(entry.get("name", "")).strip()
            if not name:
                continue
            role_cat = str(entry.get("role_category", "")).strip().lower()
            is_target = entry.get("analysis_target")
            if is_target is None:
                is_target = (bucket == "qualified_characters") and (role_cat != "ambient")
            if bool(is_target) and role_cat != "ambient":
                active.add(name)
    return active


def run_alias_discovery(offline: bool = False, sync_only: bool = False, include_ambient: bool = False):
    manifest = load_manifest()
    data_dir = manifest.get("game_data_directory", "")
    csv_path = manifest.get("raw_pre_csv") or manifest.get("output_processed_csv", "")
    tlas_dir = manifest.get("output_tlas_dir") or os.path.join(WORKSPACE_ROOT, "data", "tlas")
    scenes_path = manifest.get("output_scenes_json") or os.path.join(tlas_dir, "rpgm_scenes_v5.json")
    whitelist_path = os.path.join(tlas_dir, "character_whitelist.json")
    glossary_path = manifest.get("output_glossary_json") or os.path.join(tlas_dir, "tlas_glossary.json")
    profiles_dir = manifest.get("output_profiles_dir") or os.path.join(tlas_dir, "profiles")
    alias_mapping_path = manifest.get("output_alias_mapping_json") or os.path.join(tlas_dir, "alias_mapping.json")
    rejected_log_path = os.path.join(tlas_dir, "logs", "alias_discovery_rejected.json")

    print("=" * 80)
    print("    ATF UNIVERSAL CHARACTER ALIAS, NICKNAME & TYPO DISCOVERY (v2.1)    ")
    print("=" * 80)
    print(f"[*] Source CSV          : {csv_path}")
    print(f"[*] Master Glossary     : {glossary_path}")
    print(f"[*] Output Alias Mapping: {alias_mapping_path}")

    existing_doc = load_json_safe(alias_mapping_path) or {}
    manual_aliases = existing_doc.get("manual_aliases")
    if not isinstance(manual_aliases, dict):
        manual_aliases = {}

    active_whitelist = load_active_whitelist_names(whitelist_path)

    if sync_only:
        confirmed_existing = existing_doc.get("confirmed_aliases", [])
        if not isinstance(confirmed_existing, list):
            confirmed_existing = []
        # คัดกรอง confirmed_aliases เก่าที่ canonical ถูกผู้ใช้ตัดเป็น Ambient แล้ว (หรือผิดกฎ plural/indexed)
        if active_whitelist and not include_ambient:
            allowed_low = {n.lower() for n in active_whitelist} | {k.lower() for k in manual_aliases.keys() if not k.startswith("_")}
            before_n = len(confirmed_existing)
            confirmed_existing = [
                it for it in confirmed_existing
                if isinstance(it, dict)
                and str(it.get("canonical", "")).strip().lower() in allowed_low
                and not _is_indexed_entity(str(it.get("canonical", "")))
                and not _is_indexed_entity(str(it.get("alias", "")))
                and not _is_plural_mismatch(str(it.get("canonical", "")), str(it.get("alias", "")))
            ]
            pruned_n = before_n - len(confirmed_existing)
            if pruned_n > 0:
                print(f"🧹 [Pruned Ambient/Invalid] ตัด confirmed_aliases เก่าที่ไม่อยู่ใน Active Whitelist ออก {pruned_n} รายการ")

        manual_flat = flatten_manual_aliases(manual_aliases)
        # บันทึก alias_mapping.json ให้สะอาด (เฉพาะ manual_aliases + confirmed_aliases; ย้าย rejected ไปไว้ใน logs/)
        synced_doc = {
            "_metadata": {
                **(existing_doc.get("_metadata") if isinstance(existing_doc.get("_metadata"), dict) else {}),
                "version": "2.1",
                "manual_aliases_format": '{"CanonicalName": ["AliasTag1", "AliasTag2"]}',
                "total_manual_aliases": len(manual_flat),
                "total_confirmed": len(confirmed_existing),
                "rejected_audit_log": rejected_log_path,
            },
            "manual_aliases": manual_aliases,
            "confirmed_aliases": confirmed_existing,
        }
        if existing_doc.get("rejected_candidates"):
            atomic_write_json(rejected_log_path, {"rejected_candidates": existing_doc["rejected_candidates"]})
        atomic_write_json(alias_mapping_path, synced_doc)
        print(f"[*] [--sync-only] Loaded {len(manual_flat)} manual alias(es) + {len(confirmed_existing)} confirmed alias(es).")
        sync_aliases_to_glossary_and_profiles(confirmed_existing + manual_flat, glossary_path, profiles_dir)
        print("=" * 80 + "\n")
        return

    gdata = load_json_safe(glossary_path)
    if not isinstance(gdata, dict) or not gdata.get("Characters"):
        print("❌ [Error] tlas_glossary.json not found or empty. Run 'python atf.py prepare-glossary' first.")
        sys.exit(1)

    glossary_chars = gdata.get("Characters", {})
    if active_whitelist and not include_ambient:
        canonical_set = set(active_whitelist) | {k.strip() for k in manual_aliases.keys() if isinstance(k, str) and not k.startswith("_")}
        print(f"[*] Whitelist-Scoped Mode: Scanning ONLY {len(canonical_set)} active target character(s) (skipping Ambient NPCs)")
    else:
        profile_names = set()
        if os.path.exists(profiles_dir):
            for pf in glob.glob(os.path.join(glob.escape(profiles_dir), "*.json")):
                pd = load_json_safe(pf)
                if isinstance(pd, dict) and pd.get("name"):
                    profile_names.add(pd["name"])
        canonical_set = set(glossary_chars.keys()) | profile_names

    canonical_list = sorted(canonical_set)
    actor_id_map = load_actor_id_map(data_dir)

    print(f"[*] Scanning dialogue corpus + engine portraits/scenes against {len(canonical_list)} canonical characters...")
    candidates = harvest_alias_candidates(
        csv_path,
        canonical_list,
        actor_id_map,
        data_dir=data_dir,
        scenes_path=scenes_path,
    )
    print(f"[✔] Stage 1 Harvested {len(candidates)} high-precision candidate alias pair(s).\n")

    if not candidates:
        print("ℹ️ No candidate alias/typo pairs detected.")
        manual_flat = flatten_manual_aliases(manual_aliases)
        existing_confirmed = existing_doc.get("confirmed_aliases", []) if isinstance(existing_doc.get("confirmed_aliases"), list) else []
        empty_payload = {
            "_metadata": {
                "version": "2.1",
                "mode": "no_candidates",
                "manual_aliases_format": '{"CanonicalName": ["AliasTag1", "AliasTag2"]}',
                "total_manual_aliases": len(manual_flat),
                "total_confirmed": len(existing_confirmed),
            },
            "manual_aliases": manual_aliases,
            "confirmed_aliases": existing_confirmed,
        }
        atomic_write_json(alias_mapping_path, empty_payload)
        print(f"💾 Saved Alias Mapping       : {alias_mapping_path}")
        return

    if offline:
        print("ℹ️ [--offline mode] Saving unverified candidate drafts without LLM verification...")
        output_payload = {
            "_metadata": {
                "version": "2.1",
                "mode": "offline_draft",
                "manual_aliases_format": '{"CanonicalName": ["AliasTag1", "AliasTag2"]}',
                "total_candidates": len(candidates),
            },
            "manual_aliases": manual_aliases,
            "confirmed_aliases": existing_doc.get("confirmed_aliases", []),
            "pending_review_candidates": candidates,
        }
        atomic_write_json(alias_mapping_path, output_payload)
        print(f"💾 Saved offline draft to: {alias_mapping_path}")
        return

    verified = verify_candidates_with_llm(candidates, glossary_chars, bridge_url=BRIDGE_URL, actor_id_map=actor_id_map)

    # ผสานรายการเดิมเฉพาะที่ยังอยู่ใน canonical_set (ตัด Ambient เก่าทิ้งอัตโนมัติ)
    allowed_low = {c.lower() for c in canonical_list}
    confirmed_map: Dict[Tuple[str, str], Dict[str, Any]] = {}
    for prev in existing_doc.get("confirmed_aliases", []):
        if (
            isinstance(prev, dict)
            and prev.get("canonical")
            and prev.get("alias")
            and str(prev["canonical"]).strip().lower() in allowed_low
            and not _is_indexed_entity(str(prev["canonical"]))
            and not _is_indexed_entity(str(prev["alias"]))
            and not _is_plural_mismatch(str(prev["canonical"]), str(prev["alias"]))
        ):
            confirmed_map[(prev["canonical"], prev["alias"])] = prev

    rejected_list = []
    for item in verified:
        if item["type"] in ("typo", "elongated", "nickname", "full_name", "role_alias"):
            confirmed_map[(item["canonical"], item["alias"])] = item
        else:
            rejected_list.append(item)

    confirmed_list = sorted(confirmed_map.values(), key=lambda x: (x["canonical"], x["alias"]))
    manual_flat = flatten_manual_aliases(manual_aliases)

    print("\n" + "-" * 80)
    print(f"✅ Confirmed Aliases ({len(confirmed_list)}) | ✍️ Manual Aliases ({len(manual_flat)}) | ❌ Rejected Non-Aliases ({len(rejected_list)})")
    print("-" * 80)
    for item in confirmed_list:
        print(f"  [{item['type']:10}] {item['alias']:18} -> {item['canonical']:15} (TH: {item.get('th','')}) | {item.get('reasoning','')[:60]}")

    output_payload = {
        "_metadata": {
            "version": "2.1",
            "mode": "llm_verified",
            "manual_aliases_format": '{"CanonicalName": ["AliasTag1", "AliasTag2"]}',
            "total_manual_aliases": len(manual_flat),
            "total_confirmed": len(confirmed_list),
            "total_rejected": len(rejected_list),
            "rejected_audit_log": rejected_log_path,
        },
        "manual_aliases": manual_aliases,
        "confirmed_aliases": confirmed_list,
    }
    atomic_write_json(alias_mapping_path, output_payload)
    atomic_write_json(rejected_log_path, {"rejected_candidates": rejected_list})
    print(f"\n💾 Saved Clean Alias Mapping : {alias_mapping_path}")
    print(f"📋 Saved Rejected Audit Log  : {rejected_log_path}")

    sync_aliases_to_glossary_and_profiles(confirmed_list + manual_flat, glossary_path, profiles_dir)
    print("=" * 80 + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="ATF Universal Character Alias, Nickname & Typo Discovery Engine (v2.1)")
    parser.add_argument("--offline", action="store_true", help="Run Stage 1 Python harvester only (save drafts without Bridge)")
    parser.add_argument("--sync-only", action="store_true", help="Sync manual_aliases + confirmed_aliases from alias_mapping.json into glossary & profiles without calling Bridge")
    parser.add_argument("--include-ambient", action="store_true", help="Include Ambient/non-target glossary characters in alias scanning")
    args = parser.parse_args()
    run_alias_discovery(offline=args.offline, sync_only=args.sync_only, include_ambient=args.include_ambient)
