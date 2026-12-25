#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ATF Universal Multilingual SFX & Custom Dictionary Engine (v7.0 - Zero Hardcode)
================================================================================
สกัดและคัดกรองเสียงเอฟเฟกต์ (Onomatopoeia / SFX) และคำศัพท์เฉพาะทาง / สแลง / Adult Lexicon (Dic Glossary)
จากบทสนทนาจริงของตัวเกมแบบ 2-Stage Hybrid Pipeline (รองรับทุกภาษาและทุกเกมแบบ Plug-and-Play):

- Stage 1 (Grounded Statistical Harvester - Pure Python, Zero Hardcode):
  1. อ่านบทสนทนาจริงจาก rpgm_scenes_v5.json (ข้าม SYSTEM_DATABASE & โค้ดเทคนิคอัตโนมัติ) พร้อม Fallback CSV
  2. Template Matching แบบ Strict Grounded: ดึงคำจาก templates/*.template.json เฉพาะคำที่ปรากฏจริงในเกม (freq > 0) เท่านั้น!
     (ปิดจุดบอดการก๊อปปี้คำศัพท์ภาษาญี่ปุ่นจากเกมเก่าลงในเกมภาษาอังกฤษโดยเด็ดขาด!)
  3. Universal SFX Harvester:
     - สกัดเสียง/แอ็กชันในเครื่องหมายดอกจัน (*...*) พร้อมยุบรวมรูปยืดเสียงเป็นตระกูลเดียวกัน (Elongation Folding + Variants)
     - สกัดเสียงอุทาน/คราง/หัวเราะที่มีการลากเสียงหรือซ้ำพยางค์ (Elongated Vocalizations & Laughs)
  4. Universal Custom Dictionary Harvester:
     - สกัดวลีในเครื่องหมายคำพูด (「...」, 『...』, "...") ที่ปรากฏซ้ำ
     - สกัดคำเนื้อหาความถี่สูงและ Bigram ที่ปรากฏจริงในเกม (คัดชื่อตัวละคร/สถานที่/ไอเทมใน Master Glossary ออก)
- Stage 2 (LLM Contextual Lexicographer via ChatGPT Web Bridge พอร์ต 8765):
  1. สร้าง sfx_glossary.json พร้อม contexts ภาษาไทยที่สละสลวยและ prohibited terms ตาม [RULE_CONTEXTUAL_SFX_CALIBRATION]
  2. คัดเฉพาะคำศัพท์เฉพาะทาง / แสลง / Adult Lexicon / Idiomatic Traps ที่จำเป็นต้องล็อกคำแปลลง dic_glossary.json
     (ตัดคำทั่วไปในชีวิตประจำวันออกอัตโนมัติ)
  3. มีระบบ State Persistence Checkpoint, JSON Auto-Repair, Retry + Adaptive Bisect (No-Skip), และ timeout=None
"""

import argparse
import csv
import hashlib
import html
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from collections import Counter, defaultdict
from typing import Any, Dict, List, Set, Tuple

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
TEMPLATE_SFX_PATH = os.path.join(WORKSPACE_ROOT, "templates", "sfx_glossary.template.json")
TEMPLATE_DIC_PATH = os.path.join(WORKSPACE_ROOT, "templates", "dic_glossary.template.json")
BRIDGE_URL = "http://127.0.0.1:8765"

_CTRL_CODE_RE = re.compile(r"\\N[rclr]?<[^>]*>|\\[A-Za-z]+\d*(?:\[[^\]]*\])?|<[^>]+>|\\[!.\^\|><\{\}\$]")
_STAR_TAG_RE = re.compile(r"\*([^*\n]{2,36})\*")
_ELONGATED_LATIN_RE = re.compile(r"\b([A-Za-z\u00C0-\u024F]*([A-Za-z\u00C0-\u024F])\2{2,}[A-Za-z\u00C0-\u024F]*)\b")
_REDUPLICATED_LAUGH_RE = re.compile(r"\b((?:ha|he|hi|ho|hu|ja|je|ji|jo|ju|mua|mwa|hm|mm|uh|ah|oh|er|sh|zz){2,}[a-z\u00C0-\u024F]*)\b", re.IGNORECASE)
_LATIN_WORD_RE = re.compile(r"\b([A-Za-z\u00C0-\u024F]{3,18})\b")
_CJK_TERM_RE = re.compile(r"([\u30A0-\u30FF]{2,10}|[\u4E00-\u9FFF]{2,6})")
_QUOTED_CJK_RE = re.compile(r"「([^」\n]{2,14})」|『([^』\n]{2,14})』")
DIC_REASONS = ("POLYSEMY", "CONTEXT", "STORY_TERM", "CONSISTENCY", "REGISTER")
_QUOTED_LATIN_RE = re.compile(r'"([^"\n]{3,28})"')


from atf.core.manifest_loader import load_manifest


from atf.core.jsonio import atomic_write_json, load_json_safe





def fold_elongation(text: str) -> str:
    """ยุบตัวอักษรซ้ำติดกัน >= 2 ตัวให้เป็น 1 ตัวสำหรับจัดกลุ่มเสียงยืด (เช่น Sluuuurp -> slurp)"""
    return re.sub(r"(.)\1+", r"\1", (text or "").strip().lower())


def fold_triple_chars(text: str) -> str:
    """ยุบตัวอักษรซ้ำติดกัน >= 3 ตัวให้เหลือ 1 ตัว"""
    return re.sub(r"(.)\1{2,}", r"\1", (text or "").strip().lower())


from atf.core.bridge_client import call_chatgpt_api, check_bridge_status, trigger_new_chat, wait_for_bridge_ready











def extract_json_object(text: str) -> Dict[str, Any]:
    """สกัดและซ่อมแซม JSON Object จากคำตอบ LLM อย่างทนทาน (raw_decode multi-object + trailing comma/brace repair)"""
    s = html.unescape(text or "").strip()
    s = re.sub(r"\\\r?\n", "\n", s)
    s = re.sub(r"^```(?:json)?\s*", "", s, flags=re.MULTILINE)
    s = re.sub(r"\s*```$", "", s, flags=re.MULTILINE)
    s = s.replace("\u201c", '"').replace("\u201d", '"').replace("\u2018", "'").replace("\u2019", "'")
    s = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", s)

    if "{" not in s:
        raise ValueError("No JSON object opening brace '{' found in LLM response.")

    repaired_commas = re.sub(r",\s*([}\]])", r"\1", s)
    decoder = json.JSONDecoder(strict=False)
    found: List[Dict[str, Any]] = []

    for src in (s, repaired_commas):
        pos = 0
        while pos < len(src):
            idx = src.find("{", pos)
            if idx == -1:
                break
            try:
                obj, end_idx = decoder.raw_decode(src, idx)
                if isinstance(obj, dict):
                    found.append(obj)
                    pos = end_idx
                    continue
            except Exception:
                pass
            pos = idx + 1
        if found:
            break

    if found:
        return max(found, key=lambda d: len(json.dumps(d, ensure_ascii=False)))

    # Fallback: ปิดวงเล็บที่ขาดท้าย
    repaired = repaired_commas[repaired_commas.find("{") :]
    stack: List[str] = []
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
    repaired = re.sub(r",\s*$", "", repaired.rstrip()) + "".join(reversed(stack))
    repaired = re.sub(r",\s*([}\]])", r"\1", repaired)
    parsed = json.loads(repaired, strict=False)
    if not isinstance(parsed, dict):
        raise ValueError(f"Expected JSON dict, got {type(parsed).__name__}")
    return parsed


def hidden_csv_rows(manifest: Dict[str, Any], csv_path: str) -> Set[int]:
    """แถว CSV ที่เกมไม่แสดงบนจอ (ชื่อ BGM/ภาพ/อีเวนต์, note) ตามตำแหน่งจริงใน www/data — CSV ที่ไม่มีคอลัมน์ Displayable ก็คัดได้
    เกม/engine อื่นที่ไม่มีข้อมูลตำแหน่ง คืนเซตว่าง (ใช้ทุกแถวแบบเดิม)"""
    data_dir = manifest.get("game_data_directory") or ""
    if str(manifest.get("engine", "")).lower() != "rpgm" or not os.path.isdir(data_dir) or not os.path.exists(csv_path or ""):
        return set()
    from atf.rpgm.data_layer import DisplayRules, build_index
    from atf.tools.rpgm_data import rules_path
    index = build_index(data_dir, DisplayRules(rules_path(manifest)))
    hidden: Set[int] = set()
    with open(csv_path, "r", encoding="utf-8-sig", errors="replace") as f:
        for line_no, row in enumerate(csv.reader(f), start=1):
            if line_no == 1 or len(row) < 4 or not row[3].strip().isdigit():
                continue
            native = index.get((row[2], int(row[3])))
            if native and native[0] == row[0].replace("\r\n", "\n") and native[1] == "No":
                hidden.add(line_no)
    return hidden


def load_plugin_texts(plugins_csv: str) -> List[Tuple[str, str]]:
    """ข้อความ UI จาก `atf.py plugins --extract` (Displayable=Yes) -> [(text, scene_id)]"""
    if not plugins_csv or not os.path.exists(plugins_csv):
        return []
    out: List[Tuple[str, str]] = []
    with open(plugins_csv, "r", encoding="utf-8-sig", errors="replace") as f:
        for row in csv.DictReader(f):
            txt = (row.get("Original") or "").strip().replace("\n", " ")
            if txt and not txt.startswith(("{", "[")) and str(row.get("Displayable", "Yes")).strip().lower() != "no":  # ข้าม config JSON
                out.append((txt, f"plugin:{row.get('Row', '')}"))  # แต่ละรายการนับเป็นคนละจุดที่ปรากฏ
    return out


def load_dialogue_corpus(scenes_path: str, csv_path: str, scene_ids: List[str] = None,
                         hidden_rows: Set[int] = frozenset()) -> Tuple[List[str], str]:
    """
    โหลดบทสนทนาจริงจาก rpgm_scenes_v5.json (ข้าม SYSTEM_DATABASE & โค้ดเทคนิคอัตโนมัติ)
    หากยังไม่มี Scene Packets ให้ Fallback ไปอ่าน CSV โดยตรง
    """
    lines: List[str] = []
    scenes_data = load_json_safe(scenes_path)
    if isinstance(scenes_data, dict) and isinstance(scenes_data.get("packets"), list):
        for pkt in scenes_data["packets"]:
            if pkt.get("packet_type") == "SYSTEM_DATABASE":
                continue
            for d in pkt.get("dialogues", []):
                if d.get("csv_row") in hidden_rows:
                    continue
                txt = (d.get("clean_text") or d.get("raw_text") or "").strip().replace("\n", " ")
                if txt:
                    lines.append(txt)
                    if scene_ids is not None:
                        scene_ids.append(str(pkt.get("packet_id") or ""))
        if len(lines) >= 100:
            return lines, f"Scene Packets ({os.path.basename(scenes_path)})"

    if csv_path and os.path.exists(csv_path):
        seen = set(lines)
        with open(csv_path, "r", encoding="utf-8-sig", errors="replace") as f:
            reader = csv.reader(f)
            next(reader, None)
            for line_no, row in enumerate(reader, start=2):
                if line_no in hidden_rows:
                    continue
                if row and row[0].strip():
                    txt = row[0].strip().replace("\n", " ")
                    if txt not in seen:
                        seen.add(txt)
                        lines.append(txt)
                        if scene_ids is not None:
                            scene_ids.append(row[2] if len(row) > 2 else "csv")  # Filename = ขอบเขตฉากที่หยาบที่สุดที่ CSV มี
        src_lbl = f"Scene Packets + CSV ({os.path.basename(csv_path)})" if scenes_data else f"Source CSV ({os.path.basename(csv_path)})"
        return lines, src_lbl

    if lines:
        return lines, f"Scene Packets ({os.path.basename(scenes_path)})"

    return [], "None"


def load_glossary_renderings(glossary_path: str) -> Dict[str, str]:
    """{คำต้นฉบับ: คำแปลไทย} จาก Master Glossary ทุกหมวด — ใช้บอก AI ให้คำประสมที่มีคำเหล่านี้แปลตรงกัน"""
    out: Dict[str, str] = {}
    for section, sec in (load_json_safe(glossary_path) or {}).items():
        if section.startswith("_") or not isinstance(sec, dict):
            continue
        for k, v in sec.items():
            if isinstance(v, dict) and str(v.get("th") or "").strip():
                out[k] = str(v["th"]).strip()
    return out


def related_renderings(term: str, known: Dict[str, str]) -> Dict[str, str]:
    """คำที่รู้คำแปลแล้ว (glossary/dic) ซึ่งปรากฏอยู่ในคำนี้ เช่น ピカヌの生自画像 -> {ピカヌ: พิคานุ, 生自画像: ...}"""
    from atf.core.glossary_scanner import term_regex
    return {k: th for k, th in known.items() if k != term and len(k) >= 2 and th and term_regex(k).search(term)}


def find_inconsistent_entries(dic: Dict[str, Any], known: Dict[str, str]) -> List[str]:
    """คำใน dic ที่มีคำซึ่งรู้คำแปลแล้วอยู่ข้างใน แต่คำแปลของมันไม่มีคำแปลนั้นเลย (เสี่ยงขัดกันตอนแปล)"""
    issues: List[str] = []
    for term, v in dic.items():
        if not isinstance(v, dict) or v.get("source_origin") != "llm_new":
            continue
        renders = " ".join([str(v.get("th") or "")] + [str(x) for x in (v.get("contexts") or {}).values()])
        for part, th in related_renderings(term, known).items():
            if not any(alt.strip() and alt.strip() in renders for alt in th.split("/")):
                issues.append(f"{term} ({v.get('th')}) มี {part} แต่ไม่ได้ใช้คำแปล '{th}'")
    return issues


def load_known_entity_exclusions(glossary_path: str, alias_mapping_path: str) -> Set[str]:
    """รวบรวมชื่อตัวละคร/Aliases/สถานที่/ไอเทมที่จัดการอยู่ใน Master Glossary แล้ว เพื่อไม่ให้ซ้ำซ้อนใน SFX/Dic"""
    excluded: Set[str] = set()
    gdata = load_json_safe(glossary_path) or {}
    if isinstance(gdata, dict):
        for section, sec_dict in gdata.items():
            if section.startswith("_"):
                continue
            if isinstance(sec_dict, dict):
                for k, v in sec_dict.items():
                    if k and isinstance(k, str):
                        excluded.add(k.strip().lower())
                        if isinstance(v, dict):
                            for al in v.get("aliases", []) or []:
                                if isinstance(al, dict) and al.get("name"):
                                    excluded.add(str(al["name"]).strip().lower())
                                elif isinstance(al, str) and al.strip():
                                    excluded.add(al.strip().lower())

    adata = load_json_safe(alias_mapping_path) or {}
    if isinstance(adata, dict):
        for it in adata.get("confirmed_aliases", []) or []:
            if isinstance(it, dict):
                for key in ("canonical", "alias"):
                    if it.get(key):
                        excluded.add(str(it[key]).strip().lower())
        manual_map = adata.get("manual_aliases", {})
        if isinstance(manual_map, dict):
            for c_k, a_list in manual_map.items():
                if not c_k.startswith("_"):
                    excluded.add(c_k.strip().lower())
                if isinstance(a_list, list):
                    for a_e in a_list:
                        if isinstance(a_e, str) and a_e.strip():
                            excluded.add(a_e.strip().lower())
                        elif isinstance(a_e, dict) and a_e.get("alias"):
                            excluded.add(str(a_e["alias"]).strip().lower())
    return excluded


def harvest_grounded_sfx_candidates(
    dialogue_lines: List[str],
    known_entities_low: Set[str],
    template_sfx: Dict[str, Any],
    max_asterisk: int = 85,
    max_vocal: int = 25,
) -> Tuple[Dict[str, Any], List[Dict[str, Any]]]:
    """
    Stage 1A (Universal Grounded SFX Harvester - Zero Hardcode):
    1. จับคู่แม่แบบ templates/sfx_glossary.template.json เฉพาะคำที่พบจริงในเกม (freq > 0) เท่านั้น!
    2. สกัดเสียง/แอ็กชันในเครื่องหมายดอกจัน (*...*) พร้อมจัดกลุ่ม Elongation Folding + Variants
    3. สกัดเสียงอุทาน/คราง/หัวเราะที่มีการลากเสียงหรือซ้ำพยางค์
    """
    # 1. Template Matches (Strict freq > 0, Case-Insensitive + Elongation-Folded)
    template_matched: Dict[str, Any] = {}
    tmpl_counts: Counter = Counter()
    dialogue_lines_low = [ln.lower() for ln in dialogue_lines]
    sfx_keys_low = [(sfx_key, sfx_key.lower()) for sfx_key in template_sfx if sfx_key]
    for line_low in dialogue_lines_low:
        for sfx_key, sfx_low in sfx_keys_low:
            if sfx_low in line_low:
                tmpl_counts[sfx_key] += 1
    for sfx_key, cnt in tmpl_counts.items():
        if cnt > 0:
            entry = dict(template_sfx[sfx_key])
            entry["frequency"] = cnt
            entry["source_origin"] = "template"
            template_matched[sfx_key] = entry
    template_matched_low = {k.lower() for k in template_matched}
    template_sfx_folded = {fold_elongation(k): k for k in template_sfx if k}

    # 2. Asterisk *...* SFX & Action Tags (Elongation-Folded Clustering)
    star_clusters: Dict[str, Counter] = defaultdict(Counter)
    star_samples: Dict[str, List[str]] = defaultdict(list)

    # 3. Elongated Vocal / Laugh Onomatopoeia
    vocal_clusters: Dict[str, Counter] = defaultdict(Counter)
    vocal_samples: Dict[str, List[str]] = defaultdict(list)

    for line in dialogue_lines:
        for raw_star in _STAR_TAG_RE.findall(line):
            clean_s = raw_star.strip()
            if not clean_s or len(clean_s) < 2:
                continue
            low_s = clean_s.lower()
            if low_s in known_entities_low or f"*{low_s}*" in known_entities_low:
                continue
            # ข้ามข้อความยาวเกิน 4 คำ (มักเป็นประโยคบรรยายยาวมากกว่าเสียง SFX)
            if len(clean_s.split()) > 4:
                continue
            fold_k = fold_elongation(clean_s)
            star_clusters[fold_k][clean_s] += 1
            if len(star_samples[fold_k]) < 2:
                star_samples[fold_k].append(line[:150])

        body = _CTRL_CODE_RE.sub(" ", line)
        body = _STAR_TAG_RE.sub(" ", body)

        for m in _ELONGATED_LATIN_RE.finditer(body):
            tok = m.group(1)
            t_low = tok.lower()
            if len(tok) > 18 or t_low in known_entities_low or fold_triple_chars(tok) in known_entities_low:
                continue
            fold_k = fold_elongation(tok)
            vocal_clusters[fold_k][tok] += 1
            if len(vocal_samples[fold_k]) < 2:
                vocal_samples[fold_k].append(line[:150])

        for m in _REDUPLICATED_LAUGH_RE.finditer(body):
            tok = m.group(1)
            t_low = tok.lower()
            if len(tok) < 4 or len(tok) > 16 or t_low in known_entities_low:
                continue
            fold_k = "laugh:" + re.sub(r"([a-z]{2})\1+", r"\1\1", t_low)
            vocal_clusters[fold_k][tok] += 1
            if len(vocal_samples[fold_k]) < 2:
                vocal_samples[fold_k].append(line[:150])

    candidates: List[Dict[str, Any]] = []

    # จัดอันดับ Asterisk Clusters (freq >= 3)
    star_ranked = sorted(star_clusters.items(), key=lambda kv: sum(kv[1].values()), reverse=True)
    for fold_k, variant_counter in star_ranked:
        total_cnt = sum(variant_counter.values())
        if total_cnt < 3:
            break
        # เลือกรูปสะกด canonical ที่สั้นและพบบ่อยสุดในกลุ่ม
        canonical_inner = sorted(
            variant_counter.items(),
            key=lambda kv: (-kv[1] if len(kv[0]) <= 16 else 0, len(kv[0]), -kv[1]),
        )[0][0]
        canonical_tag = f"*{canonical_inner}*"
        variants = [
            f"*{v}*"
            for v, _ in variant_counter.most_common(12)
            if v.lower() != canonical_inner.lower()
        ]
        if canonical_tag in template_matched or canonical_tag.lower() in template_matched_low:
            continue
        if fold_k in template_sfx_folded:
            t_orig_k = template_sfx_folded[fold_k]
            if t_orig_k not in template_matched:
                entry = dict(template_sfx[t_orig_k])
                entry["frequency"] = total_cnt
                entry["source_origin"] = "template"
                if canonical_tag.lower() != t_orig_k.lower():
                    vlist = list(entry.get("variants") or [])
                    if canonical_tag not in vlist:
                        vlist.append(canonical_tag)
                    entry["variants"] = vlist
                template_matched[t_orig_k] = entry
                template_matched_low.add(t_orig_k.lower())
            continue
        candidates.append({
            "term": canonical_tag,
            "source_kind": "asterisk_sfx",
            "frequency": total_cnt,
            "variants": variants,
            "samples": star_samples[fold_k][:2],
        })
        if len(candidates) >= max_asterisk:
            break

    # จัดอันดับ Vocal / Laugh Clusters (freq >= 15)
    vocal_added = 0
    vocal_ranked = sorted(vocal_clusters.items(), key=lambda kv: sum(kv[1].values()), reverse=True)
    for fold_k, variant_counter in vocal_ranked:
        total_cnt = sum(variant_counter.values())
        if total_cnt < 15:
            break
        canonical_tok = variant_counter.most_common(1)[0][0]
        variants = [
            v for v, _ in variant_counter.most_common(10)
            if v.lower() != canonical_tok.lower()
        ]
        if canonical_tok in template_matched or canonical_tok.lower() in template_matched_low:
            continue
        tok_fold = fold_elongation(canonical_tok)
        if tok_fold in template_sfx_folded:
            t_orig_k = template_sfx_folded[tok_fold]
            if t_orig_k not in template_matched:
                entry = dict(template_sfx[t_orig_k])
                entry["frequency"] = total_cnt
                entry["source_origin"] = "template"
                if canonical_tok.lower() != t_orig_k.lower():
                    vlist = list(entry.get("variants") or [])
                    if canonical_tok not in vlist:
                        vlist.append(canonical_tok)
                    entry["variants"] = vlist
                template_matched[t_orig_k] = entry
                template_matched_low.add(t_orig_k.lower())
            continue
        candidates.append({
            "term": canonical_tok,
            "source_kind": "vocal_onomatopoeia",
            "frequency": total_cnt,
            "variants": variants,
            "samples": vocal_samples[fold_k][:2],
        })
        vocal_added += 1
        if vocal_added >= max_vocal:
            break

    return template_matched, candidates


_JA_TEXT_RE = re.compile(r"[\u3040-\u30ff]")
_JA_CONTENT_POS = ("名詞", "動詞", "形容詞", "形状詞")
_sudachi_tok = None


def _sudachi():
    """Tokenizer ภาษาญี่ปุ่น (ถ้าติดตั้ง sudachipy) — None = ใช้ regex แบบเดิม"""
    global _sudachi_tok
    if _sudachi_tok is None:
        try:
            from sudachipy import dictionary as sd_dict
            _sudachi_tok = sd_dict.Dictionary().create()
        except Exception:  # shortcut: ไม่มี sudachipy/พจนานุกรม -> ใช้ regex คันจิ/คาตาคานะ ที่ตัดคำไม่แม่น (เสียคำอย่าง 着替え)
            _sudachi_tok = False
    return _sudachi_tok or None


def extract_terms(text: str, compounds: Set[str] = None, surfaces: Dict[str, Set[str]] = None) -> List[str]:
    """คำเนื้อหา (รูปพจนานุกรม) + คำนามประสมที่ติดกัน (淫乱度上昇, ケツ穴) จากข้อความ 1 บรรทัด"""
    tok = _sudachi() if _JA_TEXT_RE.search(text) else None
    if tok is None:
        return [w.lower() for w in _LATIN_WORD_RE.findall(text)] + _CJK_TERM_RE.findall(text)
    from sudachipy import tokenizer as sd_tok
    terms: List[str] = []
    run: List[str] = []
    for m in list(tok.tokenize(text, sd_tok.Tokenizer.SplitMode.C)) + [None]:
        pos = m.part_of_speech() if m is not None else ("",)
        is_noun = pos[0] == "名詞" and pos[1] not in ("数詞", "固有名詞")
        if is_noun:
            run.append(m.surface())
        else:
            if len(run) >= 2 and re.fullmatch(r"[\w\u30fc]+", "".join(run)):  # ไม่เอาก้อนสัญลักษณ์อย่าง ッ❤❤）
                terms.append("".join(run))
                if compounds is not None:
                    compounds.add(terms[-1])
            run = []
        if m is None or pos[0] not in _JA_CONTENT_POS or pos[1] in ("数詞", "固有名詞") or "非自立可能" in pos:
            continue
        form = m.dictionary_form()
        if any(ch.isalpha() for ch in form) and (len(form) >= 2 or re.match(r"[\u4e00-\u9fff]", form)):
            terms.append(form)
            if surfaces is not None and m.surface() != form and len(m.surface()) >= 2:
                surfaces.setdefault(form, set()).add(m.surface())
    return terms


def harvest_grounded_dic_candidates(
    dialogue_lines: List[str],
    known_entities_low: Set[str],
    template_dic: Dict[str, Any],
    max_words: int = 600,
    max_quoted: int = 40,
    scene_ids: List[str] = None,
) -> Tuple[Dict[str, Any], List[Dict[str, Any]]]:
    """
    Stage 1B: หาคำที่ "อาจ" ต้องคุมคำแปล ให้ Stage 2 (AI) ตัดสินตามเกณฑ์ใน build_dic_llm_prompt
    1. Template: เฉพาะคำที่พบจริงแบบไม่ชนข้างในคำอื่น (term_regex เดียวกับตอนแปล: クリ ไม่นับ クリア)
    2. วลีในเครื่องหมายคำพูดที่ปรากฏซ้ำ >= 2 ครั้ง
    3. คำที่กระจายหลายฉาก (เสี่ยงแปลไม่ตรงกันข้ามฉาก): คำเดี่ยว >= 3 ฉาก, คำนามประสม >= 2 ฉาก
       พร้อมประโยคตัวอย่างจากฉากต่างกันสูงสุด 3 ประโยค ให้ AI เห็นว่าคำนี้มีหลายความหมาย/หลายบริบทหรือไม่
    """
    from atf.core.glossary_scanner import term_regex

    scene_ids = scene_ids if scene_ids is not None and len(scene_ids) == len(dialogue_lines) else [str(i) for i in range(len(dialogue_lines))]
    bodies = [_STAR_TAG_RE.sub(" ", _CTRL_CODE_RE.sub(" ", ln)) for ln in dialogue_lines]

    template_matched: Dict[str, Any] = {}
    for t_key, t_val in template_dic.items():
        if not t_key or not isinstance(t_val, dict):
            continue
        rx = term_regex(t_key)
        cnt = sum(1 for body in bodies if rx.search(body))
        if cnt > 0:
            entry = dict(t_val)
            entry["frequency"] = cnt
            entry["source_origin"] = "template"
            template_matched[t_key] = entry

    word_counts: Counter = Counter()
    word_scenes: Dict[str, Set[str]] = defaultdict(set)
    word_samples: Dict[str, List[str]] = defaultdict(list)
    compounds: Set[str] = set()
    surfaces: Dict[str, Set[str]] = {}
    quoted_counts: Counter = Counter()
    quoted_samples: Dict[str, List[str]] = defaultdict(list)

    for line, body, sid in zip(dialogue_lines, bodies, scene_ids):
        for m in _QUOTED_CJK_RE.findall(body):
            q = (m[0] or m[1]).strip()
            if q and q.lower() not in known_entities_low and not re.search(r"[\.!\?]", q):
                quoted_counts[q] += 1
                if len(quoted_samples[q]) < 2:
                    quoted_samples[q].append(body.strip()[:150])
        for q_raw in _QUOTED_LATIN_RE.findall(body):
            q = q_raw.strip()
            if re.fullmatch(r"[A-Za-z\u00C0-\u024F][A-Za-z\u00C0-\u024F' -]*", q) and len(q.split()) <= 3 and q.lower() not in known_entities_low:
                quoted_counts[q] += 1
                if len(quoted_samples[q]) < 2:
                    quoted_samples[q].append(body.strip()[:150])

        for term in dict.fromkeys(extract_terms(body, compounds, surfaces)):
            if term.lower() in known_entities_low or re.search(r"(.)\1{2,}", term):
                continue
            word_counts[term] += 1
            if sid not in word_scenes[term] and len(word_samples[term]) < 3:
                word_samples[term].append(body.strip()[:150])
            word_scenes[term].add(sid)

    candidates: List[Dict[str, Any]] = []
    seen_terms_low: Set[str] = {k.lower() for k in template_matched}

    for q_term, cnt in quoted_counts.most_common(max_quoted):
        if cnt < 2 or q_term.lower() in seen_terms_low:
            continue
        seen_terms_low.add(q_term.lower())
        candidates.append({"term": q_term, "source_kind": "quoted_phrase", "frequency": cnt, "samples": quoted_samples[q_term][:2]})

    def spread(t: str) -> int:
        return len(word_scenes[t])

    picked = [t for t in word_counts if spread(t) >= (2 if t in compounds else 3) and t.lower() not in seen_terms_low]
    # shortcut: เกมใหญ่ตัดที่ max_words คำที่กระจายมากสุด — ถ้าพบว่าตกหล่นให้เพิ่ม max_words
    for t in sorted(picked, key=lambda t: (-spread(t), -word_counts[t], t))[:max_words]:
        candidates.append({
            "term": t,
            "source_kind": "corpus_term",
            "frequency": word_counts[t],
            "scenes": spread(t),
            "samples": word_samples[t][:3],
            **({"variants": sorted(surfaces[t])[:8]} if surfaces.get(t) else {}),
        })
    return template_matched, candidates


def build_dic_llm_prompt(chunk: List[Dict[str, Any]]) -> Tuple[str, str]:
    system_prompt = """You are the ATF Lead Video Game Localization Lexicographer (source -> Thai).
Each input term comes from the ACTUAL game script with its frequency, the number of scenes it appears in, and sample lines from DIFFERENT scenes.
Select ONLY terms whose Thai translation must be fixed in advance, because an unguided translator working scene by scene would likely get them wrong or inconsistent. A term qualifies for exactly one of these reasons:
- POLYSEMY: the samples show the term carries different meanings here, and each meaning needs a different Thai word.
- CONTEXT: one meaning, but the right Thai wording changes with the situation (who speaks, register, scene type).
- STORY_TERM: the term has a special meaning or rendering in THIS game (a mechanic, stat, location type, title, recurring in-world name or catchphrase), or a game-genre convention that differs from the dictionary meaning (e.g. card-game "Battle" -> "แบทเทิล", not "การต่อสู้").
- CONSISTENCY: a recurring, characteristic expression (several scenes) with several plausible Thai renderings, where switching between them would read as inconsistent.
- REGISTER: adult anatomy/acts, slang, profanity or insults that translators tend to sanitize; fix a natural, non-evasive Thai word.
REJECT every term that a competent translator renders correctly and consistently without guidance: ordinary words with one obvious Thai translation (today, work, prepare, tired, wait, really, time...), even when frequent.
Do NOT invent terms that are not in the input list.
Output ONLY one raw JSON object (no markdown, no commentary):
{
  "dictionary": {
    "<EXACT_TERM_FROM_INPUT>": {
      "source": "<exact term>",
      "reason": "POLYSEMY" | "CONTEXT" | "STORY_TERM" | "CONSISTENCY" | "REGISTER",
      "scope": "game" | "universal",
      "th": "<primary Thai rendering>",
      "category": "<short category, e.g. Game Mechanic / Lore, Adult / Anatomy, Slang / Profanity, Expression>",
      "contexts": {"<when (short Thai description)>": "<Thai rendering>"},
      "prohibited": ["<wrong/awkward/over-sanitized renderings to forbid>"],
      "notes": "<brief Thai guidance>"
    }
  }
}
- POLYSEMY and CONTEXT entries MUST list at least 2 contexts, each tied to the situation in the samples.
- scope "universal" ONLY when the rendering is correct in ANY game (generic adult/slang vocabulary); everything tied to this game's story or mechanics is "game".
- `known_parts` = parts of the term whose Thai is already fixed (glossary or earlier entries): reuse exactly that Thai for the part.
- Related terms in this list (one contains another, e.g. X and "Y's X") must render their shared part identically.
- Skip a term that is just an inflected, elongated or extended form of another listed or known term when that term's rendering already covers it (e.g. an elongated moan of a verb that is already listed).
- When no term qualifies, return exactly {"dictionary": {}, "note": "no qualifying terms in this batch"} (never a bare empty object)."""

    user_prompt = (
        f"Review these {len(chunk)} terms from the actual script and return ONLY the ones that qualify:\n\n"
        + json.dumps(chunk, ensure_ascii=False, indent=2)
        + "\n\nReturn ONLY the raw JSON object."
    )
    return system_prompt, user_prompt


def normalize_sfx_wrapper_symmetry(source_term: str, raw_val: str) -> str:
    """
    บังคับกฎ Wrapper Symmetry 1:1 สำหรับคำแปล SFX/Action:
    - หากต้นฉบับมี *...* ครอบ (เช่น *Lick*, *Getting down*) -> ทุกทางเลือกในคำแปลต้องมี *...* ครอบอย่างสมมาตร
    - หากต้นฉบับไม่มี *...* ครอบ (เช่น Aaaah, Mmmmh) -> คำแปลต้องไม่มี * ครอบ
    """
    has_star = source_term.startswith("*") and source_term.endswith("*") and len(source_term) >= 3
    parts = [p.strip() for p in str(raw_val or "").split("/") if p.strip()]
    normalized = []
    for p in parts:
        core = p.strip("*").strip()
        if not core:
            continue
        normalized.append(f"*{core}*" if has_star else core)
    return " / ".join(normalized)


def build_sfx_llm_prompt(chunk: List[Dict[str, Any]]) -> Tuple[str, str]:
    system_prompt = """You are the ATF Lead Video Game Localization Linguist & Thai Literary Onomatopoeia / Stage-Direction Specialist.
Your mission is to curate a Contextual SFX & Stage-Action Glossary (sfx_glossary.json) from REAL sound-effect and asterisk action tags harvested from an in-game script (including adult/mature visual novel/RPG content — translate explicitly and naturally with ZERO censorship).

CRITICAL CLASSIFICATION — DISTINGUISH TWO KINDS STRICTLY:
1. `kind = "onomatopoeia"` (True Sound Effects, Vocalizations, Laughs, Sighs, Moans, Impact/Wet Sounds):
   - Use for genuine sound effects or sound-imitating cues (e.g. *Gloups*, *Slurp*, *Gulp*, *Kiss*, *Lick*, *Fapfapfap*, *Spurt*, *Squirt*, *Mumble*, *Sigh*, *Gasp*, *Bonk*, *SLAM*, *Tch*, *Sniff*, *Gag*, *Clic*, Aaaah, Mmmmh, Hihihi, Mwaaaah).
   - Translate into vivid, authentic Thai onomatopoeia (e.g. *อึก*, *ซู้ด*, *อึ้ก*, *จุ๊บ*, *จ๊วบ*, *แผล่บ*, *ปั่กๆๆ*, *พรวด*, *พึมพำ*, *เฮ้อ*, *เฮือก*, *โป๊ก*, *ปัง!*, *ชิ*, *ฟุดฟิด*, *ค่อก*, อ๊า..., อื้ม..., คิกๆ...).
   - NEVER use clunky descriptive meta-prose like "เสียงกลืน", "เสียงเลีย" or phonetic transliteration like "กลู๊ปส์", "สเลิร์ป" — put those in `prohibited`.
2. `kind = "stage_action"` (Descriptive Stage Directions, Physical Movements, or Emotional States inside `*...*`):
   - Use for descriptive actions, body movements, or emotional states written inside `*...*` (e.g. *Getting down*, *Getting up*, *Getting back up*, *Panic*, *Touching himself*, *Turning around*, *Breaking the kiss*, *Shocked*, *In shock*, *Whispering*, *Surprised*, *Muffled voice*, *Smirk*, *Rushing in*, *Out of breath*, *Mouth full*).
   - Translate directly as a concise, fixed, natural Thai action/emotion cue (e.g. *Getting down* -> *ก้มตัวลง*, *Getting up* -> *ลุกขึ้น*, *Panic* -> *ตื่นตระหนก* / *ลนลาน*, *Touching himself* -> *ลูบคลำตัวเอง*, *Turning around* -> *หันกลับมา*, *Breaking the kiss* -> *ถอนจูบ*, *Shocked* -> *ตกใจ* / *ช็อก*, *Whispering* -> *กระซิบ*, *Smirk* -> *ยิ้มมุมปาก*).
   - ⚠️ NEVER force fake cartoon sound effects (like *ฟึ่บ*, *โบ๊ะ*, *ฮึบ*, *ควับ*) onto descriptive `stage_action` tags!

CRITICAL WRAPPER SYMMETRY INVARIANT (1:1 ASTERISK RULE):
- If `<EXACT_TERM_FROM_INPUT>` is wrapped in `*...*` (e.g. `*Lick*`, `*Getting down*`), EVERY Thai translation value in `contexts` MUST ALSO be wrapped in `*...*` (e.g. `*แผล่บ*`, `*ก้มตัวลง*`).
- If `<EXACT_TERM_FROM_INPUT>` is NOT wrapped in `*...*` (e.g. `Aaaah`, `Mmmmh`, `Hihihi`), Thai translations in `contexts` MUST NOT have `*...*`!
- Do NOT put the valid translation itself inside `prohibited`!

3. SKIP pure non-SFX script/meta placeholders (e.g. *scene*, author notices, or ordinary elongated emphasis words like "soooo", "goooood", "fuuuuck").
4. Output ONLY a single raw JSON object with key "sfx_lexicon" (no markdown fences, no commentary):
{
  "sfx_lexicon": {
    "<EXACT_TERM_FROM_INPUT>": {
      "kind": "onomatopoeia" | "stage_action",
      "type": "<Short category e.g. Wet Oral SFX | Stage Action / Movement | Emotional State | Vocal Moan | Laugh>",
      "contexts": {
        "<context_key (คำอธิบายบริบทภาษาไทยสั้นๆ)>": "<natural Thai translation matching 1:1 *...* wrapper of input>"
      },
      "prohibited": ["<clunky meta-prose or literal transliteration to forbid>"]
    }
  }
}
If no pattern qualifies, return exactly {"sfx_lexicon": {}, "note": "no qualifying patterns in this batch"} (never a bare empty object)."""

    user_prompt = (
        f"Classify each of the {len(chunk)} harvested items as 'onomatopoeia' or 'stage_action' and produce contextual Thai rules "
        f"(preserving exact 1:1 *...* wrapper symmetry; skip non-SFX placeholders):\n\n"
        + json.dumps(chunk, ensure_ascii=False, indent=2)
        + "\n\nReturn ONLY the raw JSON object."
    )
    return system_prompt, user_prompt


def process_llm_batch_no_skip(
    batch_id: str,
    chunk: List[Dict[str, Any]],
    prompt_builder,
    expected_root_key: str,
    bridge_url: str,
    chat_state: Dict[str, int],
    depth: int = 0,
) -> Dict[str, Any]:
    """ประมวลผล 1 Batch ด้วย Retry 3 ครั้ง + JSON Repair + Adaptive Bisect (No-Skip Guarantee)"""
    max_attempts = 3
    last_err = None

    for attempt in range(1, max_attempts + 1):
        if chat_state["turns"] == 0 or chat_state["turns"] >= 6:
            trigger_new_chat(bridge_url)
            chat_state["turns"] = 0

        sys_p, usr_p = prompt_builder(chunk)
        try:
            raw_resp = call_chatgpt_api(usr_p, sys_p, bridge_url=bridge_url)
            parsed = extract_json_object(raw_resp)
            if expected_root_key in parsed and isinstance(parsed[expected_root_key], dict):
                chat_state["turns"] += 1
                return parsed[expected_root_key]
            # กรณี LLM ส่ง dict ของคำศัพท์มาตรงๆ ไม่มีคีย์ครอบ
            if parsed and all(isinstance(v, dict) for v in parsed.values()):
                chat_state["turns"] += 1
                return parsed
            raise ValueError(f"Missing '{expected_root_key}' object in response.")
        except Exception as ex:
            last_err = ex
            print(f"    ⚠️ [Attempt {attempt}/{max_attempts} Failed for {batch_id}]: {ex}")
            trigger_new_chat(bridge_url)
            chat_state["turns"] = 0
            time.sleep(3)

    if len(chunk) > 10 and depth < 3:
        mid = len(chunk) // 2
        print(f"    ✂️ [Adaptive Bisect] แบ่ง {batch_id} ({len(chunk)} items) เป็น 2 ส่วนเพื่อป้องกันการข้ามข้อมูล...")
        left = process_llm_batch_no_skip(f"{batch_id}_a", chunk[:mid], prompt_builder, expected_root_key, bridge_url, chat_state, depth + 1)
        right = process_llm_batch_no_skip(f"{batch_id}_b", chunk[mid:], prompt_builder, expected_root_key, bridge_url, chat_state, depth + 1)
        merged = dict(left)
        merged.update(right)
        return merged

    raise RuntimeError(f"Unrecoverable failure on {batch_id} after retries & bisection: {last_err}")


def promote_universal_entries_to_templates(
    sfx_lexicon: Dict[str, Any],
    dic_lexicon: Dict[str, Any],
) -> Tuple[int, int, int, int]:
    """
    ส่งเสริมคำ SFX และศัพท์สากล (ยกเว้น Lore/Game-Specific Mechanics) ที่คัดกรองแล้ว
    เข้าสู่ templates/sfx_glossary.template.json และ templates/dic_glossary.template.json
    - หากตรงกับคำเดิม (ตรงตัว / case-insensitive / กลุ่มเสียงยืดเดียวกัน เช่น *Slurp* กับ *Slurrp*) -> อัปเดตทับของเดิม (Upsert ไม่เพิ่มซ้ำ)
    - หากเป็นคำใหม่ -> เพิ่มเข้าคลัง Template
    """
    added_sfx, updated_sfx = 0, 0
    tsfx = load_json_safe(TEMPLATE_SFX_PATH) or {"_metadata": {"version": "2.1"}, "sfx_lexicon": {}}
    t_sfx_map = tsfx.setdefault("sfx_lexicon", {})
    sfx_low_idx = {tk.lower(): tk for tk in t_sfx_map}
    sfx_fold_idx = {fold_elongation(tk): tk for tk in t_sfx_map}

    for k, v in (sfx_lexicon or {}).items():
        if not isinstance(v, dict):
            continue
        clean_v = {ck: cv for ck, cv in v.items() if ck not in ("frequency", "samples", "source_origin")}
        matched_k = None
        if k in t_sfx_map:
            matched_k = k
        elif k.lower() in sfx_low_idx:
            matched_k = sfx_low_idx[k.lower()]
        elif fold_elongation(k) in sfx_fold_idx:
            matched_k = sfx_fold_idx[fold_elongation(k)]

        if matched_k is not None:
            old_v = t_sfx_map[matched_k] if isinstance(t_sfx_map[matched_k], dict) else {}
            merged_variants = list(old_v.get("variants") or [])
            for var in list(clean_v.get("variants") or []) + ([k] if k.lower() != matched_k.lower() else []):
                if var and var not in merged_variants and var.lower() != matched_k.lower():
                    merged_variants.append(var)
            if merged_variants:
                clean_v["variants"] = merged_variants
            if clean_v != old_v:
                t_sfx_map[matched_k] = clean_v
                updated_sfx += 1
        else:
            t_sfx_map[k] = clean_v
            sfx_low_idx[k.lower()] = k
            sfx_fold_idx[fold_elongation(k)] = k
            added_sfx += 1

    if added_sfx > 0 or updated_sfx > 0:
        tsfx.setdefault("_metadata", {})["total_active_patterns"] = len(t_sfx_map)
        atomic_write_json(TEMPLATE_SFX_PATH, tsfx)

    added_dic, updated_dic = 0, 0
    tdic = load_json_safe(TEMPLATE_DIC_PATH) or {"_metadata": {"version": "7.1"}, "dictionary": {}}
    t_dic_map = tdic.setdefault("dictionary", {})
    dic_low_idx = {tk.lower(): tk for tk in t_dic_map}

    for k, v in (dic_lexicon or {}).items():
        if not isinstance(v, dict):
            continue
        cat = str(v.get("category", "")).lower()
        # ไม่ promote ชื่อเกม / Lore เฉพาะเรื่องเข้า Template สากล
        if any(x in cat for x in ("lore", "game mechanic", "title", "proper noun")):
            continue
        # คำจาก AI ต้องถูกระบุ scope=universal (เดิม promote ทุกคำ ทำให้คำทั่วไปอย่าง boy/second ติดคำแปลตายตัวข้ามเกม)
        if v.get("source_origin") == "llm_new" and v.get("scope") != "universal":
            continue
        clean_v = {ck: cv for ck, cv in v.items() if ck not in ("frequency", "samples", "source_origin")}
        matched_k = k if k in t_dic_map else dic_low_idx.get(k.lower())
        if matched_k is not None:
            if clean_v != t_dic_map.get(matched_k):
                t_dic_map[matched_k] = clean_v
                updated_dic += 1
        else:
            t_dic_map[k] = clean_v
            dic_low_idx[k.lower()] = k
            added_dic += 1

    if added_dic > 0 or updated_dic > 0:
        tdic.setdefault("_metadata", {})["total_terms"] = len(t_dic_map)
        atomic_write_json(TEMPLATE_DIC_PATH, tdic)

    return added_sfx, updated_sfx, added_dic, updated_dic


def extract_sfx_and_dic(
    offline: bool = False,
    fresh: bool = False,
    sfx_only: bool = False,
    dic_only: bool = False,
    promote_to_template: bool = False,
    sfx_batch_size: int = 35,
    dic_batch_size: int = 60,
) -> None:
    manifest = load_manifest()
    csv_path = manifest.get("raw_pre_csv") or manifest.get("output_processed_csv", "")
    tlas_dir = manifest.get("output_tlas_dir") or os.path.join(WORKSPACE_ROOT, "data", "tlas")
    scenes_path = manifest.get("output_scenes_json") or os.path.join(tlas_dir, "rpgm_scenes_v5.json")
    glossary_path = manifest.get("output_glossary_json") or os.path.join(tlas_dir, "tlas_glossary.json")
    alias_mapping_path = manifest.get("output_alias_mapping_json") or os.path.join(tlas_dir, "alias_mapping.json")

    output_sfx_path = os.path.join(tlas_dir, "sfx_glossary.json")
    output_dic_path = os.path.join(tlas_dir, "dic_glossary.json")
    checkpoint_path = os.path.join(tlas_dir, "checkpoints", "sfx_dic_checkpoint.json")

    if promote_to_template:
        cur_sfx = (load_json_safe(output_sfx_path) or {}).get("sfx_lexicon", {})
        cur_dic = (load_json_safe(output_dic_path) or {}).get("dictionary", {})
        a_sfx, u_sfx, a_dic, u_dic = promote_universal_entries_to_templates(cur_sfx, cur_dic)
        print(
            f"📦 [Promote to Universal Templates] SFX: +{a_sfx} ใหม่, ~{u_sfx} อัปเดตทับเดิม | "
            f"Dic: +{a_dic} ใหม่, ~{u_dic} อัปเดตทับเดิม (ข้าม Lore/Game-Specific อัตโนมัติ)"
        )
        return

    print("=" * 80)
    print("   ATF UNIVERSAL MULTILINGUAL SFX & CUSTOM DICTIONARY ENGINE (v7.1)   ")
    print("   (Template-First Grounded + Onomatopoeia vs Stage-Action + 1:1 *...*)")
    print("=" * 80)

    scene_ids: List[str] = []
    hidden_rows = hidden_csv_rows(manifest, csv_path)
    dialogue_lines, corpus_source = load_dialogue_corpus(scenes_path, csv_path, scene_ids, hidden_rows)
    plugins_csv = manifest.get("output_plugins_csv") or ""
    plugin_texts = load_plugin_texts(plugins_csv)
    for txt, sid in plugin_texts:
        dialogue_lines.append(txt)
        scene_ids.append(sid)
    if hidden_rows:
        print(f"[*] Hidden CSV Rows      : {len(hidden_rows):,} แถวที่เกมไม่แสดงบนจอ (ชื่อ BGM/ภาพ/อีเวนต์, note) ถูกตัดออกจากคลังคำ")
    if plugin_texts:
        print(f"[*] Plugin UI Texts      : {len(plugin_texts):,} ข้อความจาก {os.path.basename(plugins_csv)}")
    elif str(manifest.get("engine", "")).lower() == "rpgm":
        print("[!] ยังไม่มีข้อความจากปลั๊กอิน: รัน 'python atf.py plugins --extract' ก่อน เพื่อไม่ให้ศัพท์ใน UI ของปลั๊กอินตกหล่น")
    if not dialogue_lines:
        print(f"❌ [Error] ไม่พบข้อมูลบทสนทนาใน {scenes_path} หรือ {csv_path}")
        sys.exit(1)

    known_entities_low = load_known_entity_exclusions(glossary_path, alias_mapping_path)
    print(f"[*] Corpus Source        : {corpus_source} ({len(dialogue_lines):,} dialogue lines)")
    print(f"[*] Excluded Entities    : {len(known_entities_low)} known character/place/item/alias names")
    print(f"[*] Target SFX Glossary  : {output_sfx_path}")
    print(f"[*] Target Custom Dic    : {output_dic_path}")

    # 1. Stage 1 Grounded Harvesting (Zero Hardcode, Strict freq > 0 for templates!)
    sfx_template_doc = load_json_safe(TEMPLATE_SFX_PATH) or {}
    dic_template_doc = load_json_safe(TEMPLATE_DIC_PATH) or {}

    tmpl_sfx_matched, sfx_candidates = harvest_grounded_sfx_candidates(
        dialogue_lines,
        known_entities_low,
        sfx_template_doc.get("sfx_lexicon", {}),
    )
    tmpl_dic_matched, dic_candidates = harvest_grounded_dic_candidates(
        dialogue_lines,
        known_entities_low,
        dic_template_doc.get("dictionary", {}),
        scene_ids=scene_ids,
    )

    print(f"\n[✔] Stage 1 SFX Harvest  : {len(tmpl_sfx_matched)} template match(es) (freq>0) + {len(sfx_candidates)} script SFX/action candidate(s)")
    if sfx_candidates:
        top_sfx_preview = ", ".join(f"{c['term']}({c['frequency']})" for c in sfx_candidates[:10])
        print(f"    Top SFX Candidates   : {top_sfx_preview}")
    print(f"[✔] Stage 1 Dic Harvest  : {len(tmpl_dic_matched)} template match(es) (freq>0) + {len(dic_candidates)} high-frequency script term(s)")

    # เก็บรักษาเฉพาะรายการที่ผู้ใช้ทำเครื่องหมาย "manual": true หรือปรากฏจริงในเกม (ตัดคำจากเกมเก่าที่ freq == 0 ทิ้งทันที!)
    # หากสั่ง --sfx-only --fresh ให้รีเซ็ตเฉพาะ SFX (คง dic_glossary.json เดิมไว้) และในทางกลับกันสำหรับ --dic-only --fresh
    reset_sfx = fresh and not dic_only
    reset_dic = fresh and not sfx_only

    final_sfx: Dict[str, Any] = dict(tmpl_sfx_matched)
    final_dic: Dict[str, Any] = dict(tmpl_dic_matched)

    if not reset_sfx:
        existing_sfx_doc = load_json_safe(output_sfx_path) or {}
        for k, v in (existing_sfx_doc.get("sfx_lexicon") or {}).items():
            if isinstance(v, dict) and (v.get("manual") or any(k.lower() in ln.lower() for ln in dialogue_lines)):
                final_sfx[k] = v

    if not reset_dic:
        from atf.core.glossary_scanner import term_regex
        existing_dic_doc = load_json_safe(output_dic_path) or {}
        pruned_stale_dic = 0
        for k, v in (existing_dic_doc.get("dictionary") or {}).items():
            if not isinstance(v, dict):
                continue
            if v.get("manual") or any(term_regex(w).search(ln) for w in [k] + list(v.get("variants") or []) for ln in dialogue_lines):
                final_dic[k] = v
            else:
                pruned_stale_dic += 1
        if pruned_stale_dic > 0:
            print(f"🧹 [Cleaned Foreign/Stale Dic] ล้างคำศัพท์ค้างเก่าที่ไม่มีในเกมนี้ (freq=0) ออก {pruned_stale_dic} คำ!")

    if offline:
        # โหมด --offline: บันทึกฉบับร่างจาก Stage 1 โดยไม่เรียก Bridge
        if not dic_only:
            for c in sfx_candidates:
                if c["term"] not in final_sfx:
                    final_sfx[c["term"]] = {
                        "type": c["source_kind"],
                        "contexts": {"general": ""},
                        "prohibited": [],
                        "variants": c.get("variants", []),
                        "frequency": c["frequency"],
                        "samples": c.get("samples", []),
                    }
            atomic_write_json(output_sfx_path, {
                "_metadata": {
                    "version": "7.0",
                    "mode": "offline_draft",
                    "description": "Active Contextual Onomatopoeia & Sound Effect Glossary (Script-Grounded)",
                    "total_active_patterns": len(final_sfx),
                },
                "sfx_lexicon": final_sfx,
            })
        if not sfx_only:
            atomic_write_json(output_dic_path, {
                "_metadata": {
                    "version": "7.0",
                    "mode": "offline_draft",
                    "description": "ATF Game-Specific Jargon, Adult Lexicon & Contextual Custom Dictionary (Script-Grounded)",
                    "total_terms": len(final_dic),
                    "pending_stage2_candidates": len(dic_candidates),
                },
                "dictionary": final_dic,
            })
        print(f"\n💾 [--offline] Saved script-grounded draft(s) without calling Bridge.")
        print(f"   - SFX Glossary : {output_sfx_path} ({len(final_sfx)} patterns)")
        print(f"   - Custom Dic   : {output_dic_path} ({len(final_dic)} active terms | {len(dic_candidates)} candidates ready for AI)")
        print("👉 รัน 'python atf.py prepare-sfx-dic' (โดยไม่ใส่ --offline) เพื่อส่งให้ ChatGPT คัดกรองและสร้างคำแปลไทยครบ 100%!\n")
        return

    for g_term in [k for k in final_dic if k in load_glossary_renderings(glossary_path)]:
        final_dic.pop(g_term)  # glossary คือคำแปลหลัก: คำเดียวกันใน dic จะซ้อนและอาจขัดกันตอนแปล
    # 2. โหลด Checkpoint (รองรับการรีเซ็ตเฉพาะ SFX หรือเฉพาะ DIC เมื่อสั่ง --sfx-only --fresh / --dic-only --fresh)
    completed_batches: Set[str] = set()
    if os.path.exists(checkpoint_path):
        cp = load_json_safe(checkpoint_path) or {}
        cp_ver = str(cp.get("version", ""))
        if cp_ver in ("7.0", "7.1", "7.2"):
            prev_completed = set(cp.get("completed_batches", []))
            if not reset_sfx:
                completed_batches.update(b for b in prev_completed if b.startswith("SFX_"))
                final_sfx.update(cp.get("sfx_lexicon", {}))
            if not reset_dic and cp_ver == "7.2":  # ชุดคำ DIC ก่อน 7.2 มาจากตัวสกัดแบบเก่า: batch id ไม่ตรงกัน
                completed_batches.update(b for b in prev_completed if b.startswith("DIC_"))
                for ck, cv in (cp.get("dictionary") or {}).items():
                    if not (isinstance(final_dic.get(ck), dict) and final_dic[ck].get("manual")):  # ไม่ทับคำที่แก้มือ
                        final_dic[ck] = cv
            if completed_batches:
                print(f"📂 [Checkpoint Resumed] ผ่านแล้ว {len(completed_batches)} batch(es)")

    review_md_path = os.path.join(tlas_dir, "sfx_dic_new_for_review.md")

    def save_outputs_and_checkpoint() -> None:
        sfx_tmpl_cnt = sum(1 for v in final_sfx.values() if isinstance(v, dict) and v.get("source_origin") == "template")
        sfx_new_cnt = sum(1 for v in final_sfx.values() if isinstance(v, dict) and v.get("source_origin") == "llm_new")
        dic_tmpl_cnt = sum(1 for v in final_dic.values() if isinstance(v, dict) and v.get("source_origin") == "template")
        dic_new_cnt = sum(1 for v in final_dic.values() if isinstance(v, dict) and v.get("source_origin") == "llm_new")

        if not dic_only:
            atomic_write_json(output_sfx_path, {
                "_metadata": {
                    "version": "7.1",
                    "mode": "hybrid_llm_verified",
                    "description": "Active Contextual Onomatopoeia & Sound Effect Glossary (Script-Grounded)",
                    "total_active_patterns": len(final_sfx),
                    "from_template_count": sfx_tmpl_cnt,
                    "llm_new_count": sfx_new_cnt,
                },
                "sfx_lexicon": final_sfx,
            })
        if not sfx_only:
            atomic_write_json(output_dic_path, {
                "_metadata": {
                    "version": "7.1",
                    "mode": "hybrid_llm_verified",
                    "description": "ATF Game-Specific Jargon, Adult Lexicon & Contextual Custom Dictionary (Script-Grounded)",
                    "total_terms": len(final_dic),
                    "active_terms_in_script": len(final_dic),
                    "from_template_count": dic_tmpl_cnt,
                    "llm_new_count": dic_new_cnt,
                },
                "dictionary": final_dic,
            })
        atomic_write_json(checkpoint_path, {
            "version": "7.2",
            "last_updated": time.time(),
            "completed_batches": sorted(list(completed_batches)),
            "sfx_lexicon": final_sfx,
            "dictionary": final_dic,
        })

        # สร้างไฟล์สรุปเฉพาะคำที่ LLM เพิ่งถอดออกมาใหม่ (llm_new) เพื่อประหยัดเวลาตรวจเช็ค
        rev_lines = [
            "# New SFX & Custom Dictionary Items for Human Review",
            "",
            f"- **SFX from Template (Verified):** {sfx_tmpl_cnt} | **LLM New:** {sfx_new_cnt}",
            f"- **Dic from Template (Verified):** {dic_tmpl_cnt} | **LLM New:** {dic_new_cnt}",
            "",
            "## 🔊 New SFX (`source_origin = llm_new`)",
        ]
        new_sfx_items = [(k, v) for k, v in final_sfx.items() if isinstance(v, dict) and v.get("source_origin") == "llm_new"]
        if new_sfx_items:
            for k, v in new_sfx_items:
                rev_lines.append(f"- **`{k}`** (`{v.get('kind', '')}` | `{v.get('type', '')}`, freq={v.get('frequency', 0)})")
                for ck, cv in (v.get("contexts") or {}).items():
                    rev_lines.append(f"  - [{ck}] -> `{cv}`")
                if v.get("prohibited"):
                    rev_lines.append(f"  - ❌ Prohibited: {', '.join(v['prohibited'])}")
        else:
            rev_lines.append("_(ไม่มี SFX ใหม่ — ใช้จากคลัง Template ทั้งหมด)_")

        rev_lines.extend(["", "## 📚 New Custom Dictionary (`source_origin = llm_new`)"])
        new_dic_items = [(k, v) for k, v in final_dic.items() if isinstance(v, dict) and v.get("source_origin") == "llm_new"]
        if new_dic_items:
            for k, v in new_dic_items:
                rev_lines.append(f"- **`{k}`** -> **{v.get('th', '')}** (`{v.get('category', '')}`, freq={v.get('frequency', 0)})")
                for ck, cv in (v.get("contexts") or {}).items():
                    rev_lines.append(f"  - [{ck}] -> `{cv}`")
                if v.get("notes"):
                    rev_lines.append(f"  - 📝 {v['notes']}")
        else:
            rev_lines.append("_(ไม่มีศัพท์ Dic ใหม่ — ใช้จากคลัง Template ทั้งหมด)_")

        with open(review_md_path, "w", encoding="utf-8") as rf:
            rf.write("\n".join(rev_lines))

    # เตรียม Stage 2 Batches (เช็กแบบ Case-Insensitive เพื่อไม่ส่งคำที่มีใน Template/คลังเดิมไปให้ LLM ซ้ำ)
    final_sfx_low = {k.lower() for k in final_sfx}
    final_dic_low = {k.lower() for k in final_dic}
    sfx_pending_items = [c for c in sfx_candidates if c["term"].lower() not in final_sfx_low] if not dic_only else []
    dic_pending_items = [c for c in dic_candidates if c["term"].lower() not in final_dic_low] if not sfx_only else []

    glossary_th = load_glossary_renderings(glossary_path)
    # คำที่ซ้อนกัน (生自画像 / ピカヌの生自画像, イク / イクッ) ให้อยู่ batch เดียวกัน: เรียงตามคำที่สั้นที่สุดที่อยู่ในคำนั้น
    pending_terms = [c["term"] for c in dic_pending_items]
    def family_root(t: str) -> str:
        roots = [o for o in pending_terms if o != t and len(o) >= 2 and o in t]
        return min(roots, key=len) if roots else t
    dic_pending_items.sort(key=lambda c: (family_root(c["term"]), len(c["term"])))
    sfx_chunks = [sfx_pending_items[i : i + sfx_batch_size] for i in range(0, len(sfx_pending_items), sfx_batch_size)]
    dic_chunks = [dic_pending_items[i : i + dic_batch_size] for i in range(0, len(dic_pending_items), dic_batch_size)]

    sfx_lookup = {c["term"].lower(): c for c in sfx_candidates}
    dic_lookup = {c["term"].lower(): c for c in dic_candidates}

    # ชื่อ batch ผูกกับคำในชุด: checkpoint จากรอบก่อน/เวอร์ชันเกมก่อนต้องไม่ทำให้คำชุดใหม่ถูกข้าม
    def _chunk_id(prefix: str, idx: int, chunk: List[Dict[str, Any]]) -> str:
        return f"{prefix}_{idx:02d}_" + hashlib.sha1("|".join(sorted(c["term"].lower() for c in chunk)).encode("utf-8")).hexdigest()[:8]
    sfx_ids = [_chunk_id("SFX", i, ch) for i, ch in enumerate(sfx_chunks, 1)]
    dic_ids = [_chunk_id("DIC", i, ch) for i, ch in enumerate(dic_chunks, 1)]
    need_bridge = any(b not in completed_batches for b in sfx_ids + dic_ids)
    if need_bridge:
        wait_for_bridge_ready(BRIDGE_URL)

    chat_state = {"turns": 0}

    # --- Stage 2A: SFX Contextual Calibration ---
    if sfx_chunks:
        print("\n" + "-" * 80)
        print(f"🔊 [STAGE 2A: SFX CALIBRATION] กำลังสังเคราะห์ sfx_glossary.json ({len(sfx_chunks)} batches / {len(sfx_pending_items)} candidates)")
        print("-" * 80)
        for idx, chunk in enumerate(sfx_chunks, start=1):
            b_id = sfx_ids[idx - 1]
            if b_id in completed_batches:
                continue
            print(f"  [{idx}/{len(sfx_chunks)}] 🔊 กำลังวิเคราะห์ SFX Batch {b_id} ({len(chunk)} patterns)...")
            res_map = process_llm_batch_no_skip(b_id, chunk, build_sfx_llm_prompt, "sfx_lexicon", BRIDGE_URL, chat_state)
            added_here = 0
            for k, v in res_map.items():
                if not isinstance(v, dict) or not v.get("contexts"):
                    continue
                orig = sfx_lookup.get(k.strip().lower())
                canon_k = orig["term"] if orig else k.strip()
                raw_ctx = v.get("contexts", {})
                norm_ctx = {
                    ck: normalize_sfx_wrapper_symmetry(canon_k, cv)
                    for ck, cv in raw_ctx.items()
                    if isinstance(ck, str) and normalize_sfx_wrapper_symmetry(canon_k, cv)
                }
                if not norm_ctx:
                    continue
                valid_cores = {
                    p.strip("*").strip()
                    for cv in norm_ctx.values()
                    for p in cv.split("/")
                    if p.strip("*").strip()
                }
                raw_prohib = v.get("prohibited", []) if isinstance(v.get("prohibited"), list) else []
                clean_prohib = []
                seen_p = set()
                for pr in raw_prohib:
                    pr_s = str(pr or "").strip()
                    if not pr_s or pr_s.strip("*") in valid_cores or pr_s.lower() in seen_p:
                        continue
                    seen_p.add(pr_s.lower())
                    clean_prohib.append(pr_s)

                kind_val = str(v.get("kind", "onomatopoeia")).strip().lower()
                if kind_val not in ("onomatopoeia", "stage_action"):
                    kind_val = "onomatopoeia"

                entry = {
                    "source_origin": "llm_new",
                    "kind": kind_val,
                    "type": str(v.get("type", "SFX")).strip(),
                    "contexts": norm_ctx,
                    "prohibited": clean_prohib,
                }
                if orig and orig.get("variants"):
                    entry["variants"] = orig["variants"]
                if orig:
                    entry["frequency"] = orig["frequency"]
                final_sfx[canon_k] = entry
                added_here += 1
            completed_batches.add(b_id)
            save_outputs_and_checkpoint()
            print(f"      ✅ [SFX OK] คัดเลือกเสียง SFX ได้ {added_here} รายการ (สะสมทั้งหมด {len(final_sfx)} patterns)")

    # --- Stage 2B: Custom Dictionary & Adult/Slang Lexicon Curation ---
    rejected_dic: List[str] = []
    if dic_chunks:
        print("\n" + "-" * 80)
        print(f"📚 [STAGE 2B: CUSTOM DICTIONARY] กำลังคัดกรอง dic_glossary.json ({len(dic_chunks)} batches / {len(dic_pending_items)} candidates)")
        print("-" * 80)
        for idx, chunk in enumerate(dic_chunks, start=1):
            b_id = dic_ids[idx - 1]
            if b_id in completed_batches:
                continue
            print(f"  [{idx}/{len(dic_chunks)}] 📚 กำลังคัดกรอง Dictionary Batch {b_id} ({len(chunk)} terms)...")
            known_now = dict(glossary_th, **{k: str(v.get("th") or "") for k, v in final_dic.items() if isinstance(v, dict)})
            for c in chunk:
                rel = related_renderings(c["term"], known_now)
                if rel:
                    c["known_parts"] = rel
            res_map = process_llm_batch_no_skip(b_id, chunk, build_dic_llm_prompt, "dictionary", BRIDGE_URL, chat_state)
            added_here = 0
            for k, v in res_map.items():
                if not isinstance(v, dict) or not v.get("th"):
                    continue
                orig = dic_lookup.get(k.strip().lower())
                if not orig or orig["term"] in glossary_th:
                    # ป้องกัน LLM แต่งคำที่ไม่ได้ปรากฏในชุดที่ส่งไป (Zero Hallucination) และไม่ซ้ำคำที่ glossary กำหนดไว้แล้ว
                    continue
                canon_k = orig["term"]
                reason = str(v.get("reason", "")).strip().upper()
                ctx = v.get("contexts", {}) if isinstance(v.get("contexts"), dict) else {}
                if reason not in DIC_REASONS or (reason in ("POLYSEMY", "CONTEXT") and len(ctx) < 2):
                    rejected_dic.append(f"{canon_k} ({reason or 'no reason'}, {len(ctx)} contexts)")
                    continue
                final_dic[canon_k] = {
                    "source_origin": "llm_new",
                    "source": canon_k,
                    "reason": reason,
                    "scope": "universal" if str(v.get("scope", "")).strip().lower() == "universal" else "game",
                    "th": str(v.get("th", "")).strip(),
                    "category": str(v.get("category", "Slang / Special Term")).strip(),
                    "contexts": ctx,
                    "prohibited": v.get("prohibited", []) if isinstance(v.get("prohibited"), list) else [],
                    "notes": str(v.get("notes", "")).strip(),
                    "frequency": orig["frequency"],
                    **({"variants": orig["variants"]} if orig.get("variants") else {}),
                }
                added_here += 1
            completed_batches.add(b_id)
            save_outputs_and_checkpoint()
            print(f"      ✅ [DIC OK] คัดเลือกศัพท์เฉพาะ/สแลงได้ {added_here} คำ (สะสมทั้งหมด {len(final_dic)} คำ)")

    for g_term in [k for k in final_dic if k in glossary_th]:
        final_dic.pop(g_term)  # รวมคำจาก checkpoint เก่าที่ glossary มีอยู่แล้ว
    for k, v in final_dic.items():
        if isinstance(v, dict) and not v.get("variants") and dic_lookup.get(k.lower(), {}).get("variants"):
            v["variants"] = dic_lookup[k.lower()]["variants"]
    save_outputs_and_checkpoint()
    inconsistent = find_inconsistent_entries(final_dic, dict(glossary_th, **{k: str(v.get("th") or "") for k, v in final_dic.items() if isinstance(v, dict)}))
    if inconsistent:
        with open(review_md_path, "a", encoding="utf-8") as rf:
            rf.write("\n\n## ⚠️ คำแปลไม่สอดคล้องกับคำที่อยู่ข้างใน (ตรวจ/แก้ก่อนแปล)\n" + "\n".join(f"- {x}" for x in inconsistent) + "\n")
        print(f"⚠️ [Dic Consistency] {len(inconsistent)} คำมีคำแปลไม่ตรงกับคำที่อยู่ข้างใน — ดูท้ายไฟล์ {os.path.basename(review_md_path)}")
    if rejected_dic:
        print(f"🧹 [Dic Filter] ไม่รับ {len(rejected_dic)} คำที่ AI ส่งมาโดยไม่มีเหตุผลตามเกณฑ์ หรือหลายความหมายแต่ให้บริบทไม่ถึง 2: {', '.join(rejected_dic[:20])}")

    print("\n" + "=" * 80)
    print("🎉 [SFX & Custom Dictionary Complete] สกัดและคัดกรองข้อมูลจากสคริปต์เกมจริงสำเร็จ 100%!")
    print(f"   - Active SFX Patterns : {len(final_sfx)} patterns -> {output_sfx_path}")
    print(f"   - Custom Dictionary   : {len(final_dic)} terms    -> {output_dic_path}")
    print(f"   - Checkpoint File     : {checkpoint_path}")
    print("=" * 80 + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="ATF Universal Multilingual SFX & Custom Dictionary Engine (v7.1)")
    parser.add_argument("--offline", action="store_true", help="Run Stage 1 grounded Python harvester only without calling Bridge")
    parser.add_argument("--fresh", "--reset-checkpoint", dest="fresh", action="store_true", help="Cleanly rebuild sfx_glossary.json & dic_glossary.json from scratch")
    parser.add_argument("--sfx-only", action="store_true", help="Only extract and calibrate sfx_glossary.json")
    parser.add_argument("--dic-only", action="store_true", help="Only extract and curate dic_glossary.json")
    parser.add_argument("--promote-to-template", action="store_true", help="Promote universal SFX & Slang/Adult Dic entries from active project into templates/*.template.json for future games")
    cli_args = parser.parse_args()
    extract_sfx_and_dic(
        offline=cli_args.offline,
        fresh=cli_args.fresh,
        sfx_only=cli_args.sfx_only,
        dic_only=cli_args.dic_only,
        promote_to_template=cli_args.promote_to_template,
    )
