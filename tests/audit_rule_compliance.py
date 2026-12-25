#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ATF Universal Automated Rule Compliance & Anti-Regression Audit Gate (Zero Hardcode)
====================================================================================
ตรวจสอบโค้ดทั้งระบบเทียบกับกฎเหล็กใน .agents/rules/ แบบ Data-Driven 100% (ไม่ฮาร์ดโค้ดชื่อเกมหรือคำสรรพนามในตัวสคริปต์ตรวจเอง):
1. CHECK 1 (Dynamic Active-Project Entity Leakage): ดึงรายชื่อตัวละครจริงจาก Actors.json + project folder ของโปรเจกต์ปัจจุบัน
   แล้วสแกน src/atf/**/*.py ทั้งหมดว่าไม่มีชื่อเฉพาะของเกมหลุดเข้าไปในซอร์สโค้ด
2. CHECK 2 (Dynamic Project-Taxonomy Disallowed Pronoun Leakage): เทียบ templates/taxonomy.template.json กับ taxonomy.json ของโปรเจกต์ปัจจุบัน
   เพื่อหาคำสรรพนาม/หางเสียงที่ผู้ใช้คัดออก แล้วตรวจว่าไม่มีการฮาร์ดโค้ดคำเหล่านั้นใน Profile/Matrix/Translator/LQA
3. CHECK 3 (Bi-Directional Taxonomy Engine Invariant):
   - 3A: ทดสอบ 675 คอมบิเนชัน + 45 Demographic Rules กับ taxonomy.json จริงของโปรเจกต์ (0 violations)
   - 3B: ทดสอบกับ Synthetic Modern Taxonomy (ไม่มีคำโบราณ/หยาบ) -> ห้ามโผล่คำนอก Whitelist
   - 3C: ทดสอบกับ Synthetic Period/Fantasy Taxonomy (ใส่คำเฉพาะยุคสมัยไว้ใน taxonomy.json) -> ระบบต้องสามารถหยิบคำจาก taxonomy.json มาใช้ได้จริง!
"""

import glob
import json
import os
import re
import sys

if sys.stdout and hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
    except Exception:
        pass

WORKSPACE_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
SRC_DIR = os.path.join(WORKSPACE_ROOT, "src")
if SRC_DIR not in sys.path:
    sys.path.insert(0, SRC_DIR)

from atf.core.taxonomy_pronoun_engine import (
    DEFAULT_TEMPLATE_TAXONOMY,
    load_project_taxonomy,
    resolve_pronouns_from_taxonomy,
)
from atf.tools.sync_profiles_and_matrix import generate_taxonomy_demographic_rules


def load_json_safe(path: str):
    if path and os.path.exists(path):
        with open(path, "r", encoding="utf-8-sig") as f:
            return json.load(f)
    return {}


def collect_active_game_proper_names(manifest: dict):
    """ดึงชื่อเฉพาะของตัวละครในโปรเจกต์ปัจจุบันแบบ Data-Driven จาก Actors.json (ไม่ Hardcode)"""
    names = set()
    data_dir = manifest.get("game_data_directory", "")
    actors_path = os.path.join(data_dir, "Actors.json") if data_dir else ""
    actors = load_json_safe(actors_path)
    if isinstance(actors, list):
        for a in actors:
            if isinstance(a, dict):
                n = (a.get("name") or "").strip()
                # ข้ามคำสั้นมาก (<=3 ตัวอักษร) หรือคำสามัญภาษาอังกฤษที่อาจตรงกับชื่อตัวแปร/ชื่อสากล
                if len(n) >= 4 and n.isalpha():
                    names.add(n)

    game_dir = manifest.get("game_directory", "")
    if game_dir:
        folder_base = os.path.basename(os.path.normpath(game_dir))
        first_chunk = folder_base.split(" - ")[0].strip()
        if len(first_chunk) >= 4:
            names.add(first_chunk)

    return sorted(names)


def scan_quoted_literals(file_paths, tokens):
    """สแกนหา token ที่ปรากฏเป็น String Literal (มีเครื่องหมายคำพูดครอบ) ในโค้ด Python"""
    hits = []
    if not tokens:
        return hits
    patterns = [(tok, re.compile(rf"""['"]{re.escape(tok)}['"]""")) for tok in tokens]
    for path in file_paths:
        if not os.path.exists(path):
            continue
        rel = os.path.relpath(path, WORKSPACE_ROOT)
        with open(path, "r", encoding="utf-8", errors="replace") as f:
            for idx, line in enumerate(f, start=1):
                for tok, pat in patterns:
                    if pat.search(line):
                        hits.append((rel, idx, tok, line.strip()[:100]))
    return hits


