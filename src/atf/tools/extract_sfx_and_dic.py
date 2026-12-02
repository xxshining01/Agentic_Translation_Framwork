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
MANIFEST_PATH = os.path.join(WORKSPACE_ROOT, "data", "project_manifest.json")
TEMPLATE_SFX_PATH = os.path.join(WORKSPACE_ROOT, "templates", "sfx_glossary.template.json")
TEMPLATE_DIC_PATH = os.path.join(WORKSPACE_ROOT, "templates", "dic_glossary.template.json")
BRIDGE_URL = "http://127.0.0.1:8765"

_CTRL_CODE_RE = re.compile(r"\\N[rclr]?<[^>]*>|\\[A-Za-z]+(?:\[\d+\])?|<[^>]+>|\\[!.\^\|><\{\}\$]")
_STAR_TAG_RE = re.compile(r"\*([^*\n]{2,36})\*")
_ELONGATED_LATIN_RE = re.compile(r"\b([A-Za-z]*([A-Za-z])\2{2,}[A-Za-z]*)\b")
_REDUPLICATED_LAUGH_RE = re.compile(r"\b((?:ha|he|hi|ho|hu|mua|mwa|hm|mm|uh|ah|oh|er|sh|zz){2,}[a-z]*)\b", re.IGNORECASE)
_LATIN_WORD_RE = re.compile(r"\b([A-Za-z]{3,18})\b")
_CJK_TERM_RE = re.compile(r"([\u30A0-\u30FF]{2,10}|[\u4E00-\u9FFF]{2,6})")
_QUOTED_CJK_RE = re.compile(r"「([^」\n]{2,14})」|『([^』\n]{2,14})』")
_QUOTED_LATIN_RE = re.compile(r'"([^"\n]{3,28})"')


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


def atomic_write_json(path: str, payload: Any) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
    os.replace(tmp, path)


def fold_elongation(text: str) -> str:
    """ยุบตัวอักษรซ้ำติดกัน >= 2 ตัวให้เป็น 1 ตัวสำหรับจัดกลุ่มเสียงยืด (เช่น Sluuuurp -> slurp)"""
    return re.sub(r"(.)\1+", r"\1", (text or "").strip().lower())


def fold_triple_chars(text: str) -> str:
    """ยุบตัวอักษรซ้ำติดกัน >= 3 ตัวให้เหลือ 1 ตัว"""
    return re.sub(r"(.)\1{2,}", r"\1", (text or "").strip().lower())


def check_bridge_status(bridge_url: str = BRIDGE_URL) -> Tuple[bool, bool]:
    try:
        req = urllib.request.Request(f"{bridge_url}/bridge/status")
        with urllib.request.urlopen(req, timeout=3) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            return data.get("status") == "online", bool(data.get("userscript_connected"))
    except Exception:
        return False, False


def wait_for_bridge_ready(bridge_url: str = BRIDGE_URL) -> bool:
    first_notify = True
    while True:
        server_ok, script_ok = check_bridge_status(bridge_url)
        if server_ok and script_ok:
            print(f"🌐 [ChatGPT Bridge Online] พอร์ต 8765 ({bridge_url}) พร้อมสกัด SFX & Custom Dictionary 100%!\n")
            return True
        if first_notify:
            print("\n" + "=" * 80)
            if not server_ok:
                print("⏳ [Waiting for ChatGPT Bridge Server] กรุณารัน: python atf.py bridge")
            else:
                print("⏳ [Waiting for ChatGPT Userscript] กรุณาเปิดแท็บ https://chatgpt.com และเปิด Tampermonkey Userscript")
            print("=" * 80 + "\n")
            first_notify = False
        time.sleep(2.0)


def trigger_new_chat(bridge_url: str = BRIDGE_URL) -> None:
    try:
        req = urllib.request.Request(
            f"{bridge_url}/v1/bridge/new_chat",
            data=b"{}",
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=30):
            print("    [🧹] New Chat initialized. Context refreshed.")
            time.sleep(2.0)
    except Exception as e:
        print(f"    [!] Warning opening new chat: {e}")


