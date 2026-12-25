#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Universal ATF Ren'Py Pipeline Adapter (Stages 3a, 3b, 3g & Export)
==================================================================
เชื่อมต่อข้อมูลเกม Ren'Py (game/ + game/tl/<lang>/*.rpy) เข้าสู่โครงสร้างมาตรฐานสากลของ ATF:
  - Stage 3a (prepare-scenes):   สกัด scene_packets.json จาก tl/<lang>/*.rpy
  - Stage 3b (prepare-glossary): สกัด tlas_glossary.json จาก Character() และ Speaker ในสคริปต์
  - Stage 3g (prepare-table):    สร้างตารางแปล 10 มิติ (_enriched.csv) พร้อม Game Shielding
  - Export (export):             ฉีดคำแปลจาก CSV กลับเข้าไฟล์ game/tl/<lang>/*.rpy อัตโนมัติ
"""

import os
import re
import csv
import json
from collections import Counter
from typing import Dict, Any, List, Optional, Set, Tuple

from atf.core.csv_formula_guard import is_spreadsheet_error, protect_csv_cell, unprotect_csv_cell
from atf.core.speaker_tag_parser import is_masked_speaker
from .character_resolver import RenpyCharacterResolver
from .py_data_extractor import extract_py_data_items, sync_py_data_strings_to_tl
from .py_speaker_resolver import RenpyPythonSpeakerResolver
from .tl_parser import RenpyTlParser, RenpyEntry


def _extract_source_line(source_ref: str) -> int:
    if ":" in source_ref:
        tail = source_ref.rsplit(":", 1)[-1].strip()
        if tail.isdigit():
            return int(tail)
    return 0


def takes_triad_speaker(engine_spk: str, triad_spk: str, is_carried: bool = False) -> bool:
    """Table speaker: keep the engine's name unless it has none, or it is a masked placeholder ("???", "Unknown"...)
    that triad resolved to a real identity. A placeholder can stand for different people per line, so the
    identity comes from triad's per-line reading of the scene, never from a name mapping."""
    if not triad_spk or triad_spk in ("None", "Untagged"):
        return False
    return (is_carried or not engine_spk or engine_spk in ("None", "System")
            or (is_masked_speaker(engine_spk) and not is_masked_speaker(triad_spk)))


def find_renpy_sdk(manifest: Dict[str, Any]) -> str:
    """ตัวสั่ง Ren'Py SDK: renpy_sdk_dir ใน manifest ก่อน ไม่งั้นหาในโฟลเดอร์แม่ของเกม (เกมที่วางไว้ในโฟลเดอร์ SDK)"""
    exe = "renpy.exe" if os.name == "nt" else "renpy.sh"
    start = manifest.get("renpy_game_dir") or manifest.get("game_directory") or ""
    dirs = [manifest.get("renpy_sdk_dir") or ""]
    d = os.path.abspath(start) if start else ""
    while d and os.path.dirname(d) != d:
        d = os.path.dirname(d)
        dirs.append(d)
    return next((os.path.join(p, exe) for p in dirs if p and os.path.isfile(os.path.join(p, exe))), "")


def _has_sdk_tl_files(tl_dir: str) -> bool:
    """มีไฟล์ที่ SDK สร้าง (ไม่นับ atf_*.rpy ที่ ATF เขียนเอง เช่น atf_carried_ จาก prepare-audit)"""
    for _root, _dirs, files in os.walk(tl_dir):
        if any(f.endswith(".rpy") and not f.startswith("atf_") for f in files):
            return True
    return False


def ensure_renpy_tl_dir(manifest: Dict[str, Any]) -> None:
    """ยังไม่มี game/tl/<lang>: สั่ง SDK Generate Translations ให้เอง (เหมือนกดปุ่มใน Launcher)"""
    tl_dir = manifest.get("renpy_tl_dir") or ""
    game_dir = manifest.get("renpy_game_dir") or ""
    if not tl_dir or not game_dir or _has_sdk_tl_files(tl_dir):
        return
    sdk = find_renpy_sdk(manifest)
    if not sdk:
        raise FileNotFoundError(
            f"ไม่พบโฟลเดอร์แปล {tl_dir} และหา Ren'Py SDK ไม่เจอ: ใส่ \"renpy_sdk_dir\" (โฟลเดอร์ที่มี renpy.exe) ใน manifest "
            "หรือเปิด Ren'Py Launcher กด Generate Translations ภาษา Thai เอง")
    import subprocess
    lang = os.path.basename(os.path.normpath(tl_dir))
    print(f"🛠️ [Ren'Py SDK] ยังไม่มี tl/{lang}: กำลังสั่ง Generate Translations ด้วย {sdk} ...")
    subprocess.run([sdk, os.path.dirname(os.path.normpath(game_dir)), "translate", lang], check=True, timeout=1800)
    if not _has_sdk_tl_files(tl_dir):
        raise FileNotFoundError(f"Ren'Py SDK ทำงานจบแต่ไม่ได้สร้าง {tl_dir} (ดู log.txt / traceback.txt ในโฟลเดอร์เกม)")
    print(f"✅ [Ren'Py SDK] สร้าง {tl_dir} แล้ว")


def run_renpy_prepare_scenes(manifest: Dict[str, Any]) -> str:
    """[Stage 3a - Ren'Py] สกัด Scene Packets จากไฟล์ game/tl/<lang>/*.rpy"""
    ensure_renpy_tl_dir(manifest)
    game_dir = manifest.get("renpy_game_dir") or manifest.get("game_data_directory") or manifest.get("game_directory")
    tl_dir = manifest.get("renpy_tl_dir")
    out_scenes = manifest.get("output_scenes_json")
    out_tlas = manifest.get("output_tlas_dir")

    resolver = RenpyCharacterResolver(game_dir)
    py_resolver = RenpyPythonSpeakerResolver(
        game_dir, resolver.char_var_map, canonicalize=resolver.canonicalize
    )
    if py_resolver.text_to_ground_truth:
        print(f"🐍 [Ren'Py Python AST] สกัด Ground-Truth Speaker จากโมดูล .py สำเร็จ: {len(py_resolver.text_to_ground_truth):,} ประโยค")
    lang_name = os.path.basename(os.path.normpath(tl_dir)) if tl_dir else "Thai"
    py_total, py_added = sync_py_data_strings_to_tl(game_dir, lang_name=lang_name, apply=True, resolver=resolver)
    if py_total > 0 and py_added > 0:
        print(f"🐍 [Python Data-Driven TL] ซิงค์ข้อความจาก init python: -> tl/{lang_name}/atf_py_data.rpy: {py_total:,} รายการ (ใหม่ {py_added:,})")
    entries = RenpyTlParser.parse_tl_dir(tl_dir, resolver=resolver)

    py_data_items, py_user_map = extract_py_data_items(game_dir, resolver=resolver)
    py_data_by_text = {}
    for pit in py_data_items:
        py_data_by_text.setdefault(pit.original, pit)

    packets: List[Dict[str, Any]] = []
    # คำนวณ csv_row ให้ตรงกับแถวข้อมูล (1-based) ใน processed_dialogues_v3.csv
    dlg_entries = []
    for csv_row_num, e in enumerate(entries, start=1):
        if e.entry_type == "dialogue":
            dlg_entries.append((csv_row_num, e))
        elif e.entry_type == "string" and (
            e.tl_file.startswith("atf_carried_")
            or os.path.basename(e.tl_file).startswith("atf_py_data")
        ):
            dlg_entries.append((csv_row_num, e))

    cur_file = None
    cur_label = None
    cur_packet_idx = 0
    last_src_line = 0
    cur_dlgs: List[Dict[str, Any]] = []
    cur_speakers = set()

    def _flush_packet():
        nonlocal cur_packet_idx
        if not cur_dlgs or not cur_file:
            return
        cur_packet_idx += 1
        pkt_id = f"{cur_file}__scene_{cur_packet_idx:03d}"
        base_loc = os.path.splitext(os.path.basename(cur_file))[0]
        ev_label = cur_label if (cur_file.startswith("atf_carried_") and cur_label and cur_label != "strings") else f"Scene {cur_packet_idx}"
        packets.append({
            "packet_id": pkt_id,
            "filename": cur_file,
            "packet_type": "EVENT_SCENE",
            "location": base_loc,
            "event_id": cur_packet_idx,
            "event_name": f"{os.path.basename(cur_file)} ({ev_label})",
            "page_num": 1,
            "story_switch": "Sequential",
            "sprite": "",
            "is_system_data": False,
            "explicit_speakers": sorted(list(cur_speakers)),
            "speakers": sorted(list(cur_speakers)),
            "dialogues": list(cur_dlgs),
            "choice_links": [],
        })

    for csv_row_num, e in dlg_entries:
        is_py_data = os.path.basename(e.tl_file).startswith("atf_py_data")
        py_it = py_data_by_text.get(e.original) if is_py_data else None

        gt_evidence = py_resolver.resolve_text_full(e.original)
        gt_locked = bool(gt_evidence and gt_evidence.get("locked") and gt_evidence.get("speaker"))
        gt_spk = str(gt_evidence.get("speaker") or "") if gt_locked else ""
        gt_py_file = str(gt_evidence.get("file") or "") if gt_locked else ""

        renpy_tag_speaker = e.speaker_canonical if e.entry_type == "dialogue" else ""
        renpy_tag_locked = bool(
            renpy_tag_speaker
            and resolver.is_authoritative_speaker(e.speaker_raw, renpy_tag_speaker)
        )
        tag_canonical = resolver.canonicalize(renpy_tag_speaker)
        py_canonical = resolver.canonicalize(gt_spk)
        speaker_evidence_conflict = bool(
            renpy_tag_locked and gt_locked and tag_canonical != py_canonical
        )
        if is_py_data and py_it:
            spk_for_scene = py_it.speaker
            speaker_locked = bool(py_it.speaker)
        elif speaker_evidence_conflict:
            spk_for_scene = ""
            speaker_locked = False
        elif renpy_tag_locked:
            spk_for_scene = tag_canonical
            speaker_locked = True
        elif gt_locked:
            spk_for_scene = py_canonical
            speaker_locked = True
        else:
            # Unknown say identifiers and unlocked table defaults are clues only.
            spk_for_scene = ""
            speaker_locked = False

        src_ln = _extract_source_line(e.source_ref)
        # ดึงชื่อ Label จาก block_id, source_ref, หรือชื่อไฟล์ .py ต้นทางสำหรับ atf_carried_* / atf_py_data
        if is_py_data and py_it:
            lbl_name = py_it.scene_id
        elif e.tl_file.startswith("atf_carried_"):
            lbl_name = gt_py_file or e.source_ref or ""
        else:
            lbl_name = re.sub(r"_[0-9a-fA-F]{8}(?:_\d+)?$", "", e.block_id or "")
        file_changed = (cur_file is not None and e.tl_file != cur_file)
        label_changed = (cur_label is not None and lbl_name and lbl_name != cur_label)
        large_gap = (src_ln > 0 and last_src_line > 0 and (src_ln - last_src_line) > 50)
        too_many = (len(cur_dlgs) >= 180)

        if file_changed or label_changed or large_gap or too_many:
            _flush_packet()
            cur_dlgs = []
            cur_speakers = set()
            if file_changed:
                cur_packet_idx = 0

        cur_file = e.tl_file
        if lbl_name:
            cur_label = lbl_name
        if src_ln > 0:
            last_src_line = src_ln
        if spk_for_scene and spk_for_scene not in ("Narrator", "System"):
            cur_speakers.add(spk_for_scene)

        dlg_item: Dict[str, Any] = {
            "csv_row": csv_row_num,
            "row_idx": csv_row_num,
            "tl_file": e.tl_file,
            "tl_line": e.tl_line,
            "speaker": spk_for_scene,
            "speaker_locked": speaker_locked,
            "raw_text": e.original,
            "clean_text": e.original,
            "text": e.original,
            "is_choice": bool(py_it and py_it.role == "Choice/Story"),
        }
        if e.entry_type == "dialogue" and (e.speaker_raw or e.speaker_canonical):
            dlg_item["renpy_speaker_evidence"] = {
                "raw": str(e.speaker_raw or ""),
                "speaker": str(renpy_tag_speaker or ""),
                "locked": renpy_tag_locked,
                "source_ref": str(e.source_ref or ""),
                "conflicts_with_python_evidence": speaker_evidence_conflict,
            }
        clues = resolver.get_speaker_clues(e.speaker_raw)
        if clues:
            if clues.get("speaker_hint"):
                dlg_item["speaker_hint"] = clues["speaker_hint"]
        speaker_candidates: List[str] = []
        if clues:
            speaker_candidates.extend(str(v) for v in (clues.get("candidate_speakers") or []) if v)
        if gt_evidence:
            evidence_candidates = list(gt_evidence.get("candidates") or [])
            evidence_candidates.extend(gt_evidence.get("all_speakers") or [])
            speaker_candidates.extend(str(v) for v in evidence_candidates if v)
            dlg_item["python_speaker_evidence"] = {
                "speaker": str(gt_evidence.get("speaker") or ""),
                "locked": bool(gt_evidence.get("locked")),
                "candidates": [str(v) for v in (gt_evidence.get("candidates") or []) if v],
                "all_speakers": [str(v) for v in (gt_evidence.get("all_speakers") or []) if v],
                "source_ref": str(gt_evidence.get("source_ref") or ""),
                "table_key": str(gt_evidence.get("table_key") or ""),
                "kind": str(gt_evidence.get("kind") or ""),
                "matched": str(gt_evidence.get("matched") or ""),
            }
        if speaker_candidates:
            dlg_item["candidate_speakers"] = list(dict.fromkeys(speaker_candidates))
        cur_dlgs.append(dlg_item)

    _flush_packet()

    # หา Active Party Leader แบบ Universal จาก Character ที่ชื่อผูกตัวแปรผู้เล่น [var] ก่อน (เช่น Character("[protagonist]"))
    active_leader = resolver.dynamic_name_chars[0] if resolver.dynamic_name_chars else ""
    if not active_leader:
        for mc_var in ("m", "mc", "protagonist", "player"):
            if mc_var in resolver.char_var_map:
                active_leader = resolver.char_var_map[mc_var]
                break
    if not active_leader and py_user_map.get("you"):
        active_leader = py_user_map["you"]

    payload = {
        "_metadata": {
            "engine": "renpy",
            "tl_dir": tl_dir,
            "total_packets": len(packets),
            "total_dialogues": len(dlg_entries),
        },
        "active_party_leader": active_leader,
        "packets": packets,
    }

    targets = [out_scenes] if out_scenes else []
    if out_tlas:
        sp_path = os.path.join(out_tlas, "scene_packets.json")
        if sp_path not in targets:
            targets.append(sp_path)

    for tp in targets:
        os.makedirs(os.path.dirname(tp), exist_ok=True)
        tmp_path = tp + ".tmp"
        with open(tmp_path, "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, indent=2)
        os.replace(tmp_path, tp)

    print(f"✅ [Ren'Py Stage 3a] สกัด Scene Packets สำเร็จ: {len(packets):,} Scenes ({len(dlg_entries):,} Dialogues)")
    _post_stage_self_check("prepare-scenes", packets=packets, dlg_entries=dlg_entries, active_leader=active_leader)
    return targets[0] if targets else ""


def _scan_static_python_string_constants(game_dir: str) -> Dict[str, str]:
    """Index unambiguous string constants for resolving static Ren'Py input defaults."""
    import ast

    values_by_name: Dict[str, Set[str]] = {}
    skipped_dirs = {"tl", "cache", "__pycache__", "saves", "lib", "renpy", "renpy_common"}

    def _target_names(target) -> List[str]:
        if isinstance(target, ast.Name):
            return [target.id]
        if isinstance(target, ast.Attribute):
            return [target.attr]
        if isinstance(target, (ast.Tuple, ast.List)):
            return [name for child in target.elts for name in _target_names(child)]
        return []

    for root, dirs, files in os.walk(game_dir):
        dirs[:] = [name for name in dirs if name.lower() not in skipped_dirs]
        for filename in files:
            if not filename.lower().endswith(".py"):
                continue
            path = os.path.join(root, filename)
            try:
                with open(path, "r", encoding="utf-8", errors="ignore") as handle:
                    tree = ast.parse(handle.read(), filename=path)
            except (OSError, SyntaxError, ValueError):
                continue
            for node in ast.walk(tree):
                if isinstance(node, ast.Assign):
                    targets = node.targets
                    value_node = node.value
                elif isinstance(node, ast.AnnAssign):
                    targets = [node.target]
                    value_node = node.value
                else:
                    continue
                if value_node is None:
                    continue
                try:
                    value = ast.literal_eval(value_node)
                except (ValueError, TypeError, SyntaxError):
                    continue
                if not isinstance(value, str) or not value.strip():
                    continue
                for target in targets:
                    for name in _target_names(target):
                        values_by_name.setdefault(name, set()).add(value.strip())

    return {
        name: next(iter(values))
        for name, values in values_by_name.items()
        if len(values) == 1
    }


_INPUT_DEFAULT_NAME_PAT = (
    r"[A-Za-z\u00C0-\u024F\u0400-\u04FF\u3040-\u30FF\u4E00-\u9FFF\uAC00-\uD7AF]"
    r"[A-Za-z0-9\u00C0-\u024F\u0400-\u04FF\u3040-\u30FF\u4E00-\u9FFF\uAC00-\uD7AF _\'-]{0,24}"
)
_RE_INPUT_LITERAL_DEFAULT = re.compile(
    rf'(renpy\.input\([^#\n]*?,\s*(?:default\s*=\s*)?)(?<!_\()(["\'])({_INPUT_DEFAULT_NAME_PAT})\2'
)
_RE_INPUT_WRAPPED_LITERAL = re.compile(
    rf'renpy\.input\([^#\n]*?_\(\s*(["\'])({_INPUT_DEFAULT_NAME_PAT})\1\s*\)'
)
_RE_INPUT_STATIC_DEFAULT = re.compile(
    r'(renpy\.input\([^#\n]*?\bdefault\s*=\s*)([A-Za-z_]\w*(?:\.[A-Za-z_]\w*)*)\b(?![\w.(])'
)
_RE_INPUT_STATIC_WRAPPED = re.compile(
    r'renpy\.input\([^#\n]*?\bdefault\s*=\s*_\(\s*([A-Za-z_]\w*(?:\.[A-Za-z_]\w*)*)\s*\)'
)


def discover_renpy_input_default_names(game_dir: str) -> List[str]:
    """
    สแกนหาชื่อ Default ที่ส่งให้ renpy.input(...) แบบ Read-Only (ไม่แก้ไขไฟล์เกม):
    รองรับทั้ง String Literal (default="Name") และค่าคงที่ในโมดูล .py/.rpy (default=MOD.CONST)
    """
    if not game_dir or not os.path.isdir(game_dir):
        return []

    static_string_constants = _scan_static_python_string_constants(game_dir)
    try:
        rpy_string_vars = RenpyCharacterResolver(game_dir).string_vars
    except Exception:
        rpy_string_vars = {}

    def _resolve_constant_name(expr: str) -> str:
        key = expr.rsplit(".", 1)[-1]
        return (static_string_constants.get(key) or rpy_string_vars.get(key) or "").strip()

    discovered_names: List[str] = []
    seen: Set[str] = set()

    for root, dirs, files in os.walk(game_dir):
        dirs[:] = [d for d in dirs if d.lower() not in ("tl", "cache", "__pycache__")]
        for fn in files:
            if not fn.lower().endswith(".rpy"):
                continue
            fp = os.path.join(root, fn)
            try:
                with open(fp, "r", encoding="utf-8", errors="ignore") as f:
                    lines = f.readlines()
            except Exception:
                continue

            for line in lines:
                stripped = line.lstrip()
                if stripped.startswith("#") or "renpy.input" not in line:
                    continue
                for m_w in _RE_INPUT_WRAPPED_LITERAL.finditer(line):
                    nm = m_w.group(2).strip()
                    if nm and nm not in seen:
                        seen.add(nm)
                        discovered_names.append(nm)
                for m_lit in _RE_INPUT_LITERAL_DEFAULT.finditer(line):
                    nm = m_lit.group(3).strip()
                    if nm and nm not in seen:
                        seen.add(nm)
                        discovered_names.append(nm)
                for m_sw in _RE_INPUT_STATIC_WRAPPED.finditer(line):
                    nm = _resolve_constant_name(m_sw.group(1))
                    if nm and nm not in seen:
                        seen.add(nm)
                        discovered_names.append(nm)
                for m_st in _RE_INPUT_STATIC_DEFAULT.finditer(line):
                    nm = _resolve_constant_name(m_st.group(2))
                    if nm and nm not in seen:
                        seen.add(nm)
                        discovered_names.append(nm)

    return discovered_names


def auto_wrap_renpy_input_defaults(game_dir: str, out_dir: Optional[str] = None) -> List[str]:
    """
    สแกนคำสั่ง renpy.input(..., "DefaultName") และ renpy.input(..., default=CONST) ในสคริปต์เกม Ren'Py (ไม่รวม tl/):
    1) คืนค่ารายชื่อ Default ทั้งหมดเพื่อนำไปสร้างฐานข้อมูลแปลใน tlas_glossary.json ไม่ให้ตกหล่น
    2) สำหรับ String Literal จะครอบ _("...") ให้ตามเดิมหากยังไม่ครอบ ส่วนค่าคงที่แบบ Expression (เช่น MOD.CONST)
       จะไม่แก้ไขไฟล์เกมต้นฉบับ (Zero State Mutation) แต่ให้ atf_runtime_i18n.rpy แปลในระดับ Runtime แทน
    """
    import shutil

    if not game_dir or not os.path.isdir(game_dir):
        return []

    re_or_def = re.compile(
        rf'(\bor\s+)(?<!_\()(["\'])({_INPUT_DEFAULT_NAME_PAT})\2'
    )

    discovered_names: List[str] = list(discover_renpy_input_default_names(game_dir))
    seen: Set[str] = set(discovered_names)

    for root, dirs, files in os.walk(game_dir):
        dirs[:] = [d for d in dirs if d.lower() not in ("tl", "cache", "__pycache__")]
        for fn in files:
            if not fn.lower().endswith(".rpy"):
                continue
            fp = os.path.join(root, fn)
            try:
                with open(fp, "r", encoding="utf-8", errors="ignore") as f:
                    lines = f.readlines()
            except Exception:
                continue

            changed = False
            new_lines = []
            for line in lines:
                stripped = line.lstrip()
                if stripped.startswith("#") or "renpy.input" not in line:
                    new_lines.append(line)
                    continue

                updated_line = line
                m_in = _RE_INPUT_LITERAL_DEFAULT.search(updated_line)
                if m_in:
                    nm = m_in.group(3).strip()
                    if nm and nm not in seen:
                        seen.add(nm)
                        discovered_names.append(nm)
                    updated_line = _RE_INPUT_LITERAL_DEFAULT.sub(r'\1_(\2\3\2)', updated_line, count=1)
                    if " or " in updated_line:
                        updated_line = re_or_def.sub(r'\1_(\2\3\2)', updated_line, count=1)
                    if updated_line != line:
                        changed = True
                new_lines.append(updated_line)

            if changed:
                if out_dir:
                    bak_dir = os.path.join(out_dir, "backups", "scripts")
                    os.makedirs(bak_dir, exist_ok=True)
                    rel_p = os.path.relpath(fp, game_dir).replace(os.sep, "__")
                    bak_p = os.path.join(bak_dir, rel_p)
                    if not os.path.exists(bak_p):
                        shutil.copy2(fp, bak_p)
                tmp_fp = fp + ".tmp"
                with open(tmp_fp, "w", encoding="utf-8", newline="") as f:
                    f.writelines(new_lines)
                os.replace(tmp_fp, fp)
                print(f"🔧 [Ren'Py Input Guard] ครอบ _(\"...\") ให้ชื่อ Default ใน {os.path.relpath(fp, game_dir)} เรียบร้อย")

    return discovered_names


def run_renpy_prepare_glossary(manifest: Dict[str, Any], include_places_items: bool = False, offline: bool = False, fresh: bool = False) -> str:
    """[Stage 3b - Ren'Py] สกัด Character & Entity Glossary (Characters, Places, Items) จากสคริปต์และไฟล์แปล"""
    game_dir = manifest.get("renpy_game_dir") or manifest.get("game_data_directory") or manifest.get("game_directory")
    tl_dir = manifest.get("renpy_tl_dir")
    out_glossary = manifest.get("output_glossary_json")
    out_dir = manifest.get("output_dir")

    from atf.renpy.display_auditor import audit_and_wrap_renpy_scripts
    audit_and_wrap_renpy_scripts(game_dir, out_dir=out_dir, wrap=True)
    default_input_names = auto_wrap_renpy_input_defaults(game_dir, out_dir=out_dir)

    resolver = RenpyCharacterResolver(game_dir)
    py_resolver = RenpyPythonSpeakerResolver(
        game_dir, resolver.char_var_map, canonicalize=resolver.canonicalize
    )
    if py_resolver.text_to_ground_truth:
        print(f"🐍 [Ren'Py Python AST] สกัด Ground-Truth Speaker จากโมดูล .py สำเร็จ: {len(py_resolver.text_to_ground_truth):,} ประโยค")
    lang_name = os.path.basename(os.path.normpath(tl_dir)) if tl_dir else "Thai"
    py_total, py_added = sync_py_data_strings_to_tl(game_dir, lang_name=lang_name, apply=True, resolver=resolver)
    if py_total > 0 and py_added > 0:
        print(f"🐍 [Python Data-Driven TL] ซิงค์ข้อความจาก init python: -> tl/{lang_name}/atf_py_data.rpy: {py_total:,} รายการ (ใหม่ {py_added:,})")
    entries = RenpyTlParser.parse_tl_dir(tl_dir, resolver=resolver)

    existing_doc: Dict[str, Any] = {}
    if not fresh and out_glossary and os.path.exists(out_glossary):
        try:
            with open(out_glossary, "r", encoding="utf-8-sig") as f:
                existing_doc = json.load(f) or {}
        except Exception:
            existing_doc = {}

    py_data_items, py_user_map = extract_py_data_items(game_dir, resolver=resolver)

    # [Single Source of Truth] นับจำนวนบทพูดของตัวละครจาก scene_packets.json เป็นหลัก
    # (หากยังไม่มี scene_packets.json ให้สร้างอัตโนมัติก่อน เพื่อให้ Stage 3a / 3b / 3c ตรงกัน 100%)
    out_tlas = manifest.get("output_tlas_dir")
    scenes_path = manifest.get("output_scenes_json") or (os.path.join(out_tlas, "scene_packets.json") if out_tlas else "")
    if not scenes_path or not os.path.exists(scenes_path):
        scenes_path = run_renpy_prepare_scenes(manifest)

    spk_counts = Counter()
    if scenes_path and os.path.exists(scenes_path):
        try:
            with open(scenes_path, "r", encoding="utf-8-sig") as sf:
                s_doc = json.load(sf) or {}
            if isinstance(s_doc, dict):
                top_lead = str(s_doc.get("active_party_leader") or "").strip()
                if top_lead and top_lead not in ("None", "Player", "Protagonist", "System"):
                    protagonist_name = top_lead
            for pkt in s_doc.get("packets", []) if isinstance(s_doc, dict) else []:
                for dlg in pkt.get("dialogues", []) if isinstance(pkt, dict) else []:
                    spk_s = str(dlg.get("speaker") or "").strip()
                    if spk_s and spk_s not in ("None", "Narrator", "System"):
                        spk_counts[spk_s] += 1
        except Exception:
            pass
    if not spk_counts:
        py_data_by_text = {}
        for pit in py_data_items:
            py_data_by_text.setdefault(pit.original, pit)
        for e in entries:
            if e.entry_type == "dialogue" and e.speaker_canonical:
                spk_counts[e.speaker_canonical] += 1
            elif e.entry_type == "string" and os.path.basename(e.tl_file).startswith("atf_py_data"):
                pit = py_data_by_text.get(e.original)
                if pit and pit.speaker:
                    spk_counts[pit.speaker] += 1

    default_input_set = set(default_input_names)
    py_user_names = {v for v in py_user_map.values() if v}
    # รวมตัวละครที่นิยามไว้ใน Character(...), Data-Driven Dicts และชื่อ Default จาก renpy.input(...) ด้วย
    all_chars = set(resolver.canonical_characters) | set(spk_counts.keys()) | default_input_set | py_user_names

    existing_chars = existing_doc.get("Characters", {}) if isinstance(existing_doc.get("Characters"), dict) else {}
    characters_dict: Dict[str, Any] = dict(existing_chars)
    for cname in sorted(all_chars, key=lambda x: (-spk_counts.get(x, 0), x)):
        cnt = spk_counts.get(cname, 0)
        is_core = cnt >= 10 or cname in resolver.canonical_characters or cname in default_input_set or (cname in py_user_names and cnt > 0)
        if cname in characters_dict and isinstance(characters_dict[cname], dict):
            characters_dict[cname]["dialogue_count"] = cnt
            continue
        if cname in resolver.canonical_characters:
            reason_label = "Ren'Py Character Definition"
        elif cname in default_input_set:
            reason_label = "Ren'Py Input Default Name"
        elif cname in py_user_names:
            reason_label = "Ren'Py Data-Driven User/Character"
        else:
            reason_label = "Dialogue Speaker"
        characters_dict[cname] = {
            "th": "",
            "type": "ProperNoun",
            "role_category": "Core" if is_core else "Ambient",
            "analysis_target": bool(is_core and cnt > 0),
            "enforce": True,
            "dialogue_count": cnt,
            "aliases": [],
            "reason": reason_label,
        }

    existing_places = existing_doc.get("Places") if isinstance(existing_doc.get("Places"), dict) else (
        existing_doc.get("Locations") if isinstance(existing_doc.get("Locations"), dict) else {}
    )
    existing_items = existing_doc.get("Items") if isinstance(existing_doc.get("Items"), dict) else {}

    glossary_payload = {
        "_metadata": {
            "version": "4.2",
            "engine": "renpy",
            "game": os.path.basename(os.path.dirname(game_dir)) if game_dir else "RenPyGame",
            "target_language": "th",
            "adr_compliance": "ADR-035 (Decoupled Glossary vs Profile)",
        },
        "Characters": characters_dict,
        "Places": dict(existing_places),
        "Items": dict(existing_items),
    }

    if out_glossary:
        os.makedirs(os.path.dirname(out_glossary), exist_ok=True)
        with open(out_glossary, "w", encoding="utf-8") as f:
            json.dump(glossary_payload, f, ensure_ascii=False, indent=2)

    should_extract_entities = False
    if not offline:
        if include_places_items:
            should_extract_entities = True
        else:
            from atf.tools.extract_sfx_and_dic import BRIDGE_URL, check_bridge_status
            srv_ok, usr_ok = check_bridge_status(BRIDGE_URL)
            if srv_ok and usr_ok:
                should_extract_entities = True
            else:
                print("ℹ️ [Ren'Py Stage 3b+] ข้ามการคัดกรอง Places/Items (ChatGPT Bridge ออฟไลน์ — เปิด `python atf.py bridge` แล้วรันซ้ำเพื่อสกัด Places/Items)")

    if should_extract_entities:
        from atf.renpy.entity_extractor import run_renpy_extract_places_items
        p_cnt, i_cnt = run_renpy_extract_places_items(manifest, entries, glossary_payload, out_glossary, fresh=fresh)
        print(f"✅ [Ren'Py Stage 3b+] สกัด Places={p_cnt:,}, Items={i_cnt:,} สำเร็จ -> {out_glossary}")

    print(f"✅ [Ren'Py Stage 3b] Master Glossary: {len(characters_dict):,} Characters | {len(glossary_payload['Places']):,} Places | {len(glossary_payload['Items']):,} Items -> {out_glossary}")
    _post_stage_self_check("prepare-glossary", glossary_payload=glossary_payload)
    return out_glossary or ""


_HARVEST_SKIP_CALLS = {
    "print", "Exception", "ValueError", "RuntimeError", "TypeError", "KeyError",
    "getattr", "setattr", "hasattr", "open", "int", "float", "bool",
    "Jump", "Call", "Show", "Hide", "ShowMenu", "SetVariable", "SetScreenVariable",
    "SetField", "ToggleVariable", "ToggleField", "Preference", "Language", "OpenURL",
    "Frame", "Solid", "Image", "Transform", "AlphaMask", "Composite", "LiveComposite",
    "FontGroup", "FileAction", "Function", "FieldValue", "VariableValue",
    "renpy.file", "renpy.loadable", "renpy.jump", "renpy.call", "renpy.show",
    "renpy.hide", "renpy.show_screen", "renpy.hide_screen", "renpy.get_screen",
    "renpy.get_widget", "renpy.play", "renpy.music.play", "renpy.sound.play",
    "renpy.log", "renpy.variant", "renpy.has_label", "re.compile", "re.match",
    "re.search", "re.sub", "re.findall",
}

_DATA_DISPLAYABLE_KEYS = {
    "name", "title", "label", "caption", "description",
    "summary", "text", "subtitle", "prompt", "hint",
}

_ASSET_EXT_TUPLE = (
    ".png", ".jpg", ".jpeg", ".webp", ".gif", ".bmp", ".svg",
    ".mp3", ".ogg", ".wav", ".opus", ".flac", ".webm", ".mp4", ".avi",
    ".ttf", ".otf", ".ttc", ".woff", ".woff2", ".rpy", ".rpyc", ".json",
    ".yaml", ".yml", ".csv", ".txt", ".py",
)

_CJK_HANGUL_RE = re.compile(r"[\u3040-\u309F\u30A0-\u30FF\u4E00-\u9FFF\uAC00-\uD7AF]")
_ALPHA_SCRIPT_RE = re.compile(r"[A-Za-z\u00C0-\u024F\u0400-\u04FF]{2,}")
_UPPER_START_RE = re.compile(r"[A-Za-z\u00C0-\u024F\u0400-\u04FF]")


def _is_human_ui_copy(s: str, allow_template: bool = False) -> bool:
    """
    ตรวจคัดกรองข้อความ UI/ประโยคมนุษย์จริงแบบพหุภาษาสากล (EN/EU/RU/JP/CN/KR):
    ตัด path, ID, snake_case, kebab-case, สี hex, และ debug log ออก 100%
    """
    val = (s or "").strip()
    if not val:
        return False
    low = val.lower()
    if low.endswith(_ASSET_EXT_TUPLE):
        return False
    if val.startswith(("#", "http://", "https://", "gui/", "images/", "audio/", "fonts/", "voice/", "jump ", "call ")):
        return False
    if val.startswith("[") and "]" in val and not re.match(r"^\[[A-Za-z_]\w*(?:![a-z]+)?(?::[^\]]+)?\](?:\s+|[,.:;!?~…-])", val):
        return False
    if "/" in val and " / " not in val and "{/" not in val:
        return False
    if "\\" in val and not any(esc in val for esc in ("\\n", '\\"', "\\'", "\\t")):
        return False
    plain = re.sub(r"\{[^}]*\}|\[[^\]]*\]", "", val).strip()
    if not plain:
        return False
    # รองรับภาษา CJK / เกาหลี (แม้ 1 ตัวอักษร เช่น "朝", "章", "戻る")
    if _CJK_HANGUL_RE.search(plain):
        return True
    if len(plain) < 2 or not _ALPHA_SCRIPT_RE.search(plain):
        return False
    if re.fullmatch(r"[A-Za-z0-9_.-]+", plain):
        if "_" in plain or "-" in plain or plain.islower() or any(ch.isdigit() for ch in plain):
            return False
    if not allow_template:
        first_alpha = _UPPER_START_RE.search(plain)
        has_sentence_cue = (" " in plain) or any(p in plain for p in ("?", "!", ".", "~", "…"))
        if not first_alpha or (not first_alpha.group(0).isupper() and not has_sentence_cue):
            return False
    return True


# ตรวจจับ Custom Icon/Symbol Tag ทุกชนิดที่ห่อสัญลักษณ์/อีโมจิล้วน (ไม่มีอักษรภาษามนุษย์) เช่น {emoji}🎀{/emoji}, {icon}★{/icon}, {sym}♪{/sym}
_RENPY_ICON_SPAN_RE = re.compile(
    r"\{([A-Za-z_][A-Za-z0-9_]*)\}([^A-Za-z\u00C0-\u024F\u0400-\u04FF\u0E00-\u0E7F\u3040-\u309F\u30A0-\u30FF\u4E00-\u9FFF\uAC00-\uD7AF{}]{1,8})\{/\1\}",
    re.DOTALL,
)
_RENPY_FMT_TAG_RE = re.compile(r"\{(?![0-9]+\})[^}]*\}")


def _strip_renpy_fmt_tags_into_segments(raw_s: str) -> List[str]:
    """
    แยกข้อความที่ห่อด้วยแท็กแสดงผลของ Ren'Py (เช่น `{size=+44}- ACT 2 -{/size}\\n\\n{size=+16} Outside {/size}`
    หรือ `Label {color=#ff99cc}{icon}★{/icon}{/color}`) ออกเป็นชิ้นข้อความสะอาดรายโทเคน
    ให้ตรงกับ plain-text token ที่ Ren'Py ส่งเข้า `config.replace_text` ตอนรันเกม 100%
    """
    if not raw_s:
        return []
    cleaned = _RENPY_ICON_SPAN_RE.sub("", raw_s)
    parts = re.split(r"(?:\\n|\r?\n|\{(?![0-9]+\})[^}]*\})+", cleaned)
    segs: List[str] = []
    for p in parts:
        st = p.strip()
        if st and _is_human_ui_copy(st, allow_template=True):
            segs.append(st)
    return segs


def _extract_ast_callee_name(func_node: Any) -> str:
    import ast
    if isinstance(func_node, ast.Name):
        return func_node.id
    if isinstance(func_node, ast.Attribute):
        parent = _extract_ast_callee_name(func_node.value)
        return f"{parent}.{func_node.attr}" if parent else func_node.attr
    return ""


def _extract_python_blocks(content: str) -> List[Tuple[int, str]]:
    """
    ดึงบล็อก `init python:` / `python:` จากสคริปต์ .rpy โดยรองรับวงเล็บ/ปีกกาปิดที่อยู่คอลัมน์ 0
    (เช่นโค้ดจาก unrpyc) คืนค่ารายการ (head_indent, dedented_python_code)
    """
    hdr_re = re.compile(r'^([ \t]*)(?:init(?:\s+-?\d+)?\s+python|python)\s*:\s*(?:#.*)?$')
    lines = content.splitlines()
    blocks: List[Tuple[int, str]] = []
    n = len(lines)
    i = 0

    def _scan_py_line(ln_str: str, depth: int, triple_q: Optional[str]) -> Tuple[int, Optional[str]]:
        in_sq = False
        in_dq = False
        esc = False
        idx = 0
        ln_len = len(ln_str)
        while idx < ln_len:
            ch = ln_str[idx]
            if triple_q is not None:
                if ln_str.startswith(triple_q, idx) and not esc:
                    triple_q = None
                    idx += 3
                    continue
                esc = (ch == "\\" and not esc)
                idx += 1
                continue
            if esc:
                esc = False
                idx += 1
                continue
            if ch == "\\" and (in_sq or in_dq):
                esc = True
                idx += 1
                continue
            if not in_sq and not in_dq:
                if ln_str.startswith('"""', idx):
                    triple_q = '"""'
                    idx += 3
                    continue
                if ln_str.startswith("'''", idx):
                    triple_q = "'''"
                    idx += 3
                    continue
                if ch == "#":
                    break
                if ch in ("(", "[", "{"):
                    depth += 1
                elif ch in (")", "]", "}") and depth > 0:
                    depth -= 1
                elif ch == "'":
                    in_sq = True
                elif ch == '"':
                    in_dq = True
            elif ch == "'" and in_sq:
                in_sq = False
            elif ch == '"' and in_dq:
                in_dq = False
            idx += 1
        return depth, triple_q

    while i < n:
        hm = hdr_re.match(lines[i])
        if not hm:
            i += 1
            continue
        head_ind = len(hm.group(1).expandtabs(4))
        i += 1
        raw_blk: List[str] = []
        depth = 0
        triple_q: Optional[str] = None
        while i < n:
            ln = lines[i]
            st = ln.strip()
            exp_ln = ln.expandtabs(4)
            cur_ind = len(exp_ln) - len(exp_ln.lstrip(" "))
            if not st or cur_ind > head_ind or depth > 0 or triple_q is not None or st[0] in (")", "]", "}"):
                raw_blk.append(exp_ln)
                depth, triple_q = _scan_py_line(exp_ln, depth, triple_q)
                i += 1
            else:
                break

        indented = [
            len(ln) - len(ln.lstrip(" "))
            for ln in raw_blk
            if ln.strip() and (len(ln) - len(ln.lstrip(" "))) > head_ind
        ]
        if indented:
            min_ind = min(indented)
            dedented = "\n".join(
                ln[min_ind:] if len(ln) >= min_ind and ln[:min_ind].strip() == "" else ln
                for ln in raw_blk
            )
            blocks.append((head_ind, dedented))
    return blocks


def _build_ui_taint_set(game_dir: str) -> Set[str]:
    """
    สร้างกราฟการไหลของข้อมูลสู่หน้าจอ (UI Taint Graph) ข้ามไฟล์ .rpy และ .py ทั้งเกม:
    รวบรวมชื่อฟังก์ชัน/ตัวแปร/คอนเทนเนอร์ที่มีเส้นทางไหลเข้าสู่ Screen UI หรือ Notify จริงเท่านั้น
    เพื่อป้องกันการกวาดตัวแปร State Logic ภายในเกมติดมาเป็นขยะใน .csv
    """
    import ast

    tainted: Set[str] = set()
    symbol_deps: Dict[str, Set[str]] = {}

    re_screen_def = re.compile(r'^screen\s+[A-Za-z_][A-Za-z0-9_]*\s*\([^)]*\)\s*:', re.MULTILINE)
    re_ident = re.compile(r'\b([A-Za-z_][A-Za-z0-9_]*)\b')
    skip_dirs = {"tl", "cache", "__pycache__", "saves", "python-packages", "lib"}

    py_trees: List[ast.AST] = []
    for root, dirs, files in os.walk(game_dir):
        dirs[:] = [d for d in dirs if d.lower() not in skip_dirs]
        for fn in sorted(files):
            low = fn.lower()
            if low.startswith("actioneditor") or not low.endswith((".rpy", ".py")):
                continue
            fp = os.path.join(root, fn)
            try:
                with open(fp, "r", encoding="utf-8", errors="ignore") as f:
                    content = f.read()
            except Exception:
                continue

            if low.endswith(".rpy"):
                lines = content.splitlines()
                for m in re_screen_def.finditer(content):
                    st_ln = content[:m.start()].count("\n")
                    blk = [lines[st_ln]]
                    for ln in lines[st_ln + 1:]:
                        if ln.strip() and not ln.startswith((" ", "\t")):
                            break
                        blk.append(ln)
                    for ident in re_ident.findall("\n".join(blk)):
                        tainted.add(ident)

                for _, ded in _extract_python_blocks(content):
                    try:
                        py_trees.append(ast.parse(ded))
                    except SyntaxError:
                        pass
            else:
                try:
                    py_trees.append(ast.parse(content))
                except SyntaxError:
                    pass

    ui_call_sinks = {"renpy.show_screen", "renpy.call_screen", "renpy.notify", "Notify", "Confirm", "Text", "Show", "ShowMenu"}
    for tree in py_trees:
        for node in getattr(tree, "body", []):
            if isinstance(node, (ast.FunctionDef, ast.ClassDef)):
                refs = {sub.id for sub in ast.walk(node) if isinstance(sub, ast.Name)}
                refs.update(sub.attr for sub in ast.walk(node) if isinstance(sub, ast.Attribute))
                symbol_deps.setdefault(node.name, set()).update(refs)
                for sub in ast.walk(node):
                    if isinstance(sub, ast.Assign):
                        for tgt in sub.targets:
                            if isinstance(tgt, ast.Name):
                                symbol_deps.setdefault(tgt.id, set()).add(node.name)
                            elif isinstance(tgt, ast.Attribute):
                                symbol_deps.setdefault(tgt.attr, set()).add(node.name)
                    elif isinstance(sub, ast.Call):
                        cname = _extract_ast_callee_name(sub.func)
                        if cname in ui_call_sinks:
                            tainted.add(node.name)
                            for a in sub.args:
                                for nm in ast.walk(a):
                                    if isinstance(nm, ast.Name):
                                        tainted.add(nm.id)
            elif isinstance(node, ast.Assign):
                refs = {sub.id for sub in ast.walk(node.value) if isinstance(sub, ast.Name)}
                refs.update(sub.attr for sub in ast.walk(node.value) if isinstance(sub, ast.Attribute))
                for tgt in node.targets:
                    if isinstance(tgt, ast.Name):
                        symbol_deps.setdefault(tgt.id, set()).update(refs)
                    elif isinstance(tgt, ast.Attribute):
                        symbol_deps.setdefault(tgt.attr, set()).update(refs)

    # Fixed-Point Transitive Taint Propagation
    for _ in range(6):
        added_new = set()
        for sym in list(tainted):
            for dep in symbol_deps.get(sym, ()):
                if dep not in tainted:
                    added_new.add(dep)
        if not added_new:
            break
        tainted.update(added_new)

    return tainted


def _harvest_python_ast_strings(
    py_code: str,
    tainted_symbols: Optional[Set[str]] = None,
    in_screen_context: bool = False,
) -> List[str]:
    """
    สแกน AST ของ Python เพื่อดึงเฉพาะข้อความและแม่แบบไดนามิก (f-string / % / .format / + concatenation)
    ที่มีเส้นทางไหลเข้าสู่ UI จริง (Taint-Guided Universal Harvester)
    """
    import ast
    found: List[str] = []
    try:
        tree = ast.parse(py_code)
    except SyntaxError:
        return found

    pct_spec_re = re.compile(r"%(?:\([^)]+\))?[-+#0 ]*(?:\d+|\*)?(?:\.(?:\d+|\*))?[hlL]?([sdioxXeEfFgGcrsa%])")

    def _convert_pct_template(fmt_str: str) -> Optional[str]:
        idx = 0
        out_parts: List[str] = []
        last = 0
        has_slot = False
        for m in pct_spec_re.finditer(fmt_str):
            out_parts.append(fmt_str[last:m.start()])
            spec = m.group(1)
            if spec == "%":
                out_parts.append("%")
            elif spec in ("x", "X"):
                return None
            else:
                out_parts.append(f"{{{idx}}}")
                idx += 1
                has_slot = True
            last = m.end()
        out_parts.append(fmt_str[last:])
        res = "".join(out_parts)
        return res if (has_slot and _is_human_ui_copy(res, allow_template=True)) else None

    def _flatten_add(n: Any) -> List[Any]:
        if isinstance(n, ast.BinOp) and isinstance(n.op, ast.Add):
            return _flatten_add(n.left) + _flatten_add(n.right)
        return [n]

    def _convert_add_template(bin_node: Any) -> Optional[str]:
        terms = _flatten_add(bin_node)
        if len(terms) < 2:
            return None
        has_lit = False
        has_dyn = False
        merged: List[Any] = []
        for t in terms:
            if isinstance(t, ast.Constant) and isinstance(t.value, str):
                # หากชิ้นส่วนใดเป็น path หรือไฟล์นามสกุล asset ให้ตัดทิ้งทั้งก้อนทันที
                if "/" in t.value and " / " not in t.value and "{/" not in t.value:
                    return None
                if t.value.lower().endswith(_ASSET_EXT_TUPLE):
                    return None
                has_lit = True
                if merged and isinstance(merged[-1], str):
                    merged[-1] += t.value
                else:
                    merged.append(t.value)
            else:
                has_dyn = True
                if not merged or merged[-1] is not None:
                    merged.append(None)
        if not (has_lit and has_dyn):
            return None
        slot_i = 0
        out_s: List[str] = []
        for item in merged:
            if isinstance(item, str):
                out_s.append(item)
            else:
                out_s.append(f"{{{slot_i}}}")
                slot_i += 1
        tmpl = "".join(out_s)
        return tmpl if _is_human_ui_copy(tmpl, allow_template=True) else None

    def _is_tainted_name(nm: str) -> bool:
        if tainted_symbols is None:
            return True
        return nm in tainted_symbols

    def _emit_str(val: str, allow_tpl: bool = False) -> None:
        if not val:
            return
        if _RENPY_FMT_TAG_RE.search(val):
            # หากเป็นประโยคบรรทัดเดียวที่มีแท็ก/ไอคอนแทรกอยู่ภายใน (เช่น {emoji}♥{/emoji}, {i}...{/i}) ให้เก็บทั้งประโยคไว้คงเดิม
            if ("\n" not in val and "\\n" not in val) and _is_human_ui_copy(val, allow_template=allow_tpl):
                found.append(val)
            else:
                for seg in _strip_renpy_fmt_tags_into_segments(val):
                    found.append(seg)
        elif _is_human_ui_copy(val, allow_template=allow_tpl):
            found.append(val)

    def _walk(node: Any, in_ui_context: bool = False) -> None:
        if isinstance(node, ast.Raise):
            return
        if isinstance(node, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            child_ui = in_ui_context if isinstance(node, ast.Module) else (in_ui_context or _is_tainted_name(node.name))
            body_nodes = list(node.body)
            # ข้าม Python Docstring (สตริงตัวแรกสุดของ Module / Function / Class)
            if (
                body_nodes
                and isinstance(body_nodes[0], ast.Expr)
                and isinstance(body_nodes[0].value, ast.Constant)
                and isinstance(body_nodes[0].value.value, str)
            ):
                body_nodes = body_nodes[1:]
            for child in body_nodes:
                _walk(child, in_ui_context=child_ui)
            return
        # ข้าม standalone string literal (คอมเมนต์หลายบรรทัด `"""..."""` ที่ไม่ได้ผูกตัวแปรหรือ return)
        if isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant) and isinstance(node.value.value, str):
            return

        if isinstance(node, ast.Call):
            callee = _extract_ast_callee_name(node.func)
            if callee in _HARVEST_SKIP_CALLS or callee.endswith((".append", ".extend", ".get", ".pop", ".setdefault", ".replace", ".split", ".join", ".format", ".startswith", ".endswith")):
                if callee.endswith(".append") and in_ui_context:
                    for a in node.args:
                        _walk(a, in_ui_context=True)
                elif callee.endswith(".format") and isinstance(node.func, ast.Attribute) and isinstance(node.func.value, ast.Constant) and isinstance(node.func.value.value, str):
                    fmt_lit = node.func.value.value
                    if re.search(r"\{\d*\}|\{[A-Za-z_]\w*\}", fmt_lit) and _is_human_ui_copy(fmt_lit, allow_template=True):
                        slot_i = 0
                        def _num_brace(bm: re.Match) -> str:
                            nonlocal slot_i
                            inner = bm.group(1)
                            if inner == "" or inner.isdigit():
                                r = f"{{{inner if inner.isdigit() else slot_i}}}"
                                slot_i += 1
                                return r
                            r = f"{{{slot_i}}}"
                            slot_i += 1
                            return r
                        _emit_str(re.sub(r"\{([A-Za-z0-9_]*)\}", _num_brace, fmt_lit), allow_tpl=True)
                return
            is_notify_or_text = callee in ("renpy.notify", "Notify", "Confirm", "Text", "_", "__", "renpy.translate_string") or _is_tainted_name(callee.split(".")[-1])
            for a in node.args:
                _walk(a, in_ui_context=(in_ui_context or is_notify_or_text))
            for kw in node.keywords:
                _walk(kw.value, in_ui_context=(in_ui_context or is_notify_or_text))
            return

        if isinstance(node, ast.JoinedStr):
            parts: List[str] = []
            slot_idx = 0
            for val_node in node.values:
                if isinstance(val_node, ast.Constant) and isinstance(val_node.value, str):
                    parts.append(val_node.value)
                elif isinstance(val_node, ast.FormattedValue):
                    parts.append(f"{{{slot_idx}}}")
                    slot_idx += 1
            if slot_idx > 0:
                tmpl = "".join(parts)
                _emit_str(tmpl, allow_tpl=True)
            return

        if isinstance(node, ast.BinOp):
            if isinstance(node.op, ast.Mod) and isinstance(node.left, ast.Constant) and isinstance(node.left.value, str):
                tmpl = _convert_pct_template(node.left.value)
                if tmpl:
                    _emit_str(tmpl, allow_tpl=True)
                return
            if isinstance(node.op, ast.Add) and in_ui_context:
                tmpl_add = _convert_add_template(node)
                if tmpl_add:
                    _emit_str(tmpl_add, allow_tpl=True)
                    return

        if isinstance(node, ast.Return):
            if in_ui_context and isinstance(node.value, ast.Constant) and isinstance(node.value.value, str):
                _emit_str(node.value.value)
                return
            if node.value is not None:
                _walk(node.value, in_ui_context=in_ui_context)
            return

        if isinstance(node, ast.Dict):
            if in_ui_context:
                for v in node.values:
                    if v is not None:
                        if isinstance(v, ast.Constant) and isinstance(v.value, str):
                            _emit_str(v.value)
                        else:
                            _walk(v, in_ui_context=True)
            return

        if isinstance(node, (ast.Tuple, ast.List)):
            if in_ui_context:
                for elt in node.elts:
                    if isinstance(elt, ast.Constant) and isinstance(elt.value, str):
                        _emit_str(elt.value)
                    else:
                        _walk(elt, in_ui_context=True)
            return

        if isinstance(node, ast.Assign):
            tgt_tainted = in_ui_context
            if not tgt_tainted:
                for tgt in node.targets:
                    if isinstance(tgt, ast.Name) and _is_tainted_name(tgt.id):
                        tgt_tainted = True
                    elif isinstance(tgt, ast.Attribute) and _is_tainted_name(tgt.attr):
                        tgt_tainted = True
            if tgt_tainted:
                if isinstance(node.value, ast.Constant) and isinstance(node.value.value, str):
                    _emit_str(node.value.value)
                    return
                _walk(node.value, in_ui_context=True)
                return

        if isinstance(node, ast.Constant) and isinstance(node.value, str) and in_ui_context:
            _emit_str(node.value)
            return

        for child in ast.iter_child_nodes(node):
            _walk(child, in_ui_context=in_ui_context)

    _walk(tree, in_ui_context=in_screen_context)
    return found


def _harvest_game_data_files(game_dir: str) -> List[str]:
    """
    สแกนไฟล์ข้อมูลภายนอกใน game/ แบบ Universal (.json, .csv, .yaml/.yml)
    ดึงเฉพาะฟิลด์ข้อความแสดงผลภายใต้คีย์ UI มาตรฐาน (name, title, description, label, caption, ...)
    """
    results: List[str] = []
    skip_fn_tokens = ("template", "manifest", "schema", "package", "tsconfig", "jsconfig", "save", "persistent")

    def _add_data_val(raw_val: str) -> None:
        if not raw_val:
            return
        if _RENPY_FMT_TAG_RE.search(raw_val):
            for seg in _strip_renpy_fmt_tags_into_segments(raw_val):
                results.append(seg)
        elif _is_human_ui_copy(raw_val, allow_template=True):
            results.append(raw_val.strip())

    def _walk_obj(obj: Any) -> None:
        if isinstance(obj, dict):
            for k, v in obj.items():
                k_low = str(k).strip().lower()
                if k_low in _DATA_DISPLAYABLE_KEYS and isinstance(v, str):
                    _add_data_val(v)
                elif isinstance(v, (dict, list)):
                    _walk_obj(v)
        elif isinstance(obj, list):
            for item in obj:
                if isinstance(item, (dict, list)):
                    _walk_obj(item)

    for root, dirs, files in os.walk(game_dir):
        dirs[:] = [d for d in dirs if d.lower() not in ("tl", "cache", "__pycache__", "saves", "python-packages")]
        for fn in sorted(files):
            low = fn.lower()
            if any(tok in re.split(r"[^a-z0-9]+", os.path.splitext(low)[0]) for tok in skip_fn_tokens):
                continue
            fp = os.path.join(root, fn)
            if low.endswith(".json"):
                try:
                    with open(fp, "r", encoding="utf-8-sig", errors="ignore") as f:
                        _walk_obj(json.load(f))
                except Exception:
                    continue
            elif low.endswith(".csv"):
                try:
                    with open(fp, "r", encoding="utf-8-sig", errors="ignore") as f:
                        rows = list(csv.reader(f))
                    if len(rows) > 1:
                        hdr = [c.strip().lower() for c in rows[0]]
                        disp_cols = [idx for idx, h in enumerate(hdr) if h in _DATA_DISPLAYABLE_KEYS]
                        for r in rows[1:]:
                            for c_idx in disp_cols:
                                if c_idx < len(r) and _is_human_ui_copy(r[c_idx], allow_template=True):
                                    results.append(r[c_idx].strip())
                except Exception:
                    continue
            elif low.endswith((".yaml", ".yml")):
                try:
                    import yaml  # type: ignore
                    with open(fp, "r", encoding="utf-8-sig", errors="ignore") as f:
                        _walk_obj(yaml.safe_load(f))
                except Exception:
                    # Fallback อ่านคู่ key: "value" โดยไม่ต้องพึ่ง PyYAML
                    try:
                        re_kv = re.compile(r'^\s*([A-Za-z_]\w*)\s*:\s*(?:"((?:[^"\\]|\\.)+)"|\'((?:[^\'\\]|\\.)+)\'|(.+))$')
                        with open(fp, "r", encoding="utf-8-sig", errors="ignore") as f:
                            for ln in f:
                                m = re_kv.match(ln.strip())
                                if m and m.group(1).lower() in _DATA_DISPLAYABLE_KEYS:
                                    v_str = (m.group(2) or m.group(3) or m.group(4) or "").strip()
                                    if _is_human_ui_copy(v_str, allow_template=True):
                                        results.append(v_str)
                    except Exception:
                        pass
    return results


def sync_extra_ui_strings_to_tl(
    game_dir: str,
    tl_dir: str,
    out_dir: Optional[str] = None,
) -> int:
    """
    สแกนข้อความ UI, `use <screen>(...)`, `input: default`, Python return/container/f-string/% templates,
    และไฟล์ข้อมูล `.json` ใน `game/` ทั้งหมดที่ Ren'Py SDK ปกติไม่สกัด
    สร้างเป็น placeholder `old "..." / new "..."` ใน `tl/<lang>/atf_extra_strings.rpy`
    เพื่อให้ Stage 3g (`prepare-table`) ดึงเข้า `.csv` -> `translate` แปล -> `export` ฉีดกลับตามโฟลว์มาตรฐาน 100%
    """
    import shutil
    from atf.renpy.display_auditor import audit_and_wrap_renpy_scripts

    if not game_dir or not os.path.isdir(game_dir) or not tl_dir or not os.path.isdir(tl_dir):
        return 0

    lang_name = os.path.basename(os.path.normpath(tl_dir))

    # รัน Pre-SDK Display-Sink Wrapper + Viewport Guard อัตโนมัติเพื่อให้สคริปต์ .rpy ครอบ _() ครบทุกจุดแม้เคย Generate tl/ ไปแล้ว
    try:
        audit_and_wrap_renpy_scripts(
            game_dir=game_dir,
            out_dir=out_dir,
            wrap=True,
            inject_lang_menu=False,
            lang_name=lang_name,
        )
    except Exception as exc:
        print(f"⚠️ [Ren'Py Audit Sync] ข้ามการครอบอัตโนมัติบางส่วน: {exc}")

    tainted_symbols = _build_ui_taint_set(game_dir)

    extra_strings: List[str] = []
    seen_extra = set()

    def _add_str(s: str) -> None:
        val = (s or "").strip()
        if not val or val in seen_extra:
            return
        # ข้ามนิพจน์โค้ด/เงื่อนไข Python สากล (เช่น func('arg') == 'val' หรือ func('arg')) โดยไม่เจาะจงชื่อฟังก์ชันเกม
        if re.fullmatch(r"[A-Za-z_]\w*\s*\([^)]*\)(?:\s*(?:==|!=|<=|>=|<|>|\bin\b|\band\b|\bor\b).*)?", val):
            return
        if " == " in val or " != " in val:
            return
        seen_extra.add(val)
        extra_strings.append(val)

    re_any_wrapped = re.compile(r'\b__?\(\s*(?:"((?:[^"\\]|\\.)+)"|\'((?:[^\'\\]|\\.)+)\')\s*\)')
    re_show_text = re.compile(r'^[ \t]*show\s+text\s+(?:"((?:[^"\\]|\\.)+)"|\'((?:[^\'\\]|\\.)+)\')', re.MULTILINE)
    re_renpy_text_disp = re.compile(r'\b(?:Text|ParameterizedText)\s*\(\s*(?!__?\(\s*)(?:"((?:[^"\\]|\\.)+)"|\'((?:[^\'\\]|\\.)+)\')')
    re_dollar_py = re.compile(r'^([ \t]*)\$\s+(.+)$', re.MULTILINE)
    skip_dirs = {"tl", "cache", "__pycache__", "saves", "python-packages", "lib"}

    for root, dirs, files in os.walk(game_dir):
        dirs[:] = [d for d in dirs if d.lower() not in skip_dirs]
        for fn in sorted(files):
            low = fn.lower()
            if low.startswith("actioneditor") or not low.endswith((".rpy", ".py")):
                continue
            fp = os.path.join(root, fn)
            try:
                with open(fp, "r", encoding="utf-8", errors="ignore") as f:
                    content = f.read()
            except Exception:
                continue

            # 1. เก็บสตริงทุกจุดที่ครอบ _("...") หรือ __("...") ในไฟล์ .rpy/.py (ปลอด Hardcode ชื่อฟังก์ชันเฉพาะเกม 100%)
            for m in re_any_wrapped.finditer(content):
                raw_w = m.group(1) if m.group(1) is not None else (m.group(2) or "")
                unesc_w = RenpyTlParser.unescape_renpy_str(raw_w)
                if _is_human_ui_copy(unesc_w, allow_template=True):
                    _add_str(unesc_w)

            if low.endswith(".py"):
                for s_hit in _harvest_python_ast_strings(content, tainted_symbols=tainted_symbols, in_screen_context=False):
                    _add_str(s_hit)
                continue

            # 1.5 เก็บข้อความจากคำสั่ง `show text "..."` และ `Text("...")` (โดยแยกแท็ก {size}/{color} ออกให้ตรงกับ token ตอน Render)
            for sm_txt in re_show_text.finditer(content):
                raw_st = sm_txt.group(1) if sm_txt.group(1) is not None else (sm_txt.group(2) or "")
                unesc_st = RenpyTlParser.unescape_renpy_str(raw_st)
                for seg_st in _strip_renpy_fmt_tags_into_segments(unesc_st):
                    _add_str(seg_st)
            for tm_disp in re_renpy_text_disp.finditer(content):
                raw_td = tm_disp.group(1) if tm_disp.group(1) is not None else (tm_disp.group(2) or "")
                unesc_td = RenpyTlParser.unescape_renpy_str(raw_td)
                for seg_td in _strip_renpy_fmt_tags_into_segments(unesc_td):
                    _add_str(seg_td)

            # 2. สแกน Python Blocks และบรรทัด `$ ...` ใน .rpy ด้วย Taint-Guided AST
            for head_indent, dedented in _extract_python_blocks(content):
                # หาก python: มีการเยื้องย่อหน้า (head_indent > 0) แปลว่าอยู่ภายใน screen หรือ label
                for s_hit in _harvest_python_ast_strings(dedented, tainted_symbols=tainted_symbols, in_screen_context=(head_indent > 0)):
                    _add_str(s_hit)
            for dm in re_dollar_py.finditer(content):
                head_indent = len(dm.group(1).expandtabs(4))
                stmt_line = dm.group(2).strip()
                if stmt_line and not stmt_line.startswith("#"):
                    for s_hit in _harvest_python_ast_strings(stmt_line, tainted_symbols=tainted_symbols, in_screen_context=(head_indent > 0)):
                        _add_str(s_hit)

    # 3. สแกนไฟล์ข้อมูลภายนอกใน game/ (.json, .csv, .yaml/.yml) แบบ Universal
    for d_str in _harvest_game_data_files(game_dir):
        _add_str(d_str)

    # 4. สแกน Inline Quoted Speakers (เช่น "Mr. Kazo" "...") จากไฟล์ tl/ รองรับทุกภาษาต้นฉบับ
    re_tl_quoted_spk = re.compile(r'^\s*"((?:[^"\\]|\\.)+)"\s+"', re.MULTILINE)
    for root, _, files in os.walk(tl_dir):
        for fn in files:
            if not fn.lower().endswith(".rpy") or fn in ("atf_extra_strings.rpy", "atf_glossary_names.rpy", "atf_runtime_i18n.rpy", "atf_thai_font.rpy"):
                continue
            try:
                with open(os.path.join(root, fn), "r", encoding="utf-8", errors="ignore") as f:
                    tl_txt = f.read()
                for m in re_tl_quoted_spk.finditer(tl_txt):
                    spk_val = RenpyTlParser.unescape_renpy_str(m.group(1)).strip()
                    if spk_val and not spk_val.startswith("[") and not re.search(r"[\u0e00-\u0e7f]", spk_val):
                        _add_str(spk_val)
            except Exception:
                continue

    if not extra_strings:
        return 0

    existing_olds = set()
    old_re = re.compile(r'^\s*old\s+"((?:[^"\\]|\\.)*)"\s*$')
    for root, _, files in os.walk(tl_dir):
        for fn in files:
            if not fn.lower().endswith(".rpy") or fn in ("atf_extra_strings.rpy", "atf_glossary_names.rpy"):
                continue
            try:
                with open(os.path.join(root, fn), "r", encoding="utf-8", errors="ignore") as f:
                    for line in f:
                        m = old_re.match(line)
                        if m:
                            existing_olds.add(RenpyTlParser.unescape_renpy_str(m.group(1)))
            except Exception:
                continue

    missing = [s for s in extra_strings if s not in existing_olds]
    if not missing:
        return 0

    rpy_path = os.path.join(tl_dir, "atf_extra_strings.rpy")
    # คงคำแปลเดิมไว้หากเคยมีอยู่ใน atf_extra_strings.rpy แล้ว
    existing_trans: Dict[str, str] = {}
    if os.path.exists(rpy_path):
        try:
            for e in RenpyTlParser.parse_tl_file(rpy_path, "atf_extra_strings.rpy"):
                if e.initial and e.initial != e.original:
                    existing_trans[e.original] = e.initial
        except Exception:
            pass

    lines = [
        f"## ATF Extra UI & Default Name Strings (Synced into CSV for Translation)",
        f"translate {lang_name} strings:",
        "",
    ]
    for s in missing:
        esc_old = RenpyTlParser.escape_renpy_str(s, quote='"')
        new_val = existing_trans.get(s, s)
        esc_new = RenpyTlParser.escape_renpy_str(new_val, quote='"')
        lines.append(f'    old "{esc_old}"')
        lines.append(f'    new "{esc_new}"')
        lines.append("")

    tmp_p = rpy_path + ".tmp"
    with open(tmp_p, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines))
    os.replace(tmp_p, rpy_path)
    print(f"📋 [Ren'Py Stage 3g] เพิ่มสตริง UI/Default ({len(missing)} รายการ) เข้า {rpy_path} เพื่อดึงลง .csv")
    return len(missing)


def _load_renpy_translation_memory(
    out_csv: Optional[str],
    out_dir: Optional[str] = None,
    fresh: bool = False,
) -> Dict[str, Any]:
    """
    โหลดคลังคำแปลเดิมจาก processed_dialogues_v3.csv ตัวล่าสุดเป็น Single Source of Truth
    (ใช้ backup/repaired เฉพาะกรณีที่ยังไม่มี out_csv เท่านั้น)
    เมื่อฟลัชฟรช (fresh=True) จะโหลดข้อมูลมาทั้งหมด แต่จะไม่ใช้ cached ค่าที่อาจเก่าหรือผิดพลาด
    จับคู่แบบเข้มงวดด้วยบริบท 4 ระดับ + คิวลำดับ (ไม่จับคู่ด้วย Original ลอยๆ ข้ามตัวละคร):
      1. (fn, role, spk, lst, tp, note, orig)
      2. (fn, role, spk, lst, tp, orig)
      3. (fn, spk, orig)
      4. (role, spk, lst, tp, orig)
    """
    from collections import defaultdict, deque

    k_exact_note: Dict[Tuple[str, str, str, str, str, str, str], Any] = defaultdict(deque)
    k_ctx: Dict[Tuple[str, str, str, str, str, str], Any] = defaultdict(deque)
    k_ctx_last: Dict[Tuple[str, str, str, str, str, str], str] = {}
    k_fn_spk: Dict[Tuple[str, str, str, str, str], str] = {}
    k_role_ctx: Dict[Tuple[str, str, str, str, str], str] = {}
    triad_saved: Dict[Tuple[str, str, str, str], Tuple[str, str]] = {}
    triad_saved_by_text: Dict[Tuple[str, str, str], Tuple[str, str]] = {}
    triad_saved_full: Dict[Tuple[str, str], Tuple[str, str, str]] = {}
    seen_orig_locs: Set[Tuple[str, str]] = set()

    csv_p = None
    if out_csv and os.path.exists(out_csv):
        csv_p = out_csv
    elif out_dir:
        for fn in ("processed_dialogues_v3_repaired.csv", "processed_dialogues_v3.backup.csv"):
            p = os.path.join(out_dir, fn)
            if os.path.exists(p):
                csv_p = p
                break

    if csv_p:
        try:
            with open(csv_p, "r", encoding="utf-8-sig", errors="ignore") as f:
                rows = list(csv.reader(f))
        except Exception:
            rows = []

        if len(rows) > 1:
            hdr = [c.strip().lower() for c in rows[0]]
            o_idx = hdr.index("original") if "original" in hdr else 0
            i_idx = hdr.index("initial") if "initial" in hdr else 1
            r_idx = hdr.index("role") if "role" in hdr else -1
            s_idx = hdr.index("speaker") if "speaker" in hdr else -1
            l_idx = hdr.index("listener") if "listener" in hdr else -1
            t_idx = hdr.index("third_person") if "third_person" in hdr else -1
            f_idx = hdr.index("filename") if "filename" in hdr else -1
            n_idx = hdr.index("note") if "note" in hdr else -1

            for r in rows[1:]:
                if len(r) <= max(o_idx, i_idx):
                    continue
                orig = unprotect_csv_cell(r[o_idx])
                init = unprotect_csv_cell(r[i_idx])
                if is_spreadsheet_error(init):
                    init = ""
                if not orig:
                    continue
                role = r[r_idx].strip() if r_idx != -1 and len(r) > r_idx else ""
                spk = r[s_idx].strip() if s_idx != -1 and len(r) > s_idx else ""
                lst = r[l_idx].strip() if l_idx != -1 and len(r) > l_idx else "None"
                tp = r[t_idx].strip() if t_idx != -1 and len(r) > t_idx else "None"
                fn = r[f_idx].strip().replace("\\", "/") if f_idx != -1 and len(r) > f_idx else ""
                note = r[n_idx].strip() if n_idx != -1 and len(r) > n_idx else ""

                if fn and (lst != "None" or tp != "None"):
                    triad_saved.setdefault((fn, spk, orig, note), (lst, tp))
                    if spk and spk != lst:
                        triad_saved_by_text.setdefault((fn, spk, orig), (lst, tp))
                if fn and spk and spk not in ("None", "System", "Untagged") and spk != lst:
                    triad_saved_full.setdefault((fn, orig), (spk, lst, tp))

                if not init or not init.strip():
                    continue
                # FIX D-009: Skip [linea_txt!q] dynamic substitution rows
                # These are variable-only say strings that are not translatable units
                if orig.strip() == "[linea_txt!q]":
                    continue
                k_exact_note[(fn, role, spk, lst, tp, note, orig)].append(init)
                k_ctx[(fn, role, spk, lst, tp, orig)].append(init)
                k_ctx_last.setdefault((fn, role, spk, lst, tp, orig), init)
                if fn:
                    k_fn_spk.setdefault((fn, spk, lst, tp, orig), init)
                    seen_orig_locs.add((fn, orig))
                k_role_ctx.setdefault((role, spk, lst, tp, orig), init)

    return {
        "k_exact_note": k_exact_note,
        "k_ctx": k_ctx,
        "k_ctx_last": k_ctx_last,
        "k_fn_spk": k_fn_spk,
        "k_role_ctx": k_role_ctx,
        "triad_saved": triad_saved,
        "triad_saved_by_text": triad_saved_by_text,
        "triad_saved_full": triad_saved_full,
        "seen_orig_locs": seen_orig_locs,
    }


def _load_renpy_triad_lookup(
    manifest: Dict[str, Any],
    out_dir: Optional[str] = None,
) -> Tuple[Dict[Tuple[str, int], Dict[str, Any]], Dict[Tuple[str, str], Dict[str, Any]]]:
    """
    โหลด triad_resolution_map.json และ scene_packets.json เพื่อนำ Speaker / Listener / Third_Person
    มาเติมลงในคอลัมน์ของ processed_dialogues_v3.csv เฉพาะแถว Dialogue:
    - จับคู่ด้วย (tl_file, tl_line) และ (tl_file, clean_text) เพื่อไม่ให้เลข Row ที่เลื่อนทำข้อมูลเพี้ยน
    """
    tlas_dir = manifest.get("output_tlas_dir") or (os.path.join(out_dir, "tlas") if out_dir else "")
    triad_by_row: Dict[str, Dict[str, Any]] = {}
    triad_by_loc: Dict[Tuple[str, int], Dict[str, Any]] = {}
    triad_by_text: Dict[Tuple[str, str], Dict[str, Any]] = {}

    if not tlas_dir:
        print("[Triad Merge] output_tlas_dir is not configured; Listener/Third_Person cannot be merged into the table.")
        return triad_by_loc, triad_by_text

    triad_path = os.path.join(tlas_dir, "triad_resolution_map.json")
    if not os.path.exists(triad_path):
        print(f"[Triad Merge] Triad map is missing: {triad_path}")
        return triad_by_loc, triad_by_text

    try:
        with open(triad_path, "r", encoding="utf-8-sig") as f:
            raw_triad = json.load(f) or {}
        if isinstance(raw_triad, dict):
            triad_by_row = {str(k): v for k, v in raw_triad.items() if isinstance(v, dict)}
        else:
            raise ValueError("triad map root must be an object keyed by CSV row")
    except Exception:
        print(f"[Triad Merge] Could not read a valid triad map: {triad_path}")
        return triad_by_loc, triad_by_text

    # [ADR-020] หาก triad_resolution_map.json มี Content-Key ('original') ฝังอยู่ ให้ผูกตรงด้วย (tl_file, original) ก่อนเสมอ
    has_content_keys = False
    for t_entry in triad_by_row.values():
        t_orig = str(t_entry.get("original") or "").strip()
        t_tlf = str(t_entry.get("tl_file") or "").replace("\\", "/")
        if t_orig and t_tlf:
            has_content_keys = True
            triad_by_text.setdefault((t_tlf, t_orig), t_entry)

    # ผูก (tl_file, tl_line) และ (tl_file, clean_text) ผ่าน scene_packets.json พร้อม Row-Shift Guard
    for sp_cand in (manifest.get("output_scenes_json"), os.path.join(tlas_dir, "scene_packets.json")):
        if sp_cand and os.path.exists(sp_cand):
            try:
                with open(sp_cand, "r", encoding="utf-8-sig") as f:
                    sp_data = json.load(f) or {}
                locked_checked = 0
                locked_mismatched = 0
                cand_loc: Dict[Tuple[str, int], Dict[str, Any]] = {}
                cand_txt: Dict[Tuple[str, str], Dict[str, Any]] = {}
                for pkt in sp_data.get("packets", []):
                    for d in pkt.get("dialogues", []):
                        r_key = str(d.get("csv_row") or d.get("row_idx") or "")
                        tl_f = str(d.get("tl_file") or "").replace("\\", "/")
                        tl_l = int(d.get("tl_line") or 0)
                        c_txt = str(d.get("clean_text") or d.get("raw_text") or "").strip()
                        if r_key in triad_by_row and tl_f:
                            t_ent = triad_by_row[r_key]
                            t_orig = str(t_ent.get("original") or "").strip()
                            if t_orig and c_txt and t_orig != c_txt:
                                locked_checked += 1
                                locked_mismatched += 1
                                continue
                            d_spk = str(d.get("speaker") or "").strip()
                            t_spk = str(t_ent.get("speaker") or "").strip()
                            if d.get("speaker_locked") and d_spk and t_spk:
                                locked_checked += 1
                                if d_spk != t_spk:
                                    locked_mismatched += 1
                            if tl_l > 0:
                                cand_loc[(tl_f, tl_l)] = t_ent
                            if c_txt and (tl_f, c_txt) not in cand_txt:
                                cand_txt[(tl_f, c_txt)] = t_ent
                # Row-Shift Guard: หากเลขแถวใน triad_resolution_map.json เลื่อนจนขัดแย้งกับ Locked Speaker > 10%
                # ห้ามนำเลขแถวที่เลื่อนมาทับเด็ดขาด เพื่อป้องกัน Speaker/Listener พังทั้งเกม!
                if not has_content_keys and locked_checked >= 20 and (locked_mismatched / locked_checked) > 0.10:
                    print(
                        f"🛑 [Triad Row-Shift Guard] ตรวจพบเลขแถวใน triad_resolution_map.json เลื่อนไม่ตรงกับ scene_packets.json "
                        f"(Locked Speaker ขัดแย้ง {locked_mismatched:,}/{locked_checked:,} แถว = {locked_mismatched / locked_checked * 100:.1f}%)!"
                    )
                    print("   👉 ยกเลิกการจับคู่ Triad ด้วยเลขแถวเก่า และสลับไปกู้คืน Triad ด้วย Content-Key (Filename, Original) จาก Translation Memory แทน")
                    break
                triad_by_loc.update(cand_loc)
                for k_ct, v_ct in cand_txt.items():
                    triad_by_text.setdefault(k_ct, v_ct)
                if triad_by_loc or triad_by_text:
                    break
            except Exception:
                print(f"[Triad Merge] Could not read scene packets for triad row alignment: {sp_cand}")

    if triad_by_row and not (triad_by_loc or triad_by_text):
        print("[Triad Merge] Map is valid, but no scene-packet rows matched it; table generation will preserve unknown triads.")

    return triad_by_loc, triad_by_text


def run_renpy_prepare_table(manifest: Dict[str, Any], fresh: bool = False) -> str:
    """[Stage 3g - Ren'Py] สร้างตารางแปล 10 มิติ (_enriched.csv) จาก game/tl/<lang>/*.rpy"""
    ensure_renpy_tl_dir(manifest)
    game_dir = manifest.get("renpy_game_dir") or manifest.get("game_data_directory") or manifest.get("game_directory")
    tl_dir = manifest.get("renpy_tl_dir")
    out_csv = manifest.get("output_processed_csv")
    out_dir = manifest.get("output_dir")

    # โหลดคลังคำแปลเดิมจาก processed_dialogues_v3.csv ตัวล่าสุดเป็นหลัก
    # เมื่อระบุ --fresh ให้ยังคงโหลด Translation Memory ไว้ แต่จะไม่ใช้ cached ค่าเก่า
    # เพื่อให้ Initial column ยังคงได้รับการรักษา (Fix D-005)
    tm_data = _load_renpy_translation_memory(out_csv, out_dir=out_dir, fresh=bool(fresh))
    if fresh:
        print("🔄 [Ren'Py Stage 3g --fresh] โหมด Fresh: รักษาคอลัมน์ Initial ไว้ แต่รีเซ็ต Triad Cache")
    triad_by_loc, triad_by_text = _load_renpy_triad_lookup(manifest, out_dir=out_dir)

    sync_extra_ui_strings_to_tl(game_dir, tl_dir, out_dir=out_dir)

    resolver = RenpyCharacterResolver(game_dir)
    py_resolver = RenpyPythonSpeakerResolver(
        game_dir, resolver.char_var_map, canonicalize=resolver.canonicalize
    )
    if py_resolver.text_to_ground_truth:
        print(f"🐍 [Ren'Py Python AST] สกัด Ground-Truth Speaker จากโมดูล .py สำเร็จ: {len(py_resolver.text_to_ground_truth):,} ประโยค")
    lang_name = os.path.basename(os.path.normpath(tl_dir)) if tl_dir else "Thai"
    py_total, py_added = sync_py_data_strings_to_tl(game_dir, lang_name=lang_name, apply=True, resolver=resolver)
    if py_total > 0 and py_added > 0:
        print(f"🐍 [Python Data-Driven TL] ซิงค์ข้อความจาก init python: -> tl/{lang_name}/atf_py_data.rpy: {py_total:,} รายการ (ใหม่ {py_added:,})")
    entries = RenpyTlParser.parse_tl_dir(tl_dir, resolver=resolver)

    py_data_items, py_user_map = extract_py_data_items(game_dir, resolver=resolver)
    py_data_by_text = {}
    for pit in py_data_items:
        py_data_by_text.setdefault(pit.original, pit)

    header = [
        "Original", "Initial", "Displayable", "Role",
        "Speaker", "Listener", "Third_Person",
        "Filename", "Row", "Note"
    ]

    os.makedirs(os.path.dirname(out_csv), exist_ok=True)
    if os.path.exists(out_csv) and out_dir:
        import datetime, shutil
        csv_bak_dir = os.path.join(out_dir, "backups", "csv")
        os.makedirs(csv_bak_dir, exist_ok=True)
        ts_bak = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        bak_csv = os.path.join(csv_bak_dir, f"processed_dialogues_v3_{ts_bak}.bak.csv")
        shutil.copy2(out_csv, bak_csv)
        print(f"💾 [Ren'Py Stage 3g] สำรอง .csv เดิมไว้ที่: {bak_csv}")

    # [Single Source of Truth] โหลด Speaker & Role ที่ Stage 3a (scene_packets.json) สกัดไว้
    out_tlas = manifest.get("output_tlas_dir")
    scenes_path = manifest.get("output_scenes_json") or (os.path.join(out_tlas, "scene_packets.json") if out_tlas else "")
    if not scenes_path or not os.path.exists(scenes_path):
        scenes_path = run_renpy_prepare_scenes(manifest)
    scene_entry_lookup: Dict[Tuple[str, int], Tuple[str, bool]] = {}
    protagonist_name = ""
    if scenes_path and os.path.exists(scenes_path):
        try:
            with open(scenes_path, "r", encoding="utf-8-sig") as sf:
                s_doc = json.load(sf) or {}
            if isinstance(s_doc, dict):
                top_lead = str(s_doc.get("active_party_leader") or "").strip()
                if top_lead and top_lead not in ("None", "Player", "Protagonist", "System"):
                    protagonist_name = top_lead
            for pkt in s_doc.get("packets", []) if isinstance(s_doc, dict) else []:
                if not protagonist_name and isinstance(pkt, dict):
                    cand_lead = str(pkt.get("active_party_leader") or "").strip()
                    if cand_lead and cand_lead not in ("None", "Player", "Protagonist", "System"):
                        protagonist_name = cand_lead
                for dlg in pkt.get("dialogues", []) if isinstance(pkt, dict) else []:
                    tl_f = str(dlg.get("tl_file") or "").replace("\\", "/")
                    tl_l = int(dlg.get("tl_line") or 0)
                    if tl_f and tl_l:
                        scene_entry_lookup[(tl_f, tl_l)] = (
                            str(dlg.get("speaker") or "").strip(),
                            bool(dlg.get("is_choice")),
                        )
        except Exception:
            pass

    tmp_csv = out_csv + ".tmp"
    restored_from_tm = 0
    triad_applied = 0
    with open(tmp_csv, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(header)
        for e in entries:
            displayable = "Yes" if e.original.strip() else "No"
            note = f"renpy_tl:{e.tl_file}:{e.tl_line}"
            norm_file = e.tl_file.replace("\\", "/")

            spk_val = e.speaker_canonical
            lis_val = "None"
            third_val = "None"
            row_role = e.role
            is_carried = os.path.basename(norm_file).startswith("atf_carried_")
            is_py_data = os.path.basename(norm_file).startswith("atf_py_data")
            if is_carried or is_py_data:
                # อย่าสืบทอด "System" จาก tl_parser (string block default) สำหรับไฟล์เนื้อเรื่อง
                spk_val = ""
            scene_hit = scene_entry_lookup.get((norm_file, e.tl_line))
            if scene_hit:
                s_spk, s_is_choice = scene_hit
                if s_spk:
                    spk_val = s_spk
                if s_is_choice:
                    row_role = "Choice/Story"
                elif is_py_data:
                    pit = py_data_by_text.get(e.original)
                    row_role = pit.role if pit else ("Dialogue/Story" if spk_val else "Narration/Story")
            elif is_py_data:
                pit = py_data_by_text.get(e.original)
                if pit:
                    row_role = pit.role
                    spk_val = pit.speaker or ("None" if row_role == "Narration/Story" else "")
            # ผูก Triad ให้แถว dialogue, atf_carried_* และ atf_py_data* (ห้ามผูกให้ UI/String ทั่วไป)
            if e.entry_type == "dialogue" or is_carried or is_py_data:
                triad_hit = triad_by_loc.get((norm_file, e.tl_line)) or triad_by_text.get((norm_file, e.original.strip()))
                if triad_hit:
                    t_spk = str(triad_hit.get("speaker") or "")
                    if takes_triad_speaker(spk_val, t_spk, is_carried):
                        spk_val = t_spk
                    lis_val = str(triad_hit.get("listener") or "None")
                    third_val = str(triad_hit.get("third_person") or "None")
                    t_role = str(triad_hit.get("role") or "")
                    if (is_carried or is_py_data) and row_role != "Choice/Story":
                        if t_role == "Dialogue":
                            row_role = "Dialogue/Story"
                        elif t_role == "Monologue":
                            row_role = "Narration/Story"
                    if lis_val != "None" or third_val != "None" or ((is_carried or is_py_data) and spk_val not in ("", "System")):
                        triad_applied += 1
                if tm_data and (lis_val == "None" and third_val == "None"):
                    saved_lt = (
                        tm_data["triad_saved"].get((norm_file, spk_val, e.original, note))
                        or tm_data.get("triad_saved_by_text", {}).get((norm_file, spk_val, e.original))
                    )
                    if saved_lt:
                        lis_val, third_val = saved_lt
                    elif (not spk_val or spk_val in ("None", "System")) and (norm_file, e.original) in tm_data.get("triad_saved_full", {}):
                        f_spk, f_lis, f_tp = tm_data["triad_saved_full"][(norm_file, e.original)]
                        spk_val, lis_val, third_val = f_spk, f_lis, f_tp
                # Logical Guard: แปลง Listener 'Protagonist' -> ชื่อตัวเอกจริง, ห้าม Speaker == Listener และกรองชื่อซ้ำออกจาก Third_Person
                if lis_val == "Protagonist" and protagonist_name and spk_val not in ("", "None", "System"):
                    lis_val = protagonist_name
                if spk_val and spk_val == lis_val and lis_val not in ("Self", "None", ""):
                    lis_val = "None"
                raw_third_val = third_val
                if third_val not in ("None", ""):
                    lis_parts_set = {
                        p.strip() for p in lis_val.split(",")
                        if p.strip() and p.strip() not in ("None", "Self", "Group")
                    }
                    clean_tp = [
                        p.strip() for p in third_val.split(",")
                        if p.strip() and p.strip() != "None"
                        and p.strip() != spk_val
                        and p.strip() not in lis_parts_set
                    ]
                    third_val = ", ".join(dict.fromkeys(clean_tp)) if clean_tp else "None"
            else:
                raw_third_val = third_val

            # ยึดคำแปลจาก processed_dialogues_v3.csv ตัวล่าสุดเป็นหลักก่อนเสมอ (ไม่เอา .rpy เก่า/ติด \u200b มาทับ)
            # ผูก TM Key กับ Triad เต็ม (Speaker, Listener, Third_Person) เพื่อ invalidate อัตโนมัติเมื่อ Triad เปลี่ยน (D-007)
            tm_hit = None
            if tm_data and e.original.strip():
                third_candidates = [third_val] if raw_third_val == third_val else [third_val, raw_third_val]
                for tp_cand in third_candidates:
                    k1 = (norm_file, row_role, spk_val, lis_val, tp_cand, note, e.original)
                    k2 = (norm_file, row_role, spk_val, lis_val, tp_cand, e.original)
                    k3 = (norm_file, spk_val, lis_val, tp_cand, e.original)
                    k4 = (row_role, spk_val, lis_val, tp_cand, e.original)
                    if tm_data["k_exact_note"][k1]:
                        tm_hit = tm_data["k_exact_note"][k1].popleft()
                    elif tm_data["k_ctx"][k2]:
                        tm_hit = tm_data["k_ctx"][k2].popleft()
                    else:
                        tm_hit = (
                            tm_data["k_ctx_last"].get(k2)
                            or tm_data["k_fn_spk"].get(k3)
                            or tm_data["k_role_ctx"].get(k4)
                        )
                    if tm_hit is not None:
                        break
            if tm_hit is not None:
                init_val = tm_hit
                restored_from_tm += 1
            elif tm_data and (norm_file, e.original) in tm_data.get("seen_orig_locs", set()):
                # แถวนี้เคยอยู่ใน CSV เดิมแล้วแต่ TM ไม่ตรง (เช่น Speaker/Listener/Third_Person เปลี่ยน)
                # ห้ามดึงคำแปลเก่าจาก tl/*.rpy กลับมา เพื่อให้ translate --empty-only แปลซ่อมให้ถูกตัวละคร
                init_val = ""
            else:
                # เฉพาะแถวใหม่ที่ยังไม่มีใน .csv เท่านั้น: ค่อยดึงจาก tl/*.rpy (ล้าง \u200b ออก)
                clean_rpy_init = (e.initial or "").replace("\u200b", "")
                init_val = clean_rpy_init if (clean_rpy_init.strip() and clean_rpy_init.strip() != e.original.strip()) else ""
            writer.writerow([
                protect_csv_cell(e.original),
                protect_csv_cell(init_val),
                displayable,
                row_role,
                spk_val,
                lis_val,
                third_val,
                e.tl_file,
                str(e.tl_line),
                note,
            ])
    os.replace(tmp_csv, out_csv)

    if triad_applied > 0:
        print(f"🎭 [Ren'Py Triad Merge] ผูกข้อมูล Listener & Third_Person จาก triad_resolution_map.json สำเร็จ: {triad_applied:,} แถว")
    if restored_from_tm > 0:
        print(f"♻️ [Ren'Py Translation Memory] กู้คืนคำแปลเดิมที่ตรงกันข้าม Row อัตโนมัติ: {restored_from_tm:,} แถว")
    print(f"✅ [Ren'Py Stage 3g] สร้างตารางแปล 10 มิติสำเร็จ: {len(entries):,} แถว -> {out_csv}")
    _post_stage_self_check("prepare-table", out_csv=out_csv, restored_from_tm=restored_from_tm)
    return out_csv


def scan_renpy_game_fonts(game_dir: str) -> List[Dict[str, Any]]:
    """
    สแกนไฟล์ .rpy และไฟล์ฟอนต์ (.ttf/.otf/.ttc/.woff) ทั้งหมดใน game_dir (ไม่รวม game/tl/)
    เพื่อระบุฟอนต์ทุกตัวที่เกมเรียกใช้ พร้อมจำแนกน้ำหนัก (Bold vs Regular) สำหรับแทนที่แบบ 1-ต่อ-1
    """
    import re

    if not game_dir or not os.path.isdir(game_dir):
        return []

    font_entries: Dict[str, Dict[str, Any]] = {}
    gui_font_vars: Dict[str, str] = {}

    def _register_font(ref: str, source: str, gui_var: str = "") -> None:
        ref_clean = ref.strip().replace("\\", "/")
        if not ref_clean:
            return
        base = os.path.basename(ref_clean).lower()
        # ข้ามฟอนต์ Emoji (เช่น TwemojiCOLRv0.ttf) เพื่อไม่ให้แท็ก {emoji} เสียหาย
        if "emoji" in base:
            return
        if gui_var:
            gui_font_vars[gui_var] = ref_clean
        # คง DejaVuSans ไว้เป็นฟอนต์สำรองสัญลักษณ์/ลูกศรใน FontGroup (แต่เก็บ gui_var ข้างบนไว้สลับเป็น FontGroup)
        if base.startswith("dejavusans"):
            return
        is_bold = any(k in base for k in ("bold", "heavy", "black", "semibold", "demibold", "bd."))
        if ref_clean not in font_entries:
            font_entries[ref_clean] = {
                "ref": ref_clean,
                "basename": os.path.basename(ref_clean),
                "is_bold": is_bold,
                "sources": set(),
                "gui_vars": set(),
            }
        font_entries[ref_clean]["sources"].add(source)
        if gui_var:
            font_entries[ref_clean]["gui_vars"].add(gui_var)

    # จับตัวแปร gui.<any_name> ทุกตัวที่ชี้ไปยังไฟล์ฟอนต์ (รวมชื่อที่ไม่มีคำว่า font เช่น gui.walls_serif_italic)
    re_gui_font = re.compile(r'define\s+gui\.([A-Za-z_][A-Za-z0-9_]*)\s*=\s*["\']([^"\']+\.(?:ttf|otf|ttc|woff2?))["\']', re.IGNORECASE)
    re_style_font = re.compile(r'\bfont\s+["\']([^"\']+\.(?:ttf|otf|ttc|woff2?))["\']', re.IGNORECASE)
    re_inline_font = re.compile(r'\{font=([^}\s]+\.(?:ttf|otf|ttc|woff2?))\}', re.IGNORECASE)
    re_fontgroup = re.compile(r'\.add\(\s*["\']([^"\']+\.(?:ttf|otf|ttc|woff2?))["\']', re.IGNORECASE)

    for root, dirs, files in os.walk(game_dir):
        dirs[:] = [d for d in dirs if d.lower() not in ("tl", "cache", "__pycache__")]
        rel_dir = os.path.relpath(root, game_dir).replace("\\", "/")
        for fn in files:
            low = fn.lower()
            full_p = os.path.join(root, fn)
            rel_p = fn if rel_dir == "." else f"{rel_dir}/{fn}"

            if low.endswith((".ttf", ".otf", ".ttc", ".woff", ".woff2")):
                _register_font(rel_p, "disk_asset")
            elif low.endswith(".rpy"):
                try:
                    with open(full_p, "r", encoding="utf-8", errors="ignore") as f:
                        content = f.read()
                except Exception:
                    continue
                for m in re_gui_font.finditer(content):
                    _register_font(m.group(2), rel_p, gui_var=m.group(1))
                for m in re_style_font.finditer(content):
                    _register_font(m.group(1), rel_p)
                for m in re_inline_font.finditer(content):
                    _register_font(m.group(1), rel_p)
                for m in re_fontgroup.finditer(content):
                    _register_font(m.group(1), rel_p)

    results = []
    for item in sorted(font_entries.values(), key=lambda x: x["ref"].lower()):
        results.append({
            "ref": item["ref"],
            "basename": item["basename"],
            "is_bold": item["is_bold"],
            "sources": sorted(item["sources"]),
            "gui_vars": sorted(item["gui_vars"]),
        })
    return results


def ensure_renpy_thai_font(
    tl_dir: str,
    game_dir: Optional[str] = None,
    dry_run: bool = False,
) -> Optional[str]:
    """
    สแกนฟอนต์ทั้งหมดที่เกมเรียกใช้จริง -> ติดตั้งฟอนต์ไทย (Regular + Bold) ลงใน game/tl/<lang>/fonts/
    -> สร้าง atf_thai_font.rpy เพื่อแทนที่แบบฟอนต์ต่อฟอนต์ (1-to-1) ผ่าน config.font_replacement_map,
    gui.*_font และ style.* เฉพาะเมื่อตั้งค่าเกมเป็นภาษา <lang> (เช่น Thai)
    """
    import shutil

    if not tl_dir or not os.path.exists(tl_dir):
        return None

    if not game_dir:
        abs_tl = os.path.abspath(tl_dir)
        parent_tl = os.path.dirname(abs_tl)
        if os.path.basename(parent_tl).lower() == "tl":
            game_dir = os.path.dirname(parent_tl)

    lang_name = os.path.basename(os.path.normpath(tl_dir))
    fonts_dir = os.path.join(tl_dir, "fonts")

    # 1. ค้นหาฟอนต์ภาษาไทยทั้ง Regular และ Bold
    regular_candidates = [
        r"C:\Windows\Fonts\LeelawUI.ttf",
        r"C:\Windows\Fonts\leelawad.ttf",
        r"C:\Windows\Fonts\tahoma.ttf",
        "/usr/share/fonts/truetype/tlwg/Sarabun-Regular.ttf",
        "/usr/share/fonts/truetype/noto/NotoSansThai-Regular.ttf",
    ]
    bold_candidates = [
        r"C:\Windows\Fonts\leelawdb.ttf",
        r"C:\Windows\Fonts\tahomabd.ttf",
        "/usr/share/fonts/truetype/tlwg/Sarabun-Bold.ttf",
        "/usr/share/fonts/truetype/noto/NotoSansThai-Bold.ttf",
    ]

    src_reg = next((p for p in regular_candidates if os.path.exists(p)), None)
    src_bold = next((p for p in bold_candidates if os.path.exists(p)), None) or src_reg

    if not src_reg:
        print("⚠️ [Ren'Py Font] ไม่พบฟอนต์ภาษาไทยบนระบบ — กรุณาวางไฟล์ .ttf/.otf ใน", fonts_dir)
        return None

    reg_name = os.path.basename(src_reg)
    bold_name = os.path.basename(src_bold)

    if not dry_run:
        os.makedirs(fonts_dir, exist_ok=True)
        for src_p, fn in ((src_reg, reg_name), (src_bold, bold_name)):
            dst_p = os.path.join(fonts_dir, fn)
            if not os.path.exists(dst_p):
                shutil.copy2(src_p, dst_p)

    rel_reg = f"tl/{lang_name}/fonts/{reg_name}"
    rel_bold = f"tl/{lang_name}/fonts/{bold_name}"

    # 2. สแกนฟอนต์ทั้งหมดที่เกมเรียกใช้จริงเพื่อทำ 1-to-1 Font Replacement Map
    discovered_fonts = scan_renpy_game_fonts(game_dir) if game_dir else []
    print(f"🔍 [Ren'Py Font Scanner] ตรวจพบฟอนต์ในเกมทั้งหมด {len(discovered_fonts)} รายการ:")

    map_keys_and_targets: List[Tuple[str, bool, bool, str]] = []
    seen_keys = set()

    for f_info in discovered_fonts:
        target_thai = rel_bold if f_info["is_bold"] else rel_reg
        weight_lbl = "Bold" if f_info["is_bold"] else "Regular"
        print(f"   🔄 [1-to-1] {f_info['ref']} ({weight_lbl}) -> {target_thai}")

        for key_name in {f_info["ref"], f_info["basename"]}:
            for b_flag in (False, True):
                for i_flag in (False, True):
                    tgt = rel_bold if (f_info["is_bold"] or b_flag) else rel_reg
                    k_tuple = (key_name, b_flag, i_flag)
                    if k_tuple not in seen_keys:
                        seen_keys.add(k_tuple)
                        map_keys_and_targets.append((key_name, b_flag, i_flag, tgt))

    # สแกนตัวแปร gui.<var> ทั้งหมดในเกมที่ชี้ไปยังไฟล์ฟอนต์ (รวม DejaVuSans และตัวแปร custom เช่น walls_serif_italic)
    custom_gui_vars: List[Tuple[str, bool]] = []
    if game_dir and os.path.isdir(game_dir):
        re_all_gui_fonts = re.compile(
            r'define\s+gui\.([A-Za-z_][A-Za-z0-9_]*)\s*=\s*["\']([^"\']+\.(?:ttf|otf|ttc|woff2?))["\']',
            re.IGNORECASE,
        )
        seen_gv = set()
        for root, dirs, files in os.walk(game_dir):
            dirs[:] = [d for d in dirs if d.lower() not in ("tl", "cache", "__pycache__")]
            for fn in sorted(files):
                if not fn.lower().endswith(".rpy"):
                    continue
                try:
                    with open(os.path.join(root, fn), "r", encoding="utf-8", errors="ignore") as f:
                        txt_g = f.read()
                    for mg in re_all_gui_fonts.finditer(txt_g):
                        gvar, gref = mg.group(1), mg.group(2)
                        gbase = os.path.basename(gref).lower()
                        if "emoji" in gbase or gvar in seen_gv:
                            continue
                        seen_gv.add(gvar)
                        g_bold = any(k in gbase for k in ("bold", "heavy", "black", "semibold", "demibold", "bd."))
                        custom_gui_vars.append((gvar, g_bold))
                except Exception:
                    continue

    # กำหนดฟอนต์ผ่าน FontGroup (ไทย+ละตินใช้ LeelawUI / สัญลักษณ์ลูกศรใช้ DejaVuSans ป้องกันกรอบสี่เหลี่ยม 100%)
    gui_bold_vars = {gv for f_info in discovered_fonts if f_info["is_bold"] for gv in f_info["gui_vars"]}
    fg_text_expr = "_atf_fg_bold" if "text_font" in gui_bold_vars else "_atf_fg_reg"
    fg_name_expr = "_atf_fg_bold" if "name_text_font" in gui_bold_vars else "_atf_fg_reg"
    fg_iface_expr = "_atf_fg_bold" if "interface_text_font" in gui_bold_vars else "_atf_fg_reg"

    core_styles = (
        ("default", fg_text_expr),
        ("gui_text", fg_iface_expr),
        ("say_dialogue", fg_text_expr),
        ("say_label", fg_name_expr),
        ("button_text", fg_iface_expr),
        ("choice_button_text", fg_text_expr),
        ("label_text", fg_iface_expr),
        ("prompt_text", fg_iface_expr),
        ("notify_text", fg_iface_expr),
        ("input", fg_iface_expr),
    )

    rpy_lines = [
        f"## ATF Universal 1-to-1 Thai Font & Symbol Fallback Hook (Auto-generated)",
        f"## Discovered {len(discovered_fonts)} game font(s) + {len(custom_gui_vars)} gui font var(s); activates ONLY when language == '{lang_name}'",
        "init -1 python:",
        "    _atf_orig_gui_fonts = {}",
        "    _atf_orig_style_fonts = {}",
        "    _atf_orig_style_props = {}",
        "",
        f"translate {lang_name} python:",
        f'    _atf_fg_reg = FontGroup().add("{rel_reg}", 0x0E00, 0x0E7F).add("{rel_reg}", 0x0020, 0x024F).add("{rel_reg}", 0x2000, 0x206F).add("DejaVuSans.ttf", 0x0000, 0xFFFF)',
        f'    _atf_fg_bold = FontGroup().add("{rel_bold}", 0x0E00, 0x0E7F).add("{rel_bold}", 0x0020, 0x024F).add("{rel_bold}", 0x2000, 0x206F).add("DejaVuSans.ttf", 0x0000, 0xFFFF)',
    ]
    all_gv_names = {"text_font", "name_text_font", "interface_text_font", "button_text_font", "choice_button_text_font"} | {gv for gv, _ in custom_gui_vars}
    for gv_save in sorted(all_gv_names):
        rpy_lines.append(f'    if "{gv_save}" not in _atf_orig_gui_fonts and hasattr(gui, "{gv_save}"):')
        rpy_lines.append(f'        _atf_orig_gui_fonts["{gv_save}"] = getattr(gui, "{gv_save}")')

    rpy_lines.extend([
        f"    gui.text_font = {fg_text_expr}",
        f"    gui.name_text_font = {fg_name_expr}",
        f"    gui.interface_text_font = {fg_iface_expr}",
        f"    gui.button_text_font = {fg_iface_expr}",
        f"    gui.choice_button_text_font = {fg_text_expr}",
    ])
    for gvar, g_bold in custom_gui_vars:
        if gvar in ("text_font", "name_text_font", "interface_text_font", "button_text_font", "choice_button_text_font"):
            continue
        rpy_lines.append(f"    gui.{gvar} = {'_atf_fg_bold' if g_bold else '_atf_fg_reg'}")

    for st_name, st_fg in core_styles:
        rpy_lines.append(f'    if hasattr(style, "{st_name}"):')
        rpy_lines.append(f'        if "{st_name}" not in _atf_orig_style_fonts:')
        rpy_lines.append(f'            _atf_orig_style_fonts["{st_name}"] = getattr(style.{st_name}, "font", None)')
        rpy_lines.append(f"        style.{st_name}.font = {st_fg}")
    rpy_lines.extend([
        '    if hasattr(style, "gui_text"):',
        '        if "gui_text_ls" not in _atf_orig_style_props:',
        '            _atf_orig_style_props["gui_text_ls"] = getattr(style.gui_text, "line_spacing", 0)',
        "        style.gui_text.line_spacing = -2",
        '    if hasattr(style, "button_text"):',
        '        if "button_text_ls" not in _atf_orig_style_props:',
        '            _atf_orig_style_props["button_text_ls"] = getattr(style.button_text, "line_spacing", 0)',
        '        if "button_text_layout" not in _atf_orig_style_props:',
        '            _atf_orig_style_props["button_text_layout"] = getattr(style.button_text, "layout", "tex")',
        "        style.button_text.line_spacing = -2",
        '        style.button_text.layout = "subtitle"',
    ])
    for k_name, b_flag, i_flag, tgt in map_keys_and_targets:
        rpy_lines.append(
            f'    config.font_replacement_map["{k_name}", {b_flag}, {i_flag}] = ("{tgt}", False, {i_flag})'
        )
    rpy_lines.extend([
        "    try:",
        "        renpy.style.rebuild()",
        "    except Exception:",
        "        pass",
        "",
        "translate None python:",
        "    for _gv, _orig_f in list(_atf_orig_gui_fonts.items()):",
        "        setattr(gui, _gv, _orig_f)",
    ])
    for k_name, b_flag, i_flag, _ in map_keys_and_targets:
        rpy_lines.append(f'    config.font_replacement_map.pop(("{k_name}", {b_flag}, {i_flag}), None)')
    rpy_lines.extend([
        "    if _atf_orig_gui_fonts or _atf_orig_style_fonts:",
        '        _atf_fallback_font = _atf_orig_gui_fonts.get("interface_text_font") or _atf_orig_gui_fonts.get("text_font") or "DejaVuSans.ttf"',
        '        for _st_n in ("default", "gui_text", "say_dialogue", "say_label", "button_text", "choice_button_text", "label_text", "prompt_text", "notify_text", "input"):',
        "            if hasattr(style, _st_n):",
        '                _orig_sf = _atf_orig_style_fonts.get(_st_n) or _atf_fallback_font',
        '                setattr(getattr(style, _st_n), "font", _orig_sf)',
        '        if hasattr(style, "gui_text"):',
        '            _orig_gls = _atf_orig_style_props.get("gui_text_ls", 0)',
        '            style.gui_text.line_spacing = _orig_gls if isinstance(_orig_gls, (int, float)) else 0',
        '        if hasattr(style, "button_text"):',
        '            _orig_bls = _atf_orig_style_props.get("button_text_ls", 0)',
        '            style.button_text.line_spacing = _orig_bls if isinstance(_orig_bls, (int, float)) else 0',
        '            _orig_bly = _atf_orig_style_props.get("button_text_layout")',
        '            style.button_text.layout = _orig_bly if _orig_bly in ("tex", "subtitle", "greedy", "nobreak") else "tex"',
        "        try:",
        "            renpy.style.rebuild()",
        "        except Exception:",
        "            pass",
        "",
    ])

    rpy_path = os.path.join(tl_dir, "atf_thai_font.rpy")
    if not dry_run:
        tmp_rpy = rpy_path + ".tmp"
        with open(tmp_rpy, "w", encoding="utf-8", newline="\n") as f:
            f.write("\n".join(rpy_lines))
        os.replace(tmp_rpy, rpy_path)
        print(f"🔤 [Ren'Py Font] ติดตั้งฟอนต์ไทย ({reg_name}, {bold_name}) และสคริปต์สลับฟอนต์ 1:1 -> {rpy_path}")
    return rpy_path


def _thai_first_consonant(word: str) -> str:
    """ดึงพยัญชนะตัวแรกสุดตามกฎ [RULE_THAI_STUTTERING_INVARIANT] (ข้ามสระนำ เ แ โ ไ ใ)"""
    for ch in word:
        if ch in ("เ", "แ", "โ", "ไ", "ใ"):
            continue
        if "\u0e01" <= ch <= "\u0e2e":
            return ch
    return word[0] if word else ""


def _load_glossary_character_map(glossary_path: Optional[str]) -> Dict[str, str]:
    """โหลดคู่ชื่อตัวละคร {eng_name: th_name} จาก tlas_glossary.json (Zero Hardcode)"""
    if not glossary_path or not os.path.exists(glossary_path):
        return {}
    try:
        with open(glossary_path, "r", encoding="utf-8") as f:
            data = json.load(f)
    except Exception:
        return {}
    char_map: Dict[str, str] = {}
    for section in ("Characters", "Places", "Items", "Terms"):
        sec_data = data.get(section)
        if not isinstance(sec_data, dict):
            continue
        for eng, info in sec_data.items():
            if not isinstance(info, dict):
                continue
            th = str(info.get("th") or "").strip()
            if eng and th and eng.strip() != th:
                char_map[eng.strip()] = th
    return char_map


def _translate_stuttered_or_punctuated_name(text: str, name_map: Dict[str, str]) -> Optional[str]:
    """
    แปลงชื่อตัวละครเดี่ยวหรือชื่อที่พูดตะกุกตะกัก/มีเครื่องหมายวรรคตอน (เช่น H-Haruto~, T-Tanaka. . ., Taro?)
    ให้เป็นภาษาไทยตาม [RULE_THAI_STUTTERING_INVARIANT]
    """
    raw = text.strip()
    if not raw:
        return None
    if raw in name_map:
        return name_map[raw]

    # รูปแบบ: [เครื่องหมายเปิด][X-]<Name>[เครื่องหมายท้าย เช่น ~ . . . ? ! ♡]
    m = re.match(r'^([\"\'\u201c\u300c]?)(?:([A-Za-z])-)?([A-Za-z]+)([^A-Za-z]*)$', raw)
    if not m:
        return None
    lead_q, stutter_ch, base_name, tail = m.groups()
    th_name = name_map.get(base_name)
    if not th_name:
        # ลอง match แบบ case-insensitive
        low_base = base_name.lower()
        for k, v in name_map.items():
            if k.lower() == low_base:
                th_name = v
                break
    if not th_name:
        return None

    if stutter_ch:
        c = _thai_first_consonant(th_name)
        translated = f"{c}-{th_name}"
    else:
        translated = th_name

    # คงเครื่องหมายคำพูดปิดท้ายถ้ามี
    return f"{lead_q}{translated}{tail}"


_RENPY_SELF_CLOSING_TAGS = frozenset({"w", "p", "nw", "fast", "done", "clear", "space", "vspace", "image"})
_RENPY_PAIRED_TAGS = frozenset({
    "a", "alpha", "alt", "art", "b", "color", "cps", "font", "i", "k",
    "noalt", "outlinecolor", "plain", "rb", "rt", "s", "shader", "size", "u",
})


def _sanitize_renpy_text_tags(orig: str, text: str) -> str:
    """
    Universal Ren'Py Text Tag Sanitizer & Zero-Crash Guard:
    1. ลบช่องว่างแปลกปลอมภายในแท็ก `{ i }` -> `{i}`, `{/i }` -> `{/i}`, `{ color = #fff }` -> `{color=#fff}`
       และตัวแปร `[ protagonist ]` -> `[protagonist]`
    2. ตรวจสอบชื่อแท็กทั้งหมดเทียบกับ Built-in Tags ของ Ren'Py + Custom Tags ที่ปรากฏจริงใน `orig` (เช่น `{emoji}`)
       ตัดแท็กหลอนที่ไม่มีอยู่จริงทิ้งเพื่อกัน `Exception: Unknown text tag`
    3. ตรวจสมดุลคู่แท็กเปิด-ปิดด้วย Stack ปิดแท็กที่ลืมปิดและตัดแท็กปิดเกิน/สลับลำดับเพื่อกัน `Closing text tag does not match`
    4. ป้องกัน `{` เดี่ยวที่ไม่มี `}` ปิด (Unterminated text tag)
    """
    if not text or ("{" not in text and "[" not in text):
        return text

    # 1. ลบช่องว่างแปลกปลอมภายในแท็ก {...} และตัวแปร [...]
    res = re.sub(r'\{\s*/\s*([A-Za-z_][A-Za-z0-9_]*)\s*\}', r'{/\1}', text)
    res = re.sub(r'\{\s*([A-Za-z_][A-Za-z0-9_]*)\s*\}', r'{\1}', res)
    res = re.sub(r'\{\s*([A-Za-z_][A-Za-z0-9_]*)\s*=\s*([^}]+?)\s*\}', r'{\1=\2}', res)
    res = re.sub(r'\[\s*([A-Za-z_][A-Za-z0-9_.]*(?:![a-z]+)?(?::[^\]]+)?)\s*\]', r'[\1]', res)

    if "{" not in res:
        return res

    # 2. รวบรวม Custom Tags, Numeric Placeholders และ Bare Format Slots จากต้นฉบับ orig (Zero Hardcode)
    orig_custom_tags: Set[str] = set()
    orig_paired_custom: Set[str] = set()
    orig_bare_tokens: Set[str] = set()
    orig_num_slots: Set[str] = set()
    orig_has_empty_brace = bool(orig and "{}" in orig)
    if orig and "{" in orig:
        for om in re.finditer(r'\{\{(?=\S)|\}\}|\{(/?)([A-Za-z_][A-Za-z0-9_]*)(=[^}]*)?\}|\{(\d+)\}', orig):
            if om.group(4) is not None:
                orig_num_slots.add(om.group(4))
            elif om.group(2):
                t_nm = om.group(2)
                orig_custom_tags.add(t_nm)
                if om.group(1) == "/":
                    orig_paired_custom.add(t_nm)
                elif om.group(3) is None:
                    orig_bare_tokens.add(t_nm)

    # หากในต้นฉบับมี {name} แบบไม่มี {...=...} และไม่มี {/name} คู่กัน แสดงว่าเป็น Python .format() placeholder ไม่ใช่ Ren'Py paired tag
    orig_unclosed_placeholders = orig_bare_tokens - orig_paired_custom
    allowed_tags = _RENPY_SELF_CLOSING_TAGS | _RENPY_PAIRED_TAGS | orig_custom_tags
    paired_tags = (_RENPY_PAIRED_TAGS | orig_paired_custom) - orig_unclosed_placeholders

    # 3. เดินตรวจทุกแท็ก {...} พร้อม Stack เช็กสมดุลเปิด-ปิด
    tok_re = re.compile(r'\{\{|\}\}|\{[^}]*\}')
    out_parts: List[str] = []
    open_stack: List[str] = []
    last_pos = 0

    for m in tok_re.finditer(res):
        if m.start() > last_pos:
            out_parts.append(res[last_pos:m.start()])
        tok = m.group(0)
        last_pos = m.end()

        if tok in ("{{", "}}") or tok.startswith("{#") or (tok == "{}" and orig_has_empty_brace):
            out_parts.append(tok)
            continue

        inner = tok[1:-1]
        if inner.isdigit() and inner in orig_num_slots:
            out_parts.append(tok)
            continue

        m_tag = re.match(r'^(/?)([A-Za-z_][A-Za-z0-9_]*)(?:=(.*))?$', inner)
        if not m_tag:
            # แท็กผิดรูป (เช่น มีช่องว่างกลางชื่อหรือข้อความไทยใน {...}) -> escape เป็น {{...}} เพื่อไม่ให้เกมแครช
            out_parts.append("{" + tok + "}")
            continue

        is_close = (m_tag.group(1) == "/")
        t_name = m_tag.group(2)
        if t_name not in allowed_tags:
            # ตัดแท็กหลอนที่ไม่มีใน Ren'Py และไม่มีในต้นฉบับทิ้ง
            continue

        if t_name in paired_tags:
            if not is_close:
                open_stack.append(t_name)
                out_parts.append(tok)
            else:
                if t_name in open_stack:
                    # ปิดแท็กที่ซ้อนอยู่ข้างในให้เรียบร้อยตามลำดับ LIFO ก่อนปิดแท็กนี้
                    while open_stack:
                        top = open_stack.pop()
                        out_parts.append(f"{{/{top}}}")
                        if top == t_name:
                            break
                # ถ้าไม่มีแท็กเปิดคู่กัน ให้ตัดแท็กปิดเกินทิ้ง
        else:
            if not is_close:
                out_parts.append(tok)

    if last_pos < len(res):
        tail = res[last_pos:]
        # ป้องกัน '{' เดี่ยวที่ไม่มี '}' ปิดท้ายประโยค
        if "{" in tail:
            tail = tail.replace("{", "{{")
        out_parts.append(tail)

    while open_stack:
        out_parts.append(f"{{/{open_stack.pop()}}}")

    return "".join(out_parts)


