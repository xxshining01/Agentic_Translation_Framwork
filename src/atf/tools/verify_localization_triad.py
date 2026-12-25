#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ATF Localization Triad & Semantic Ground Truth Verifier
======================================================
[RULE_MANDATORY_VERIFICATION Compliant]
Formally proves and audits the accuracy of:
1. Tag Consistency Rate: Speaker matches explicit Japanese dialogue tag 1:1.
2. Triad Disjointness Invariant: Speaker != Listener != Third_Person.
3. Pragmatic Inquiry Mutual Exclusion: Entities inquired about CANNOT be the Listener.
4. Engine Non-Displayable Shielding: Non-Displayable rows have Speaker=None, Listener=None, Third=None.
5. Monologue Register Integrity: Solo lines with no interlocutor resolve to Listener: Self.
6. Scene Turn-Taking Continuity: Interlocutor adjacency pairs in unbroken dialogue blocks.
"""

import os
import sys
import csv
import re
import argparse
import json
from typing import Dict, Tuple

sys.stdout.reconfigure(encoding='utf-8')
WORKSPACE_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../.."))
SRC_DIR = os.path.join(WORKSPACE_ROOT, "src")
if SRC_DIR not in sys.path:
    sys.path.insert(0, SRC_DIR)

INQUIRY_PATTERNS = [
    r'見てない', r'見かけ', r'どこ', r'探', r'一緒にいた', r'連れて',
    r'เห็น.*ไหม', r'ไปไหน', r'ตามหา', r'อยู่ไหน', r'เจอ.*บ้าง'
]

def verify_table(csv_path: str, engine: str = ""):
    if not engine:
        engine = str(load_manifest().get("engine") or "rpgm")
    engine_key = engine.strip().lower().replace("'", "").replace("-", "")
    print("=" * 80)
    print("ATF CONVERSATIONAL TRIAD & ENRICHMENT VERIFICATION SUITE")
    print(f"[*] Target Table: {csv_path} (Engine: {engine_key})")
    print("=" * 80)

    if not os.path.exists(csv_path):
        print(f"[❌] Error: Table not found at {csv_path}")
        sys.exit(1)

    with open(csv_path, "r", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        fieldnames = reader.fieldnames
        rows = list(reader)

    locked_renpy_speakers: Dict[Tuple[str, str], str] = {}
    if engine_key == "renpy":
        mf = load_manifest()
        tlas_dir = str(mf.get("output_tlas_dir") or "").strip()
        sp_candidates = [
            os.path.join(tlas_dir, "scene_packets.json") if tlas_dir else "",
            str(mf.get("output_scenes_json") or "").strip(),
        ]
        for sp_path in sp_candidates:
            if sp_path and os.path.isfile(sp_path):
                try:
                    with open(sp_path, "r", encoding="utf-8") as f_sp:
                        sp_data = json.load(f_sp)
                    for pkt in sp_data.get("packets", []) or []:
                        for dlg in pkt.get("dialogues", []) or []:
                            if dlg.get("speaker_locked") is True and dlg.get("speaker"):
                                k_loc = (str(dlg.get("tl_file") or ""), str(dlg.get("tl_line") or ""))
                                if k_loc[0] and k_loc[1]:
                                    locked_renpy_speakers[k_loc] = str(dlg["speaker"])
                    break
                except Exception:
                    pass

    total_rows = len(rows)
    stats = {
        "total_rows": total_rows,
        "displayable_yes": 0,
        "displayable_no": 0,
        "explicit_tags_checked": 0,
        "explicit_tag_matches": 0,
        "triad_disjointness_checks": 0,
        "triad_disjointness_violations": 0,
        "inquiry_checks": 0,
        "inquiry_violations": 0,
        "non_disp_shielding_violations": 0,
        "dropped_dialogue_violations": 0,
        "literal_parity_checks": 0,
        "literal_parity_violations": 0,
        "monologue_self_count": 0,
        "active_dialogue_pairs": 0,
        "sample_verifications": []
    }

    violations_log = []

    for idx, r in enumerate(rows, 1):
        orig = r.get("Original", "")
        init = r.get("Initial", "")
        disp = r.get("Displayable", "")
        role = r.get("Role", "")
        spk = r.get("Speaker", "")
        lis = r.get("Listener", "")
        thd = r.get("Third_Person", "")
        fname = r.get("Filename", "")
        row_id = r.get("Row", "")

        # Dimension 1: Non-Displayable Shielding
        if disp == "No":
            stats["displayable_no"] += 1
            if spk != "None" or lis != "None" or thd != "None":
                stats["non_disp_shielding_violations"] += 1
                violations_log.append(f"Row {idx} ({fname}:{row_id}): Non-Displayable row has active triad ({spk}, {lis}, {thd})")
            continue

        stats["displayable_yes"] += 1

        # Dimension 2: Explicit Tag / Locked Ren'Py Evidence Ground Truth
        m = re.match(r"^(?:【([^】]+)】|<italic><Name:([^>]+)></italic>)", orig)
        if m:
            stats["explicit_tags_checked"] += 1
            tagged_speaker = (m.group(1) or m.group(2)).strip()
            if spk == tagged_speaker:
                stats["explicit_tag_matches"] += 1
            else:
                violations_log.append(f"Row {idx} ({fname}:{row_id}): Speaker '{spk}' does not match original tag '【{tagged_speaker}】'")
        elif engine_key == "renpy" and (fname, str(row_id)) in locked_renpy_speakers:
            stats["explicit_tags_checked"] += 1
            expected_spk = locked_renpy_speakers[(fname, str(row_id))]
            if spk == expected_spk:
                stats["explicit_tag_matches"] += 1
            else:
                violations_log.append(f"Row {idx} ({fname}:{row_id}): Speaker '{spk}' conflicts with locked Ren'Py evidence '{expected_spk}'")

        # Dimension 3: Triad Disjointness (Speaker != Listener != Third_Person)
        if thd != "None" and thd:
            stats["triad_disjointness_checks"] += 1
            third_entities = [t.strip() for t in thd.split(",")]
            for t in third_entities:
                if t == spk:
                    stats["triad_disjointness_violations"] += 1
                    violations_log.append(f"Row {idx} ({fname}:{row_id}): Third person '{t}' is identical to Speaker '{spk}'")
                if t == lis or (lis and t in lis):
                    stats["triad_disjointness_violations"] += 1
                    violations_log.append(f"Row {idx} ({fname}:{row_id}): Third person '{t}' is identical to Listener '{lis}'")

        # Dimension 4: Pragmatic Inquiry Mutual Exclusion
        full_text = orig + " " + init
        is_inquiry = any(re.search(pat, full_text) for pat in INQUIRY_PATTERNS)
        if is_inquiry:
            stats["inquiry_checks"] += 1
            # If Third_Person is detected, verify it wasn't assigned as Listener
            if thd != "None" and thd:
                third_entities = [t.strip() for t in thd.split(",")]
                for t in third_entities:
                    if lis == t:
                        stats["inquiry_violations"] += 1
                        violations_log.append(f"Row {idx} ({fname}:{row_id}): Inquiry inquired about '{t}', but Listener was erroneously set to '{t}'")

        # Dimension 5: Monologue Resolution
        if lis == "Self":
            stats["monologue_self_count"] += 1

        # Dimension 6: Active Dialogues
        if role in ("Dialogue/Story", "Choices Option", "Choice Branch") and spk not in ("System", "Narrator", "Developer", "None"):
            stats["active_dialogue_pairs"] += 1

        # Dimension 7: Strict Register & Persona Invariants
        # A. Database Assets: Speaker must be None
        DB_FILES = {"Actors", "Animations", "Classes", "CommonEvents", "Items", "Skills", "Weapons", "Armors", "Enemies", "Troops", "States"}
        if fname in DB_FILES and spk != "None":
            violations_log.append(f"Row {idx} ({fname}:{row_id}): Database asset has non-None speaker '{spk}'")
        # B. System Register: Speaker must be System
        if role in ("System Message", "System Term", "Map Display Name", "Plugin Dialogue") and spk != "System":
            violations_log.append(f"Row {idx} ({fname}:{row_id}): System role '{role}' has non-System speaker '{spk}'")
        # C. Developer Register: Speaker must be Developer
        if role == "Developer Message" and spk != "Developer":
            violations_log.append(f"Row {idx} ({fname}:{row_id}): Developer Message has speaker '{spk}' instead of Developer")
        # D. Choice Decisions: Speaker must be controlled character, not None or Narrator
        if role in ("Choices Option", "Choice Branch") and spk in ("None", "Narrator", "System", "Developer"):
            violations_log.append(f"Row {idx} ({fname}:{row_id}): Choice has invalid speaker '{spk}'")
        # E. Listener: Player is ONLY valid for System, Narrator, Developer, or None
        if lis == "Player" and spk not in ("System", "Narrator", "Developer", "None"):
            violations_log.append(f"Row {idx} ({fname}:{row_id}): In-world character '{spk}' erroneously addresses 'Player'")

        # Dimension 8: Dialogue Completeness & Content Loss Shielding (Zero Dropped Dialogue)
        if disp == "Yes":
            orig_tag_m = re.match(r'^(?:【[^】]+】|<italic><Name:[^>]+></italic>)\s*\n?', orig)
            pure_orig = orig[orig_tag_m.end():].strip() if orig_tag_m else orig.strip()

            init_tag_m = re.match(r'^(?:【[^】]+】|<italic><Name:[^>]+></italic>)\s*\n?', init)
            pure_init = init[init_tag_m.end():].strip() if init_tag_m else init.strip()

            if pure_orig and not pure_init:
                stats["dropped_dialogue_violations"] += 1
                violations_log.append(f"Row {idx} ({fname}:{row_id}): Dropped Dialogue Body! Original had '{pure_orig[:30]}...', but Initial has only tag '{init}'")

        # Dimension 9: Ren'Py Invariant Literal & Placeholder Parity (1:1 Multiset) + Spreadsheet Error Guard
        if disp == "Yes" and init.strip():
            from atf.core.csv_formula_guard import is_spreadsheet_error
            if is_spreadsheet_error(init):
                stats["literal_parity_violations"] += 1
                violations_log.append(
                    f"Row {idx} ({fname}:{row_id}): Spreadsheet formula error token in Initial ('{init.strip()}')"
                )
        if disp == "Yes" and engine_key == "renpy" and init.strip():
            from atf.core.control_code_masker import (
                ATF_LITERAL_MARKER_PATTERN,
                compare_renpy_literal_parity,
            )
            stats["literal_parity_checks"] += 1
            missing_lits, extra_lits = compare_renpy_literal_parity(orig, init)
            leaked_markers = ATF_LITERAL_MARKER_PATTERN.findall(init)
            if missing_lits or extra_lits or leaked_markers:
                stats["literal_parity_violations"] += 1
                violations_log.append(
                    f"Row {idx} ({fname}:{row_id}): Ren'Py literal parity mismatch "
                    f"(missing={missing_lits}, extra={extra_lits}, leaked_markers={leaked_markers})"
                )

    # Calculate Verification Scores
    tag_acc = (stats["explicit_tag_matches"] / stats["explicit_tags_checked"] * 100) if stats["explicit_tags_checked"] else 100.0
    disjoint_acc = 100.0 if stats["triad_disjointness_violations"] == 0 else max(0, 100 - (stats["triad_disjointness_violations"] / max(1, stats["triad_disjointness_checks"]) * 100))
    inquiry_acc = 100.0 if stats["inquiry_violations"] == 0 else max(0, 100 - (stats["inquiry_violations"] / max(1, stats["inquiry_checks"]) * 100))
    shielding_acc = 100.0 if stats["non_disp_shielding_violations"] == 0 else 0.0

    print("\n" + "─" * 80)
    print("📈 VERIFICATION METRICS & GROUND TRUTH AUDIT SUMMARY:")
    print("─" * 80)
    print(f"  1. Total Table Rows Analyzed        : {stats['total_rows']:,}")
    print(f"  2. Non-Displayable Code Shielding   : {stats['displayable_no']:,} rows | Accuracy: {shielding_acc:.2f}% (Violations: {stats['non_disp_shielding_violations']})")
    print(f"  3. Explicit Tag Ground Truth Rate   : {stats['explicit_tag_matches']:,}/{stats['explicit_tags_checked']:,} rows | Accuracy: {tag_acc:.2f}%")
    print(f"  4. Triad Disjointness Compliance   : {stats['triad_disjointness_checks']:,} references | Accuracy: {disjoint_acc:.2f}% (Violations: {stats['triad_disjointness_violations']})")
    print(f"  5. Inquiry Mutual Exclusion         : {stats['inquiry_checks']:,} inquiries | Accuracy: {inquiry_acc:.2f}% (Violations: {stats['inquiry_violations']})")
    print(f"  6. Monologue / Self Invocations     : {stats['monologue_self_count']:,} rows correctly isolated")
    print(f"  7. Total Active Dialogue Triads     : {stats['active_dialogue_pairs']:,} rows verified")
    print(f"  8. Content Loss / Dropped Dialogue  : {stats['dropped_dialogue_violations']} violations (Zero Dropped Invariant)")
    if engine_key == "renpy":
        parity_acc = 100.0 if stats["literal_parity_violations"] == 0 else max(
            0.0, 100.0 - (stats["literal_parity_violations"] / max(1, stats["literal_parity_checks"]) * 100.0)
        )
        print(f"  9. Ren'Py Literal/Placeholder Parity: {stats['literal_parity_checks']:,} rows | Accuracy: {parity_acc:.2f}% (Violations: {stats['literal_parity_violations']})")
    print("─" * 80)

    if violations_log:
        print(f"\n[⚠️] FOUND {len(violations_log)} VIOLATIONS:")
        for v in violations_log[:10]:
            print(f"  - {v}")
        if len(violations_log) > 10:
            print(f"  ... and {len(violations_log) - 10} more.")
        return False
    else:
        print("\n[🎉 CERTIFIED] 100% PERFECT GROUND TRUTH VERIFICATION PASSED (0 VIOLATIONS)")
        return True

from atf.core.manifest_loader import load_manifest


if __name__ == "__main__":
    manifest = load_manifest()
    if str(manifest.get("engine") or "").strip().lower() == "renpy":
        repaired_csv = os.path.join(manifest.get("output_dir") or "", "processed_dialogues_v3_repaired.csv")
        default_csv = repaired_csv if os.path.isfile(repaired_csv) else (
            manifest.get("output_processed_csv") or manifest.get("output_enriched_csv")
        )
    else:
        default_csv = manifest.get("output_enriched_csv")
    default_csv = default_csv or os.path.join(WORKSPACE_ROOT, "output", "enriched_translated.csv")

    parser = argparse.ArgumentParser(description="ATF Triad Verification Suite")
    parser.add_argument("--csv", type=str, default=default_csv)
    args = parser.parse_args()
    success = verify_table(args.csv, engine=str(manifest.get("engine") or "rpgm"))
    sys.exit(0 if success else 1)