def call_chatgpt_api(prompt: str, system_prompt: str, bridge_url: str = BRIDGE_URL) -> str:
    """ส่งคำขอไปยัง ChatGPT Web Bridge โดยไม่กำหนด Timeout (timeout=None ตาม [RULE_SYSTEM_PRINCIPLES])"""
    payload = json.dumps({
        "model": "chatgpt-web",
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": prompt},
        ],
    }).encode("utf-8")

    retry_count = 0
    while True:
        req = urllib.request.Request(
            f"{bridge_url}/v1/chat/completions",
            data=payload,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=None) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                choices = data.get("choices", [])
                if choices and "message" in choices[0]:
                    return choices[0]["message"].get("content", "")
                raise RuntimeError(f"Unexpected Bridge response schema: {data}")
        except urllib.error.HTTPError as e:
            err_body = e.read().decode("utf-8", errors="ignore")
            retry_count += 1
            print(f"⚠️ [Bridge HTTP Error {e.code}] ({err_body[:160]}) -> Emergency New Chat...")
            trigger_new_chat(bridge_url)
            time.sleep(45 if e.code == 429 else 10)
        except Exception as ex:
            retry_count += 1
            print(f"⚠️ [Bridge Error]: {ex} -> Emergency New Chat (retry {retry_count})...")
            trigger_new_chat(bridge_url)
            time.sleep(5)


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


def load_dialogue_corpus(scenes_path: str, csv_path: str) -> Tuple[List[str], str]:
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
                txt = (d.get("clean_text") or d.get("raw_text") or "").strip().replace("\n", " ")
                if txt:
                    lines.append(txt)
        if lines:
            return lines, f"Scene Packets ({os.path.basename(scenes_path)})"

    if csv_path and os.path.exists(csv_path):
        with open(csv_path, "r", encoding="utf-8-sig", errors="replace") as f:
            reader = csv.reader(f)
            next(reader, None)
            for row in reader:
                if row and row[0].strip():
                    lines.append(row[0].strip().replace("\n", " "))
        return lines, f"Source CSV ({os.path.basename(csv_path)})"

    return [], "None"


def load_known_entity_exclusions(glossary_path: str, alias_mapping_path: str) -> Set[str]:
    """รวบรวมชื่อตัวละคร/Aliases/สถานที่/ไอเทมที่จัดการอยู่ใน Master Glossary แล้ว เพื่อไม่ให้ซ้ำซ้อนใน SFX/Dic"""
    excluded: Set[str] = set()
    gdata = load_json_safe(glossary_path) or {}
    if isinstance(gdata, dict):
        for section in ("Characters", "Places", "Items", "Skills"):
            sec_dict = gdata.get(section, {})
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