def enforce_glossary_names_in_csv(csv_path: str, glossary_path: Optional[str], dry_run: bool = False) -> int:
    """
    ตรวจสอบและซ่อมแซมชื่อตัวละคร/คำศัพท์จาก tlas_glossary.json รวมถึงซ่อมแซมแท็ก Ren'Py ที่เสียหายใน CSV:
    1. แถวที่ Initial == Original หรือว่าง และเป็นชื่อตัวละคร/ชื่อตะกุกตะกัก (เช่น Taro, H-Haruto~)
    2. แถวที่แปลไทยแล้วแต่ยังมีชื่อตัวละครภาษาอังกฤษปนอยู่ (นอกแท็ก [...] และ {...})
    3. ซ่อมแท็กควบคุมเกมที่เสียหาย (`{ i }`, `{/i }`, แท็กไม่ปิด, แท็กหลอน, `\fi`, HTML `<a>`) เพื่อกันเกมแครช 100%
    """
    if not csv_path or not os.path.exists(csv_path):
        return 0
    name_map = _load_glossary_character_map(glossary_path)

    with open(csv_path, "r", encoding="utf-8-sig", errors="ignore") as f:
        rows = list(csv.reader(f))
    if len(rows) <= 1:
        return 0

    header = [c.strip().lower() for c in rows[0]]
    orig_idx = header.index("original") if "original" in header else 0
    init_idx = header.index("initial") if "initial" in header else 1
    disp_idx = header.index("displayable") if "displayable" in header else -1

    # เรียงชื่อจากยาวไปสั้นเพื่อไม่ให้คำสั้นทับคำยาว
    sorted_names = sorted(name_map.keys(), key=len, reverse=True)
    word_pat = re.compile(r'\b(' + '|'.join(re.escape(n) for n in sorted_names) + r')\b') if sorted_names else None
    # ซ่อมคำสะกดผิดภาษาไทยที่พยัญชนะ 'อ' ตกกลางสระจากชื่อใน Glossary แบบไดนามิก (เช่น ชื่อที่มี ีอา -> หลุดเป็น ีา)
    thai_drop_o_repairs: List[Tuple[str, str]] = []
    seen_drop = set()
    for th_val in set(name_map.values()):
        if re.search(r"[\u0e34\u0e35\u0e36\u0e37]อ\u0e32", th_val):
            corrupted = re.sub(r"([\u0e34\u0e35\u0e36\u0e37])อ(\u0e32)", r"\1\2", th_val)
            if corrupted != th_val and corrupted not in seen_drop:
                seen_drop.add(corrupted)
                thai_drop_o_repairs.append((corrupted, th_val))
    # แยกแท็ก [...] และ {...} เพื่อไม่ให้ไปแก้ชื่อตัวแปร Ren'Py เช่น [k], {color=#fff}
    tag_split_pat = re.compile(r'(\[[^\]]+\]|\{[^}]+\})')

    fixed_count = 0
    for r in rows[1:]:
        if len(r) <= max(orig_idx, init_idx):
            continue
        if disp_idx != -1 and len(r) > disp_idx and r[disp_idx].strip().lower() == "no":
            continue

        orig = r[orig_idx]
        init = r[init_idx].replace("\u200b", "")
        new_val = init

        # กรณี 1: ยังไม่ได้แปล (ว่าง หรือ Initial == Original)
        if name_map and (not init.strip() or init.strip() == orig.strip()):
            cand = _translate_stuttered_or_punctuated_name(orig, name_map)
            if cand and cand != init:
                new_val = cand

        # กรณี 2: แปลเป็นไทยแล้ว (หรือเพิ่งแก้) แต่ยังมีชื่ออังกฤษหลงเหลืออยู่นอกแท็ก
        if word_pat is not None and re.search(r'[\u0e00-\u0e7f]', new_val) and word_pat.search(new_val):
            parts = tag_split_pat.split(new_val)
            for idx_p, part in enumerate(parts):
                if not part or tag_split_pat.fullmatch(part):
                    continue
                parts[idx_p] = word_pat.sub(lambda m: name_map.get(m.group(1), m.group(1)), part)
            new_val = "".join(parts)

        # กรณี 2b: ซ่อมคำสะกดผิดภาษาไทยที่พยัญชนะ 'อ' ตกจากชื่อใน Glossary (เช่น มีา -> มีอา)
        if thai_drop_o_repairs and re.search(r'[\u0e00-\u0e7f]', new_val):
            for bad_th, good_th in thai_drop_o_repairs:
                if bad_th in new_val:
                    new_val = new_val.replace(bad_th, good_th)

        # กรณี 3: ซ่อมแท็กควบคุมเกม [...] หรือ {...} ที่ถูกตัดขึ้นบรรทัดใหม่ (\n) ตรงกลางแท็ก (เช่น [ren\npy.license!t])
        if "[" in new_val or "{" in new_val:
            new_val = re.sub(
                r'\[[^\]]*?\n[^\]]*?\]',
                lambda m: m.group(0).replace("\r", "").replace("\n", ""),
                new_val,
            )
            new_val = re.sub(
                r'\{[^}]*?\n[^}]*?\}',
                lambda m: m.group(0).replace("\r", "").replace("\n", ""),
                new_val,
            )

        # กรณี 4: คืนวงเล็บ [var] ที่ AI เผลอทำหล่น (เช่น Original มี [k] แต่คำแปลไทยกลายเป็น k)
        orig_vars = re.findall(r'\[([A-Za-z_][A-Za-z0-9_.]*)\]', orig)
        if orig_vars and re.search(r'[\u0e00-\u0e7f]', new_val):
            for vname in set(orig_vars):
                if f"[{vname}]" not in new_val and re.search(rf'(?<![A-Za-z0-9_\[]){re.escape(vname)}(?![A-Za-z0-9_\]])', new_val):
                    parts_v = tag_split_pat.split(new_val)
                    v_pat = re.compile(rf'(?<![A-Za-z0-9_\[]){re.escape(vname)}(?![A-Za-z0-9_\]])')
                    for idx_p, part in enumerate(parts_v):
                        if not part or tag_split_pat.fullmatch(part):
                            continue
                        parts_v[idx_p] = v_pat.sub(f"[{vname}]", part)
                    new_val = "".join(parts_v)

        # กรณี 5: ซ่อมแท็ก \fi...\fi / \fb...\fb ที่หลุดมาจาก RPGM ให้เป็น {i}...{/i} / {b}...{/b} สำหรับ Ren'Py
        if "\\fi" in new_val or "\x0ci" in new_val:
            new_val = new_val.replace("\x0ci", "\\fi")
            new_val = re.sub(r'\\fi(.*?)\\fi', r'{i}\1{/i}', new_val, flags=re.DOTALL)
        if "\\fb" in new_val or "\x0cb" in new_val:
            new_val = new_val.replace("\x0cb", "\\fb")
            new_val = re.sub(r'\\fb(.*?)\\fb', r'{b}\1{/b}', new_val, flags=re.DOTALL)

        # กรณี 6: ซ่อมแท็กลิงก์ HTML <a href="...">...</a> ที่ AI เผลอแปลง ให้กลับเป็น Ren'Py {a=...}...{/a}
        if "<a " in new_val.lower() and "</a>" in new_val.lower():
            new_val = re.sub(
                r'<a\s+href=["\']([^"\']+)["\']\s*>(.*?)</a>',
                r'{a=\1}\2{/a}',
                new_val,
                flags=re.IGNORECASE | re.DOTALL,
            )

        # กรณี 7: Universal Ren'Py Text Tag Sanitizer (ซ่อม `{ i }`, `{/i }`, แท็กไม่ปิด, แท็กหลอน, `{` เดี่ยว) กันเกมแครช 100%
        if new_val and ("{" in new_val or "[" in new_val):
            new_val = _sanitize_renpy_text_tags(orig, new_val)

        if new_val != init:
            r[init_idx] = new_val
            fixed_count += 1

    if fixed_count > 0 and not dry_run:
        tmp_p = csv_path + ".tmp"
        with open(tmp_p, "w", encoding="utf-8", newline="") as f:
            writer = csv.writer(f)
            writer.writerows(rows)
        os.replace(tmp_p, csv_path)
        print(f"🛠️ [Ren'Py Glossary Enforcer] ซ่อมชื่อตัวละครที่ยังเป็นภาษาอังกฤษใน CSV สำเร็จ: {fixed_count:,} แถว")

    return fixed_count


