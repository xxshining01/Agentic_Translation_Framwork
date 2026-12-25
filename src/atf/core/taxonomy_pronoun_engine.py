#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ATF Taxonomy-Driven Pronoun & Ending Resolution Engine
======================================================
[RULE_ZERO_HARDCODE & RULE_UNIVERSAL_PARADIGM COMPLIANT]
อ่านและบังคับใช้กฎจากไฟล์ taxonomy.json ประจำโปรเจกต์ 100%:
1. โหลด pronoun_options (self, target, third_person, ending) เป็น Hard Whitelist
   คำใดที่ถูกลบออกจาก taxonomy.json จะไม่มีวันถูกสร้างลงใน Profile หรือ Pronoun Matrix เด็ดขาด
2. pronoun_space: แท็กสังเกตได้รายฉาก -> เวกเตอร์หลายมิติ -> คะแนนสรรพนามแต่ละคำจากพื้นที่ (regions) ของคำนั้น
3. ค่ามัธยฐานแยกบริบท + ตัวยึดหลักฐานที่นับได้ (evidence_cues) ทำให้ผลเหมือนเดิมเมื่อข้อมูลเดิม
"""

import json
import math
import os
import re
import statistics
import sys
from typing import Any, Dict, List, Optional, Sequence, Tuple

WORKSPACE_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../.."))
DEFAULT_TEMPLATE_TAXONOMY = os.path.join(WORKSPACE_ROOT, "templates", "taxonomy.template.json")


def _read_json(path: str) -> Optional[Dict[str, Any]]:
    try:
        with open(path, "r", encoding="utf-8-sig") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else None
    except (OSError, ValueError):
        return None


def load_project_taxonomy(manifest: Optional[Dict[str, Any]] = None, taxonomy_path: Optional[str] = None) -> Dict[str, Any]:
    """โหลด taxonomy.json ของโปรเจกต์ปัจจุบัน (ตาม manifest) ถ้าไม่มีใช้ template กลาง; คีย์ที่ไฟล์โปรเจกต์ยังไม่มีเติมจาก template
    (ไม่หยิบไฟล์ของเกมอื่นใน data/tlas ของ ATF อีกต่อไป เพราะทำให้กฎของเกมก่อนหน้ารั่วข้ามเกม)"""
    if manifest is None and taxonomy_path is None:
        try:
            from atf.core.manifest_loader import load_manifest
            manifest = load_manifest()
        except Exception:
            manifest = {}
    candidates: List[str] = []
    if taxonomy_path:
        candidates.append(taxonomy_path)
    if manifest:
        if manifest.get("output_taxonomy_json"):
            candidates.append(manifest["output_taxonomy_json"])
        if manifest.get("output_tlas_dir"):
            candidates.append(os.path.join(manifest["output_tlas_dir"], "taxonomy.json"))
    template = _read_json(DEFAULT_TEMPLATE_TAXONOMY) or {}
    for path in candidates:
        if path and os.path.exists(path):
            data = _read_json(path)
            if data is None:
                continue
            for k, v in template.items():
                data.setdefault(k, v)
            data["_loaded_from"] = os.path.abspath(path)
            return data
    if candidates:
        print(f"[taxonomy] ไม่พบ taxonomy ของโปรเจกต์ ({candidates[0]}) - ใช้ template กลาง; รัน 'python atf.py prepare-taxonomy' เพื่อสร้างไฟล์ของเกมนี้", file=sys.stderr)
    template["_loaded_from"] = os.path.abspath(DEFAULT_TEMPLATE_TAXONOMY) if template else ""
    return template


def _get_allowed_options(taxonomy: Dict[str, Any], slot: str) -> List[str]:
    opts = (taxonomy.get("pronoun_options") or {}).get(slot, [])
    return [str(x) for x in opts] if isinstance(opts, list) else []


# ---------------------------------------------------------------------------
# Pronoun Space (taxonomy.json["pronoun_space"]): แท็กสังเกตได้ -> เวกเตอร์ -> คะแนนสรรพนามแต่ละคำ
# ---------------------------------------------------------------------------
def _space(taxonomy: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    sp = (taxonomy or {}).get("pronoun_space")
    if not isinstance(sp, dict):
        sp = (_read_json(DEFAULT_TEMPLATE_TAXONOMY) or {}).get("pronoun_space") or {}
    return sp


def space_setting(taxonomy: Optional[Dict[str, Any]], key: str) -> Any:
    """ค่าใน pronoun_space; taxonomy ของโปรเจกต์ที่สร้างก่อนมีคีย์นี้ใช้ค่าจาก template"""
    sp = _space(taxonomy)
    return sp[key] if key in sp else _space(_read_json(DEFAULT_TEMPLATE_TAXONOMY) or {}).get(key)


def observation_to_vector(obs: Dict[str, Any], taxonomy: Optional[Dict[str, Any]] = None) -> Dict[str, float]:
    """{'politeness': 'POL_BLUNT', ...} -> {'politeness': -1.0, ...}; แท็กที่ไม่รู้จักถูกข้าม (ไม่เดา)"""
    out: Dict[str, float] = {}
    for dim, levels in (_space(taxonomy).get("dimensions") or {}).items():
        tag = str(obs.get(dim) or "").strip().upper()
        if tag in levels:
            out[dim] = float(levels[tag])
    return out


def legacy_vector(formality_level: Any, tags: Sequence[str], taxonomy: Optional[Dict[str, Any]] = None) -> Dict[str, float]:
    """แปลงข้อมูลรุ่นเก่า (formality 1-5 + AFF_/INT_/DYN_/ROLE_) เป็นเวกเตอร์ผ่าน legacy_tag_vectors (เฉลี่ยรายมิติ)"""
    table = _space(taxonomy).get("legacy_tag_vectors") or {}
    sums: Dict[str, List[float]] = {}
    keys = [f"FORMALITY_{int(formality_level)}"] if str(formality_level or "").strip().isdigit() else []
    for key in keys + [str(t) for t in tags if t]:
        for dim, val in (table.get(key) or {}).items():
            sums.setdefault(dim, []).append(float(val))
    return {d: sum(v) / len(v) for d, v in sums.items()}


def _gate_factor(spec: Dict[str, Any], demo: Dict[str, str]) -> float:
    factor = 1.0
    for key, allowed in (spec.get("gate") or {}).items():
        val = str(demo.get(key) or "UNKNOWN").upper()
        if val not in [str(a).upper() for a in allowed]:
            factor *= 0.3 if val == "UNKNOWN" else 0.0  # ไม่รู้ค่า = ไม่ตัดทิ้งแต่ลดน้ำหนัก
    for key, mults in (spec.get("prefer") or {}).items():
        factor *= float((mults or {}).get(str(demo.get(key) or "").upper(), 1.0))
    return factor


def _region_score(regions: Sequence[Dict[str, Any]], vec: Dict[str, float]) -> float:
    best = 0.0
    for reg in regions or []:
        center, width = reg.get("c") or {}, reg.get("w") or {}
        d2 = sum(((vec[d] - float(c)) / float(width.get(d, 1.0))) ** 2 for d, c in center.items() if d in vec)
        best = max(best, float(reg.get("weight", 1.0)) * math.exp(-0.5 * d2))
    return best


def rank_words(slot: str, vec: Dict[str, float], demo: Dict[str, str], taxonomy: Optional[Dict[str, Any]] = None) -> List[Tuple[str, float]]:
    """คะแนนของทุกคำใน slot (self/target/third_person) เรียงมาก->น้อย เฉพาะคำที่ pronoun_options อนุญาต"""
    tax = taxonomy or {}
    allowed = _get_allowed_options(tax, slot)
    demo = dict(demo, setting=str(tax.get("setting") or "modern"))
    scored = []
    for word, spec in ((_space(tax).get("prototypes") or {}).get(slot) or {}).items():
        if allowed and word not in allowed:
            continue
        score = _region_score(spec.get("regions"), vec) * _gate_factor(spec, demo)
        if score > 0:
            scored.append((word, round(score, 4)))
    return sorted(scored, key=lambda x: (-x[1], x[0]))


def pick_options(ranked: Sequence[Tuple[str, float]], taxonomy: Optional[Dict[str, Any]] = None) -> List[str]:
    sp = _space(taxonomy)
    if not ranked:
        return []
    top = ranked[0][1]
    ratio = float(sp.get("option_ratio", 0.6))
    return [w for w, sc in ranked if sc >= top * ratio][: int(sp.get("max_options", 3))]


def resolve_from_vector(vec: Dict[str, float], demo: Dict[str, str], taxonomy: Optional[Dict[str, Any]] = None,
                        is_self: bool = False) -> Dict[str, Any]:
    """เวกเตอร์ของคู่ -> speech_style (คำหลัก + ตัวเลือก) ; ใช้ร่วมกันทั้งโปรไฟล์ กฎ demographic และ audit"""
    tax = taxonomy if isinstance(taxonomy, dict) else load_project_taxonomy()
    sp = _space(tax)
    out: Dict[str, Any] = {}
    slots = ("self",) if is_self else ("self", "target", "third_person")
    for slot in slots:
        opts = pick_options(rank_words(slot, vec, demo, tax), tax)
        if not opts:
            allowed = _get_allowed_options(tax, slot)
            opts = allowed[:1]  # taxonomy ที่ไม่มีต้นแบบของคำที่อนุญาตเลย: ใช้คำแรกที่อนุญาต
        if slot == "target" and str(demo.get("target_number", "")).upper() == "PLURAL" and sp.get("plural_prefix"):
            opts = [w if w.startswith(sp["plural_prefix"]) else sp["plural_prefix"] + w for w in opts]
        key = "third_person" if slot == "third_person" else slot
        out[f"{key}_pronoun"] = opts[0] if opts else ""
        out[f"{key}_options"] = opts
    end_rank = sorted(
        ((reg, _region_score(spec.get("regions"), vec)) for reg, spec in (sp.get("ending") or {}).items()),
        key=lambda x: (-x[1], x[0]),
    )
    polite = bool(end_rank) and end_rank[0][0] == "POLITE" and not is_self
    gender = str(demo.get("speaker_gender") or "").upper()
    allowed_end = _get_allowed_options(tax, "ending")
    word = str((_ending_registers(tax).get("polite_by_gender") or {}).get(gender, "")) if polite else ""
    if allowed_end and word not in allowed_end:
        word = ""
    out["ending_particle"] = word
    lvl = max(1, min(5, int(math.floor(vec.get("politeness", 0.0) + 3.5))))
    out["formality_level"] = max(lvl, 3) if polite else min(lvl, 2)
    out["derivation_rule"] = "PRONOUN_SPACE"
    out["vector"] = {d: round(v, 2) for d, v in sorted(vec.items())}
    return out


def resolve_pronouns_from_taxonomy(
    speaker_gender: str,
    speaker_age: str,
    target_gender: str,
    target_age: str,
    target_number: str,
    roles: List[str],
    intimacy: str,
    formality_level: int,
    power_dynamic: str = "DYN_EQUAL",
    affinity: str = "AFF_NEUTRAL",
    taxonomy: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """อินเทอร์เฟซรุ่นเก่า (ระดับภาษา + แท็กความสัมพันธ์) -> แปลงเป็นเวกเตอร์แล้วใช้ pronoun space ตัวเดียวกัน"""
    tax = taxonomy if isinstance(taxonomy, dict) else load_project_taxonomy()
    vec = legacy_vector(formality_level, [affinity, intimacy, power_dynamic] + list(roles or []), tax)
    demo = {"speaker_gender": speaker_gender, "speaker_age": speaker_age, "target_gender": target_gender,
            "target_age": target_age, "target_number": target_number}
    return resolve_from_vector(vec, demo, tax, is_self="ROLE_SELF" in (roles or []))


def apply_evidence_bounds(vec: Dict[str, float], lines: Sequence[str], taxonomy: Optional[Dict[str, Any]] = None) -> Tuple[Dict[str, float], List[str]]:
    """บีบเวกเตอร์ด้วยสัญญาณที่นับได้จากบทพูดจริงของคู่นั้น (evidence_cues) -> (เวกเตอร์ใหม่, รายการ pattern ที่ใช้)"""
    out, used = dict(vec), []
    if not lines:
        return out, used
    for lang, cues in (_space(taxonomy).get("evidence_cues") or {}).items():
        if not isinstance(cues, list):
            continue
        for cue in cues:
            rx = re.compile(cue["pattern"])
            ratio = sum(1 for ln in lines if rx.search(ln)) / len(lines)
            if ratio < float(cue.get("min_ratio", 0.1)):
                continue
            used.append(f"{lang}:{cue['pattern'][:24]}")
            for dim, b in (cue.get("bounds") or {}).items():
                cur = out.get(dim, 0.0)
                if "max" in b:
                    cur = min(cur, float(b["max"]))
                if "min" in b:
                    cur = max(cur, float(b["min"]))
                out[dim] = cur
    return out, used


MIN_SWITCH_SCENES = 2  # distinct scenes a context needs before its own words count
SELF_SWITCH_MIN_SHIFT = 1.5  # politeness steps (BLUNT -1 .. POLITE +1 is 2) before a context may change the self word


def aggregate_observations(observations: Sequence[Dict[str, Any]], taxonomy: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
    """รวมข้อสังเกตรายฉากของคู่หนึ่ง แยกตามบริบท: ค่ามัธยฐานรายมิติ + ความมั่นใจ (สัดส่วนที่อยู่ห่างมัธยฐาน <= 0.5)
    คืนรายการโหมดเรียงจากพบบ่อยสุด (โหมดแรก = โหมดหลักของคู่)"""
    by_ctx: Dict[str, List[Dict[str, float]]] = {}
    scenes: Dict[str, set] = {}
    for ob in observations:
        vec = {d: float(v) for d, v in (ob.get("vector") or {}).items()}
        if vec:
            ctx = str(ob.get("context") or "CTX_UNSPECIFIED")
            by_ctx.setdefault(ctx, []).append(vec)
            # parts of one long scene (..._Part01/_Part02) are one piece of evidence
            scenes.setdefault(ctx, set()).add(re.sub(r"_Part\d+$", "", str(ob.get("scene") or id(ob)).split("..")[0]))
    modes = []
    for ctx, vecs in by_ctx.items():
        med, conf = {}, {}
        for dim in sorted({d for v in vecs for d in v}):
            vals = [v[dim] for v in vecs if dim in v]
            med[dim] = statistics.median(vals)
            conf[dim] = round(sum(1 for x in vals if abs(x - med[dim]) <= 0.5) / len(vals), 2)
        modes.append({"context": ctx, "count": len(vecs), "scenes": len(scenes[ctx]), "vector": med, "confidence": conf})
    return sorted(modes, key=lambda m: (-m["count"], m["context"]))


def resolve_pair_from_observations(observations: Sequence[Dict[str, Any]], demo: Dict[str, str], lines: Sequence[str] = (),
                                   taxonomy: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """โหมดหลักให้คำหลัก + ตัวเลือก; คำหลักของโหมดอื่น (เช่น ตอนขัดแย้ง/ตอนอยู่สองต่อสอง) ต่อท้ายเป็นตัวเลือก"""
    tax = taxonomy if isinstance(taxonomy, dict) else load_project_taxonomy()
    modes = aggregate_observations(observations, tax)
    if not modes:
        return {}
    cap = int(_space(tax).get("max_options", 3))
    # สัญญาณจากบทพูดนับรวมทุกบรรทัดของคู่ = ระดับภาษาที่ใช้เป็นหลัก: ใช้บีบเฉพาะโหมดหลัก
    # (ถ้าบีบทุกโหมด โหมดส่วนน้อย เช่น ฉากขัดแย้ง จะถูกดึงกลับเป็นสุภาพและคำของมันหายไปจากตัวเลือก)
    bounded = [apply_evidence_bounds(m["vector"], lines, tax) for m in modes]
    moved = [sum(abs(b[0][d] - m["vector"][d]) for d in b[0]) for m, b in zip(modes, bounded)]
    # โหมดหลัก = ข้อสังเกตมากสุด; เสมอกันให้โหมดที่ตรงกับบทพูดจริงมากกว่า (ถูกบีบน้อยกว่า)
    order = sorted(range(len(modes)), key=lambda i: (-modes[i]["count"], moved[i], i))
    modes = [modes[i] for i in order]
    modes[0]["vector"], modes[0]["evidence_cues"] = bounded[order[0]]
    for m in modes[1:]:
        m["evidence_cues"] = []
    styles = [resolve_from_vector(m["vector"], demo, tax) for m in modes]
    # A speaker's word for themself is part of their voice toward this listener: a public/private nuance must not
    # flip it (ฉัน -> ผม); only a real register shift (e.g. a fight turning vulgar) may.
    main_pol = modes[0]["vector"].get("politeness", 0.0)
    main_att = modes[0]["vector"].get("attitude", 0.0)
    close_warm = modes[0]["vector"].get("closeness", 0.0) >= 1 and main_att > 0  # friends, partners, family
    for m, st in zip(modes[1:], styles[1:]):
        pol = m["vector"].get("politeness", 0.0)
        # one mis-read scene must not change words; close warm pairs (friends, partners) keep their words in a quarrel;
        # strangers/acquaintances, cold pairs, or speakers rough by default may drop to ruder words
        rougher = pol < main_pol
        if m.get("scenes", 1) < MIN_SWITCH_SCENES or (rougher and close_warm and main_pol > -1):
            st["self_pronoun"], st["target_pronoun"] = styles[0]["self_pronoun"], styles[0]["target_pronoun"]
        elif abs(pol - main_pol) < SELF_SWITCH_MIN_SHIFT:
            st["self_pronoun"] = styles[0]["self_pronoun"]
    main = dict(styles[0])
    for key in ("self", "target", "third_person"):
        words = [main[f"{key}_pronoun"]] + [st[f"{key}_pronoun"] for st in styles[1:]] + main[f"{key}_options"]
        main[f"{key}_options"] = list(dict.fromkeys(w for w in words if w))[:cap]
    main["modes"] = [
        {"context": m["context"], "count": m["count"], "vector": {d: round(v, 2) for d, v in m["vector"].items()},
         "confidence": m["confidence"], "self": st["self_pronoun"], "target": st["target_pronoun"],
         "polite": bool(st["ending_particle"]) or st["formality_level"] >= 3, "evidence_cues": m["evidence_cues"]}
        for m, st in zip(modes, styles)
    ]
    return main


def sanitize_slash_options_against_taxonomy(expr: str, allowed: Sequence[str], fallback: str = "") -> str:
    """
    กรองค่าแบบคั่นด้วย ' / ' (ใช้ใน global_pronoun_matrix.json) ให้เหลือเฉพาะคำที่อนุญาตใน taxonomy.json
    """
    if not allowed:
        return expr
    allowed_set = set(allowed)
    raw = str(expr or "").strip()
    if not raw:
        return "" if "" in allowed_set else fallback

    parts = [p.strip() for p in raw.split("/") if p.strip()]
    kept = []
    for p in parts:
        # อนุญาตตรงตัว หรือกรณีพหูพจน์ "พวก<คำที่อนุญาต>" เช่น พวกเธอ/พวกคุณ/พวกแก
        if p in allowed_set or (p.startswith("พวก") and p[3:] in allowed_set):
            if p not in kept:
                kept.append(p)

    if kept:
        return " / ".join(kept)
    if "" in allowed_set and fallback == "":
        return ""
    return fallback if fallback in allowed_set else (allowed[0] if allowed else "")


def sanitize_speech_style_with_taxonomy(speech_style: Dict[str, Any], taxonomy: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """ทำความสะอาด speech_style ให้ทุกช่องสอดคล้องกับ taxonomy.json['pronoun_options'] 100%"""
    tax = taxonomy if isinstance(taxonomy, dict) else load_project_taxonomy()
    allowed_self = _get_allowed_options(tax, "self")
    allowed_target = _get_allowed_options(tax, "target")
    allowed_ending = _get_allowed_options(tax, "ending")

    out = dict(speech_style or {})
    if "self_pronoun" in out and allowed_self:
        out["self_pronoun"] = sanitize_slash_options_against_taxonomy(out["self_pronoun"], allowed_self, fallback="ฉัน")
    if "target_pronoun" in out and allowed_target:
        out["target_pronoun"] = sanitize_slash_options_against_taxonomy(out["target_pronoun"], allowed_target, fallback="คุณ")
    if "ending_particle" in out and allowed_ending:
        out["ending_particle"] = sanitize_slash_options_against_taxonomy(out["ending_particle"], allowed_ending, fallback="")
    for key, allowed in (("self_options", allowed_self), ("target_options", allowed_target), ("third_person_options", _get_allowed_options(tax, "third_person"))):
        if isinstance(out.get(key), list) and allowed:
            plural = str(_space(tax).get("plural_prefix") or "")
            out[key] = [w for w in out[key] if w in allowed or (plural and w.startswith(plural) and w[len(plural):] in allowed)]
    return out


def _ending_registers(taxonomy: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    reg = (taxonomy or {}).get("ending_registers")
    if not isinstance(reg, dict):
        reg = (_read_json(DEFAULT_TEMPLATE_TAXONOMY) or {}).get("ending_registers") or {}
    return reg


def format_pronoun_options(value: Any, options: Any = None) -> str:
    """'ผม' หรือ ['ผม','ฉัน'] -> 'ผม/ฉัน' (คำแรก = ค่าหลักของคู่, คำถัดไป = ใช้เมื่อสถานการณ์ในบรรทัดเปลี่ยนระดับภาษา)"""
    words: List[str] = []
    for src in (options if isinstance(options, list) else [], [value]):
        for w in src:
            for part in str(w or "").split("/"):
                part = part.strip()
                if part and part.lower() != "none" and part not in words:
                    words.append(part)
    return "/".join(words)


def format_ending_register(ending: str, gender: str = "", formality_level: Optional[int] = None,
                           is_self: bool = False, taxonomy: Optional[Dict[str, Any]] = None) -> str:
    """กฎคำลงท้ายแบบ 'ระดับ' ไม่ใช่คำตายตัว: ล็อกแค่ว่าใช้หางเสียงสุภาพหรือไม่ ส่วนคำลงท้ายเชิงอารมณ์ให้ผู้แปลเลือกเอง"""
    if is_self:
        return "ท้าย=ไม่ใช้หางเสียงสุภาพ (ความคิด/พูดกับตัวเอง)"
    reg = _ending_registers(taxonomy)
    polite = set(reg.get("polite") or [])
    words = [w.strip() for w in str(ending or "").split("/") if w.strip()]
    polite_words = [w for w in words if w in polite]
    tone_words = [w for w in words if w not in polite]
    if polite_words:
        return f"ท้าย=สุภาพ ({'/'.join(polite_words)} เมื่อเป็นจังหวะที่ควรมี ไม่ต้องทุกประโยค)"
    if tone_words:
        return f"ท้าย=ไม่ใช้หางเสียงสุภาพ (โทน {'/'.join(tone_words)})"
    if formality_level is not None and formality_level >= 3:
        g = (gender or "").upper()
        by_g = reg.get("polite_by_gender") or {}
        word = by_g.get("FEMALE") if ("FEMALE" in g or "หญิง" in gender) else by_g.get("MALE") if ("MALE" in g or "ชาย" in gender) else "/".join(by_g.values())
        return f"ท้าย=สุภาพ ({word} เมื่อเป็นจังหวะที่ควรมี ไม่ต้องทุกประโยค)"
    return "ท้าย=ไม่ใช้หางเสียงสุภาพ"


def format_relationship_criteria(taxonomy: Dict[str, Any]) -> Tuple[str, str]:
    """สร้างคำอธิบายแท็กความสัมพันธ์ + สคีมาจาก taxonomy.json['pronoun_space'] (แท็กในพรอมต์ตรงกับที่ engine อ่านเสมอ)"""
    sp = taxonomy.get("pronoun_space") or {}
    dims = sp.get("dimensions") or {}
    crit = sp.get("criteria") or {}
    ctxs = sp.get("contexts") or {}
    lines = [f"   - {dim}: {crit.get(dim, '')} -> pick one of {' | '.join(levels)}" for dim, levels in dims.items()]
    lines.append("   - context: " + "; ".join(f"{k}={v}" for k, v in ctxs.items()))
    schema = ",\n".join(f'          "{dim}": "{" | ".join(levels)}"' for dim, levels in dims.items())
    schema = f'          "context": "{" | ".join(ctxs)}",\n' + schema
    return "\n".join(lines), schema


# รายการแท็กที่ prompt ของ Triad และ prepare-profiles ใช้ร่วมกัน (ฝั่งรวมผลอ่านด้วยคำนำหน้า PER_/ROLE_)
PERSONALITY_TAGS = ["PER_SOC_CASUAL", "PER_SOC_POLITE", "PER_SOC_RUDE", "PER_VIBE_CHEERFUL", "PER_VIBE_SERIOUS", "PER_SOC_PLAYFUL"]
RELATION_ROLES = ["ROLE_FAM_SPOUSE", "ROLE_FAM_PARENT", "ROLE_FAM_CHILD", "ROLE_SOC_FRIEND", "ROLE_SOC_ACQUAINTANCE",
                  "ROLE_SOC_PEER", "ROLE_EDU_TEACHER", "ROLE_SOC_CLIENT", "ROLE_SOC_NEIGHBOR", "ROLE_CON_ENEMY",
                  "ROLE_CON_RIVAL", "ROLE_AUTH_MASTER", "ROLE_AUTH_SERVANT"]


def cast_observations_to_scene_data(cast: Any) -> Dict[str, Any]:
    """แปลง "cast" แบบย่อจาก Triad ให้อยู่ในรูปเดียวกับผล prepare-profiles รายฉาก ({"characters": {...}})"""
    chars: Dict[str, Any] = {}
    for c in cast if isinstance(cast, list) else []:
        if not isinstance(c, dict) or not str(c.get("name") or "").strip():
            continue
        rels = []
        for r in c.get("relations") or []:
            if isinstance(r, dict) and str(r.get("to") or "").strip():
                rels.append(dict(r, target_name=str(r["to"]).strip()))
        chars[str(c["name"]).strip()] = {
            "identity": {k: c.get(k, "") for k in ("gender", "age", "number", "social_role")},
            "personality_tags": [p for p in c.get("personality") or [] if isinstance(p, str)],
            "relationships": rels,
        }
    return {"characters": chars}


def pronouns_used(text: str, words: Sequence[str]) -> List[str]:
    """สรรพนามจาก words ที่ปรากฏในคำแปล ตามลำดับที่พบ (ตัดคำก่อน: กัน แก้ว/ขอบคุณ/นายก ถูกนับเป็น แก/คุณ/นาย)"""
    if not text or not words:
        return []
    try:
        from pythainlp.tokenize import word_tokenize
        tokens = word_tokenize(text, engine="newmm", keep_whitespace=False)
    except ImportError:  # shortcut: ไม่มี pythainlp ไม่จำสรรพนามรายฉาก (ไม่เดา จากการค้นหาสตริงย่อย)
        return []
    wanted = set(words)
    return list(dict.fromkeys(tok for tok in tokens if tok in wanted))

