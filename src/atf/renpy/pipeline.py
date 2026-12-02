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
from typing import Dict, Any, List, Optional, Tuple

from .character_resolver import RenpyCharacterResolver
from .tl_parser import RenpyTlParser, RenpyEntry


def _extract_source_line(source_ref: str) -> int:
    if ":" in source_ref:
        tail = source_ref.rsplit(":", 1)[-1].strip()
        if tail.isdigit():
            return int(tail)
    return 0


def run_renpy_prepare_scenes(manifest: Dict[str, Any]) -> str:
    """[Stage 3a - Ren'Py] สกัด Scene Packets จากไฟล์ game/tl/<lang>/*.rpy"""
    game_dir = manifest.get("renpy_game_dir") or manifest.get("game_data_directory") or manifest.get("game_directory")
    tl_dir = manifest.get("renpy_tl_dir")
    out_scenes = manifest.get("output_scenes_json")
    out_tlas = manifest.get("output_tlas_dir")

    resolver = RenpyCharacterResolver(game_dir)
    entries = RenpyTlParser.parse_tl_dir(tl_dir, resolver=resolver)

    packets: List[Dict[str, Any]] = []
    # คำนวณ csv_row ให้ตรงกับแถวข้อมูล (1-based) ใน processed_dialogues_v3.csv
    dlg_entries = []
    for csv_row_num, e in enumerate(entries, start=1):
        if e.entry_type == "dialogue":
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
        packets.append({
            "packet_id": pkt_id,
            "filename": cur_file,
            "packet_type": "EVENT_SCENE",
            "location": os.path.splitext(os.path.basename(cur_file))[0],
            "event_id": cur_packet_idx,
            "event_name": f"{os.path.basename(cur_file)} (Scene {cur_packet_idx})",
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
        src_ln = _extract_source_line(e.source_ref)
        # ดึงชื่อ Label จาก block_id (เช่น Denji_Part_1_70f13e5c -> Denji_Part_1) เพื่อแยกฉากเมื่อเปลี่ยน Label
        lbl_name = re.sub(r"_[0-9a-fA-F]{8}(?:_\d+)?$", "", e.block_id or "")
        file_changed = (cur_file is not None and e.tl_file != cur_file)
        label_changed = (cur_label is not None and lbl_name and lbl_name != cur_label)
        large_gap = (src_ln > 0 and last_src_line > 0 and (src_ln - last_src_line) > 50)
        too_many = (len(cur_dlgs) >= 60)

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
        if e.speaker_canonical:
            cur_speakers.add(e.speaker_canonical)

        cur_dlgs.append({
            "csv_row": csv_row_num,
            "row_idx": csv_row_num,
            "tl_file": e.tl_file,
            "tl_line": e.tl_line,
            "speaker": e.speaker_canonical,
            "raw_text": e.original,
            "clean_text": e.original,
            "text": e.original,
            "is_choice": False,
        })

    _flush_packet()

    # หา Active Party Leader แบบไดนามิกจากตัวแปรมาตรฐานของตัวเอก (เช่น m, mc) ถ้ามี
    active_leader = ""
    for mc_var in ("m", "mc", "protagonist", "player"):
        if mc_var in resolver.char_var_map:
            active_leader = resolver.char_var_map[mc_var]
            break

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
        with open(tp, "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, indent=2)

    print(f"✅ [Ren'Py Stage 3a] สกัด Scene Packets สำเร็จ: {len(packets):,} Scenes ({len(dlg_entries):,} Dialogues)")
    return targets[0] if targets else ""


def auto_wrap_renpy_input_defaults(game_dir: str, out_dir: Optional[str] = None) -> List[str]:
    """
    สแกนคำสั่ง renpy.input(..., "DefaultName") ในสคริปต์เกม Ren'Py (ไม่รวม tl/)
    1) หากชื่อ Default ยังไม่ได้ครอบด้วย _("...") จะครอบให้อัตโนมัติ (พร้อมสำรองไฟล์นอก game/)
    2) คืนค่ารายชื่อ Default ทั้งหมดเพื่อนำไปสร้างฐานข้อมูลแปลไทยใน tlas_glossary.json ไม่ให้ตกหล่น
    """
    import shutil

    if not game_dir or not os.path.isdir(game_dir):
        return []

    # จับ renpy.input(..., "DefaultName", ...) หรือ renpy.input(..., default="DefaultName") ที่ยังไม่ครอบ _("...")
    re_input_def = re.compile(
        r'(renpy\.input\([^#\n]*?,\s*(?:default\s*=\s*)?)(?<!_\()(["\'])([A-Za-z][A-Za-z0-9 _\'-]{1,24})\2'
    )
    re_or_def = re.compile(
        r'(\bor\s+)(?<!_\()(["\'])([A-Za-z][A-Za-z0-9 _\'-]{1,24})\2'
    )
    re_already_wrapped = re.compile(
        r'renpy\.input\([^#\n]*?_\(\s*(["\'])([A-Za-z][A-Za-z0-9 _\'-]{1,24})\1\s*\)'
    )

    discovered_names: List[str] = []
    seen = set()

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

                for m_w in re_already_wrapped.finditer(line):
                    nm = m_w.group(2).strip()
                    if nm and nm not in seen:
                        seen.add(nm)
                        discovered_names.append(nm)

                updated_line = line
                m_in = re_input_def.search(updated_line)
                if m_in:
                    nm = m_in.group(3).strip()
                    if nm and nm not in seen:
                        seen.add(nm)
                        discovered_names.append(nm)
                    updated_line = re_input_def.sub(r'\1_(\2\3\2)', updated_line, count=1)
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
    entries = RenpyTlParser.parse_tl_dir(tl_dir, resolver=resolver)

    existing_doc: Dict[str, Any] = {}
    if out_glossary and os.path.exists(out_glossary):
        try:
            with open(out_glossary, "r", encoding="utf-8-sig") as f:
                existing_doc = json.load(f) or {}
        except Exception:
            existing_doc = {}

    spk_counts = Counter()
    for e in entries:
        if e.entry_type == "dialogue" and e.speaker_canonical:
            spk_counts[e.speaker_canonical] += 1

    # รวมตัวละครที่นิยามไว้ใน Character(...) และชื่อ Default จาก renpy.input(...) ด้วย
    all_chars = set(resolver.canonical_characters) | set(spk_counts.keys()) | set(default_input_names)

    existing_chars = existing_doc.get("Characters", {}) if isinstance(existing_doc.get("Characters"), dict) else {}
    characters_dict: Dict[str, Any] = dict(existing_chars)
    for cname in sorted(all_chars, key=lambda x: (-spk_counts.get(x, 0), x)):
        cnt = spk_counts.get(cname, 0)
        is_core = cnt >= 10 or cname in resolver.canonical_characters
        if cname in characters_dict and isinstance(characters_dict[cname], dict):
            characters_dict[cname]["dialogue_count"] = cnt
            continue
        characters_dict[cname] = {
            "th": "",
            "type": "ProperNoun",
            "role_category": "Core" if is_core else "Ambient",
            "analysis_target": bool(is_core and cnt > 0),
            "enforce": True,
            "dialogue_count": cnt,
            "aliases": [],
            "reason": "Ren'Py Character Definition" if cname in resolver.canonical_characters else "Dialogue Speaker",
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

    if include_places_items and not offline:
        from atf.renpy.entity_extractor import run_renpy_extract_places_items
        p_cnt, i_cnt = run_renpy_extract_places_items(manifest, entries, glossary_payload, out_glossary, fresh=fresh)
        print(f"✅ [Ren'Py Stage 3b+] สกัด Places={p_cnt:,}, Items={i_cnt:,} สำเร็จ -> {out_glossary}")

    print(f"✅ [Ren'Py Stage 3b] Master Glossary: {len(characters_dict):,} Characters | {len(glossary_payload['Places']):,} Places | {len(glossary_payload['Items']):,} Items -> {out_glossary}")
    return out_glossary or ""


def sync_extra_ui_strings_to_tl(
    game_dir: str,
    tl_dir: str,
    out_dir: Optional[str] = None,
) -> int:
    """
    สแกนข้อความ UI/ชื่อ Default ที่ Ren'Py tl ปกติไม่สกัด (เช่น ReplayItem titles, renpy.input defaults)
    สร้างเป็น placeholder `old "..." / new "..."` (ยังไม่แปล) ใน tl/<lang>/atf_extra_strings.rpy
    เพื่อให้ Stage 3g (`prepare-table`) ดึงเข้า .csv -> `translate` แปล -> `export` ฉีดกลับตามโฟลว์มาตรฐาน 100%
    """
    import shutil

    if not game_dir or not os.path.isdir(game_dir) or not tl_dir or not os.path.isdir(tl_dir):
        return 0

    lang_name = os.path.basename(os.path.normpath(tl_dir))
    extra_strings: List[str] = []
    seen_extra = set()

    def _add_str(s: str) -> None:
        val = (s or "").strip()
        if val and val not in seen_extra:
            seen_extra.add(val)
            extra_strings.append(val)

    re_replay_item = re.compile(r'ReplayItem\s*\([^,\n]+,\s*[^,\n]+,\s*(?:"((?:[^"\\]|\\.)+)"|\'((?:[^\'\\]|\\.)+)\')\s*\)')
    re_input_wrapped = re.compile(r'renpy\.input\([^#\n]*?_\(\s*(["\'])([A-Za-z][A-Za-z0-9 _\'-]{1,24})\1\s*\)')
    re_replay_render = re.compile(r'(\btext\s+)(Replay_items\[[^\]]+\]\.name)\b')
    re_unwrapped_btn = re.compile(r'^(\s*textbutton\s+)(?<!_\()(?:"((?:[^"\\]|\\.)+)"|\'((?:[^\'\\]|\\.)+)\')(\s*:|\s+action\b)', re.MULTILINE)
    re_wrapped_btn = re.compile(r'^\s*textbutton\s+_\(\s*(?:"((?:[^"\\]|\\.)+)"|\'((?:[^\'\\]|\\.)+)\')\s*\)', re.MULTILINE)
    re_screen_arg = re.compile(r'^\s*(?!#)(?:show|call)\s+screen\s+\w+\s*\(\s*(?:_\()?\s*"((?:[^"\\]|\\.)+)"', re.MULTILINE)
    re_centeredbox_text = re.compile(r'^(\s*text\s+)(said)\s*$', re.MULTILINE)
    re_phone_send = re.compile(
        r'^\s*(?!#).*?send_phone_message\s*\([^,\n]+,\s*(?:_\()?\s*(["\'])((?:[^"\\]|\\.)+)\1',
        re.MULTILINE,
    )
    re_phone_choices = re.compile(
        r'^\s*(?!#).*?present_phone_choices\s*\(\s*\[([^\]]+)\]',
        re.MULTILINE,
    )
    re_quoted_str = re.compile(r'(["\'])((?:[^"\\]|\\.)+)\1')

    for root, dirs, files in os.walk(game_dir):
        dirs[:] = [d for d in dirs if d.lower() not in ("tl", "cache", "__pycache__")]
        for fn in files:
            if not fn.lower().endswith(".rpy") or fn.lower().startswith("actioneditor"):
                continue
            fp = os.path.join(root, fn)
            try:
                with open(fp, "r", encoding="utf-8", errors="ignore") as f:
                    content = f.read()
            except Exception:
                continue

            for m in re_replay_item.finditer(content):
                _add_str(m.group(1) or m.group(2) or "")
            for m in re_input_wrapped.finditer(content):
                _add_str(m.group(2))
            for m in re_wrapped_btn.finditer(content):
                val = m.group(1) or m.group(2) or ""
                if re.search(r'[A-Za-z]{2,}', re.sub(r'\{[^}]+\}|\[[^\]]+\]', '', val)):
                    _add_str(val)
            for m in re_screen_arg.finditer(content):
                val = m.group(1).strip()
                if re.search(r'[A-Za-z]{2,}', re.sub(r'\{[^}]+\}|\[[^\]]+\]', '', val)):
                    _add_str(val)
            for m in re_phone_send.finditer(content):
                val = m.group(2).strip()
                if val and not val.lower().endswith((".png", ".jpg", ".jpeg", ".webp")) and not val.startswith("images/"):
                    _add_str(val)
            for m in re_phone_choices.finditer(content):
                for qm in re_quoted_str.finditer(m.group(1)):
                    val = qm.group(2).strip()
                    if val and not val.startswith(("jump ", "call ")):
                        _add_str(val)

            new_content = content
            if fn.lower() == "phone.rpy":
                if "message_text = __(message_text)" not in new_content:
                    target_line = "        message_data = (current_id, sender, message_text, message_kind, current_global_id, summary_alt, image_x, image_y)"
                    if target_line in new_content:
                        new_content = new_content.replace(
                            target_line,
                            "        if message_kind != 2 and isinstance(message_text, str):\n"
                            "            message_text = __(message_text)\n"
                            "        if isinstance(summary_alt, str) and summary_alt != \"none\":\n"
                            "            summary_alt = __(summary_alt)\n"
                            + target_line,
                        )
                if 'layout "tex"' in new_content:
                    new_content = new_content.replace('layout "tex"', 'layout "greedy"')
            if re_replay_render.search(new_content):
                new_content = re_replay_render.sub(r'\1__(\2)', new_content)
            if "screen centeredbox(said):" in new_content and re_centeredbox_text.search(new_content):
                new_content = re_centeredbox_text.sub(r'\1__(\2)', new_content)

            def _wrap_btn_match(m: re.Match) -> str:
                q_char = '"' if m.group(2) is not None else "'"
                val = m.group(2) if m.group(2) is not None else (m.group(3) or "")
                plain = re.sub(r'\{[^}]+\}|\[[^\]]+\]', '', val).strip()
                if re.search(r'[A-Za-z]{2,}', plain):
                    _add_str(val)
                    return f'{m.group(1)}_({q_char}{val}{q_char}){m.group(4)}'
                return m.group(0)

            new_content = re_unwrapped_btn.sub(_wrap_btn_match, new_content)

            if new_content != content:
                if out_dir:
                    bak_dir = os.path.join(out_dir, "backups", "scripts")
                    os.makedirs(bak_dir, exist_ok=True)
                    bak_p = os.path.join(bak_dir, os.path.relpath(fp, game_dir).replace(os.sep, "__"))
                    if not os.path.exists(bak_p):
                        shutil.copy2(fp, bak_p)
                tmp_fp = fp + ".tmp"
                with open(tmp_fp, "w", encoding="utf-8", newline="") as f:
                    f.write(new_content)
                os.replace(tmp_fp, fp)

    # สแกน Inline Quoted Speakers (เช่น "Mr. Kazo" "...") จากไฟล์ tl/ เพื่อให้เข้า .csv -> translate -> export
    re_tl_quoted_spk = re.compile(r'^\s*"((?:[^"\\]|\\.)+)"\s+"', re.MULTILINE)
    for root, _, files in os.walk(tl_dir):
        for fn in files:
            if not fn.lower().endswith(".rpy") or fn == "atf_extra_strings.rpy":
                continue
            try:
                with open(os.path.join(root, fn), "r", encoding="utf-8", errors="ignore") as f:
                    tl_txt = f.read()
                for m in re_tl_quoted_spk.finditer(tl_txt):
                    spk_val = RenpyTlParser.unescape_renpy_str(m.group(1)).strip()
                    if spk_val and spk_val.isascii() and not spk_val.startswith("["):
                        _add_str(spk_val)
            except Exception:
                continue

    if not extra_strings:
        return 0

    existing_olds = set()
    old_re = re.compile(r'^\s*old\s+"((?:[^"\\]|\\.)*)"\s*$')
    for root, _, files in os.walk(tl_dir):
        for fn in files:
            if not fn.lower().endswith(".rpy") or fn == "atf_extra_strings.rpy":
                continue
            try:
                with open(os.path.join(root, fn), "r", encoding="utf-8", errors="ignore") as f:
                    for line in f:
                        m = old_re.match(line)
                        if m:
                            existing_olds.add(m.group(1))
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
            for e in RenpyTlParser.parse_tl_file(rpy_path, tl_dir=tl_dir):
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
) -> Tuple[Dict[Tuple[str, str, str], str], Dict[Tuple[str, str], str], Dict[str, str]]:
    """
    โหลดคลังคำแปลเดิม (Translation Memory) จาก .csv เดิมหรือไฟล์ backup.csv
    โดยผูกกับ (Filename, Speaker, Original) / (Filename, Original) / (Original)
    เพื่อกู้คืนคำแปลเก่าได้ 100% แม้เลขบรรทัด (Row) จะเลื่อนหลังสั่ง Ren'Py SDK Generate ใหม่
    """
    by_file_spk: Dict[Tuple[str, str, str], str] = {}
    by_file_orig: Dict[Tuple[str, str], str] = {}
    by_orig: Dict[str, str] = {}

    candidates: List[str] = []
    if out_csv and os.path.exists(out_csv):
        candidates.append(out_csv)
    if out_dir:
        for fn in ("processed_dialogues_v3.backup.csv", "processed_dialogues_v3_repaired.csv"):
            p = os.path.join(out_dir, fn)
            if os.path.exists(p) and p not in candidates:
                candidates.append(p)

    for csv_p in candidates:
        try:
            with open(csv_p, "r", encoding="utf-8-sig", errors="ignore") as f:
                rows = list(csv.reader(f))
        except Exception:
            continue
        if len(rows) <= 1:
            continue
        hdr = [c.strip().lower() for c in rows[0]]
        o_idx = hdr.index("original") if "original" in hdr else 0
        i_idx = hdr.index("initial") if "initial" in hdr else 1
        s_idx = hdr.index("speaker") if "speaker" in hdr else -1
        f_idx = hdr.index("filename") if "filename" in hdr else -1

        for r in rows[1:]:
            if len(r) <= max(o_idx, i_idx):
                continue
            orig = r[o_idx]
            init = r[i_idx]
            if not orig or not init or not init.strip() or init.strip() == orig.strip():
                continue
            spk = r[s_idx].strip() if s_idx != -1 and len(r) > s_idx else ""
            fn = r[f_idx].strip().replace("\\", "/") if f_idx != -1 and len(r) > f_idx else ""

            if fn and (fn, spk, orig) not in by_file_spk:
                by_file_spk[(fn, spk, orig)] = init
            if fn and (fn, orig) not in by_file_orig:
                by_file_orig[(fn, orig)] = init
            if orig not in by_orig:
                by_orig[orig] = init

    return by_file_spk, by_file_orig, by_orig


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
        return triad_by_loc, triad_by_text

    triad_path = os.path.join(tlas_dir, "triad_resolution_map.json")
    if not os.path.exists(triad_path):
        return triad_by_loc, triad_by_text

    try:
        with open(triad_path, "r", encoding="utf-8-sig") as f:
            raw_triad = json.load(f) or {}
        if isinstance(raw_triad, dict):
            triad_by_row = {str(k): v for k, v in raw_triad.items() if isinstance(v, dict)}
    except Exception:
        return triad_by_loc, triad_by_text

    # ผูก (tl_file, tl_line) และ (tl_file, clean_text) ผ่าน scene_packets.json เพื่อให้ทนทานต่อการเลื่อนเลข Row
    for sp_cand in (manifest.get("output_scenes_json"), os.path.join(tlas_dir, "scene_packets.json")):
        if sp_cand and os.path.exists(sp_cand):
            try:
                with open(sp_cand, "r", encoding="utf-8-sig") as f:
                    sp_data = json.load(f) or {}
                for pkt in sp_data.get("packets", []):
                    for d in pkt.get("dialogues", []):
                        r_key = str(d.get("csv_row") or d.get("row_idx") or "")
                        tl_f = str(d.get("tl_file") or "").replace("\\", "/")
                        tl_l = int(d.get("tl_line") or 0)
                        c_txt = str(d.get("clean_text") or d.get("raw_text") or "").strip()
                        if r_key in triad_by_row and tl_f:
                            if tl_l > 0:
                                triad_by_loc[(tl_f, tl_l)] = triad_by_row[r_key]
                            if c_txt and (tl_f, c_txt) not in triad_by_text:
                                triad_by_text[(tl_f, c_txt)] = triad_by_row[r_key]
                break
            except Exception:
                pass

    return triad_by_loc, triad_by_text


def run_renpy_prepare_table(manifest: Dict[str, Any]) -> str:
    """[Stage 3g - Ren'Py] สร้างตารางแปล 10 มิติ (_enriched.csv) จาก game/tl/<lang>/*.rpy"""
    game_dir = manifest.get("renpy_game_dir") or manifest.get("game_data_directory") or manifest.get("game_directory")
    tl_dir = manifest.get("renpy_tl_dir")
    out_csv = manifest.get("output_processed_csv")
    out_dir = manifest.get("output_dir")

    # โหลดคลังคำแปลเดิมก่อนสร้าง .csv ใหม่ (กันเหนียวหาก tl/*.rpy ถูกลบและ Generate ใหม่)
    tm_file_spk, tm_file_orig, tm_orig = _load_renpy_translation_memory(out_csv, out_dir=out_dir)
    triad_by_loc, triad_by_text = _load_renpy_triad_lookup(manifest, out_dir=out_dir)

    sync_extra_ui_strings_to_tl(game_dir, tl_dir, out_dir=out_dir)

    resolver = RenpyCharacterResolver(game_dir)
    entries = RenpyTlParser.parse_tl_dir(tl_dir, resolver=resolver)

    header = [
        "Original", "Initial", "Displayable", "Role",
        "Speaker", "Listener", "Third_Person",
        "Filename", "Row", "Note"
    ]

    os.makedirs(os.path.dirname(out_csv), exist_ok=True)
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
            # ผูก Triad เฉพาะแถว dialogue เท่านั้น (ห้ามผูกให้ UI/String เด็ดขาด)
            if e.entry_type == "dialogue":
                triad_hit = triad_by_loc.get((norm_file, e.tl_line)) or triad_by_text.get((norm_file, e.original.strip()))
                if triad_hit:
                    if not spk_val and triad_hit.get("speaker") not in ("", "None", "Untagged"):
                        spk_val = str(triad_hit.get("speaker"))
                    lis_val = str(triad_hit.get("listener") or "None")
                    third_val = str(triad_hit.get("third_person") or "None")
                    if lis_val != "None" or third_val != "None":
                        triad_applied += 1

            init_val = e.initial
            if (not init_val or init_val.strip() == e.original.strip()) and e.original.strip():
                tm_hit = (
                    tm_file_spk.get((norm_file, spk_val, e.original))
                    or tm_file_spk.get((norm_file, e.speaker_canonical, e.original))
                    or tm_file_orig.get((norm_file, e.original))
                    or tm_orig.get(e.original)
                )
                if tm_hit:
                    init_val = tm_hit
                    restored_from_tm += 1
            writer.writerow([
                e.original,
                init_val,
                displayable,
                e.role,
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
        # คง DejaVuSans ไว้สำหรับไอคอน/สัญลักษณ์ระบบของ Ren'Py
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
            gui_font_vars[gui_var] = ref_clean

    re_gui_font = re.compile(r'define\s+gui\.(\w*font\w*)\s*=\s*["\']([^"\']+\.(?:ttf|otf|ttc|woff2?))["\']', re.IGNORECASE)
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

    # กำหนดฟอนต์ให้ gui.* ตามน้ำหนักเดิมของฟอนต์ที่สแกนเจอ
    gui_bold_vars = {gv for f_info in discovered_fonts if f_info["is_bold"] for gv in f_info["gui_vars"]}
    gui_text_target = rel_bold if "text_font" in gui_bold_vars else rel_reg
    gui_name_target = rel_bold if "name_text_font" in gui_bold_vars else rel_reg
    gui_iface_target = rel_bold if "interface_text_font" in gui_bold_vars else rel_reg

    rpy_lines = [
        f"## ATF Universal 1-to-1 Thai Font Hook (Auto-generated)",
        f"## Discovered {len(discovered_fonts)} game font(s); activates ONLY when language == '{lang_name}'",
        f"translate {lang_name} python:",
        f'    gui.text_font = "{gui_text_target}"',
        f'    gui.name_text_font = "{gui_name_target}"',
        f'    gui.interface_text_font = "{gui_iface_target}"',
        f'    gui.button_text_font = "{gui_iface_target}"',
        f'    gui.choice_button_text_font = "{gui_text_target}"',
        f'    style.default.font = "{gui_text_target}"',
        f'    style.say_dialogue.font = "{gui_text_target}"',
        f'    style.say_label.font = "{gui_name_target}"',
        f'    style.button_text.font = "{gui_iface_target}"',
        f'    style.choice_button_text.font = "{gui_text_target}"',
    ]
    for k_name, b_flag, i_flag, tgt in map_keys_and_targets:
        rpy_lines.append(
            f'    config.font_replacement_map["{k_name}", {b_flag}, {i_flag}] = ("{tgt}", False, {i_flag})'
        )

    rpy_lines.extend([
        "",
        f"translate None python:",
    ])
    for k_name, b_flag, i_flag, _ in map_keys_and_targets:
        rpy_lines.append(f'    config.font_replacement_map.pop(("{k_name}", {b_flag}, {i_flag}), None)')
    rpy_lines.append("")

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


def enforce_glossary_names_in_csv(csv_path: str, glossary_path: Optional[str], dry_run: bool = False) -> int:
    """
    ตรวจสอบและซ่อมแซมชื่อตัวละคร/คำศัพท์จาก tlas_glossary.json ที่ยังหลงเหลือเป็นภาษาอังกฤษใน CSV:
    1. แถวที่ Initial == Original หรือว่าง และเป็นชื่อตัวละคร/ชื่อตะกุกตะกัก (เช่น Taro, H-Haruto~)
    2. แถวที่แปลไทยแล้วแต่ยังมีชื่อตัวละครภาษาอังกฤษปนอยู่ (นอกแท็ก [...] และ {...})
    """
    name_map = _load_glossary_character_map(glossary_path)
    if not name_map or not csv_path or not os.path.exists(csv_path):
        return 0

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
    word_pat = re.compile(r'\b(' + '|'.join(re.escape(n) for n in sorted_names) + r')\b')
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
        if not init.strip() or init.strip() == orig.strip():
            cand = _translate_stuttered_or_punctuated_name(orig, name_map)
            if cand and cand != init:
                new_val = cand

        # กรณี 2: แปลเป็นไทยแล้ว (หรือเพิ่งแก้) แต่ยังมีชื่ออังกฤษหลงเหลืออยู่นอกแท็ก
        if re.search(r'[\u0e00-\u0e7f]', new_val) and word_pat.search(new_val):
            parts = tag_split_pat.split(new_val)
            for idx_p, part in enumerate(parts):
                if not part or tag_split_pat.fullmatch(part):
                    continue
                parts[idx_p] = word_pat.sub(lambda m: name_map.get(m.group(1), m.group(1)), part)
            new_val = "".join(parts)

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
                            existing_olds.add(m.group(1))
            except Exception:
                continue

    missing_names = [
        (eng, th) for eng, th in sorted(name_map.items())
        if eng not in existing_olds and " " not in eng and eng.isascii()
    ]
    if not missing_names:
        return 0

    rpy_path = os.path.join(tl_dir, "atf_glossary_names.rpy")
    lines = [
        f"## ATF Universal Character & Default Name Strings (Auto-generated)",
        f"translate {lang_name} strings:",
        "",
    ]
    for eng, th in missing_names:
        lines.append(f'    old "{eng}"')
        lines.append(f'    new "{th}"')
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


def run_renpy_export(manifest: Dict[str, Any], dry_run: bool = False) -> Dict[str, int]:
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
    ensure_renpy_thai_font(tl_dir=tl_dir, game_dir=game_dir, dry_run=dry_run)
    from atf.renpy.mod_packager import build_renpy_mod_package
    mod_zip = build_renpy_mod_package(manifest, dry_run=dry_run)
    print(f"✅ [Ren'Py Export] อัปเดตคำแปลกลับเข้า tl/*.rpy สำเร็จ: {stats['updated']:,} บรรทัด ใน {stats['files']:,} ไฟล์")
    if mod_zip:
        print(f"🎁 [Ren'Py Mod ZIP] พร้อมแจกจ่าย/ติดตั้ง: {mod_zip}")
    return stats
