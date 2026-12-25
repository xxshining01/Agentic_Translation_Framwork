#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ATF Full-Coverage Forensic Proof Auditor (100% Read-Only, Zero-Trust, Universal)
================================================================================
ตรวจสอบไฟล์ตารางแปล CSV ทุกแถว (100% ไม่สุ่มตัวอย่าง) เทียบกับหลักฐานต้นฉบับจริงใน `game/`
โดยไม่แก้ไขไฟล์งานหรือไฟล์เกมใดๆ ทั้งสิ้น แล้วสรุปตัวเลขความถูกต้องครบ 6 มิติ พร้อมส่งออก
รายการแถวที่มีปัญหาทุกแถวลง `audit_violations.csv` เพื่อให้ผู้ใช้พิสูจน์ด้วยตาตนเอง

6+3 มิติการพิสูจน์ (100% Row & Game-Source Coverage):
  1. Ground-Truth Speaker Proof:  เทียบคอลัมน์ Speaker ทุกแถวกับหลักฐานจริงจากสคริปต์เกม (`game/*.rpy`)
  2. Beat/Scene Listener Proof:   ตรวจว่า Listener อยู่ในกลุ่มตัวละครของฉาก/แชตนั้นจริง และไม่เกิด Speaker == Listener หรือ Listener == Third_Person
  3. Coverage & Garbage Proof:    ตรวจว่ามีแถว Displayable ที่ยังไม่แปล/ตกหล่น หรือมีโค้ดเงื่อนไขหลุดเข้า CSV หรือไม่
  4. Pairwise Pronoun Proof:      ตรวจทุกแถวด้วย LQATranslationAuditor (ตัดคำไทย pythainlp, ตรวจ 2 ทิศทาง ผม/ฉัน, คุณ, หางเสียง, แชตกลุ่ม)
  5. Glossary, Dic & Orthography: ตรวจชื่อตัวละคร/ไอเทม/สถานที่/คำต้องห้ามใน dic_glossary.json และสระไทยผิดหลักไวยากรณ์
  6. Control Tag & Placeholder:   ตรวจความครบถ้วน 1:1 ของ [var], {tag}, %s/%d และ Spreadsheet Error
  7. _() / _atf_tr() Safety:      ตรวจ Python AST ทุกบล็อกใน game/*.rpy (ไม่พัง SyntaxError) และตรวจว่าจุดที่ครอบเป็น Displayable จริง
  8. Scene Segmentation Parity:   เทียบก้อนซีนใน scene_packets.json กับโครงสร้างซีน/Beat จริงของตัวเกม
"""

import argparse
import ast
import csv
import json
import os
import re
import sys
from collections import Counter
from typing import Any, Dict, List, Set, Tuple

if sys.stdout and hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

WORKSPACE_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
SRC_DIR = os.path.join(WORKSPACE_ROOT, "src")
if SRC_DIR not in sys.path:
    sys.path.insert(0, SRC_DIR)

from atf.core.control_code_masker import ATF_LITERAL_MARKER_PATTERN, compare_renpy_literal_parity
from atf.core.csv_formula_guard import is_spreadsheet_error, unprotect_csv_cell
from atf.core.lqa_translation_auditor import LQATranslationAuditor
from atf.core.manifest_loader import get_manifest_path
from atf.renpy.character_resolver import RenpyCharacterResolver
from atf.renpy.display_auditor import find_residual_unwrapped_sinks
from atf.renpy.pipeline import _extract_python_blocks
from atf.renpy.py_data_extractor import extract_py_data_items


def _load_json(path: str) -> Any:
    if path and os.path.exists(path):
        try:
            with open(path, "r", encoding="utf-8-sig") as f:
                return json.load(f)
        except Exception:
            return None
    return None


def audit_csv_full_proof(csv_path: str, manifest: Dict[str, Any], report_csv_path: str) -> int:
    if not csv_path or not os.path.exists(csv_path):
        print(f"❌ ไม่พบไฟล์ CSV: {csv_path}")
        return 2

    engine = str(manifest.get("engine") or "renpy").strip().lower()
    game_dir = manifest.get("renpy_game_dir") or manifest.get("game_data_directory") or ""
    tlas_dir = manifest.get("output_tlas_dir") or ""
    glossary_path = manifest.get("output_glossary_json") or os.path.join(tlas_dir, "tlas_glossary.json")
    matrix_path = manifest.get("output_pronoun_matrix_json") or os.path.join(tlas_dir, "global_pronoun_matrix.json")
    scenes_path = manifest.get("output_scenes_json") or os.path.join(tlas_dir, "scene_packets.json")

    # 1. สกัด Ground-Truth จากตัวเกมดิบโดยตรง (ไม่อ้างอิง CSV หรือ triad_resolution_map)
    gt_speaker_by_text: Dict[str, Set[str]] = {}
    gt_unattributed_texts: Set[str] = set()
    gt_scene_participants_by_text: Dict[str, Set[str]] = {}
    gt_all_texts: Set[str] = set()
    gt_scene_texts: Dict[str, Set[str]] = {}
    gt_text_to_scenes: Dict[str, Set[str]] = {}
    if engine == "renpy" and game_dir and os.path.isdir(game_dir):
        resolver = RenpyCharacterResolver(game_dir)
        py_items, py_user_map = extract_py_data_items(game_dir, resolver=resolver)
        scene_members: Dict[str, Set[str]] = {}
        for pit in py_items:
            t_orig = pit.original.strip()
            gt_all_texts.add(t_orig)
            gt_scene_texts.setdefault(pit.scene_id, set()).add(t_orig)
            gt_text_to_scenes.setdefault(t_orig, set()).add(pit.scene_id)
            if pit.speaker:
                gt_speaker_by_text.setdefault(t_orig, set()).add(pit.speaker)
                scene_members.setdefault(pit.scene_id, set()).add(pit.speaker)
            else:
                gt_unattributed_texts.add(t_orig)
        protag = py_user_map.get("you", "")
        for pit in py_items:
            members = set(scene_members.get(pit.scene_id, set()))
            if protag:
                members.add(protag)
            if members:
                gt_scene_participants_by_text.setdefault(pit.original.strip(), set()).update(members)

    # 2. โหลด LQA Auditor + Glossary + Dic Glossary
    auditor = LQATranslationAuditor(
        glossary_path=glossary_path,
        pronoun_matrix_path=matrix_path,
    )
    glossary_doc = _load_json(glossary_path) or {}
    en_to_th_chars: Dict[str, str] = {}
    for g_cat in ("Characters", "Places", "Items"):
        for cname, cinfo in (glossary_doc.get(g_cat) or {}).items():
            if isinstance(cinfo, dict):
                th_v = str(cinfo.get("th") or "").strip()
                if th_v and th_v.lower() != cname.lower() and re.search(r"[\u0E00-\u0E7F]", th_v):
                    if re.match(r"^[A-Z][A-Za-z.]*(?:\s+[A-Za-z0-9.]+)*$", cname) and len(cname) >= 3:
                        en_to_th_chars[cname] = th_v

    dic_path = os.path.join(tlas_dir, "dic_glossary.json") if tlas_dir else ""
    dic_doc = _load_json(dic_path) or {}
    dic_rules: List[Tuple[re.Pattern, str, str, List[str]]] = []
    for d_key, d_val in (dic_doc.get("dictionary") or {}).items():
        if not isinstance(d_val, dict):
            continue
        src_term = str(d_val.get("source") or d_key).strip()
        th_pref = str(d_val.get("th") or "").strip()
        raw_prohib = d_val.get("prohibited") or []
        clean_prohib = []
        for pr in raw_prohib:
            p_clean = re.sub(r"\s*\([^)]*\)", "", str(pr or "")).strip()
            if p_clean and len(p_clean) >= 2 and p_clean != th_pref:
                clean_prohib.append(p_clean)
        if src_term and len(src_term) >= 3 and clean_prohib:
            dic_rules.append((re.compile(rf"(?<![A-Za-z0-9_]){re.escape(src_term)}(?![A-Za-z0-9_])", re.IGNORECASE), src_term, th_pref, clean_prohib))

    # 3. อ่าน CSV ทั้งหมด 100%
    with open(csv_path, "r", encoding="utf-8-sig", errors="replace") as f:
        rows = list(csv.reader(f))
    if len(rows) <= 1:
        print("❌ ไฟล์ CSV ว่างเปล่า")
        return 2

    hdr = [c.strip().lower() for c in rows[0]]
    o_i = hdr.index("original") if "original" in hdr else 0
    i_i = hdr.index("initial") if "initial" in hdr else 1
    d_i = hdr.index("displayable") if "displayable" in hdr else 2
    r_i = hdr.index("role") if "role" in hdr else 3
    s_i = hdr.index("speaker") if "speaker" in hdr else 4
    l_i = hdr.index("listener") if "listener" in hdr else 5
    t_i = hdr.index("third_person") if "third_person" in hdr else 6
    f_i = hdr.index("filename") if "filename" in hdr else 7
    row_i = hdr.index("row") if "row" in hdr else 8

    stats = Counter()
    violations: List[List[str]] = []
    seen_csv_texts: Set[str] = set()
    tag_split_pat = re.compile(r"(\[[^\]]+\]|\{[^}]+\})")
    code_expr_pat = re.compile(r"^[A-Za-z_]\w*\s*\([^)]*\)\s*(?:==|!=|<=|>=|<|>)\s*['\"].*['\"]$")

    for idx, row in enumerate(rows[1:], start=2):
        if len(row) <= max(o_i, i_i):
            continue
        stats["total_rows"] += 1
        orig = unprotect_csv_cell(row[o_i]).strip()
        init = unprotect_csv_cell(row[i_i]).strip()
        disp = row[d_i].strip() if d_i < len(row) else "Yes"
        role = row[r_i].strip() if r_i < len(row) else ""
        spk = row[s_i].strip() if s_i < len(row) else ""
        lis = row[l_i].strip() if l_i < len(row) else ""
        thd = row[t_i].strip() if t_i < len(row) else ""
        fn = row[f_i].strip() if f_i < len(row) else ""
        r_num = row[row_i].strip() if row_i < len(row) else ""

        if orig:
            seen_csv_texts.add(orig)
        if disp.lower() == "no":
            stats["non_displayable"] += 1
            continue
        stats["displayable"] += 1

        def _add_v(dim: str, sev: str, msg: str) -> None:
            stats[f"v_{dim}"] += 1
            violations.append([str(idx), dim, sev, fn, r_num, role, spk, lis, thd, orig, init, msg])

        # --- Proof 1: โค้ด/ขยะหลุดเข้า CSV ---
        if code_expr_pat.match(orig):
            _add_v("CODE_LEAK", "FATAL", f"พบนิพจน์โค้ดหลุดเป็น Displayable: {orig}")

        # --- Proof 2: Ground-Truth Speaker vs สคริปต์เกมดิบ (เฉพาะข้อความที่สคริปต์ดิบระบุตัวผู้พูดครบทุกจุด) ---
        gt_spks = gt_speaker_by_text.get(orig)
        if gt_spks and orig not in gt_unattributed_texts and role in ("Dialogue/Story", "Choice/Story"):
            stats["gt_speaker_checked"] += 1
            if spk in gt_spks:
                stats["gt_speaker_matched"] += 1
            else:
                _add_v("SPEAKER_MISMATCH", "FATAL", f"Speaker ใน CSV='{spk}' ขัดกับสคริปต์เกมดิบ={sorted(gt_spks)}")

        # --- Proof 3: Triad Structural & Scene-Bounded Listener ---
        if role in ("Dialogue/Story", "Choice/Story"):
            if spk in ("", "System", "None", "Untagged"):
                _add_v("SPEAKER_EMPTY_OR_SYSTEM", "FATAL", f"แถวบทสนทนาแต่ Speaker='{spk}'")
            if spk and lis and spk == lis and lis not in ("Self", "None"):
                _add_v("TRIAD_SELF_LOOP", "FATAL", f"Speaker == Listener ('{spk}' -> '{lis}')")
            if lis and thd and lis not in ("None", "Self", "Group", "Player"):
                thd_parts = [x.strip() for x in thd.split(",") if x.strip()]
                if lis in thd_parts:
                    _add_v("TRIAD_DISJOINT", "FATAL", f"Listener '{lis}' ซ้ำกับ Third_Person '{thd}'")
            # ตรวจว่า Listener อยู่ในกลุ่มผู้ร่วมฉากจริงของ Beat/Post นี้หรือไม่ (กรณี Beat ที่รู้สมาชิกชัด)
            allowed_members = gt_scene_participants_by_text.get(orig)
            if allowed_members and lis not in ("", "None", "Self", "Group", "Player"):
                lis_parts = [x.strip() for x in lis.split(",") if x.strip()]
                # ตรวจเฉพาะกรณีที่สมาชิกใน Beat มีครบทั้งผู้พูดและผู้ฟัง (>=2 คน)
                if len(allowed_members) >= 2:
                    outside = [lp for lp in lis_parts if lp not in allowed_members]
                    if outside:
                        _add_v("LISTENER_OUT_OF_SCENE", "WARN", f"Listener={outside} ไม่ปรากฏใน Beat/ฉากนี้ (สมาชิก={sorted(allowed_members)})")

        # --- Proof 4: แปลครบหรือยัง / ว่างหรือไม่ ---
        if orig and not init:
            _add_v("UNTRANSLATED_EMPTY", "FATAL", "คอลัมน์ Initial ว่างเปล่า")
            continue
        if is_spreadsheet_error(init):
            _add_v("SPREADSHEET_ERROR", "FATAL", f"พบ Error สูตรตารางใน Initial: {init}")

        # --- Proof 5: LQA Pairwise Pronoun + Thai Orthography ---
        res_a = auditor.audit(orig, init, row_id=str(idx), speaker=spk, listener=lis)
        for v in res_a.violations:
            if v.dimension in ("PRONOUN", "ORTHOGRAPHY") and v.severity == "FATAL":
                _add_v(v.dimension, v.severity, v.message)

        # --- Proof 6: Glossary English Name Leak + Ren'Py Tag Parity ---
        if re.search(r"[\u0E00-\u0E7F]", init):
            # ตรวจชื่อตัวละคร/สถานที่/ไอเทม EN หลุดนอกแท็ก [...]/{...}
            plain_segs = [p for k_idx, p in enumerate(tag_split_pat.split(init)) if k_idx % 2 == 0]
            plain_body = " ".join(plain_segs)
            for en_c, th_c in en_to_th_chars.items():
                if re.search(rf"(?<![A-Za-z0-9_@]){re.escape(en_c)}(?![A-Za-z0-9_])", plain_body):
                    _add_v("GLOSSARY_EN_LEAK", "WARN", f"คำศัพท์/ชื่ออังกฤษตาม Glossary '{en_c}' หลุดในคำแปลไทย (ควรเป็น '{th_c}')")
                    break
            # ตรวจคำต้องห้ามใน dic_glossary.json (เฉพาะเมื่อต้นฉบับมีคำนั้นและคำแปลไม่ใช้คำที่กำหนด)
            for d_pat, d_src, d_th, d_prohibs in dic_rules:
                if d_pat.search(orig) and (not d_th or d_th not in plain_body):
                    hit_p = next((p for p in d_prohibs if p in plain_body), None)
                    if hit_p:
                        _add_v("DIC_PROHIBITED_TERM", "WARN", f"คำแปล '{d_src}' ใช้คำต้องห้าม '{hit_p}' ตาม dic_glossary.json (ควรเป็น '{d_th}')")
                        break

        if engine == "renpy" and init:
            miss_l, extra_l = compare_renpy_literal_parity(orig, init)
            leaked_m = ATF_LITERAL_MARKER_PATTERN.findall(init)
            if miss_l or extra_l or leaked_m:
                _add_v("TAG_PARITY", "FATAL", f"แท็ก/ตัวแปรไม่ตรง 1:1 (missing={miss_l}, extra={extra_l}, leaked={leaked_m})")

    # --- Proof 7 (Ren'Py): ตรวจความปลอดภัย Python AST + การครอบ _() / _atf_tr() ใน game/*.rpy ---
    rpy_ast_checked = 0
    rpy_ast_errors = 0
    rpy_wrapped_total = 0
    rpy_bad_wraps = 0
    rpy_residual_unwrapped: List[Dict[str, str]] = []
    if engine == "renpy" and game_dir and os.path.isdir(game_dir):
        rpy_residual_unwrapped = find_residual_unwrapped_sinks(game_dir)
        for rs in rpy_residual_unwrapped:
            stats["v_UNWRAPPED_SINK"] += 1
            violations.append((0, "UNWRAPPED_SINK", "WARN", rs["file"], rs["line"], "UI", "", "", "", rs["text"], "", f"จุด Display-Sink [{rs['sink']}] ยังไม่ถูกครอบ _(): '{rs['text']}'"))
        wrap_pat = re.compile(r'(?<![A-Za-z0-9_])(?:_|_atf_tr)\(\s*(?P<q>["\'])(?P<s>(?:\\.|[^\\])*?)(?P=q)\s*\)')
        non_disp_pat = re.compile(
            r'^(?:[A-Za-z0-9_/.-]+\.(?:png|jpg|jpeg|webp|ogg|mp3|wav|mp4|webm|ttf|otf|rpy|rpyc)|'
            r'#[0-9a-fA-F]{3,8}|[a-z][a-z0-9]*(?:_[a-z0-9]+)+)$'
        )
        skip_dirs = {"tl", "cache", "__pycache__", "saves", "python-packages", "lib"}
        for root_d, dirs, files in os.walk(game_dir):
            dirs[:] = [d for d in dirs if d.lower() not in skip_dirs]
            for fn in sorted(files):
                if not fn.lower().endswith(".rpy") or fn.lower().startswith("actioneditor"):
                    continue
                fp = os.path.join(root_d, fn)
                rel_fp = os.path.relpath(fp, game_dir).replace("\\", "/")
                try:
                    with open(fp, "r", encoding="utf-8", errors="ignore") as rf:
                        content = rf.read()
                except Exception:
                    continue
                for _, py_blk in _extract_python_blocks(content):
                    rpy_ast_checked += 1
                    try:
                        ast.parse(py_blk)
                    except SyntaxError as se:
                        rpy_ast_errors += 1
                        stats["v_RPY_SYNTAX_ERROR"] += 1
                        violations.append((0, "RPY_SYNTAX_ERROR", "FATAL", rel_fp, str(se.lineno or 0), "Code", "", "", "", "", "", f"Python AST SyntaxError หลังครอบ _(): {se.msg}"))
                for wm in wrap_pat.finditer(content):
                    rpy_wrapped_total += 1
                    ws = wm.group("s").strip()
                    if ws and non_disp_pat.match(ws):
                        if ws in seen_csv_texts:
                            rpy_bad_wraps += 1
                            stats["v_NON_DISPLAYABLE_WRAP"] += 1
                            ln_no = content[:wm.start()].count("\n") + 1
                            violations.append((0, "NON_DISPLAYABLE_WRAP", "WARN", rel_fp, str(ln_no), "Code", "", "", "", ws, "", f"ครอบ _() บนสตริงที่คล้าย Asset/ID และหลุดเข้า Displayable CSV: '{ws}'"))

    # --- Proof 8: ตรวจความตรงกันของการแบ่งซีน (scene_packets.json vs Raw Game Scenes/Beats) ---
    scene_parity_gt = len(gt_scene_texts)
    scene_parity_packets = 0
    scene_covered_gt = 0
    scene_mixed_packets = 0
    scenes_doc = _load_json(scenes_path) if scenes_path else None
    if isinstance(scenes_doc, dict):
        pkts = scenes_doc.get("packets") or []
        scene_parity_packets = len(pkts)
        if gt_scene_texts:
            pkt_all_texts: Set[str] = set()
            for pkt in pkts:
                if not isinstance(pkt, dict):
                    continue
                # หาชุดซีนของข้อความที่ปรากฏเฉพาะใน 1 ซีนเท่านั้น (Unique-to-Scene texts) เพื่อตรวจว่ามี Packet ใดรวมข้ามซีนหรือไม่
                unique_sids: Set[str] = set()
                for dlg in pkt.get("dialogues") or []:
                    if not isinstance(dlg, dict):
                        continue
                    dt = str(dlg.get("text") or dlg.get("original") or "").strip()
                    if not dt:
                        continue
                    pkt_all_texts.add(dt)
                    sids = gt_text_to_scenes.get(dt)
                    if sids and len(sids) == 1:
                        unique_sids.add(next(iter(sids)))
                if len(unique_sids) > 1:
                    scene_mixed_packets += 1
                    stats["v_SCENE_CROSS_MERGE"] += 1
                    violations.append((0, "SCENE_CROSS_MERGE", "WARN", str(pkt.get("filename") or ""), str(pkt.get("packet_id") or ""), "Scene", "", "", "", "", "", f"Packet รวมข้อความข้ามซีน {len(unique_sids)} ซีน: {sorted(unique_sids)[:4]}"))
            for gt_sid, texts_set in gt_scene_texts.items():
                if texts_set & pkt_all_texts:
                    scene_covered_gt += 1

    # ตรวจความครบถ้วนเทียบสคริปต์ดิบ: มีข้อความในเกมที่ตกหล่นไม่อยู่ใน CSV กี่บรรทัด
    missing_from_csv = sorted(gt_all_texts - seen_csv_texts) if gt_all_texts else []

    # เขียนรายงานจุดบกพร่องทุกแถวลง CSV แยกต่างหาก (Read-Only ต่อไฟล์งาน)
    if report_csv_path:
        os.makedirs(os.path.dirname(report_csv_path), exist_ok=True)
        with open(report_csv_path, "w", encoding="utf-8-sig", newline="") as rf:
            w = csv.writer(rf)
            w.writerow(["CSV_Line", "Dimension", "Severity", "Filename", "Row", "Role", "Speaker", "Listener", "Third_Person", "Original", "Initial", "Detail"])
            w.writerows(violations)

    # พิมพ์สรุปผลพิสูจน์ 100%
    gt_chk = stats["gt_speaker_checked"]
    gt_ok = stats["gt_speaker_matched"]
    gt_pct = (gt_ok / gt_chk * 100.0) if gt_chk else 100.0
    fatal_total = sum(1 for v in violations if v[2] == "FATAL")
    warn_total = sum(1 for v in violations if v[2] == "WARN")

    print("=" * 82)
    print("🔬 ATF FULL-COVERAGE FORENSIC PROOF REPORT (100% ROW AUDIT - READ ONLY)")
    print("=" * 82)
    print(f"📄 ไฟล์ที่ตรวจ:          {csv_path}")
    print(f"📊 จำนวนแถวทั้งหมด:      {stats['total_rows']:,} แถว (Displayable={stats['displayable']:,} | Shielded={stats['non_displayable']:,})")
    print("-" * 82)
    print(f"1. Ground-Truth Speaker (เทียบสคริปต์เกมดิบ): {gt_ok:,} / {gt_chk:,} ({gt_pct:.2f}%) | ผิด={stats['v_SPEAKER_MISMATCH']:,}")
    print(f"2. Triad Logic Integrity:")
    print(f"   - บทสนทนาแต่ Speaker ว่าง/System:          {stats['v_SPEAKER_EMPTY_OR_SYSTEM']:,}")
    print(f"   - Speaker == Listener (คุยกับตัวเองผิดรูป): {stats['v_TRIAD_SELF_LOOP']:,}")
    print(f"   - Listener ซ้ำ Third_Person:               {stats['v_TRIAD_DISJOINT']:,}")
    print(f"   - Listener นอกฉาก/นอก Beat (WARN):        {stats['v_LISTENER_OUT_OF_SCENE']:,}")
    print(f"3. Coverage & Cleanliness:")
    print(f"   - แถว Displayable ที่ยังว่าง (ยังไม่แปล):  {stats['v_UNTRANSLATED_EMPTY']:,}")
    print(f"   - นิพจน์โค้ดหลุดเข้า CSV:                  {stats['v_CODE_LEAK']:,}")
    print(f"   - ข้อความใน init python ที่ยังไม่เข้า CSV: {len(missing_from_csv):,}")
    print(f"4. Pairwise Pronoun Audit (pythainlp 2-Way): {stats['v_PRONOUN']:,} Violations")
    print(f"5. Orthography, Glossary & Dic:")
    print(f"   - สระไทยผิดหลัก (เช่น พยัญชนะ 'อ' ตก):     {stats['v_ORTHOGRAPHY']:,}")
    print(f"   - ชื่อ/คำศัพท์ Glossary หลุดเป็น EN (WARN): {stats['v_GLOSSARY_EN_LEAK']:,}")
    print(f"   - คำต้องห้ามตาม dic_glossary.json (WARN):  {stats['v_DIC_PROHIBITED_TERM']:,}")
    print(f"6. Tag/Placeholder Parity & Formula Error:   {stats['v_TAG_PARITY'] + stats['v_SPREADSHEET_ERROR']:,}")
    if engine == "renpy" and game_dir:
        print(f"7. _() / _atf_tr() Injection & Displayable Safety:")
        print(f"   - Python AST blocks ใน game/*.rpy:         {rpy_ast_checked:,} บล็อก | SyntaxError={rpy_ast_errors:,}")
        print(f"   - จุดที่ครอบ _()/_atf_tr() ทั้งหมด:        {rpy_wrapped_total:,} จุด | น่าสงสัยหลุด Displayable={rpy_bad_wraps:,}")
        print(f"   - จุด Display-Sink ที่ยังไม่ครอบ _() (WARN): {len(rpy_residual_unwrapped):,} จุด")
        print(f"8. Scene Segmentation Parity:")
        print(f"   - ครอบคลุมซีน/Beat เกมดิบ:                 {scene_covered_gt:,} / {scene_parity_gt:,} beats ({scene_parity_packets:,} packets) | รวมข้ามซีน={scene_mixed_packets:,}")
    print("-" * 82)
    print(f"🚨 สรุปทั้งหมด: FATAL = {fatal_total:,} รายการ | WARN = {warn_total:,} รายการ")
    if report_csv_path:
        print(f"📑 รายการแถวที่ผิดทั้งหมดทุกแถวถูกบันทึกไว้ที่: {report_csv_path}")
    if missing_from_csv:
        print(f"ℹ️ ตัวอย่างข้อความใน init python ที่ยังไม่เข้า CSV ({len(missing_from_csv):,} รายการ): {missing_from_csv[:5]}")
    print("=" * 82)

    return 0 if fatal_total == 0 else 1


def main() -> None:
    parser = argparse.ArgumentParser(description="ATF Full-Coverage Read-Only Forensic Proof Auditor")
    parser.add_argument("--csv", type=str, default="", help="Path to CSV file to audit (default: active manifest output_processed_csv)")
    parser.add_argument("--report", type=str, default="", help="Output path for detailed violations CSV")
    args = parser.parse_args()

    manifest_path = get_manifest_path(WORKSPACE_ROOT)
    manifest = _load_json(manifest_path) or {}
    target_csv = args.csv or manifest.get("output_processed_csv") or ""
    out_dir = manifest.get("output_dir") or os.path.dirname(target_csv) or WORKSPACE_ROOT
    report_csv = args.report or os.path.join(out_dir, "audit_violations.csv")

    sys.exit(audit_csv_full_proof(target_csv, manifest, report_csv))


if __name__ == "__main__":
    main()