def harvest_grounded_dic_candidates(
    dialogue_lines: List[str],
    known_entities_low: Set[str],
    template_dic: Dict[str, Any],
    max_words: int = 550,
    max_quoted: int = 40,
) -> Tuple[Dict[str, Any], List[Dict[str, Any]]]:
    """
    Stage 1B (Universal Grounded Custom Dictionary Harvester - Zero Hardcode):
    1. จับคู่แม่แบบ templates/dic_glossary.template.json เฉพาะคำที่พบจริงในเกม (freq > 0) เท่านั้น!
    2. สกัดวลีในเครื่องหมายคำพูด (「...」, 『...』, "...") ที่ปรากฏซ้ำ >= 2 ครั้ง
    3. สกัดคำเนื้อหาความถี่สูง (Latin / CJK) ที่ปรากฏจริงในบทสนทนา (>= 8 ครั้ง) พร้อมประโยคตัวอย่างจริง
       เพื่อให้ Stage 2 LLM คัดเฉพาะ Adult Lexicon, Slang, Profanity, Lore และ Idiomatic Traps
    """
    # 1. Template Matches (Strict freq > 0, Case-Insensitive — ห้ามก๊อปคำจากเกมภาษาอื่นที่ freq == 0 เด็ดขาด!)
    template_matched: Dict[str, Any] = {}
    tmpl_counts: Counter = Counter()
    dialogue_lines_low = [ln.lower() for ln in dialogue_lines]
    dic_keys_low = [(t_key, t_key.lower()) for t_key in template_dic if t_key]
    for line_low in dialogue_lines_low:
        for t_key, t_low in dic_keys_low:
            if t_low in line_low:
                tmpl_counts[t_key] += 1
    for t_key, cnt in tmpl_counts.items():
        if cnt > 0:
            entry = dict(template_dic[t_key])
            entry["frequency"] = cnt
            entry["source_origin"] = "template"
            template_matched[t_key] = entry

    word_counts: Counter = Counter()
    word_samples: Dict[str, List[str]] = defaultdict(list)
    quoted_counts: Counter = Counter()
    quoted_samples: Dict[str, List[str]] = defaultdict(list)

    for line in dialogue_lines:
        body = _CTRL_CODE_RE.sub(" ", line)
        body_no_star = _STAR_TAG_RE.sub(" ", body)

        # Quoted terms (CJK & Latin)
        for m in _QUOTED_CJK_RE.findall(body_no_star):
            q = (m[0] or m[1]).strip()
            if q and q.lower() not in known_entities_low and not re.search(r"[\.!\?]", q):
                quoted_counts[q] += 1
                if len(quoted_samples[q]) < 2:
                    quoted_samples[q].append(line[:150])
        for q_raw in _QUOTED_LATIN_RE.findall(body_no_star):
            q = q_raw.strip()
            w_cnt = len(q.split())
            if 1 <= w_cnt <= 3 and q.lower() not in known_entities_low and not re.search(r"[.!?,]", q):
                quoted_counts[q] += 1
                if len(quoted_samples[q]) < 2:
                    quoted_samples[q].append(line[:150])

        seen_in_line: Set[str] = set()
        for tok in _LATIN_WORD_RE.findall(body_no_star):
            wl = tok.lower()
            if wl in known_entities_low or re.search(r"(.)\1{2,}", wl):
                continue
            word_counts[wl] += 1
            if wl not in seen_in_line:
                seen_in_line.add(wl)
                if len(word_samples[wl]) < 2:
                    word_samples[wl].append(line[:150])

        for tok in _CJK_TERM_RE.findall(body_no_star):
            if tok.lower() in known_entities_low:
                continue
            word_counts[tok] += 1
            if tok not in seen_in_line:
                seen_in_line.add(tok)
                if len(word_samples[tok]) < 2:
                    word_samples[tok].append(line[:150])

    candidates: List[Dict[str, Any]] = []
    seen_terms_low: Set[str] = {k.lower() for k in template_matched}

    # เพิ่ม Quoted Phrases ที่ปรากฏ >= 2 ครั้งก่อน
    for q_term, cnt in quoted_counts.most_common(max_quoted):
        if cnt < 2 or q_term.lower() in seen_terms_low:
            continue
        seen_terms_low.add(q_term.lower())
        candidates.append({
            "term": q_term,
            "source_kind": "quoted_phrase",
            "frequency": cnt,
            "samples": quoted_samples[q_term][:2],
        })

    # เพิ่ม High-Frequency Content Words จาก Corpus (freq >= 8, เรียงจากความถี่สูงสุด)
    added_words = 0
    for w_term, cnt in word_counts.most_common(max_words * 2):
        if cnt < 8:
            break
        if w_term.lower() in seen_terms_low:
            continue
        seen_terms_low.add(w_term.lower())
        candidates.append({
            "term": w_term,
            "source_kind": "corpus_term",
            "frequency": cnt,
            "samples": word_samples[w_term][:1],
        })
        added_words += 1
        if added_words >= max_words:
            break

    return template_matched, candidates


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
}"""

    user_prompt = (
        f"Classify each of the {len(chunk)} harvested items as 'onomatopoeia' or 'stage_action' and produce contextual Thai rules "
        f"(preserving exact 1:1 *...* wrapper symmetry; skip non-SFX placeholders):\n\n"
        + json.dumps(chunk, ensure_ascii=False, indent=2)
        + "\n\nReturn ONLY the raw JSON object."
    )
    return system_prompt, user_prompt


def build_dic_llm_prompt(chunk: List[Dict[str, Any]]) -> Tuple[str, str]:
    system_prompt = """You are the ATF Lead Video Game Localization Lexicographer & Adult/Slang Terminology Curator.