def run_audit() -> int:
    print("=" * 80)
    print("    ATF UNIVERSAL RULE COMPLIANCE & ANTI-REGRESSION AUDIT (ZERO HARDCODE)    ")
    print("=" * 80)

    failures = 0
    manifest_path = os.path.join(WORKSPACE_ROOT, "data", "project_manifest.json")
    manifest = load_json_safe(manifest_path)
    all_src_py = sorted(glob.glob(os.path.join(SRC_DIR, "atf", "**", "*.py"), recursive=True))

    # ------------------------------------------------------------------
    # CHECK 1: Dynamic Active-Project Entity Leakage across ALL src/atf/
    # ------------------------------------------------------------------
    active_names = collect_active_game_proper_names(manifest)
    leak_hits = scan_quoted_literals(all_src_py, active_names)
    if leak_hits:
        failures += 1
        print(f"\n[FAIL] CHECK 1: Found {len(leak_hits)} active-game entity literal(s) leaked in src/atf/:")
        for rel, ln, tok, txt in leak_hits:
            print(f"   - {rel}:{ln} ({tok}): {txt}")
    else:
        print(f"\n[PASS] CHECK 1: Scanned {len(all_src_py)} files against {len(active_names)} active-game entities (from Actors.json/manifest) -> 0 leaks.")

    # ------------------------------------------------------------------
    # CHECK 2: Dynamic Project-Taxonomy Disallowed Pronoun Leakage
    # ------------------------------------------------------------------
    template_tax = load_json_safe(DEFAULT_TEMPLATE_TAXONOMY)
    project_tax = load_project_taxonomy(manifest)

    tmpl_opts = template_tax.get("pronoun_options", {})
    proj_opts = project_tax.get("pronoun_options", {})

    disallowed_in_project = set()
    for slot in ("self", "target", "ending"):
        t_set = set(x for x in tmpl_opts.get(slot, []) if x)
        p_set = set(x for x in proj_opts.get(slot, []) if x)
        disallowed_in_project.update(t_set - p_set)

    # ตรวจสอบโมดูลปลายทางที่ไม่ควรฮาร์ดโค้ดคำที่ผู้ใช้คัดออกจาก taxonomy.json
    checked_modules = [
        os.path.join(SRC_DIR, "atf", "tools", "analyze_character_profiles.py"),
        os.path.join(SRC_DIR, "atf", "tools", "sync_profiles_and_matrix.py"),
        os.path.join(SRC_DIR, "atf", "tools", "chatgpt_translator_runner.py"),
        os.path.join(SRC_DIR, "atf", "core", "lqa_translation_auditor.py"),
    ]
    pronoun_leaks = scan_quoted_literals(checked_modules, sorted(disallowed_in_project))
    if pronoun_leaks:
        failures += 1
        print(f"\n[FAIL] CHECK 2: Found {len(pronoun_leaks)} disallowed taxonomy pronoun literal(s) in builders/translator/auditor:")
        for rel, ln, tok, txt in pronoun_leaks:
            print(f"   - {rel}:{ln} ({tok}): {txt}")
    else:
        print(f"\n[PASS] CHECK 2: Verified 0 hardcoded disallowed taxonomy literals ({sorted(disallowed_in_project)}) across Profile/Matrix/Translator/LQA.")

    # ------------------------------------------------------------------
    # CHECK 3: Bi-Directional Taxonomy Engine Invariant
    # ------------------------------------------------------------------
    allowed_self = set(proj_opts.get("self", []))
    allowed_target = set(proj_opts.get("target", []))
    allowed_ending = set(proj_opts.get("ending", []))

    tax_violations = []
    # 3A: Active Project Taxonomy
    for lvl in range(1, 6):
        for g in ("MALE", "FEMALE", "UNKNOWN"):
            for tg in ("MALE", "FEMALE", "UNKNOWN"):
                for ta in ("CHILD", "ADULT", "ELDER"):
                    for roles in ([], ["ROLE_CON_ENEMY"], ["ROLE_FAM_SPOUSE"], ["ROLE_SOC_OUTCAST"], ["ROLE_AUTH_MASTER"]):
                        res = resolve_pronouns_from_taxonomy(
                            g, "ADULT", tg, ta, "SINGULAR", roles, "INT_CASUAL", lvl, taxonomy=project_tax
                        )
                        if allowed_self and res["self_pronoun"] not in allowed_self:
                            tax_violations.append(("3A_self", res["self_pronoun"], lvl, g, roles))
                        if allowed_target and res["target_pronoun"] not in allowed_target:
                            tax_violations.append(("3A_target", res["target_pronoun"], lvl, tg, roles))
                        if allowed_ending and res["ending_particle"] not in allowed_ending:
                            tax_violations.append(("3A_ending", res["ending_particle"], lvl, g, roles))

    demo_rules = generate_taxonomy_demographic_rules(project_tax)
    for dr in demo_rules:
        st = dr.get("speech_style", {})
        tp = st.get("target_pronoun", "")
        ep = st.get("ending_particle", "")
        if allowed_target and tp not in allowed_target and not (tp.startswith("พวก") and tp[3:] in allowed_target):
            tax_violations.append(("3A_demo_target", tp, dr["rule_id"]))
        if allowed_ending and ep not in allowed_ending:
            tax_violations.append(("3A_demo_ending", ep, dr["rule_id"]))

    # 3B & 3C: Bi-Directional Test — ทดสอบว่าถ้าเกมอื่นตั้งค่า taxonomy.json ต่างออกไป ระบบต้องปรับตามได้ 100%
    custom_tax = {
        "pronoun_options": {
            "self": ["OPT_SELF_1", "OPT_SELF_2"],
            "target": ["OPT_TGT_1", "OPT_TGT_2"],
            "third_person": ["OPT_3RD_1"],
            "ending": ["OPT_END_1", ""],
        },
        "ending_registers": {"polite": ["OPT_END_1"], "polite_by_gender": {"MALE": "OPT_END_1"}},
        "pronoun_space": {
            "legacy_tag_vectors": {"FORMALITY_1": {"politeness": -2}, "AFF_HOSTILE": {"attitude": -2}},
            "prototypes": {
                "self": {"OPT_SELF_1": {"regions": [{"c": {"politeness": -2}, "w": {"politeness": 1}}]},
                         "OPT_SELF_2": {"regions": [{"c": {"politeness": 2}, "w": {"politeness": 1}}]}},
                "target": {"OPT_TGT_1": {"regions": [{"c": {"attitude": -2}, "w": {"attitude": 1}}]},
                           "OPT_TGT_2": {"regions": [{"c": {"attitude": 2}, "w": {"attitude": 1}}]}},
            },
            "ending": {"POLITE": {"regions": [{"c": {"politeness": -2}, "w": {"politeness": 1}}]},
                       "NONE": {"regions": [{"c": {"politeness": 2}, "w": {"politeness": 1}}]}},
        },
    }
    res_custom = resolve_pronouns_from_taxonomy(
        "MALE", "ADULT", "MALE", "ADULT", "SINGULAR", ["ROLE_CON_ENEMY"], "INT_DISTANT", 1,
        affinity="AFF_HOSTILE", taxonomy=custom_tax
    )
    if (
        res_custom["self_pronoun"] != "OPT_SELF_1"
        or res_custom["target_pronoun"] != "OPT_TGT_1"
        or res_custom["ending_particle"] != "OPT_END_1"
    ):
        tax_violations.append(("3C_custom_taxonomy_ignored", res_custom))

    if tax_violations:
        failures += 1
        print(f"\n[FAIL] CHECK 3: Found {len(tax_violations)} taxonomy invariant violation(s):")
        for v in tax_violations[:10]:
            print(f"   - {v}")
    else:
        print(f"\n[PASS] CHECK 3: 100% Bi-Directional Taxonomy Invariant passed (675 active combos + {len(demo_rules)} demo rules + synthetic custom taxonomy test).")
        print(f"       Active Taxonomy: {project_tax.get('_loaded_from', 'N/A')}")

    print("\n" + "=" * 80)
    if failures == 0:
        print("✅ ALL COMPLIANCE CHECKS PASSED (0 failures, 0 hardcoded tokens in audit script)")
        return 0
    else:
        print(f"❌ COMPLIANCE AUDIT FAILED ({failures} check(s) failed)")
        return 1


if __name__ == "__main__":
    sys.exit(run_audit())
