#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ATF Identity-Driven Demographic Matrix & Profile Cleaner (v6.0 - 100% Taxonomy-Driven)
======================================================================================
1. นำ target_pronoun และ third_person_pronoun ออกจาก base_speech_style ในทุก Profile
2. ตรวจสอบและระบุ identity.number (SINGULAR / PLURAL)
3. กำหนด demographic_persona สำหรับการจับคู่กลุ่มประชากร
4. สกัด Specific Pairwise Rules จาก relationships ของโปรไฟล์ทุกตัว
5. สร้าง Demographic Matrix (Speaker Persona x Listener Demographic) จาก taxonomy.json 100% (Zero Hardcode)
6. อัปเดต global_pronoun_matrix.json
"""

import os
import sys
import json
import glob

if sys.stdout and hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
    except Exception:
        pass

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
SRC_DIR = os.path.join(BASE_DIR, "src")
if SRC_DIR not in sys.path:
    sys.path.insert(0, SRC_DIR)

from atf.core.manifest_loader import get_manifest_path
from atf.core.taxonomy_pronoun_engine import (
    load_project_taxonomy,
    resolve_pronouns_from_taxonomy,
    sanitize_speech_style_with_taxonomy,
)

MANIFEST_PATH = get_manifest_path(BASE_DIR)


from atf.core.manifest_loader import load_manifest


_manifest = load_manifest()
tlas_dir = _manifest.get("output_tlas_dir") or os.path.join(BASE_DIR, "data", "tlas")
PROFILES_DIR = _manifest.get("output_profiles_dir") or os.path.join(tlas_dir, "profiles")
MATRIX_FILE = _manifest.get("output_pronoun_matrix_json") or os.path.join(tlas_dir, "global_pronoun_matrix.json")
from atf.core import pronoun_locks  # noqa: E402
PRONOUN_LOCKS = pronoun_locks.load(tlas_dir)
TAXONOMY_DATA = load_project_taxonomy(_manifest)


def infer_demographic_persona(pdata):
    """วิเคราะห์ Persona Category จาก Dominant Personality Tag (#1), Speech Habits และ Identity (Age)"""
    ident = pdata.get("identity", {})
    age = ident.get("age", "").upper()

    bs = pdata.get("base_state", {})
    per_tags = [x.get("tag", "") for x in bs.get("personality", []) if isinstance(x, dict)]
    hab_tags = [x.get("tag", "") for x in bs.get("speech_habit", []) if isinstance(x, dict)]
    primary_tag = per_tags[0] if per_tags else ""
    all_tags = set(per_tags + hab_tags)

    # 1. ตรวจ Dominant Rough / Vulgar ก่อน Age เพื่อไม่ให้ตัวละครสูงอายุที่หยาบคายถูกปัดเป็น ELDER_AFFECTIONATE
    if primary_tag in ("PER_SOC_VULGAR", "PER_SOC_RUDE", "PER_SOC_ARROGANT", "PER_SOC_PEEPING") or any(
        t in all_tags for t in ("PER_SOC_VULGAR", "PER_SOC_ARROGANT", "PER_SOC_PEEPING", "SPR_SLANG", "SPR_BLUNT")
    ):
        return "THUG_VULGAR"

    if any(t in all_tags for t in ("PER_SOC_CHARMING", "PER_MIND_MANIPULATIVE", "SPR_SMOOTH_TALK")):
        return "CHARMING_MANIPULATIVE"

    if age == "CHILD":
        return "CHILD_POLITE"
    if age == "ELDER":
        return "ELDER_AFFECTIONATE"

    if primary_tag in ("PER_SOC_POLITE", "PER_VIBE_SERIOUS"):
        return "CALM_POLITE"

    if primary_tag in ("PER_SOC_CASUAL", "PER_VIBE_CHEERFUL", "PER_SOC_PLAYFUL"):
        return "CASUAL_FRIENDLY"

    return "CALM_POLITE"


def generate_taxonomy_demographic_rules(taxonomy_data):
    """
    สังเคราะห์ Demographic Rules ทั้งหมดแบบไดนามิกจาก taxonomy.json 100%
    ปราศจากการฮาร์ดโค้ดคำสรรพนาม/หางเสียง หรือชื่อตัวละครเฉพาะเกมในซอร์สโค้ด
    """
    persona_specs = [
        ("THUG_VULGAR", "THUG", "MALE", "ADULT", 1, ["ROLE_CON_ENEMY"], "AFF_HOSTILE", "DYN_DOMINANT"),
        ("CASUAL_FRIENDLY", "CASUAL", "UNKNOWN", "ADULT", 2, [], "AFF_FOND", "DYN_EQUAL"),
        ("CALM_POLITE", "POLITE", "UNKNOWN", "ADULT", 3, [], "AFF_NEUTRAL", "DYN_EQUAL"),
        ("CHARMING_MANIPULATIVE", "CHARMING", "MALE", "ADULT", 2, [], "AFF_INTRIGUED", "DYN_DOMINANT"),
        ("ELDER_AFFECTIONATE", "ELDER", "UNKNOWN", "ELDER", 2, [], "AFF_FOND", "DYN_EQUAL"),
        ("CHILD_POLITE", "CHILD", "UNKNOWN", "CHILD", 3, [], "AFF_NEUTRAL", "DYN_SUBMISSIVE"),
    ]

    listener_specs = [
        ("TO_GROUP", {"number": "PLURAL"}, "UNKNOWN", "ADULT", "PLURAL"),
        ("TO_MALE_CHILD", {"gender": "MALE", "age": "CHILD", "number": "SINGULAR"}, "MALE", "CHILD", "SINGULAR"),
        ("TO_FEMALE_CHILD", {"gender": "FEMALE", "age": "CHILD", "number": "SINGULAR"}, "FEMALE", "CHILD", "SINGULAR"),
        ("TO_FEMALE_TEEN", {"gender": "FEMALE", "age": "TEEN", "number": "SINGULAR"}, "FEMALE", "TEEN", "SINGULAR"),
        ("TO_FEMALE_ADULT", {"gender": "FEMALE", "age": "ADULT", "number": "SINGULAR"}, "FEMALE", "ADULT", "SINGULAR"),
        ("TO_MALE_ADULT", {"gender": "MALE", "age": "ADULT", "number": "SINGULAR"}, "MALE", "ADULT", "SINGULAR"),
        ("TO_MALE_TEEN", {"gender": "MALE", "age": "TEEN", "number": "SINGULAR"}, "MALE", "TEEN", "SINGULAR"),
        ("TO_MALE_ELDER", {"gender": "MALE", "age": "ELDER", "number": "SINGULAR"}, "MALE", "ELDER", "SINGULAR"),
        ("TO_FEMALE_ELDER", {"gender": "FEMALE", "age": "ELDER", "number": "SINGULAR"}, "FEMALE", "ELDER", "SINGULAR"),
    ]

    demographic_rules = []
    for persona, short_code, spk_gender, spk_age, f_lvl, roles, affinity, power_dyn in persona_specs:
        for l_suffix, l_match, t_gender, t_age, t_num in listener_specs:
            # กรณีเด็กคุยกับผู้ใหญ่ให้ยกระดับความสุภาพ
            eff_lvl = f_lvl
            if persona == "CHILD_POLITE" and t_age in ("ADULT", "ELDER"):
                eff_lvl = 4
            resolved = resolve_pronouns_from_taxonomy(
                speaker_gender=spk_gender,
                speaker_age=spk_age,
                target_gender=t_gender,
                target_age=t_age,
                target_number=t_num,
                roles=roles,
                intimacy="INT_DISTANT" if eff_lvl >= 3 else "INT_CASUAL",
                formality_level=eff_lvl,
                power_dynamic=power_dyn,
                affinity=affinity,
                taxonomy=taxonomy_data,
            )
            demographic_rules.append({
                "type": "DEMOGRAPHIC_RULE",
                "rule_id": f"DEMO_{short_code}_{l_suffix}",
                "speaker_persona": persona,
                "listener_match": l_match,
                "speech_style": {
                    "target_pronoun": resolved["target_pronoun"],
                    "target_options": resolved["target_options"],
                    "third_person_pronoun": resolved["third_person_pronoun"],
                    "ending_particle": resolved["ending_particle"],
                    "formality_level": resolved["formality_level"],
                },
            })

    return demographic_rules


def align_mode_self(modes, style) -> None:
    """A context mode may only use a self word the pair allows (a lock or the main voice pins it to one)."""
    allowed = style.get("self_options") or [style.get("self_pronoun")]
    for m in modes or []:
        if isinstance(m, dict) and m.get("self") and m["self"] not in allowed:
            m["self"] = style.get("self_pronoun")


def clean_profiles_and_enrich():
    """
    1. นำ target_pronoun และ third_person_pronoun ออกจาก base_speech_style และกรองตาม taxonomy.json
    2. เติม identity.number และ demographic_persona
    """
    print(f"[*] Loaded Project Taxonomy: {TAXONOMY_DATA.get('_loaded_from', 'N/A')}")
    print("[*] Processing and sanitizing character profiles on disk...")
    profile_files = glob.glob(os.path.join(glob.escape(PROFILES_DIR), "*.json"))
    if not profile_files:
        print("[*] No profiles found in profiles directory. Synthesizing clean profiles from whitelist...")
        try:
            from atf.tools.analyze_character_profiles import main as analyze_profiles_main
            analyze_profiles_main()
            profile_files = glob.glob(os.path.join(glob.escape(PROFILES_DIR), "*.json"))
        except Exception as e:
            print(f"[!] Warning: Could not auto-synthesize profiles: {e}")

    cleaned_count = 0
    all_profiles = {}

    for pfile in profile_files:
        try:
            with open(pfile, "r", encoding="utf-8") as f:
                data = json.load(f)

            char_name = data.get("name") or os.path.splitext(os.path.basename(pfile))[0]
            base_style = data.get("base_speech_style", {})

            if "target_pronoun" in base_style:
                del base_style["target_pronoun"]
            if "third_person_pronoun" in base_style:
                del base_style["third_person_pronoun"]
            data["base_speech_style"], _ = pronoun_locks.apply(
                PRONOUN_LOCKS, char_name, "", sanitize_speech_style_with_taxonomy(base_style, TAXONOMY_DATA))

            bs_rels = data.get("base_state", {}).get("relationships", [])
            for rel in bs_rels:
                if isinstance(rel, dict) and isinstance(rel.get("speech_style"), dict):
                    rel["speech_style"] = sanitize_speech_style_with_taxonomy(rel["speech_style"], TAXONOMY_DATA)
                    if rel.get("target_name") == "Self":
                        rel["speech_style"].pop("target_pronoun", None)
                        rel["speech_style"].pop("third_person_pronoun", None)
                    rel["speech_style"], rel["pronoun_locked"] = pronoun_locks.apply(
                        PRONOUN_LOCKS, char_name, str(rel.get("target_name") or ""), rel["speech_style"])
                    align_mode_self(rel.get("evidence_modes"), rel["speech_style"])

            ident = data.setdefault("identity", {})
            if "2人" in char_name or "PAIR" in data.get("character_id", ""):
                ident["number"] = "PLURAL"
            else:
                ident.setdefault("number", "SINGULAR")

            persona = infer_demographic_persona(data)
            data["demographic_persona"] = persona

            all_profiles[char_name] = data

            with open(pfile, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)

            cleaned_count += 1
            print(f"  [✔] Profile updated: {char_name:15} | Persona: {persona:20} | Number: {ident.get('number')}")
        except Exception as e:
            print(f"  [❌] Error processing {pfile}: {e}")

    print(f"[✔] Successfully sanitized and calibrated {cleaned_count} profile files.\n")
    return all_profiles


def build_unified_matrix(all_profiles):
    """
    สร้าง Unified Pronoun Matrix (v6.0 - 100% Taxonomy-Driven):
    1. Specific Pairwise Rules จาก relationships ในโปรไฟล์ทุกตัว (Sanitized ด้วย taxonomy.json)
    2. Identity Demographic Rules สังเคราะห์จาก taxonomy.json 100%
    """
    print("[*] Synthesizing Unified Pronoun Matrix (Specific Pairs + Taxonomy Demographic Rules)...")

    specific_rules = []
    seen_pairs = set()

    for speaker_name, pdata in all_profiles.items():
        base_state = pdata.get("base_state", {})
        relationships = base_state.get("relationships", [])
        if not relationships:
            relationships = pdata.get("relationships", [])

        for rel in relationships:
            target_name = rel.get("target_name") or rel.get("target_character")
            if not target_name:
                continue

            pair_key = (speaker_name, target_name)
            if pair_key in seen_pairs:
                continue
            seen_pairs.add(pair_key)

            speech_style = sanitize_speech_style_with_taxonomy(
                rel.get("speech_style") or rel.get("specific_speech") or {},
                TAXONOMY_DATA,
            )
            speech_style, locked = pronoun_locks.apply(PRONOUN_LOCKS, speaker_name, target_name, speech_style)
            rule_speech = {
                "self_pronoun": speech_style.get("self_pronoun", ""),
                "self_options": speech_style.get("self_options", []),
                "ending_particle": speech_style.get("ending_particle", ""),
                "formality_level": speech_style.get("formality_level", 3),
                "derivation_rule": speech_style.get("derivation_rule", "RULE_PAIRWISE_OVERRIDE"),
            }
            if target_name != "Self":
                rule_speech["target_pronoun"] = speech_style.get("target_pronoun", "")
                rule_speech["target_options"] = speech_style.get("target_options", [])
                rule_speech["third_person_pronoun"] = speech_style.get("third_person_pronoun", "")
                rule_speech["third_person_options"] = speech_style.get("third_person_options", [])
                # คู่ที่ล็อกตามแพตช์ก่อน: ไม่ส่ง modes ไม่งั้นขั้นแปลสลับไปคำอื่นตามบริบทฉาก
                modes = [] if locked else [{k: m.get(k) for k in ("context", "count", "vector", "self", "target", "polite")} for m in rel.get("evidence_modes") or []]
                align_mode_self(modes, speech_style)
                if modes:
                    rule_speech["modes"] = modes  # ขั้นแปลใช้เลือกคำเดียวต่อฉากตามบริบท
                if rel.get("address_terms"):
                    rule_speech["address_terms"] = rel["address_terms"]
            specific_rules.append({
                "type": "SPECIFIC_PAIR",
                "speaker": speaker_name,
                "listener": target_name,
                "roles": rel.get("roles", []),
                "affinity": rel.get("affinity", "AFF_NEUTRAL"),
                "intimacy": rel.get("intimacy", "INT_DISTANT"),
                "power_dynamic": rel.get("power_dynamic", "DYN_EQUAL"),
                "speech_style": rule_speech,
            })

    # คู่ที่แพตช์ก่อนมีแต่ profile รอบนี้ไม่มี: ใส่กฎจากล็อกให้ ไม่งั้นตกไปใช้กฎตามเพศ/อายุซึ่งอาจได้คำต่างจากเดิม
    locked_only = 0
    for speaker_name, targets in PRONOUN_LOCKS.items():
        if speaker_name not in all_profiles:
            continue
        for target_name, _words in targets.items():
            if (speaker_name, target_name) in seen_pairs:
                continue
            speech, _ = pronoun_locks.apply(PRONOUN_LOCKS, speaker_name, target_name, {"ending_particle": "", "formality_level": 3})
            specific_rules.append({"type": "SPECIFIC_PAIR", "speaker": speaker_name, "listener": target_name, "roles": [],
                                   "affinity": "AFF_NEUTRAL", "intimacy": "INT_DISTANT", "power_dynamic": "DYN_EQUAL", "speech_style": speech})
            seen_pairs.add((speaker_name, target_name))
            locked_only += 1
    if PRONOUN_LOCKS:
        n_locked = sum(1 for r in specific_rules if r["speech_style"].get("derivation_rule") == "PREVIOUS_PATCH_LOCK")
        print(f"🔒 [Pronoun Lock] ใช้สรรพนามตามแพตช์ก่อน {n_locked} คู่ (เพิ่มคู่ที่ profile รอบนี้ไม่มี {locked_only} คู่)")

    demographic_rules = generate_taxonomy_demographic_rules(TAXONOMY_DATA)

    unified_matrix = {
        "_metadata": {
            "version": "6.0",
            "description": "Unified TLAS Pronoun Matrix (100% Taxonomy-Driven Specific Pairs + Demographic Rules)",
            "taxonomy_source": TAXONOMY_DATA.get("_loaded_from", ""),
            "specific_pair_rules_count": len(specific_rules),
            "demographic_rules_count": len(demographic_rules),
        },
        "specific_pair_rules": specific_rules,
        "demographic_rules": demographic_rules,
    }

    os.makedirs(os.path.dirname(MATRIX_FILE), exist_ok=True)
    with open(MATRIX_FILE, "w", encoding="utf-8") as mf:
        json.dump(unified_matrix, mf, ensure_ascii=False, indent=2)

    print(f"[✔] Successfully generated Unified Matrix (v6.0 - Taxonomy Driven):")
    print(f"    - Specific Pairwise Rules : {len(specific_rules)}")
    print(f"    - Demographic Matching    : {len(demographic_rules)}")
    print(f"    - Saved to: {MATRIX_FILE}")


def sync_profile_genders_to_glossary(all_profiles):
    """ซิงค์เพศ (Gender) และชื่อแปลไทยจาก Character Profiles กลับเข้า tlas_glossary.json อัตโนมัติ"""
    glossary_path = _manifest.get("output_glossary_json") or os.path.join(tlas_dir, "tlas_glossary.json")
    if not os.path.exists(glossary_path):
        return
    try:
        with open(glossary_path, "r", encoding="utf-8") as f:
            gdata = json.load(f)
        chars = gdata.get("Characters", {})
        updated = 0
        for name, pdata in all_profiles.items():
            if name in chars:
                p_gender = pdata.get("identity", {}).get("gender")
                if p_gender and p_gender != "UNKNOWN":
                    chars[name]["gender"] = p_gender
                    updated += 1
                p_th = pdata.get("th_name")
                if p_th and (not chars[name].get("th") or chars[name].get("th").strip() == ""):
                    chars[name]["th"] = p_th
        if updated > 0:
            with open(glossary_path, "w", encoding="utf-8") as f:
                json.dump(gdata, f, ensure_ascii=False, indent=2)
            print(f"[✔] Synced verified gender & identity for {updated} characters back to: {glossary_path}\n")
    except Exception as e:
        print(f"[!] Warning syncing glossary genders: {e}")


if __name__ == "__main__":
    profiles = clean_profiles_and_enrich()
    sync_profile_genders_to_glossary(profiles)
    build_unified_matrix(profiles)