Your mission is to inspect high-frequency words and phrases harvested from an ACTUAL game script and select ONLY high-value terms that belong in `dic_glossary.json` (Custom Dictionary, Adult Lexicon, Slang, Profanity, Recurring Fetish/Role Titles, Game Mechanics, and Idiomatic Localization Traps).

CRITICAL INVARIANTS:
1. STRICT SELECTIVITY — SKIP ALL ordinary everyday words (pronouns, auxiliary verbs, basic adjectives, common nouns like "really", "home", "night", "people", "thank", "work", "ready", "maybe", "today", "something", etc.).
2. SELECT ONLY terms that require consistent, bold, non-evasive Thai localization across the entire game:
   - Adult / Anatomy (explicit genitalia & erotic body terms -> raw natural Thai equivalents, NO clinical euphemisms!)
   - Adult / Action & Climax (sexual acts, oral, penetration, climax/orgasm verbs & nouns -> explicit natural Thai, NO evasive dodging!)
   - Adult / Role & Fetish Titles (e.g. Mistress, Goddess, Slave, Mommy, Daddy, Master, Pet when used as recurring relationship/fetish titles)
   - Slang / Profanity / Insults (vulgar curses, sharp slang, idiomatic insults that LLMs tend to over-sanitize)
   - Game Mechanic / Lore / Quoted Special Terms (recurring system/story terms unique to this game)
3. Zero Evasion & Natural Thai Register:
   - Provide the exact primary Thai term (`th`), contextual variations (`contexts`), and awkward/clinical/censored translations to forbid (`prohibited`).
   - Do NOT invent terms that are NOT in the input list.
