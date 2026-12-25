#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Universal Ren'Py Translation File (tl/<lang>/*.rpy) Parser & Injector
=====================================================================
อ่านและเขียนไฟล์แปลมาตรฐานของ Ren'Py SDK ทั้ง 2 รูปแบบ:
  1. Dialogue Blocks:
       # game/story/...:187
       translate Thai block_id:
           # k "Original"
           k "Translated" (with vpunch)
  2. String Blocks:
       translate Thai strings:
           # game/variables.rpy:11
           old "Original"
           new "Translated"
พร้อมระบบ Backup และ Atomic Write ป้องกันไฟล์เสียหาย 100%
"""

import os
import re
import csv
import shutil
import datetime
from dataclasses import dataclass
from typing import List, Dict, Tuple, Optional

from atf.core.csv_formula_guard import is_spreadsheet_error, unprotect_csv_cell
from .character_resolver import RenpyCharacterResolver


@dataclass
class RenpyEntry:
    entry_type: str        # "dialogue" or "string"
    tl_file: str           # relative path inside tl/<lang>/
    tl_line: int           # 1-based line number of the target line to replace
    block_id: str          # e.g. "Denji_Part_1_d89dea76" or "strings"
    source_ref: str        # e.g. "game/story/.../Denji part 1.rpy:187"
    speaker_raw: str       # e.g. "k", '"Denji"', ""
    speaker_canonical: str # e.g. "Kanade", "Denji", ""
    original: str          # unescaped source text
    initial: str           # unescaped current target text ("" if untranslated)
    trailing_clause: str   # e.g. "with vpunch"
    role: str              # "Dialogue/Story", "Narration/Story", "UI/String"


class RenpyTlParser:
    """ตัวแยกและฉีดคำแปลกลับเข้าไฟล์ game/tl/<lang>/*.rpy"""

    TRANSLATE_BLOCK_RE = re.compile(r"^translate\s+\S+\s+([A-Za-z0-9_]+)\s*:\s*$")
    SOURCE_REF_RE = re.compile(r"^#\s+((?:game/.+:\d+)|(?:[A-Za-z_][A-Za-z0-9_]*\.[A-Za-z0-9_.]+))\s*$")

    # ไวยากรณ์ Say Statement สากลของ Ren'Py (renpy/parser.py: parse_say):
    #   [who] [image_attribute ...] [@ temp_attribute ...] "what" [arguments] [id ...] [with ...]
    # เช่น  ay laugh "...",  t @ tired "...",  e happy -sad @ blush "...",  "Mr. Kazo" "...",  "..." with vpunch
    # คำสั่งที่ไม่ใช่ Say (voice/play/show/...) ต้องไม่ถูกตีความเป็นผู้พูดเด็ดขาด
    _SAY_NON_SPEAKER_KW = (
        r"(?!(?:voice|play|queue|stop|show|scene|hide|with|window|pause|jump|call|return|pass|python|"
        r"if|elif|else|while|for|menu|label|image|define|default|init|translate|old|new|camera|"
        r"transform|screen|style|at|as|behind|onlayer|zorder|expression)\b)"
    )
    _SAY_WHO = r"""(?P<who>""" + _SAY_NON_SPEAKER_KW + r"""[A-Za-z_][A-Za-z0-9_\.]*|"(?:\\.|[^"])*"|'(?:\\.|[^'])*')"""
    _SAY_ATTRS = r"""(?P<attrs>(?:\s+(?:@\s*)?-?[A-Za-z_][A-Za-z0-9_]*)*)"""
    _SAY_WHAT = r"""(?P<quote>["'])(?P<text>(?:\\.|(?!(?P=quote)).)*)(?P=quote)(?P<trailing>.*)$"""
    DIALOGUE_LINE_RE = re.compile(
        r"^(?P<indent>\s*)(?:" + _SAY_WHO + _SAY_ATTRS + r"\s+)?" + _SAY_WHAT
    )
    COMMENTED_ORIG_RE = re.compile(
        r"^\s*#\s*(?:" + _SAY_WHO + _SAY_ATTRS + r"\s+)?" + _SAY_WHAT
    )
    OLD_STR_RE = re.compile(r"""^(\s*)old\s+(["'])((?:\\.|(?!\2).)*)\2\s*$""")
    NEW_STR_RE = re.compile(r"""^(\s*)new\s+(["'])((?:\\.|(?!\2).)*)\2\s*$""")

    @staticmethod
    def unescape_renpy_str(s: str) -> str:
        return (
            s.replace("\u200b", "")
            .replace("\\n", "\n")
            .replace('\\"', '"')
            .replace("\\'", "'")
            .replace("\\\\", "\\")
        )

    @staticmethod
    def escape_renpy_str(s: str, quote: str = '"') -> str:
        res = s.replace("\\", "\\\\").replace("\r\n", "\n").replace("\r", "\n").replace("\n", "\\n")
        if quote == '"':
            res = res.replace('"', '\\"')
        else:
            res = res.replace("'", "\\'")
        return res

    @classmethod
    def parse_tl_dir(cls, tl_dir: str, resolver: Optional[RenpyCharacterResolver] = None) -> List[RenpyEntry]:
        if not os.path.isdir(tl_dir):
            raise FileNotFoundError(f"Ren'Py translation directory not found: {tl_dir}")

        paths: List[str] = []
        for root, dirs, files in os.walk(tl_dir):
            dirs.sort()
            paths.extend(os.path.join(root, fn) for fn in sorted(files) if fn.lower().endswith(".rpy"))
        # ไฟล์ที่ ATF เขียนเอง (atf_*.rpy) ไว้ท้ายสุด: สร้าง/เพิ่มทีหลัง (เช่น prepare-table) ต้องไม่ทำให้เลขแถวของบทเกมเลื่อน
        # ไม่งั้น fingerprint ของ triad (ผูก csv_row) ไม่ตรงทั้งเกมและต้องวิเคราะห์ใหม่หมด
        paths.sort(key=lambda fp: os.path.basename(fp).startswith("atf_"))
        entries: List[RenpyEntry] = []
        for fp in paths:
            rel_tl = os.path.relpath(fp, tl_dir).replace("\\", "/")
            entries.extend(cls.parse_tl_file(fp, rel_tl, resolver))
        return entries

    @classmethod
    def parse_tl_file(
        cls,
        file_path: str,
        rel_tl: str,
        resolver: Optional[RenpyCharacterResolver] = None
    ) -> List[RenpyEntry]:
        entries: List[RenpyEntry] = []
        with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
            lines = f.readlines()

        current_block_id = ""
        in_strings_block = False
        last_source_ref = ""
        last_commented_orig: Optional[str] = None
        pending_old: Optional[Tuple[int, str]] = None
        last_dialogue_speaker = ""

        for line_no, raw_line in enumerate(lines, start=1):
            stripped = raw_line.strip()
            if not stripped:
                continue

            # อ้างอิงบรรทัดต้นฉบับ (# game/story/...:187)
            sref = cls.SOURCE_REF_RE.match(stripped)
            if sref:
                last_source_ref = sref.group(1)
                continue

            # หัวบล็อก translate <lang> <id>:
            tb = cls.TRANSLATE_BLOCK_RE.match(stripped)
            if tb:
                current_block_id = tb.group(1)
                in_strings_block = (current_block_id == "strings")
                last_commented_orig = None
                pending_old = None
                continue

            if not current_block_id:
                continue

            if in_strings_block:
                # รูปแบบ old "..." / new "..."
                om = cls.OLD_STR_RE.match(raw_line)
                if om:
                    pending_old = (line_no, cls.unescape_renpy_str(om.group(3)))
                    continue
                nm = cls.NEW_STR_RE.match(raw_line)
                if nm and pending_old is not None:
                    _, orig_text = pending_old
                    new_text = cls.unescape_renpy_str(nm.group(3))
                    init_val = new_text if new_text != orig_text else ""
                    entries.append(RenpyEntry(
                        entry_type="string",
                        tl_file=rel_tl,
                        tl_line=line_no,
                        block_id="strings",
                        source_ref=last_source_ref,
                        speaker_raw="",
                        speaker_canonical="System",
                        original=orig_text,
                        initial=init_val,
                        trailing_clause="",
                        role="UI/String",
                    ))
                    pending_old = None
                continue

            # Dialogue block: บรรทัดคอมเมนต์ต้นฉบับ (# k "Hello")
            cm = cls.COMMENTED_ORIG_RE.match(raw_line)
            if cm:
                last_commented_orig = cls.unescape_renpy_str(cm.group("text"))
                continue

            if stripped.startswith("#"):
                continue

            # Dialogue block: บรรทัดเป้าหมายที่เกมอ่านจริง
            dm = cls.DIALOGUE_LINE_RE.match(raw_line)
            if dm:
                spk_raw = (dm.group("who") or "").strip()
                cur_text = cls.unescape_renpy_str(dm.group("text"))
                trailing = dm.group("trailing").rstrip("\r\n")
                orig_text = last_commented_orig if last_commented_orig is not None else cur_text
                init_val = cur_text if (last_commented_orig is not None and cur_text != last_commented_orig) else ""

                if spk_raw == "extend":
                    spk_canon = last_dialogue_speaker
                elif spk_raw == "centered":
                    spk_canon = ""
                else:
                    spk_canon = resolver.resolve_speaker(spk_raw) if resolver else spk_raw
                    if spk_canon:
                        last_dialogue_speaker = spk_canon
                role = "Dialogue/Story" if spk_canon else "Narration/Story"

                entries.append(RenpyEntry(
                    entry_type="dialogue",
                    tl_file=rel_tl,
                    tl_line=line_no,
                    block_id=current_block_id,
                    source_ref=last_source_ref,
                    speaker_raw=spk_raw,
                    speaker_canonical=spk_canon,
                    original=orig_text,
                    initial=init_val,
                    trailing_clause=trailing,
                    role=role,
                ))
                last_commented_orig = None

        return entries

    @staticmethod
    def insert_thai_word_breaks(text: str) -> str:
        """
        แทรก Zero-Width Space (U+200B) ตามขอบเขตคำภาษาไทยจริงด้วย pythainlp (engine='newmm')
        เพื่อให้เอนจิน Ren'Py (ซึ่งรองรับ U+200B กว้าง 0px ใน renpy/text/font.py)
        ตัดขึ้นบรรทัดใหม่พอดีกรอบอัตโนมัติแบบเต็มคำ ไม่ตัดกลางคำ และไม่แตะต้องแท็ก [...], {...}
        """
        if not text or not re.search(r"[\u0e00-\u0e7f]", text):
            return text
        try:
            from pythainlp.tokenize import word_tokenize
        except ImportError:
            return text

        tag_split = re.compile(r"(\[[^\]]+\]|\{[^}]+\}|\\n|\n|\s+)")
        parts = tag_split.split(text)
        out: List[str] = []
        for idx, part in enumerate(parts):
            if not part or idx % 2 == 1:
                out.append(part)
                continue
            if re.search(r"[\u0e00-\u0e7f]", part):
                tokens = [t for t in word_tokenize(part, engine="newmm", keep_whitespace=False) if t]
                out.append("\u200b".join(tokens) if tokens else part)
            else:
                out.append(part)
        return "".join(out)

    @classmethod
    def inject_tl_csv(
        cls,
        tl_dir: str,
        csv_path: str,
        dry_run: bool = False,
        backup_root: Optional[str] = None,
        speaker_map: Optional[Dict[str, str]] = None,
    ) -> Dict[str, int]:
        """
        ฉีดคำแปลจาก ATF CSV (คอลัมน์ Initial) กลับเข้าไฟล์ game/tl/<lang>/*.rpy
        โดยอ้างอิงตำแหน่งไฟล์และบรรทัด (Filename / Row หรือ Note: tl_file:line)
        """
        if not os.path.exists(csv_path):
            raise FileNotFoundError(f"Translated CSV not found: {csv_path}")

        with open(csv_path, "r", encoding="utf-8-sig", errors="ignore") as f:
            rows = list(csv.reader(f))
        if not rows:
            return {"updated": 0, "files": 0}

        header = [c.strip().lower() for c in rows[0]]
        orig_idx = header.index("original") if "original" in header else 0
        init_idx = header.index("initial") if "initial" in header else 1
        file_idx = header.index("filename") if "filename" in header else -1
        row_idx = header.index("row") if "row" in header else -1
        note_idx = header.index("note") if "note" in header else -1

        # จัดกลุ่มการแก้ไขตามไฟล์ tl/<lang>/<rel_path> พร้อมเก็บ (orig, init) เพื่อตรวจยืนยันก่อนเขียนทับ
        updates_by_file: Dict[str, Dict[int, Tuple[str, str]]] = {}
        updates_by_orig: Dict[str, Dict[str, List[str]]] = {}
        for r in rows[1:]:
            if len(r) <= max(orig_idx, init_idx):
                continue
            orig = unprotect_csv_cell(r[orig_idx])
            init = unprotect_csv_cell(r[init_idx])
            if is_spreadsheet_error(init):
                continue
            # ข้ามเฉพาะแถวที่ Initial ว่างเปล่า; หาก Initial == Original ให้เขียนทับกลับเข้า .rpy เพื่อล้างคำแปลเก่าที่อาจค้าง/เลื่อนจากรอบก่อน
            if not init or not init.strip():
                continue

            tl_rel = ""
            tl_line = 0
            # รองรับทั้ง Filename+Row และ Note (renpy_tl:rel_path:line)
            if note_idx != -1 and len(r) > note_idx and r[note_idx].startswith("renpy_tl:"):
                parts = r[note_idx].split(":", 2)
                if len(parts) == 3 and parts[2].isdigit():
                    tl_rel = parts[1]
                    tl_line = int(parts[2])
            if (not tl_rel or tl_line <= 0) and file_idx != -1 and row_idx != -1 and len(r) > max(file_idx, row_idx):
                if r[row_idx].strip().isdigit():
                    tl_rel = r[file_idx].strip()
                    tl_line = int(r[row_idx].strip())

            if tl_rel and tl_line > 0:
                updates_by_file.setdefault(tl_rel, {})[tl_line] = (orig, init)
                updates_by_orig.setdefault(tl_rel, {}).setdefault(orig, []).append(init)

        if not updates_by_file:
            return {"updated": 0, "files": 0}

        backup_dir = ""
        if not dry_run:
            ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
            if backup_root:
                backup_dir = os.path.join(backup_root, "backups", f"tl_{ts}")
            else:
                # หลีกเลี่ยงการสร้างโฟลเดอร์สำรองไว้ใน game/ หรือ game/tl/ เพราะ Ren'Py จะโหลดไฟล์ .rpy ซ้ำจน Crash!
                abs_tl = os.path.abspath(tl_dir)
                parent_tl = os.path.dirname(abs_tl)
                if os.path.basename(parent_tl).lower() == "tl":
                    game_dir = os.path.dirname(parent_tl)
                    safe_base = os.path.dirname(game_dir) if os.path.basename(game_dir).lower() == "game" else game_dir
                else:
                    safe_base = os.path.dirname(abs_tl)
                backup_dir = os.path.join(safe_base, "_atf_backups", f"tl_{ts}")
            os.makedirs(backup_dir, exist_ok=True)
            print(f"💾 [Ren'Py Backup] สำรองไฟล์ tl ต้นฉบับไว้ที่: {backup_dir}")

        total_updated = 0
        files_modified = 0

        for tl_rel, line_map in updates_by_file.items():
            full_path = os.path.join(tl_dir, tl_rel.replace("/", os.sep))
            if not os.path.exists(full_path):
                continue

            with open(full_path, "r", encoding="utf-8", errors="ignore") as f:
                lines = f.readlines()

            # สร้างดัชนี (line_idx -> orig_text) ของไฟล์จริงบนดิสก์ เพื่อตรวจสอบ 1:1 ก่อนฉีดทับ (กันเลข Row เลื่อน)
            file_orig_at_idx: Dict[int, str] = {}
            orig_to_indices: Dict[str, List[int]] = {}
            norm_orig_to_indices: Dict[str, List[int]] = {}
            cur_pending_old: Optional[str] = None
            cur_comment_orig: Optional[str] = None
            in_str_blk = False
            for i_ln, raw_l in enumerate(lines):
                st_l = raw_l.strip()
                tb = cls.TRANSLATE_BLOCK_RE.match(st_l)
                if tb:
                    in_str_blk = (tb.group(1) == "strings")
                    cur_pending_old = None
                    cur_comment_orig = None
                    continue
                if in_str_blk:
                    om = cls.OLD_STR_RE.match(raw_l)
                    if om:
                        cur_pending_old = cls.unescape_renpy_str(om.group(3))
                        continue
                    nm_chk = cls.NEW_STR_RE.match(raw_l)
                    if nm_chk and cur_pending_old is not None:
                        file_orig_at_idx[i_ln] = cur_pending_old
                        orig_to_indices.setdefault(cur_pending_old, []).append(i_ln)
                        norm_orig_to_indices.setdefault(cur_pending_old.strip().lstrip("'"), []).append(i_ln)
                        cur_pending_old = None
                else:
                    cm_chk = cls.COMMENTED_ORIG_RE.match(raw_l)
                    if cm_chk:
                        cur_comment_orig = cls.unescape_renpy_str(cm_chk.group("text"))
                        continue
                    if st_l.startswith("#") or not st_l:
                        continue
                    dm_chk = cls.DIALOGUE_LINE_RE.match(raw_l)
                    if dm_chk and cur_comment_orig is not None:
                        file_orig_at_idx[i_ln] = cur_comment_orig
                        orig_to_indices.setdefault(cur_comment_orig, []).append(i_ln)
                        norm_orig_to_indices.setdefault(cur_comment_orig.strip().lstrip("'"), []).append(i_ln)
                        cur_comment_orig = None

            # จับคู่ (target_idx -> new_th): ใช้เลขบรรทัดเฉพาะเมื่อ Original ตรงกัน 100% (หรือต่างแค่ช่องว่าง/' นำหน้าที่ Excel ตัด), มิฉะนั้น fallback ไปหาบรรทัดที่ Original ตรงกันในไฟล์
            resolved_idx_map: Dict[int, str] = {}
            used_orig_cursor: Dict[str, int] = {}
            for ln, (exp_orig, new_th) in line_map.items():
                idx = ln - 1
                actual_orig = file_orig_at_idx.get(idx)
                norm_exp = exp_orig.strip().lstrip("'")
                if actual_orig is not None and (
                    actual_orig == exp_orig
                    or actual_orig.strip().lstrip("'") == norm_exp
                ):
                    resolved_idx_map[idx] = new_th
                else:
                    cands = orig_to_indices.get(exp_orig) or norm_orig_to_indices.get(norm_exp, [])
                    cur_pos = used_orig_cursor.get(exp_orig, 0)
                    while cur_pos < len(cands) and cands[cur_pos] in resolved_idx_map:
                        cur_pos += 1
                    if cur_pos < len(cands):
                        resolved_idx_map[cands[cur_pos]] = new_th
                        used_orig_cursor[exp_orig] = cur_pos + 1

            changed_in_file = 0
            for idx, new_th in sorted(resolved_idx_map.items()):
                cur_line = lines[idx]

                # ตรวจสอบว่าเป็น new "..." หรือ dialogue line
                nm = cls.NEW_STR_RE.match(cur_line)
                if nm:
                    indent, quote = nm.group(1), nm.group(2)
                    wrapped_th = cls.insert_thai_word_breaks(new_th)
                    escaped = cls.escape_renpy_str(wrapped_th, quote=quote)
                    lines[idx] = f"{indent}new {quote}{escaped}{quote}\n"
                    changed_in_file += 1
                    continue

                dm = cls.DIALOGUE_LINE_RE.match(cur_line)
                if dm:
                    indent = dm.group("indent")
                    spk_raw = dm.group("who")
                    spk_attrs = dm.group("attrs") or ""
                    quote = dm.group("quote")
                    trailing = dm.group("trailing").rstrip("\r\n")
                    # แปลชื่อผู้พูดแบบ Inline Quoted Speaker (เช่น "Mr. Kazo" "..." -> "คุณคาโซ่" "...") ตาม Glossary
                    if spk_raw and speaker_map and len(spk_raw) >= 2 and spk_raw[0] in ('"', "'") and spk_raw[-1] == spk_raw[0]:
                        spk_q = spk_raw[0]
                        spk_inner = cls.unescape_renpy_str(spk_raw[1:-1]).strip()
                        th_spk = speaker_map.get(spk_inner)
                        if not th_spk:
                            low_spk = spk_inner.lower()
                            th_spk = next((v for k, v in speaker_map.items() if k.lower() == low_spk), None)
                        if th_spk:
                            spk_raw = f"{spk_q}{cls.escape_renpy_str(th_spk, quote=spk_q)}{spk_q}"
                    wrapped_th = cls.insert_thai_word_breaks(new_th)
                    escaped = cls.escape_renpy_str(wrapped_th, quote=quote)
                    # คง Image Attributes (เช่น `laugh`, `@ tired`) ไว้ครบ 100% เพื่อไม่ให้สีหน้าตัวละครหาย
                    spk_prefix = f"{spk_raw}{spk_attrs} " if spk_raw else ""
                    lines[idx] = f"{indent}{spk_prefix}{quote}{escaped}{quote}{trailing}\n"
                    changed_in_file += 1

            if changed_in_file > 0:
                total_updated += changed_in_file
                files_modified += 1
                if not dry_run:
                    bak_path = os.path.join(backup_dir, tl_rel.replace("/", os.sep))
                    os.makedirs(os.path.dirname(bak_path), exist_ok=True)
                    shutil.copy2(full_path, bak_path)

                    tmp_path = full_path + ".tmp"
                    with open(tmp_path, "w", encoding="utf-8", newline="") as out_f:
                        out_f.writelines(lines)
                    os.replace(tmp_path, full_path)

        return {"updated": total_updated, "files": files_modified}
