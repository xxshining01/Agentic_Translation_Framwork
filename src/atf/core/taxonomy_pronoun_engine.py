#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ATF Taxonomy-Driven Pronoun & Ending Resolution Engine
======================================================
[RULE_ZERO_HARDCODE & RULE_UNIVERSAL_PARADIGM COMPLIANT]
อ่านและบังคับใช้กฎจากไฟล์ taxonomy.json ประจำโปรเจกต์ 100%:
1. โหลด pronoun_options (self, target, third_person, ending) เป็น Hard Whitelist
   คำใดที่ถูกลบออกจาก taxonomy.json จะไม่มีวันถูกสร้างลงใน Profile หรือ Pronoun Matrix เด็ดขาด
2. ประเมิน pronoun_mapping_rules จาก taxonomy.json ตามลำดับ priority_score (เฉพาะ Static Rules)
3. ใช้ formality_levels ใน taxonomy.json (หากมี) ประกอบกับแกนประชากรศาสตร์ (Gender, Age, Number, Role, Formality)
"""

import json
import os
from typing import Any, Dict, List, Optional, Sequence

WORKSPACE_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../.."))
DEFAULT_TEMPLATE_TAXONOMY = os.path.join(WORKSPACE_ROOT, "templates", "taxonomy.template.json")


def load_project_taxonomy(manifest: Optional[Dict[str, Any]] = None, taxonomy_path: Optional[str] = None) -> Dict[str, Any]:
    """โหลดไฟล์ taxonomy.json ประจำโปรเจกต์จาก manifest (fallback ไป template)"""
    candidates: List[str] = []
    if taxonomy_path:
        candidates.append(taxonomy_path)
    if manifest:
        if manifest.get("output_taxonomy_json"):
            candidates.append(manifest["output_taxonomy_json"])
        if manifest.get("output_tlas_dir"):
            candidates.append(os.path.join(manifest["output_tlas_dir"], "taxonomy.json"))
        if manifest.get("legacy_taxonomy_json"):
            candidates.append(manifest["legacy_taxonomy_json"])
    candidates.append(os.path.join(WORKSPACE_ROOT, "data", "tlas", "taxonomy.json"))
    candidates.append(DEFAULT_TEMPLATE_TAXONOMY)

    for path in candidates:
        if path and os.path.exists(path):
            try:
                with open(path, "r", encoding="utf-8-sig") as f:
                    data = json.load(f)
                if isinstance(data, dict):
                    if not data.get("pronoun_options") and os.path.abspath(path) != os.path.abspath(DEFAULT_TEMPLATE_TAXONOMY) and os.path.exists(DEFAULT_TEMPLATE_TAXONOMY):
                        try:
                            with open(DEFAULT_TEMPLATE_TAXONOMY, "r", encoding="utf-8-sig") as tf:
                                tmpl = json.load(tf)
                            for k in ("pronoun_options", "formality_levels", "pronoun_mapping_rules"):
                                if k not in data and k in tmpl:
                                    data[k] = tmpl[k]
                        except Exception:
                            pass
                    data["_loaded_from"] = os.path.abspath(path)
                    return data
            except Exception:
                continue
    return {"_loaded_from": "", "pronoun_options": {}, "pronoun_mapping_rules": []}


def _get_allowed_options(taxonomy: Dict[str, Any], slot: str) -> List[str]:
    opts = taxonomy.get("pronoun_options", {})
    raw = opts.get(slot)
    if isinstance(raw, list):
        return [str(x) for x in raw]
    return []


def _pick_from_allowed(preferred: Sequence[str], allowed: Sequence[str], default_if_empty: str = "") -> str:
    """
    เลือกคำแรกใน preferred ที่ได้รับอนุญาตใน allowed (taxonomy.json["pronoun_options"])
    รับประกัน 100% ว่าจะไม่คืนค่าคำที่ผู้ใช้ลบออกจาก taxonomy.json เด็ดขาด
    """
    if not allowed:
        for cand in preferred:
            if cand is not None:
                return cand
        return default_if_empty

    allowed_set = set(allowed)
    for cand in preferred:
        if cand in allowed_set:
            return cand

    if "" in allowed_set and default_if_empty == "":
        return ""
    return allowed[0]


def _pick_first_valid_slash_option(raw_expr: str, allowed: Sequence[str]) -> Optional[str]:
    """แยกค่าแบบ 'ข้าน้อย/กระหม่อม' แล้วเลือกตัวแรกที่อยู่ใน allowed ของ taxonomy.json"""
    if raw_expr is None:
        return None
    parts = [p.strip() for p in str(raw_expr).split("/")]
    if not allowed:
        return parts[0] if parts else ""
    allowed_set = set(allowed)
    for p in parts:
        if p in allowed_set:
            return p
    return None


def _match_static_mapping_rule(
    taxonomy: Dict[str, Any],
    roles: List[str],
    affinity: str,
    intimacy: str,
    power_dynamic: str,
) -> Optional[Dict[str, Any]]:
    """จับคู่กฎ Static ใน taxonomy.json['pronoun_mapping_rules'] เรียงตาม priority_score สูงสุด"""
    rules = taxonomy.get("pronoun_mapping_rules", [])
    if not isinstance(rules, list) or not rules:
        return None

    role_set = set(roles or [])
    sorted_rules = sorted(rules, key=lambda r: r.get("priority_score", 0), reverse=True)

    for rule in sorted_rules:
        if not isinstance(rule, dict):
            continue
        cond = rule.get("conditions", {})
        if not isinstance(cond, dict) or not cond:
            continue
        # ข้าม Dynamic Override Rules (ที่ต้องรอ emotion/tone รายประโยคตอนแปล)
        if cond.get("dynamic_tags"):
            continue

        matched = True
        rel_cond = cond.get("relation", {})
        if isinstance(rel_cond, dict):
            req_roles = rel_cond.get("roles")
            if req_roles and not (role_set & set(req_roles)):
                matched = False
            req_aff = rel_cond.get("affinity")
            if matched and req_aff and affinity != req_aff:
                matched = False
            req_int = rel_cond.get("intimacy")
            if matched and req_int and intimacy != req_int:
                matched = False
            req_dyn = rel_cond.get("power_dynamic")
            if matched and req_dyn and power_dynamic != req_dyn:
                matched = False

        spk_cond = cond.get("speaker_base", {})
        if matched and isinstance(spk_cond, dict):
            req_spk_dyn = spk_cond.get("power_dynamic")
            if req_spk_dyn and power_dynamic != req_spk_dyn:
                matched = False

        if matched:
            return rule

    return None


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
    """
    คำนวณ self_pronoun, target_pronoun, third_person_pronoun, ending_particle
    โดยยึด taxonomy.json['pronoun_options'], ['pronoun_mapping_rules'], และ ['formality_levels'] เป็นแหล่งความจริง 100%
    """
    tax = taxonomy if isinstance(taxonomy, dict) else load_project_taxonomy()
    allowed_self = _get_allowed_options(tax, "self")
    allowed_target = _get_allowed_options(tax, "target")
    allowed_third = _get_allowed_options(tax, "third_person")
    allowed_ending = _get_allowed_options(tax, "ending")

    lvl = max(1, min(5, int(formality_level or 3)))
    f_cfg = (tax.get("formality_levels") or {}).get(str(lvl), {})
    f_self = [x for x in f_cfg.get("typical_self", []) if not allowed_self or x in allowed_self]
    f_target = [x for x in f_cfg.get("typical_target", []) if not allowed_target or x in allowed_target]
    f_third = [x for x in f_cfg.get("typical_third", []) if not allowed_third or x in allowed_third]
    f_ending = [x for x in f_cfg.get("ending_particles", []) if not allowed_ending or x in allowed_ending]

    roles = roles or []
    is_plural = target_number == "PLURAL"
    is_elder = target_age == "ELDER"
    is_child = target_age == "CHILD"
    is_female = target_gender == "FEMALE"
    is_male = target_gender == "MALE"
    is_enemy = any(r in ("ROLE_CON_ENEMY", "ROLE_CON_RIVAL") for r in roles) or affinity in ("AFF_HOSTILE", "AFF_DISLIKE")
    is_spouse = any(r in ("ROLE_FAM_SPOUSE", "ROLE_ROM_OFFICIAL", "ROLE_ROM_ILLICIT") for r in roles)

    # 1. ประเมิน Static Rule จาก taxonomy.json["pronoun_mapping_rules"] ก่อน
    matched_rule = _match_static_mapping_rule(tax, roles, affinity, intimacy, power_dynamic)
    rule_id = matched_rule.get("rule_id") if matched_rule else None
    rule_pronouns = (matched_rule or {}).get("pronouns", {})

    # 2. THIRD PERSON PRONOUN
    if is_plural:
        third_pref = ["พวกเขา", "พวกเธอ", "เขา"]
    elif lvl == 1 and is_enemy:
        third_pref = ["มัน", "เขา"]
    elif (is_elder and lvl >= 3) or lvl >= 5 or (power_dynamic == "DYN_SUBMISSIVE" and lvl >= 4):
        third_pref = ["ท่าน", "เขา"]
    elif is_female:
        third_pref = ["เธอ", "หล่อน", "เขา"]
    elif is_male:
        third_pref = ["เขา", "ท่าน"]
    else:
        third_pref = ["เขา", "เธอ"]
    third_p = _pick_from_allowed(third_pref + f_third, allowed_third, default_if_empty="เขา")

    # 3. TARGET PRONOUN (ต้องอยู่ใน taxonomy.json["pronoun_options"]["target"] เสมอ)
    rule_target = _pick_first_valid_slash_option(rule_pronouns.get("target"), allowed_target) if rule_pronouns.get("target") is not None else None
    if rule_target:
        target_p = rule_target
    else:
        if is_plural:
            target_pref = ["พวกเธอ", "พวกคุณ", "เธอ", "คุณ"] if (lvl <= 2 or is_child) else ["พวกคุณ", "คุณ", "ท่าน"]
        elif lvl == 1:
            if is_enemy:
                target_pref = f_target + ["แก", "มึง", "นาย", "เธอ"]
            else:
                target_pref = (["เธอ", "แก", "นาย"] if is_female else ["นาย", "แก", "เธอ"]) + f_target
        elif is_spouse:
            target_pref = ["เธอ", "ตัวเอง", "คุณ"] if speaker_gender == "MALE" else ["คุณ", "เธอ", "ตัวเอง"]
        elif lvl == 2:
            target_pref = (["เธอ", "หนู", "คุณ"] if (is_female or is_child) else ["นาย", "เธอ", "คุณ"]) + f_target
        elif lvl in (3, 4):
            if (is_elder and lvl >= 4) or (power_dynamic == "DYN_SUBMISSIVE" and lvl >= 4):
                target_pref = ["ท่าน", "คุณ"] + f_target
            elif is_child:
                target_pref = ["หนู", "เธอ", "คุณ"] + f_target
            else:
                target_pref = ["คุณ", "ท่าน", "เธอ"] + f_target
        else:  # Level 5
            target_pref = f_target + ["ท่าน", "นายท่าน", "ฝ่าบาท", "คุณ"]
        target_p = _pick_from_allowed(target_pref, allowed_target, default_if_empty="คุณ")

    # 4. SELF PRONOUN (ต้องอยู่ใน taxonomy.json["pronoun_options"]["self"] เสมอ)
    rule_self = _pick_first_valid_slash_option(rule_pronouns.get("self"), allowed_self) if rule_pronouns.get("self") is not None else None
    if rule_self:
        self_p = rule_self
    else:
        if lvl == 1:
            if speaker_gender == "MALE":
                self_pref = (f_self + ["กู", "ฉัน", "ผม"]) if is_enemy else (["ฉัน", "ผม", "เรา"] + f_self)
            else:
                self_pref = ["ฉัน", "เรา", "กู"] + f_self
        elif speaker_age == "CHILD":
            self_pref = (["หนู", "ฉัน"] if speaker_gender == "FEMALE" else ["ผม", "หนู", "ฉัน"]) + f_self
        elif is_spouse:
            self_pref = (["ผม", "ฉัน", "เรา"] if speaker_gender == "MALE" else ["ฉัน", "เรา", "หนู"]) + f_self
        elif lvl in (2, 3, 4):
            self_pref = (["ผม", "ฉัน", "เรา"] if speaker_gender == "MALE" else ["ฉัน", "ดิฉัน", "เรา"]) + f_self
        else:  # Level 5
            self_pref = (f_self + ["กระผม", "ข้าพเจ้า", "ข้าน้อย", "ผม"]) if speaker_gender == "MALE" else (["ดิฉัน", "ข้าน้อย", "ฉัน"] + f_self)
        self_p = _pick_from_allowed(self_pref, allowed_self, default_if_empty="ฉัน")

    # 5. ENDING PARTICLE (ต้องอยู่ใน taxonomy.json["pronoun_options"]["ending"] เสมอ)
    # [RULE_ZERO_HARDCODE]: หาก speaker_gender == UNKNOWN ห้ามยัดเยียดหางเสียงเพศ ("ครับ"/"ค่ะ"/"จ้ะ") ให้ใช้ "" เท่านั้น
    rule_ending = _pick_first_valid_slash_option(rule_pronouns.get("ending"), allowed_ending) if rule_pronouns.get("ending") is not None else None
    if rule_ending is not None:
        ending_p = rule_ending
    elif speaker_gender not in ("MALE", "FEMALE"):
        ending_p = _pick_from_allowed([""], allowed_ending, default_if_empty="")
    else:
        if lvl == 1:
            ending_pref = (f_ending + [""]) if (speaker_gender == "MALE" and is_enemy) else ([""] + f_ending)
        elif lvl == 2:
            if is_spouse:
                ending_pref = ["", "ครับ"] if speaker_gender == "MALE" else ["ค่ะ", "จ้ะ", ""]
            elif speaker_gender == "MALE":
                ending_pref = ["", "ฮะ", "ครับ"] if speaker_age != "CHILD" else ["ฮะ", "ครับ", ""]
            else:
                ending_pref = ["จ้ะ", "", "ค่ะ"]
            ending_pref = ending_pref + f_ending
        elif lvl in (3, 4):
            ending_pref = (["ครับ", ""] if speaker_gender == "MALE" else ["ค่ะ", ""]) + f_ending
        else:  # Level 5
            ending_pref = (["ขอรับ", "พ่ะย่ะค่ะ", "ครับ", ""] if speaker_gender == "MALE" else ["เจ้าค่ะ", "เพคะ", "ค่ะ", ""]) + f_ending
        ending_p = _pick_from_allowed(ending_pref, allowed_ending, default_if_empty="")

    result = {
        "self_pronoun": self_p,
        "target_pronoun": target_p,
        "third_person_pronoun": third_p,
        "ending_particle": ending_p,
        "formality_level": lvl,
    }
    if rule_id:
        result["derivation_rule"] = rule_id
    return result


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
    return out