4. Output ONLY a single raw JSON object with key "dictionary" (no markdown fences, no commentary):
{
  "dictionary": {
    "<EXACT_TERM_FROM_INPUT>": {
      "source": "<exact term from input>",
      "th": "<primary natural Thai translation>",
      "category": "Adult / Anatomy" | "Adult / Action" | "Adult / Climax" | "Adult / Role & Fetish" | "Slang / Profanity" | "Game Mechanic / Lore",
      "contexts": {
        "<context_key (คำอธิบายบริบทภาษาไทยสั้นๆ)>": "<natural Thai translation(s)>"
      },
      "prohibited": ["<clinical, awkward, literal, or over-sanitized translations to forbid>"],
      "notes": "<brief Thai localization guidance>"
    }
  }
}"""

    user_prompt = (
        f"Filter the {len(chunk)} actual-script terms below and return ONLY the high-value terms that belong in dic_glossary.json "
        f"(ignore all ordinary everyday words):\n\n"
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
    dic_batch_size: int = 120,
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

    dialogue_lines, corpus_source = load_dialogue_corpus(scenes_path, csv_path)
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
        existing_dic_doc = load_json_safe(output_dic_path) or {}
        pruned_stale_dic = 0
        for k, v in (existing_dic_doc.get("dictionary") or {}).items():
            if not isinstance(v, dict):
                continue
            if v.get("manual") or any(k.lower() in ln.lower() for ln in dialogue_lines):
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

    # 2. โหลด Checkpoint (รองรับการรีเซ็ตเฉพาะ SFX หรือเฉพาะ DIC เมื่อสั่ง --sfx-only --fresh / --dic-only --fresh)
    completed_batches: Set[str] = set()
    if os.path.exists(checkpoint_path):
        cp = load_json_safe(checkpoint_path) or {}
        if str(cp.get("version", "")) in ("7.0", "7.1"):
            prev_completed = set(cp.get("completed_batches", []))
            if not reset_sfx:
                completed_batches.update(b for b in prev_completed if b.startswith("SFX_"))
                final_sfx.update(cp.get("sfx_lexicon", {}))
            if not reset_dic:
                completed_batches.update(b for b in prev_completed if b.startswith("DIC_"))
                final_dic.update(cp.get("dictionary", {}))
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
            "version": "7.0",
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

    sfx_chunks = [sfx_pending_items[i : i + sfx_batch_size] for i in range(0, len(sfx_pending_items), sfx_batch_size)]
    dic_chunks = [dic_pending_items[i : i + dic_batch_size] for i in range(0, len(dic_pending_items), dic_batch_size)]

    sfx_lookup = {c["term"].lower(): c for c in sfx_candidates}
    dic_lookup = {c["term"].lower(): c for c in dic_candidates}

    need_bridge = any(f"SFX_{i+1:02d}" not in completed_batches for i in range(len(sfx_chunks))) or any(
        f"DIC_{i+1:02d}" not in completed_batches for i in range(len(dic_chunks))
    )
    if need_bridge:
        wait_for_bridge_ready(BRIDGE_URL)

    chat_state = {"turns": 0}

    # --- Stage 2A: SFX Contextual Calibration ---
    if sfx_chunks:
        print("\n" + "-" * 80)
        print(f"🔊 [STAGE 2A: SFX CALIBRATION] กำลังสังเคราะห์ sfx_glossary.json ({len(sfx_chunks)} batches / {len(sfx_pending_items)} candidates)")
        print("-" * 80)
        for idx, chunk in enumerate(sfx_chunks, start=1):
            b_id = f"SFX_{idx:02d}"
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
    if dic_chunks:
        print("\n" + "-" * 80)
        print(f"📚 [STAGE 2B: CUSTOM DICTIONARY] กำลังคัดกรอง dic_glossary.json ({len(dic_chunks)} batches / {len(dic_pending_items)} candidates)")
        print("-" * 80)
        for idx, chunk in enumerate(dic_chunks, start=1):
            b_id = f"DIC_{idx:02d}"
            if b_id in completed_batches:
                continue
            print(f"  [{idx}/{len(dic_chunks)}] 📚 กำลังคัดกรอง Dictionary Batch {b_id} ({len(chunk)} terms)...")
            res_map = process_llm_batch_no_skip(b_id, chunk, build_dic_llm_prompt, "dictionary", BRIDGE_URL, chat_state)
            added_here = 0
            for k, v in res_map.items():
                if not isinstance(v, dict) or not v.get("th"):
                    continue
                orig = dic_lookup.get(k.strip().lower())
                if not orig:
                    # ป้องกัน LLM แต่งคำที่ไม่ได้ปรากฏในชุดที่ส่งไป (Zero Hallucination)
                    continue
                canon_k = orig["term"]
                final_dic[canon_k] = {
                    "source_origin": "llm_new",
                    "source": canon_k,
                    "th": str(v.get("th", "")).strip(),
                    "category": str(v.get("category", "Slang / Special Term")).strip(),
                    "contexts": v.get("contexts", {}) if isinstance(v.get("contexts"), dict) else {},
                    "prohibited": v.get("prohibited", []) if isinstance(v.get("prohibited"), list) else [],
                    "notes": str(v.get("notes", "")).strip(),
                    "frequency": orig["frequency"],
                }
                added_here += 1
            completed_batches.add(b_id)
            save_outputs_and_checkpoint()
            print(f"      ✅ [DIC OK] คัดเลือกศัพท์เฉพาะ/สแลงได้ {added_here} คำ (สะสมทั้งหมด {len(final_dic)} คำ)")

    save_outputs_and_checkpoint()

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