def ensure_renpy_glossary_names_in_tl(
    tl_dir: str,
    glossary_path: Optional[str],
    dry_run: bool = False,
) -> int:
    """
    สแกนหา old "<Name>" ใน tl/<lang>/*.rpy ที่ยังเป็นภาษาอังกฤษอยู่ และสร้าง atf_glossary_names.rpy
    เฉพาะชื่อตัวละครจาก tlas_glossary.json ที่ยังไม่เคยมีอยู่ในไฟล์ tl/ (ป้องกัน Duplicate Translation Error)
    """
    name_map = _load_glossary_character_map(glossary_path)
    if not name_map or not tl_dir or not os.path.isdir(tl_dir):
        return 0

    lang_name = os.path.basename(os.path.normpath(tl_dir))
    existing_olds = set()
    old_re = re.compile(r'^\s*old\s+"((?:[^"\\]|\\.)*)"\s*$')

    for root, _, files in os.walk(tl_dir):
        for fn in files:
            if not fn.lower().endswith(".rpy") or fn == "atf_glossary_names.rpy":
                continue
            fp = os.path.join(root, fn)
            try:
                with open(fp, "r", encoding="utf-8", errors="ignore") as f:
                    for line in f:
                        m = old_re.match(line)
                        if m:
                            existing_olds.add(RenpyTlParser.unescape_renpy_str(m.group(1)))
            except Exception:
                continue

    missing_names = [
        (eng, th) for eng, th in sorted(name_map.items())
        if eng not in existing_olds
        and not re.search(r"[\u0e00-\u0e7f]", eng)
        and (_CJK_HANGUL_RE.search(eng) or len(eng) >= 2)
    ]
    rpy_path = os.path.join(tl_dir, "atf_glossary_names.rpy")
    if not missing_names:
        if not dry_run and os.path.exists(rpy_path):
            try:
                os.remove(rpy_path)
            except Exception:
                pass
        return 0

    lines = [
        f"## ATF Universal Character & Default Name Strings (Auto-generated)",
        f"translate {lang_name} strings:",
        "",
    ]
    for eng, th in missing_names:
        esc_e = RenpyTlParser.escape_renpy_str(eng, quote='"')
        esc_t = RenpyTlParser.escape_renpy_str(th, quote='"')
        lines.append(f'    old "{esc_e}"')
        lines.append(f'    new "{esc_t}"')
        lines.append("")

    if not dry_run:
        tmp_p = rpy_path + ".tmp"
        with open(tmp_p, "w", encoding="utf-8", newline="\n") as f:
            f.write("\n".join(lines))
        os.replace(tmp_p, rpy_path)
        print(f"🏷️ [Ren'Py Glossary Strings] เพิ่มคำแปลชื่อตัวละคร/ค่า Default ({len(missing_names)} รายการ) -> {rpy_path}")

    return len(missing_names)


def _load_speaker_map_from_csv(csv_path: Optional[str]) -> Dict[str, str]:
    """สร้าง speaker_map จากคอลัมน์ Original -> Initial ใน .csv โดยตรง (Single Source of Truth)"""
    speaker_map: Dict[str, str] = {}
    if not csv_path or not os.path.exists(csv_path):
        return speaker_map
    try:
        with open(csv_path, "r", encoding="utf-8-sig", errors="ignore") as f:
            rows = list(csv.reader(f))
    except Exception:
        return speaker_map
    if len(rows) <= 1:
        return speaker_map
    hdr = [c.strip().lower() for c in rows[0]]
    o_idx = hdr.index("original") if "original" in hdr else 0
    i_idx = hdr.index("initial") if "initial" in hdr else 1
    for r in rows[1:]:
        if len(r) <= max(o_idx, i_idx):
            continue
        orig = r[o_idx].strip()
        init = r[i_idx].strip()
        if orig and init and init != orig:
            speaker_map[orig] = init
    return speaker_map


def ensure_renpy_runtime_i18n(
    tl_dir: str,
    game_dir: Optional[str] = None,
    glossary_path: Optional[str] = None,
    dry_run: bool = False,
) -> Optional[str]:
    """
    สร้างสคริปต์ `tl/<lang>/atf_runtime_i18n.rpy` (Universal Multilingual Runtime Text & Template Hook):
    ผูกเข้ากับ `config.replace_text` ของ Ren'Py เพื่อแปลข้อความที่สร้างแบบไดนามิกตอนรันเกมอัตโนมัติ (Zero State Mutation):
    1. ตัวแปรใน Screen ที่ไม่ใส่ `!t` (รองรับทุกภาษาต้นฉบับ EN/EU/RU/JP/CN/KR)
    2. แม่แบบประโยคไดนามิก (f-string / `%` / `.format` / `+` / `[var]`)
    3. ชื่อตัวแปรผู้เล่น/ตัวละครที่ถูกแทนค่า `[var]` ลงในประโยคไทยแล้ว โดยไม่ต้องแก้ค่าตัวแปร State ใน Python
    4. ข้อความคั่นหลายส่วน และป้องกันสัญลักษณ์ลูกศร/เรขาคณิต (`←`, `▶`, `◇`, `◆`, `✕`) กลายเป็นสี่เหลี่ยม
    """
    if not tl_dir or not os.path.isdir(tl_dir):
        return None

    lang_name = os.path.basename(os.path.normpath(tl_dir))
    ph_re = re.compile(r'\{(\d+)\}|\[([A-Za-z_][A-Za-z0-9_]*)(?:![a-z]+)?(?::[^\]]+)?\]')

    compiled_rules: List[Tuple[int, str, List[Tuple[str, Any]]]] = []
    plain_tag_map: Dict[str, str] = {}
    tl_exact_strings: Dict[str, str] = {}
    seen_rx = set()

    for root, _, files in os.walk(tl_dir):
        for fn in sorted(files):
            if not fn.lower().endswith(".rpy") or fn in ("atf_runtime_i18n.rpy", "atf_thai_font.rpy"):
                continue
            fp = os.path.join(root, fn)
            rel_tl = os.path.relpath(fp, tl_dir).replace("\\", "/")
            try:
                entries = RenpyTlParser.parse_tl_file(fp, rel_tl)
            except Exception:
                continue
            for e in entries:
                if e.entry_type != "string":
                    continue
                old_s = (e.original or "").replace("\u200b", "").strip()
                new_s = (e.initial or "").strip()
                if not old_s or not new_s or old_s == new_s.replace("\u200b", "").strip():
                    continue
                tl_exact_strings.setdefault(old_s, new_s.replace("\u200b", "").strip())
                if re.search(r'\[[^\]]*[\+\-\*/\(\)][^\]]*\]', old_s):
                    continue

                def _register_pair(src_old: str, src_new: str, is_stripped_fmt: bool) -> None:
                    if not src_old or not src_new or src_old == src_new.replace("\u200b", "").strip():
                        return
                    matches = list(ph_re.finditer(src_old))
                    if not matches:
                        if is_stripped_fmt and "\n" not in src_old and not re.search(r"\{\d+\}", src_new):
                            plain_tag_map.setdefault(src_old, src_new)
                        return
                    lit_only = re.sub(r'\{[^}]*\}|\[[^\]]*\]', '', src_old).strip()
                    if not (_CJK_HANGUL_RE.search(lit_only) or _ALPHA_SCRIPT_RE.search(lit_only)):
                        return

                    rx_parts: List[str] = ["^"]
                    key_to_grp: Dict[str, int] = {}
                    last_idx = 0
                    for grp_i, m in enumerate(matches):
                        rx_parts.append(re.escape(src_old[last_idx:m.start()]))
                        rx_parts.append(r"([^\n]+?)")
                        ph_key = f"num:{m.group(1)}" if m.group(1) is not None else f"var:{m.group(2)}"
                        key_to_grp.setdefault(ph_key, grp_i)
                        last_idx = m.end()
                    rx_parts.append(re.escape(src_old[last_idx:]))
                    rx_parts.append("$")
                    rx_str = "".join(rx_parts)
                    if rx_str in seen_rx:
                        return

                    segs: List[Tuple[str, Any]] = []
                    valid_new = True
                    last_n = 0
                    for nm in ph_re.finditer(src_new):
                        if nm.start() > last_n:
                            segs.append(("lit", src_new[last_n:nm.start()]))
                        n_key = f"num:{nm.group(1)}" if nm.group(1) is not None else f"var:{nm.group(2)}"
                        if n_key not in key_to_grp:
                            valid_new = False
                            break
                        segs.append(("grp", key_to_grp[n_key]))
                        last_n = nm.end()
                    if not valid_new:
                        return
                    if last_n < len(src_new):
                        segs.append(("lit", src_new[last_n:]))

                    seen_rx.add(rx_str)
                    compiled_rules.append((len(lit_only), rx_str, segs))

                has_fmt_tags = bool(_RENPY_FMT_TAG_RE.search(old_s))
                if has_fmt_tags:
                    # เก็บทั้งแบบคงแท็ก/ไอคอนเต็ม (เช่น {emoji}♥{/emoji} คู่กับ placeholder) และแบบปอกแท็กเป็น fallback
                    _register_pair(old_s, new_s, is_stripped_fmt=False)
                    clean_old = _RENPY_FMT_TAG_RE.sub("", _RENPY_ICON_SPAN_RE.sub("", old_s)).strip()
                    clean_new = _RENPY_FMT_TAG_RE.sub("", _RENPY_ICON_SPAN_RE.sub("", new_s)).strip()
                    _register_pair(clean_old, clean_new, is_stripped_fmt=True)
                    # รองรับ Ren'Py Text.apply_custom_tags ที่แยกส่งทีละ (TEXT, ...) token เมื่อมีแท็กคั่นกลางประโยค
                    split_tok_re = re.compile(r"\x00|\{(?![0-9]+\})[^}]*\}")
                    old_chunks = [c.strip() for c in split_tok_re.split(_RENPY_ICON_SPAN_RE.sub("\x00", old_s)) if c.strip()]
                    new_chunks = [c.strip() for c in split_tok_re.split(_RENPY_ICON_SPAN_RE.sub("\x00", new_s)) if c.strip()]
                    if len(old_chunks) >= 2 and len(old_chunks) == len(new_chunks):
                        for oc, nc in zip(old_chunks, new_chunks):
                            if len(oc) >= 3 and (_ALPHA_SCRIPT_RE.search(oc) or _CJK_HANGUL_RE.search(oc)):
                                _register_pair(oc, nc, is_stripped_fmt=True)
                else:
                    _register_pair(old_s, new_s, is_stripped_fmt=False)

    compiled_rules.sort(key=lambda x: -x[0])

    # ค้นหาชื่อเริ่มต้นของตัวแปรผู้เล่น/ตัวละคร และค่า default จาก renpy.input(...) (Zero Hardcode)
    dynamic_var_names: Dict[str, str] = {}
    input_default_map: Dict[str, str] = {}
    if game_dir:
        char_glossary = _load_glossary_character_map(glossary_path) if glossary_path else {}
        input_default_names = discover_renpy_input_default_names(game_dir)
        candidate_defaults: Set[str] = set(input_default_names)
        try:
            resolver = RenpyCharacterResolver(game_dir)
            candidate_defaults |= set(resolver.string_vars.values()) | set(resolver.canonical_characters)
        except Exception:
            pass
        for c_orig in candidate_defaults:
            c_clean = (c_orig or "").strip()
            if not c_clean:
                continue
            localized = (char_glossary.get(c_clean) or tl_exact_strings.get(c_clean) or "").strip()
            if localized and localized != c_clean:
                dynamic_var_names[c_clean] = localized
        for inp_orig in input_default_names:
            c_clean = (inp_orig or "").strip()
            if c_clean and c_clean in dynamic_var_names:
                input_default_map[c_clean] = dynamic_var_names[c_clean]

    sorted_dyn_names = sorted(dynamic_var_names.keys(), key=len, reverse=True)
    dyn_name_pat_str = (
        r"(?<![A-Za-z0-9_])(" + "|".join(re.escape(k) for k in sorted_dyn_names) + r")(?![A-Za-z0-9_])"
        if sorted_dyn_names else ""
    )

    rpy_lines = [
        "## ATF Universal Multilingual Runtime String & Dynamic Template Hook (Auto-generated)",
        f"## Dynamic templates compiled from tl/{lang_name}: {len(compiled_rules)} rule(s) | Tag-stripped strings: {len(plain_tag_map)} | Dynamic character vars: {len(dynamic_var_names)} | Input defaults: {len(input_default_map)}",
        "init 999 python:",
        "    import re as _atf_re",
        "",
        "    _atf_prev_replace_text = getattr(config, 'replace_text', None)",
        "    _atf_rt_cache = {}",
        "    _atf_rt_busy = False",
        '    _atf_re_tag_split = _atf_re.compile(r"(\\{[^}]*\\})")',
        '    _atf_re_nl_split = _atf_re.compile(r"(\\r?\\n+)")',
        '    _atf_re_has_source = _atf_re.compile(r"[A-Za-z\\u00c0-\\u024f\\u0400-\\u04ff\\u3040-\\u30ff\\u4e00-\\u9fff\\uac00-\\ud7af]")',
        '    _atf_re_has_thai = _atf_re.compile(r"[\\u0e00-\\u0e7f]")',
        f"    _atf_plain_tag_map = {plain_tag_map!r}",
        f"    _atf_dyn_var_map = {dynamic_var_names!r}",
        f"    _atf_input_default_map = {input_default_map!r}",
        f"    _atf_re_dyn_vars = _atf_re.compile({dyn_name_pat_str!r}) if {bool(dyn_name_pat_str)!r} else None",
        "    _atf_tpl_rules = [",
    ]
    for _, rx_s, segs in compiled_rules:
        rpy_lines.append(f"        (_atf_re.compile({rx_s!r}, _atf_re.IGNORECASE), {segs!r}),")
    rpy_lines.extend([
        "    ]",
        "",
        "    def _atf_tr_atomic(piece, _depth=0):",
        "        st = piece.strip()",
        "        if not st or not _atf_re_has_source.search(st):",
        "            return piece",
        "        lead = piece[:len(piece) - len(piece.lstrip())]",
        "        trail = piece[len(piece.rstrip()):]",
        "        try:",
        "            tr = renpy.translate_string(piece)",
        "            if tr != piece:",
        "                return tr",
        "            if st != piece:",
        "                tr_s = renpy.translate_string(st)",
        "                if tr_s != st:",
        "                    return lead + tr_s + trail",
        "        except Exception:",
        "            pass",
        "        mapped_tag = _atf_plain_tag_map.get(st)",
        "        if mapped_tag is not None:",
        "            return lead + mapped_tag + trail",
        "        for rx, segs in _atf_tpl_rules:",
        "            m = rx.match(st)",
        "            if m:",
        "                out_p = []",
        "                for kind, val in segs:",
        "                    if kind == 'lit':",
        "                        out_p.append(val)",
        "                    else:",
        "                        gv = m.group(val + 1)",
        "                        gv_st = gv.strip()",
        "                        if gv_st and _atf_re_has_source.search(gv_st):",
        "                            gv_lead = gv[:len(gv) - len(gv.lstrip())]",
        "                            gv_trail = gv[len(gv.rstrip()):]",
        "                            try:",
        "                                gv_tr = renpy.translate_string(gv_st)",
        "                                if gv_tr != gv_st:",
        "                                    gv = gv_lead + gv_tr + gv_trail",
        "                                elif gv_st in _atf_plain_tag_map:",
        "                                    gv = gv_lead + _atf_plain_tag_map[gv_st] + gv_trail",
        "                                elif _depth < 3 and gv_st != st:",
        "                                    gv_sub = _atf_tr_line(gv_st, _depth + 1)",
        "                                    if gv_sub != gv_st:",
        "                                        gv = gv_lead + gv_sub + gv_trail",
        "                            except Exception:",
        "                                pass",
        "                        out_p.append(gv)",
        "                return lead + ''.join(out_p) + trail",
        "        return piece",
        "",
        "    def _atf_tr_line(line_s, _depth=0):",
        "        res_l = _atf_tr_atomic(line_s, _depth)",
        "        if res_l != line_s or not _atf_re_has_source.search(line_s):",
        "            return res_l",
        "        for sep, strict_all in (('  ·  ', False), (' · ', False), (' • ', False), (' | ', True), (' » ', False), (' - ', True), (' / ', True)):",
        "            if sep in line_s:",
        "                sub_parts = line_s.split(sep)",
        "                tr_parts = []",
        "                any_ch = False",
        "                all_ok = True",
        "                for p in sub_parts:",
        "                    tp = _atf_tr_atomic(p, _depth)",
        "                    if tp != p:",
        "                        any_ch = True",
        "                    elif _atf_re_has_source.search(p):",
        "                        all_ok = False",
        "                    tr_parts.append(tp)",
        "                if any_ch and (all_ok or not strict_all):",
        "                    return sep.join(tr_parts)",
        "        if '. ' in line_s:",
        "            has_end_dot = line_s.endswith('.')",
        "            core_s = line_s[:-1] if has_end_dot else line_s",
        "            sents = core_s.split('. ')",
        "            if len(sents) >= 2:",
        "                tr_sents = []",
        "                changed_any = False",
        "                for sn in sents:",
        "                    t_sn = _atf_tr_atomic(sn + '.', _depth)",
        "                    if t_sn != sn + '.':",
        "                        tr_sents.append(t_sn.rstrip('.'))",
        "                        changed_any = True",
        "                    else:",
        "                        t_sn2 = _atf_tr_atomic(sn, _depth)",
        "                        if t_sn2 != sn:",
        "                            changed_any = True",
        "                        tr_sents.append(t_sn2)",
        "                if changed_any:",
        "                    return '. '.join(tr_sents) + ('.' if has_end_dot else '')",
        "        if _depth < 3:",
        "            for q_open, q_close in (('\\u201c', '\\u201d'), ('\"', '\"'), (\"'\", \"'\")):",
        "                if len(line_s) > 2 and line_s.startswith(q_open) and line_s.endswith(q_close):",
        "                    tr_inner = _atf_tr_line(line_s[len(q_open):-len(q_close)], _depth + 1)",
        "                    if tr_inner != line_s[len(q_open):-len(q_close)]:",
        "                        return q_open + tr_inner + q_close",
        "            if len(line_s) > 1 and line_s.startswith('\\u201c'):",
        "                tr_r = _atf_tr_line(line_s[1:], _depth + 1)",
        "                if tr_r != line_s[1:]:",
        "                    return '\\u201c' + tr_r",
        "            if len(line_s) > 1 and line_s.endswith('\\u201d'):",
        "                tr_l = _atf_tr_line(line_s[:-1], _depth + 1)",
        "                if tr_l != line_s[:-1]:",
        "                    return tr_l + '\\u201d'",
        "            for pfx in ('\\u00b7 ', '\\u2022 ', '- ', '\\u25b8 ', '\\u25ba '):",
        "                if line_s.startswith(pfx):",
        "                    tr_rest = _atf_tr_line(line_s[len(pfx):], _depth + 1)",
        "                    if tr_rest != line_s[len(pfx):]:",
        "                        return pfx + tr_rest",
        "            if len(line_s) > 2 and line_s.endswith('.') and not line_s.endswith('..'):",
        "                tr_nd = _atf_tr_line(line_s[:-1], _depth + 1)",
        "                if tr_nd != line_s[:-1]:",
        "                    return tr_nd",
        "        return res_l",
        "",
        "    def _atf_replace_inline_dyn_vars(text_val):",
        "        if _atf_re_dyn_vars is None or not _atf_re_dyn_vars.search(text_val):",
        "            return text_val",
        "        parts = _atf_re_tag_split.split(text_val)",
        "        if not _atf_re_has_thai.search(text_val):",
        "            leftover = _atf_re_dyn_vars.sub('', ''.join(parts[0::2]))",
        "            if _atf_re.search(r'[A-Za-z]{2,}', leftover):",
        "                return text_val",
        "        for idx_p, part in enumerate(parts):",
        "            if part and idx_p % 2 == 0:",
        "                parts[idx_p] = _atf_re_dyn_vars.sub(lambda m: _atf_dyn_var_map.get(m.group(1), m.group(1)), part)",
        "        return ''.join(parts)",
        "",
        "    def _atf_replace_text(s):",
        "        global _atf_rt_busy",
        "        if _atf_prev_replace_text is not None and _atf_prev_replace_text is not _atf_replace_text:",
        "            try:",
        "                s = _atf_prev_replace_text(s)",
        "            except Exception:",
        "                pass",
        "        if _atf_rt_busy or not isinstance(s, str) or not s:",
        "            return s",
        f"        if getattr(_preferences, 'language', None) != {lang_name!r}:",
        "            return s",
        "        cached = _atf_rt_cache.get(s)",
        "        if cached is not None:",
        "            return cached",
        "        _atf_rt_busy = True",
        "        try:",
        "            res = _atf_tr_line(s)",
        "            if res == s and '\\n' in s and _atf_re_has_source.search(s):",
        "                nl_parts = _atf_re_nl_split.split(s)",
        "                ch_nl = False",
        "                for idx_nl, seg_nl in enumerate(nl_parts):",
        "                    if seg_nl and idx_nl % 2 == 0:",
        "                        tr_nl = _atf_tr_line(seg_nl)",
        "                        if tr_nl != seg_nl:",
        "                            nl_parts[idx_nl] = tr_nl",
        "                            ch_nl = True",
        "                if ch_nl:",
        "                    res = ''.join(nl_parts)",
        "            res = _atf_replace_inline_dyn_vars(res)",
        "            if len(_atf_rt_cache) > 4096:",
        "                _atf_rt_cache.clear()",
        "            _atf_rt_cache[s] = res",
        "            return res",
        "        finally:",
        "            _atf_rt_busy = False",
        "",
        "    config.replace_text = _atf_replace_text",
        "",
        "    _atf_orig_renpy_input = getattr(renpy, 'input', None)",
        "    if _atf_orig_renpy_input is not None and _atf_input_default_map and not getattr(_atf_orig_renpy_input, '_atf_input_wrapped', False):",
        "        def _atf_wrapped_renpy_input(*args, **kwargs):",
        "            orig_default = None",
        "            localized_default = None",
        f"            if getattr(_preferences, 'language', None) == {lang_name!r}:",
        "                max_len = kwargs.get('length')",
        "                if max_len is None and len(args) >= 5:",
        "                    max_len = args[4]",
        "                if 'default' in kwargs and isinstance(kwargs['default'], str) and kwargs['default'] in _atf_input_default_map:",
        "                    cand_loc = _atf_input_default_map[kwargs['default']]",
        "                    if not (isinstance(max_len, int) and max_len > 0 and len(cand_loc) > max_len):",
        "                        orig_default = kwargs['default']",
        "                        localized_default = cand_loc",
        "                        kwargs = dict(kwargs)",
        "                        kwargs['default'] = localized_default",
        "                elif len(args) >= 2 and isinstance(args[1], str) and args[1] in _atf_input_default_map:",
        "                    cand_loc = _atf_input_default_map[args[1]]",
        "                    if not (isinstance(max_len, int) and max_len > 0 and len(cand_loc) > max_len):",
        "                        orig_default = args[1]",
        "                        localized_default = cand_loc",
        "                        args = (args[0], localized_default) + tuple(args[2:])",
        "            res = _atf_orig_renpy_input(*args, **kwargs)",
        "            if localized_default is not None and isinstance(res, str) and res.strip() == localized_default:",
        "                return orig_default",
        "            return res",
        "        _atf_wrapped_renpy_input._atf_input_wrapped = True",
        "        renpy.input = _atf_wrapped_renpy_input",
        "",
    ])

    rpy_path = os.path.join(tl_dir, "atf_runtime_i18n.rpy")
    if not dry_run:
        tmp_p = rpy_path + ".tmp"
        with open(tmp_p, "w", encoding="utf-8", newline="\n") as f:
            f.write("\n".join(rpy_lines))
        os.replace(tmp_p, rpy_path)
        print(f"⚡ [Ren'Py Runtime i18n] สร้างสคริปต์แปลสตริงไดนามิก/แม่แบบอัตโนมัติ ({len(compiled_rules)} แม่แบบ) -> {rpy_path}")
    return rpy_path


def run_renpy_export(
    manifest: Dict[str, Any],
    dry_run: bool = False,
    with_credits: bool = False,
    orig_dir: Optional[str] = None,
) -> Dict[str, int]:
    """[Export - Ren'Py] ฉีดคำแปลภาษาไทยจาก CSV กลับเข้าไฟล์ game/tl/<lang>/*.rpy"""
    tl_dir = manifest.get("renpy_tl_dir")
    game_dir = manifest.get("renpy_game_dir")
    out_csv = manifest.get("output_processed_csv")
    out_dir = manifest.get("output_dir")
    glossary_path = manifest.get("output_glossary_json")

    # ตรวจสอบไฟล์ _repaired.csv ก่อนเป็นอันดับแรก (หากมี)
    source_csv = out_csv
    if out_dir:
        repaired_cand = os.path.join(out_dir, "processed_dialogues_v3_repaired.csv")
        if os.path.exists(repaired_cand):
            source_csv = repaired_cand

    # ซ่อมแซมชื่อตัวละคร/ชื่อตะกุกตะกักที่ยังเป็นภาษาอังกฤษจาก tlas_glossary.json ก่อนฉีดกลับเข้าเกม
    enforce_glossary_names_in_csv(csv_path=source_csv, glossary_path=glossary_path, dry_run=dry_run)
    # ดึง speaker_map จาก .csv เท่านั้น (ไม่ฉีดตรงจาก glossary เพื่อเคารพการแก้ไขใน .csv 100%)
    speaker_map = _load_speaker_map_from_csv(source_csv)

    stats = RenpyTlParser.inject_tl_csv(
        tl_dir=tl_dir,
        csv_path=source_csv,
        dry_run=dry_run,
        backup_root=out_dir,
        speaker_map=speaker_map,
    )
    ensure_renpy_glossary_names_in_tl(tl_dir=tl_dir, glossary_path=glossary_path, dry_run=dry_run)
    ensure_renpy_thai_font(tl_dir=tl_dir, game_dir=game_dir, dry_run=dry_run)
    ensure_renpy_runtime_i18n(tl_dir=tl_dir, game_dir=game_dir, glossary_path=glossary_path, dry_run=dry_run)
    if game_dir:
        from atf.renpy.display_auditor import fit_flanked_elastic_widgets
        from atf.renpy.prep_engine import LanguageSwitcherInjector

        fit_flanked_elastic_widgets(game_dir=game_dir, tl_dir=tl_dir, out_dir=out_dir, dry_run=dry_run)
        lang_name = os.path.basename(os.path.normpath(tl_dir)) if tl_dir else "Thai"
        scripts_bak_dir = os.path.join(out_dir, "backups", "scripts") if out_dir else ""
        lang_status, _ = LanguageSwitcherInjector.inject(
            game_dir=game_dir,
            lang_name=lang_name,
            apply=not dry_run,
            backup_dir=scripts_bak_dir,
        )
        print(f"🌐 [Language Switcher] {lang_status}")
    stale_rpyc_cleared = 0
    if not dry_run:
        for scan_root in [d for d in (game_dir, tl_dir) if d and os.path.isdir(d)]:
            for r_dir, _, fns in os.walk(scan_root):
                for fn in fns:
                    if not fn.lower().endswith(".rpy"):
                        continue
                    rpy_p = os.path.join(r_dir, fn)
                    rpyc_p = rpy_p + "c"
                    if os.path.exists(rpyc_p):
                        try:
                            if os.path.getmtime(rpyc_p) < os.path.getmtime(rpy_p):
                                os.remove(rpyc_p)
                                stale_rpyc_cleared += 1
                        except Exception:
                            pass
        if stale_rpyc_cleared > 0:
            print(f"🧹 [Ren'Py Cache Sync] ล้างไฟล์ .rpyc เก่าที่ล้าสมัยกว่า .rpy ออก {stale_rpyc_cleared:,} ไฟล์ เพื่อบังคับให้เกมโหลดโค้ดล่าสุด")
    from atf.renpy.mod_packager import build_renpy_mod_package
    mod_zip = build_renpy_mod_package(
        manifest,
        dry_run=dry_run,
        with_credits=with_credits,
        orig_dir=orig_dir,
    )
    print(f"✅ [Ren'Py Export] อัปเดตคำแปลกลับเข้า tl/*.rpy สำเร็จ: {stats['updated']:,} บรรทัด ใน {stats['files']:,} ไฟล์")
    if mod_zip:
        print(f"🎁 [Ren'Py Mod ZIP] พร้อมแจกจ่าย/ติดตั้ง: {mod_zip}")
    _post_stage_self_check("export", game_dir=game_dir, tl_dir=tl_dir, export_stats=stats)
    return stats


def _post_stage_self_check(stage: str, **ctx: Any) -> List[str]:
    """
    Universal Post-Stage Self-Check: ตรวจสอบผลลัพธ์จริงทันทีท้ายแต่ละขั้นตอนของ ATF
    (prepare-scenes, prepare-glossary, prepare-table, export) เพื่อจับความผิดปกติทันทีที่เกิด
    """
    issues: List[str] = []
    if stage == "prepare-scenes":
        packets = ctx.get("packets") or []
        dlgs = ctx.get("dlg_entries") or []
        if not packets or not dlgs:
            issues.append("สกัดได้ 0 Scenes หรือ 0 Dialogues")
        if not str(ctx.get("active_leader") or "").strip():
            issues.append("ไม่พบ active_party_leader ใน scene_packets.json")
    elif stage == "prepare-glossary":
        gp = ctx.get("glossary_payload") or {}
        chars = gp.get("Characters") or {}
        if not chars:
            issues.append("ไม่พบตัวละครใน Master Glossary (Characters=0)")
        bad_thai = [
            f"{k}->{v.get('th')}"
            for cat in ("Characters", "Places", "Items")
            for k, v in (gp.get(cat) or {}).items()
            if isinstance(v, dict) and re.search(r"[\u0E01-\u0E2E][\u0E34-\u0E37]\u0E32", str(v.get("th") or ""))
        ]
        if bad_thai:
            issues.append(f"พบสระไทยผิดหลักใน Glossary: {bad_thai[:5]}")
    elif stage == "prepare-table":
        out_csv = str(ctx.get("out_csv") or "")
        if out_csv and os.path.exists(out_csv):
            with open(out_csv, "r", encoding="utf-8-sig", errors="ignore") as f:
                rows = list(csv.reader(f))
            if len(rows) > 1:
                hdr = [c.strip().lower() for c in rows[0]]
                o_i = hdr.index("original") if "original" in hdr else 0
                d_i = hdr.index("displayable") if "displayable" in hdr else 2
                r_i = hdr.index("role") if "role" in hdr else 3
                s_i = hdr.index("speaker") if "speaker" in hdr else 4
                l_i = hdr.index("listener") if "listener" in hdr else 5
                t_i = hdr.index("third_person") if "third_person" in hdr else 6
                spk_empty = self_loop = protag_lis = tp_dup = code_leak = 0
                code_pat = re.compile(r"^[A-Za-z_]\w*\s*\([^)]*\)\s*(?:==|!=|<=|>=|<|>)\s*['\"].*['\"]$")
                for r in rows[1:]:
                    if len(r) <= max(o_i, t_i):
                        continue
                    if r[d_i].strip().lower() == "no":
                        continue
                    orig = unprotect_csv_cell(r[o_i]).strip()
                    if code_pat.match(orig):
                        code_leak += 1
                    role = r[r_i].strip()
                    if role in ("Dialogue/Story", "Choice/Story"):
                        spk, lis, thd = r[s_i].strip(), r[l_i].strip(), r[t_i].strip()
                        if spk in ("", "System", "None", "Untagged"):
                            spk_empty += 1
                        if spk and lis and spk == lis and lis not in ("Self", "None"):
                            self_loop += 1
                        if lis == "Protagonist":
                            protag_lis += 1
                        if lis and thd and lis not in ("None", "Self", "Group", "Player"):
                            if lis in [x.strip() for x in thd.split(",") if x.strip()]:
                                tp_dup += 1
                if spk_empty:
                    issues.append(f"บทสนทนาที่ Speaker ว่าง/System={spk_empty}")
                if self_loop:
                    issues.append(f"Speaker == Listener={self_loop}")
                if protag_lis:
                    issues.append(f"Listener == 'Protagonist' ค้างอยู่={protag_lis}")
                if tp_dup:
                    issues.append(f"Listener ซ้ำ Third_Person={tp_dup}")
                if code_leak:
                    issues.append(f"นิพจน์โค้ดหลุดเข้า Displayable={code_leak}")
    elif stage == "export":
        game_dir = str(ctx.get("game_dir") or "")
        tl_dir = str(ctx.get("tl_dir") or "")
        if game_dir and os.path.isdir(game_dir):
            uses_tr = False
            for fn in os.listdir(game_dir):
                if fn.endswith(".rpy") and not fn.lower().startswith("actioneditor"):
                    try:
                        with open(os.path.join(game_dir, fn), "r", encoding="utf-8", errors="ignore") as f:
                            if "_atf_tr(" in f.read():
                                uses_tr = True
                                break
                    except Exception:
                        pass
            if uses_tr and not os.path.exists(os.path.join(game_dir, "atf_i18n_helper.rpy")):
                issues.append("พบ _atf_tr() ในสคริปต์เกม แต่ไม่มีไฟล์ atf_i18n_helper.rpy (เสี่ยง NameError!)")
        if tl_dir and os.path.isdir(tl_dir):
            tl_files = [f for f in os.listdir(tl_dir) if f.endswith(".rpy")]
            if not tl_files:
                issues.append("ไม่พบไฟล์ .rpy ในโฟลเดอร์ tl ปลายทาง")
        for scan_root in [d for d in (game_dir, tl_dir) if d and os.path.isdir(d)]:
            stale_left = 0
            for r_dir, _, fns in os.walk(scan_root):
                for fn in fns:
                    if fn.lower().endswith(".rpy"):
                        rpy_p = os.path.join(r_dir, fn)
                        rpyc_p = rpy_p + "c"
                        if os.path.exists(rpyc_p) and os.path.getmtime(rpyc_p) < os.path.getmtime(rpy_p):
                            stale_left += 1
            if stale_left:
                issues.append(f"ยังพบไฟล์ .rpyc เก่ากว่า .rpy จำนวน {stale_left} ไฟล์ใน {os.path.basename(scan_root)}")

    if not issues:
        print(f"✅ [Post-{stage} Self-Check] ผ่านครบทุกเกณฑ์ (0 issues)")
    else:
        print(f"⚠️ [Post-{stage} Self-Check] พบข้อสังเกต {len(issues)} จุด: " + " | ".join(issues))
    return issues
