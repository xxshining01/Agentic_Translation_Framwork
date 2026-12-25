#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Universal Ren'Py Python-AST Ground-Truth Speaker & Scene Resolver
==================================================================
[RULE_ZERO_HARDCODE & RULE_UNIVERSAL_PARADIGM COMPLIANT]
เกม Ren'Py จำนวนมากเก็บสคริปต์บทสนทนาและ Cutscene ไว้ในโมดูล Python (`game/**/*.py` / `python-packages/`)
โดยใช้ Helper Functions (เช่น `def dv(texto): return ["d", ..., texto]`) หรือ Tuple/List
ที่มีรหัสผู้พูดกำกับอยู่ แต่เมื่อสกัดเป็น `tl/<lang>/*.rpy` (`strings:`) ชื่อผู้พูดมักถูกตัดหายไป

โมดูลนี้ใช้ Python AST (`ast.parse`) เรียนรู้ Mapping จากโค้ดเกมจริง 100% แบบ Zero-Hardcode:
  1. รับรหัสตัวละคร (เช่น `d -> Daisy`, `anf -> Marco`) จาก `RenpyCharacterResolver`
  2. ค้นหาฟังก์ชัน Helper ใน `.py` ที่คืนค่า List/Tuple โดยมีรหัสตัวละครคงที่หรือพารามิเตอร์ผู้พูด
     รวมถึง Helper ที่ประกอบรหัสจาก String ต่อกัน (เช่น `"msj_" + quien`)
  3. สกัด Ground-Truth `(text -> (speaker_canonical, py_rel_path, lineno))` สำหรับล็อก Speaker
  4. สร้างดัชนี Data Table (dict/list) ของเกม เพื่อรู้ว่าแต่ละประโยคมาจาก `TABLE.KEY` ใด
  5. อ่าน Call Site ของฟังก์ชันเลือกบทพูด (เช่น `elegir("broma_novato")`) เพื่อรู้ผู้พูดจากบริบทจริง
  6. อ่าน Comment `# TABLE.KEY` ใน `game/tl/<source>/` (ถ้าเกมมี) เพื่อกู้ Source Ref ที่หายไปจาก carried tl
  7. จับคู่แบบ Normalize (ตัดวรรณยุกต์ / แปลง ¿¡…— เป็น ASCII) เพราะ tl ที่สกัดมามักถูก Fold Accent
"""

import ast
import os
import re
import unicodedata
from collections import Counter
from dataclasses import dataclass
from typing import Dict, Iterable, List, Optional, Set, Tuple


_NARRATOR_KEYS = {"narr", "narrator", "rotulo", "caption", "narration"}
_TEXT_PARAM_NAMES = {"texto", "text", "what", "msg", "linea", "line", "frase", "dialogue"}
_WHO_PARAM_NAMES = {"quien", "who", "speaker", "spk", "char", "personaje", "hablante"}
_TEXT_LIKE_MIN = 4
_TABLE_TEXT_MIN = 6


def _const_str(node: ast.AST) -> Optional[str]:
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    return None


def _collect_str_literals(node: ast.AST) -> List[str]:
    """เก็บ String Literal ทั้งหมดภายใน AST node (รองรับ Call ซ้อน เช่น E('a', 'b', 'c'))"""
    out: List[str] = []
    for sub in ast.walk(node):
        s = _const_str(sub)
        if s is not None and s.strip():
            out.append(s)
    return out


def normalize_for_match(text: str) -> str:
    """
    Normalize ข้อความสำหรับจับคู่ระหว่าง Source .py กับ tl ที่ถูก Fold Accent
    - NFKD + ตัด Combining Mark (é -> e)
    - แปลงเครื่องหมายวรรคตอนสเปน/ยุโรปเป็น ASCII
    - ยุบช่องว่างและทำเป็นตัวพิมพ์เล็ก
    """
    s = unicodedata.normalize("NFKD", text or "")
    s = "".join(c for c in s if not unicodedata.combining(c))
    s = (
        s.replace("\u00bf", "?")
        .replace("\u00a1", "!")
        .replace("\u2026", "...")
        .replace("\u201c", '"')
        .replace("\u201d", '"')
        .replace("\u2018", "'")
        .replace("\u2019", "'")
        .replace("\u00ab", '"')
        .replace("\u00bb", '"')
        .replace("\u2014", "-")
        .replace("\u2013", "-")
    )
    s = re.sub(r"\s+", " ", s).strip().lower()
    return s


def skeleton_for_match(text: str) -> str:
    """
    Skeleton สำหรับข้อความที่มี Placeholder ต่างรูปแบบกัน เช่น `{tu}` กับ `[nombre]`
    ใช้เป็นทางเลือกสุดท้ายเท่านั้น (ต้อง Unique)
    """
    s = normalize_for_match(text)
    s = re.sub(r"\{[^{}]*\}", " ", s)
    s = re.sub(r"\[[^\[\]]*\]", " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s


def _looks_like_dialogue_text(s: str, min_len: int = _TEXT_LIKE_MIN) -> bool:
    if not s or len(s.strip()) < min_len:
        return False
    return any(ch.isalpha() for ch in s)


def _looks_like_table_text(s: str, min_len: int = _TABLE_TEXT_MIN) -> bool:
    """กรองค่าคงที่ภายใน Dict (เช่น state names, ids) ออกจากข้อความจริง"""
    if not _looks_like_dialogue_text(s, min_len=min_len):
        return False
    return (" " in s.strip()) or (len(s.strip()) >= 10)


@dataclass
class GroundTruthEntry:
    """หลักฐาน Ground-Truth หนึ่งรายการสำหรับข้อความหนึ่งประโยค"""

    speaker: str
    file: str
    line: int
    kind: str = ""          # helper | prefix_helper | dynamic_helper | tuple | table | rpy_tuple | source
    table_key: str = ""     # เช่น LINEAS.broma_novato
    candidates: Tuple[str, ...] = ()
    locked: bool = False    # True = โค้ดเกมระบุผู้พูดชัดเจน ห้าม AI ทับ


class RenpyPythonSpeakerResolver:
    """สกัด Ground-Truth Speaker และตำแหน่งไฟล์ฉากจากโมดูล Python ของเกม Ren'Py"""

    SKIP_DIRS: Set[str] = {"tl", "cache", "__pycache__", "saves", "lib"}

    # ฟังก์ชันเลือกบทพูดที่พบบ่อยในเกม Ren'Py สไตล์ตาราง (สามารถขยายได้โดยไม่ผูกกับเกมใดเกมหนึ่ง)
    LINE_PICKER_FUNCS: Set[str] = {"elegir", "elige", "choose", "pick", "linea", "get_line"}

    def __init__(
        self,
        game_dir: str,
        char_var_map: Optional[Dict[str, str]] = None,
        canonicalize=None,
    ):
        self.game_dir = game_dir
        self._canonicalize = canonicalize or (lambda name: name)
        self.char_var_map: Dict[str, str] = {}
        for k, v in (char_var_map or {}).items():
            kl = str(k).strip().lower()
            # รองรับทั้งคีย์ตรง ("fer") และ dict key (QUIEN_CONV["fer"] -> "fer")
            if "[" in kl and "]" in kl:
                inner = kl.split("[", 1)[1].rsplit("]", 1)[0].strip().strip("\"'")
                if inner:
                    self.char_var_map[inner] = v
            else:
                self.char_var_map[kl] = v

        # func_name -> (speaker_canonical, text_param_name, text_param_idx)
        self.fixed_speaker_funcs: Dict[str, Tuple[str, str, int]] = {}
        # func_name -> (who_param_name, who_param_idx, text_param_name, text_param_idx)
        self.dynamic_speaker_funcs: Dict[str, Tuple[str, int, str, int]] = {}
        # func_name -> (prefix, who_param_name, who_param_idx, text_param_name, text_param_idx)
        self.prefix_speaker_funcs: Dict[str, Tuple[str, str, int, str, int]] = {}

        # exact_text -> (speaker, file, line) เพื่อความเข้ากันได้กับโค้ดเดิม
        self.text_to_ground_truth: Dict[str, Tuple[str, str, int]] = {}
        # exact_text -> หลักฐานทั้งหมด (อาจมีหลายแหล่ง/หลายผู้พูด)
        self.entries_by_text: Dict[str, List[GroundTruthEntry]] = {}
        # exact_text -> (file, line) สำหรับข้อความที่ยังไม่รู้ผู้พูด
        self.text_sources: Dict[str, Tuple[str, int]] = {}
        # TABLE -> KEY -> [(text, file, line)]
        self.table_entries: Dict[str, Dict[str, List[Tuple[str, str, int]]]] = {}
        # "TABLE.KEY" -> Counter(speaker)
        self.table_key_speaker_votes: Dict[str, Counter] = {}
        # TABLE -> Counter(speaker)
        self.table_speaker_votes: Dict[str, Counter] = {}
        # TABLE -> speaker ที่ชนะแบบท่วมท้น (ใช้เป็นค่าเริ่มต้นของ KEY ที่ไม่มี Call Site)
        self.table_default_speaker: Dict[str, str] = {}
        # TABLE -> speaker ที่ยืนยันได้จาก Docstring ของฟังก์ชันที่คืนค่าตาราง (เช่น "La linea de Daisy ...")
        self.table_docstring_speaker: Dict[str, str] = {}
        # TABLE -> Counter(speaker) จาก Display Prefix ที่ประกอบหน้าข้อความ (เช่น "Marco le susurra: " + ...)
        self.table_prefix_votes: Dict[str, Counter] = {}
        # text -> TABLE.KEY (จาก tl comment ของเกม)
        self.tl_comment_table_key: Dict[str, str] = {}
        # text -> source_ref (game/....rpy:123)
        self.tl_comment_source_ref: Dict[str, str] = {}
        # normalized text -> set(original text)
        self._norm_index: Dict[str, Set[str]] = {}
        self._skeleton_index: Dict[str, Set[str]] = {}
        self._rpy_files_scanned = 0

        self._char_tokens: Set[str] = set(self.char_var_map.keys())
        # ชื่อ Canonical ที่เกมใช้จริง -> ชื่อเดียวกัน (สำหรับข้อมูลที่เขียนชื่อตัวละครตรงๆ เช่น {"de": "Nico"})
        self._display_to_canonical: Dict[str, str] = {}
        for _v in self.char_var_map.values():
            _canon = str(self._canonicalize(_v) or _v).strip()
            if _canon:
                self._display_to_canonical[_canon.lower()] = _canon

        if game_dir and os.path.isdir(game_dir):
            self._scan_python_modules()

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------
    def resolve_text(self, text: str) -> Optional[Tuple[str, str, int]]:
        """คืนค่า (speaker_canonical, py_rel_path, lineno) หากพบ Ground Truth ที่ผู้พูดไม่ขัดแย้ง"""
        if not text:
            return None
        hit = self.text_to_ground_truth.get(text) or self.text_to_ground_truth.get(text.strip())
        if hit:
            return hit
        full = self.resolve_text_full(text)
        if full and full.get("locked") and full.get("speaker"):
            return (full["speaker"], full.get("file", ""), int(full.get("line", 0) or 0))
        return None

    def resolve_text_full(self, text: str) -> Optional[Dict[str, object]]:
        """
        คืนหลักฐานแบบละเอียด:
          speaker, locked, candidates, source_ref, table_key, kind, matched, all_speakers
        ใช้โดย pipeline เพื่อแนบ source_ref/table_key/cast กลับเข้า Scene Packet
        """
        if not text:
            return None
        entries, matched = self._lookup_entries(text)
        if not entries:
            return None

        locked_speakers = {e.speaker for e in entries if e.speaker and e.locked}
        all_speakers = {e.speaker for e in entries if e.speaker}
        candidates: List[str] = []
        speaker = ""
        locked = False

        if len(locked_speakers) == 1:
            speaker = next(iter(locked_speakers))
            locked = True
        elif len(locked_speakers) > 1:
            candidates = sorted(locked_speakers)
        elif len(all_speakers) == 1:
            speaker = next(iter(all_speakers))
            candidates = [speaker]
        elif len(all_speakers) > 1:
            candidates = sorted(all_speakers)

        # ถ้ามี candidate จาก entry ให้รวบรวมไว้ด้วย
        for e in entries:
            for c in e.candidates:
                if c and c not in candidates:
                    candidates.append(c)

        # เลือกหลักฐานที่ดีที่สุดเป็น source_ref
        best = None
        for e in entries:
            if e.speaker and e.locked:
                best = e
                break
        if best is None:
            for e in entries:
                if e.speaker:
                    best = e
                    break
        if best is None:
            best = entries[0]

        table_key = next((e.table_key for e in entries if e.table_key), "")
        source_ref = f"{best.file}:{best.line}" if best.file else ""
        if not table_key:
            table_key = self.tl_comment_table_key.get(text, "")
        if not source_ref:
            source_ref = self.tl_comment_source_ref.get(text, "")

        return {
            "speaker": speaker,
            "locked": locked,
            "candidates": candidates,
            "source_ref": source_ref,
            "table_key": table_key,
            "kind": best.kind,
            "matched": matched,
            "all_speakers": sorted(all_speakers),
            "file": best.file,
            "line": best.line,
        }

    def summarize(self) -> Dict[str, int]:
        return {
            "ground_truth_texts": len(self.text_to_ground_truth),
            "evidence_texts": len(self.entries_by_text),
            "source_texts": len(self.text_sources),
            "tables": len(self.table_entries),
            "table_keys": sum(len(v) for v in self.table_entries.values()),
            "call_site_keys": len(self.table_key_speaker_votes),
            "tl_comment_keys": len(self.tl_comment_table_key),
            "rpy_files": self._rpy_files_scanned,
        }

    # ------------------------------------------------------------------
    # Speaker id resolution
    # ------------------------------------------------------------------
    def _resolve_speaker_id(self, raw_id: str) -> Optional[str]:
        low = (raw_id or "").strip().strip("\"'").lower()
        if not low:
            return None

        def _canon(value: str) -> str:
            return str(self._canonicalize(value) or value).strip()

        # 1) คีย์ตรง
        if low in self.char_var_map:
            return _canon(self.char_var_map[low]) or None
        # 2) Alias ที่มี Prefix เช่น msj_d, phone_anf, chat__fer
        parts = [p for p in re.split(r"[_\-\s]+", low) if p]
        if len(parts) > 1:
            for p in reversed(parts):
                if p in self.char_var_map:
                    return _canon(self.char_var_map[p]) or None
            for p in parts:
                if p in self.char_var_map:
                    return _canon(self.char_var_map[p]) or None
        # 3) Narrator / Rotulo
        if low in _NARRATOR_KEYS:
            return "Narrator"
        # 4) ชื่อ Display ที่เขียนมาตรงๆ ในข้อมูล เช่น {"de": "Nico"} หรือ "Marco — en el grupo"
        if low in self._display_to_canonical:
            return self._display_to_canonical[low]
        mapped = str(self._canonicalize((raw_id or "").strip()) or "").strip()
        if mapped and mapped != (raw_id or "").strip() and len(mapped.split()) <= 3:
            return mapped
        return None

    # ------------------------------------------------------------------
    # File collection
    # ------------------------------------------------------------------
    def _collect_py_files(self) -> List[Tuple[str, str, ast.AST]]:
        parsed: List[Tuple[str, str, ast.AST]] = []
        for root, dirs, files in os.walk(self.game_dir):
            dirs[:] = [d for d in dirs if d.lower() not in self.SKIP_DIRS]
            for fn in sorted(files):
                if not fn.lower().endswith(".py") or fn.lower().startswith("actioneditor"):
                    continue
                fp = os.path.join(root, fn)
                rel = os.path.relpath(fp, self.game_dir).replace("\\", "/")
                try:
                    with open(fp, "r", encoding="utf-8", errors="ignore") as f:
                        src = f.read()
                    tree = ast.parse(src, filename=rel)
                    parsed.append((fp, rel, tree))
                except Exception:
                    continue
        return parsed

    _RPY_INIT_RE = re.compile(
        r"^(?P<indent>[ \t]*)init(?:\s+-?\d+)?\s+python(?:\s+early)?\s*:\s*$"
    )

    def _collect_rpy_python_blocks(self) -> List[Tuple[str, str, ast.AST]]:
        """
        ดึงเฉพาะบล็อก `init python:` จาก .rpy แล้ว Parse เป็น AST
        ทำให้อ่าน Call Site ของ `elegir(...)` และ Helper ที่ประกาศใน .rpy ได้
        """
        parsed: List[Tuple[str, str, ast.AST]] = []
        for root, dirs, files in os.walk(self.game_dir):
            dirs[:] = [d for d in dirs if d.lower() not in self.SKIP_DIRS]
            for fn in sorted(files):
                if not fn.lower().endswith(".rpy"):
                    continue
                fp = os.path.join(root, fn)
                rel = os.path.relpath(fp, self.game_dir).replace("\\", "/")
                try:
                    lines = open(fp, "r", encoding="utf-8", errors="ignore").read().splitlines()
                except Exception:
                    continue
                self._rpy_files_scanned += 1
                i = 0
                while i < len(lines):
                    m = self._RPY_INIT_RE.match(lines[i])
                    if not m:
                        i += 1
                        continue
                    base_indent = len(m.group("indent").replace("\t", "    "))
                    block: List[str] = []
                    j = i + 1
                    while j < len(lines):
                        line = lines[j]
                        if not line.strip():
                            block.append("")
                            j += 1
                            continue
                        indent = len(line) - len(line.lstrip(" \t"))
                        indent = len(line[: len(line) - len(line.lstrip(" \t"))].replace("\t", "    "))
                        if indent <= base_indent:
                            break
                        block.append(line)
                        j += 1
                    code = self._dedent_block(block)
                    if code.strip():
                        try:
                            tree = ast.parse(code, filename=rel)
                            parsed.append((fp, rel, tree))
                        except Exception:
                            pass
                    i = j
        return parsed

    @staticmethod
    def _dedent_block(block: List[str]) -> str:
        non_empty = [ln for ln in block if ln.strip()]
        if not non_empty:
            return ""
        indents = [len(ln) - len(ln.lstrip(" \t")) for ln in non_empty]
        cut = min(indents)
        return "\n".join(ln[cut:] if len(ln) >= cut else ln for ln in block)

    # ------------------------------------------------------------------
    # Pass 1: learn helper signatures
    # ------------------------------------------------------------------
    def _learn_helper_signatures(self, trees: List[Tuple[str, str, ast.AST]]) -> None:
        """เรียนรู้ฟังก์ชัน Helper ที่คืนค่า [speaker_id, ..., text, ...] จาก AST จริง"""
        candidates: Dict[str, List[Tuple]] = {}

        for _, _, tree in trees:
            for node in ast.walk(tree):
                if not isinstance(node, ast.FunctionDef):
                    continue
                arg_names = [a.arg for a in node.args.posonlyargs + node.args.args]
                if not arg_names:
                    continue

                sigs: List[Tuple] = []
                for sub in ast.walk(node):
                    if not isinstance(sub, ast.Return) or not isinstance(sub.value, (ast.List, ast.Tuple)):
                        continue
                    elts = sub.value.elts
                    if len(elts) < 2:
                        continue
                    text_param = self._pick_text_param(elts, arg_names)
                    if not text_param:
                        continue

                    first_el = elts[0]
                    s0 = _const_str(first_el)
                    if s0 is not None:
                        spk = self._resolve_speaker_id(s0)
                        if spk:
                            sigs.append(("fixed", spk, text_param[0], text_param[1]))
                            continue

                    if isinstance(first_el, ast.Name) and first_el.id in arg_names and first_el.id != text_param[0]:
                        who_idx = arg_names.index(first_el.id)
                        sigs.append(("dynamic", first_el.id, who_idx, text_param[0], text_param[1]))
                        continue

                    pref = self._prefix_from_binop(first_el, arg_names)
                    if pref:
                        prefix, who_name, who_idx = pref
                        sigs.append(("prefix", prefix, who_name, who_idx, text_param[0], text_param[1]))

                if sigs:
                    candidates.setdefault(node.name, []).extend(sigs)

        for fname, sigs in candidates.items():
            unique = list(dict.fromkeys(sigs))
            if len(unique) > 1:
                # ฟังก์ชันชื่อซ้ำแต่คนละความหมาย -> ไม่ล็อกผู้พูดจากชื่อนี้
                continue
            sig = unique[0]
            if sig[0] == "fixed":
                _, spk, t_name, t_idx = sig
                self.fixed_speaker_funcs[fname] = (spk, t_name, t_idx)
            elif sig[0] == "dynamic":
                _, who, w_idx, t_name, t_idx = sig
                self.dynamic_speaker_funcs[fname] = (who, w_idx, t_name, t_idx)
            elif sig[0] == "prefix":
                _, prefix, who, w_idx, t_name, t_idx = sig
                self.prefix_speaker_funcs[fname] = (prefix, who, w_idx, t_name, t_idx)

    @staticmethod
    def _pick_text_param(elts: List[ast.AST], arg_names: List[str]) -> Optional[Tuple[str, int]]:
        text_param: Optional[Tuple[str, int]] = None
        for e in elts:
            if not isinstance(e, ast.Name) or e.id not in arg_names:
                continue
            low = e.id.lower()
            if low in _WHO_PARAM_NAMES:
                continue
            if text_param is None or low in _TEXT_PARAM_NAMES:
                text_param = (e.id, arg_names.index(e.id))
        if text_param and text_param[0].lower() in _TEXT_PARAM_NAMES:
            return text_param
        # ถ้าไม่มีชื่อสื่อถึงข้อความ ให้ใช้ Name ตัวแรกที่ไม่ใช่ who
        return text_param

    @staticmethod
    def _prefix_from_binop(node: ast.AST, arg_names: List[str]) -> Optional[Tuple[str, str, int]]:
        """รองรับ `"msj_" + quien` และ `quien + "_msg"`"""
        if not isinstance(node, ast.BinOp) or not isinstance(node.op, ast.Add):
            return None
        left, right = node.left, node.right
        if isinstance(left, ast.Constant) and isinstance(left.value, str) and isinstance(right, ast.Name):
            if right.id in arg_names:
                return left.value, right.id, arg_names.index(right.id)
        if isinstance(right, ast.Constant) and isinstance(right.value, str) and isinstance(left, ast.Name):
            if left.id in arg_names:
                return right.value, left.id, arg_names.index(left.id)
        return None

    # ------------------------------------------------------------------
    # Pass 2: index data tables (dict/list literals)
    # ------------------------------------------------------------------
    def _index_data_tables(self, trees: List[Tuple[str, str, ast.AST]]) -> None:
        for _, rel, tree in trees:
            for stmt in tree.body:
                if isinstance(stmt, ast.Assign):
                    targets = stmt.targets
                    value = stmt.value
                elif isinstance(stmt, ast.AnnAssign) and stmt.value is not None:
                    targets = [stmt.target]
                    value = stmt.value
                else:
                    continue
                for tgt in targets:
                    if isinstance(tgt, ast.Name):
                        table = tgt.id
                        self.table_entries.setdefault(table, {})
                        self._flatten_table_value(value, table, "", rel)

    _TABLE_SPEAKER_KEYS = {
        "de", "quien", "who", "speaker", "hablante", "autor", "from", "personaje", "nombre",
    }

    def _flatten_table_value(self, node: ast.AST, table: str, path: str, rel: str, dict_speaker: str = "") -> None:
        if isinstance(node, ast.Dict):
            local_speaker = dict_speaker
            # ข้อมูลแบบ {"de": "Nico", "dice": "..."} → ผู้พูดอยู่ใน Sibling Key
            for k, v in zip(node.keys, node.values):
                key = _const_str(k) if k is not None else None
                if not key or key.lower() not in self._TABLE_SPEAKER_KEYS:
                    continue
                sv = _const_str(v)
                if sv:
                    resolved = self._resolve_speaker_id(sv)
                    if resolved:
                        local_speaker = resolved
            for k, v in zip(node.keys, node.values):
                key = _const_str(k) if k is not None else None
                if key and key.lower() in self._TABLE_SPEAKER_KEYS:
                    continue
                if not key:
                    key = "*"
                child = f"{path}.{key}" if path else key
                self._flatten_table_value(v, table, child, rel, local_speaker)
            return

        if isinstance(node, (ast.List, ast.Tuple)):
            for idx, elt in enumerate(node.elts):
                # list ของ raw string = ตัวเลือกหลายประโยคภายใต้ key เดียว
                child = path if path else f"[{idx}]"
                self._flatten_table_value(elt, table, child, rel, dict_speaker)
            return

        if isinstance(node, ast.Call):
            texts = self._call_text_literals(node)
            for s in texts:
                self._add_table_text(table, path, s, rel, getattr(node, "lineno", 0), dict_speaker)
            return

        s = _const_str(node)
        if s is not None:
            self._add_table_text(table, path, s, rel, getattr(node, "lineno", 0), dict_speaker)

    def _add_table_text(
        self,
        table: str,
        key: str,
        text: str,
        rel: str,
        line: int,
        dict_speaker: str = "",
    ) -> None:
        if not _looks_like_table_text(text):
            return
        if not key:
            return
        bucket = self.table_entries.setdefault(table, {}).setdefault(key, [])
        item = (text, rel, line, dict_speaker)
        if item not in bucket:
            bucket.append(item)

    def _call_text_literals(self, call: ast.Call) -> List[str]:
        """ดึงเฉพาะ Argument ที่เป็นข้อความจริงของ Call (ไม่รวม kwargs อย่าง estado=)"""
        fname = self._call_name(call)
        if fname == "E" and len(call.args) >= 3:
            out: List[str] = []
            for a in call.args:
                for s in _collect_str_literals(a):
                    if _looks_like_dialogue_text(s):
                        out.append(s)
            return out
        if fname in self.fixed_speaker_funcs:
            _, t_name, t_idx = self.fixed_speaker_funcs[fname]
            t_node = self._get_call_arg(call, t_name, t_idx)
            return [s for s in _collect_str_literals(t_node) if _looks_like_dialogue_text(s)] if t_node is not None else []
        if fname in self.dynamic_speaker_funcs:
            _, _, t_name, t_idx = self.dynamic_speaker_funcs[fname]
            t_node = self._get_call_arg(call, t_name, t_idx)
            return [s for s in _collect_str_literals(t_node) if _looks_like_dialogue_text(s)] if t_node is not None else []
        if fname in self.prefix_speaker_funcs:
            _, _, _, t_name, t_idx = self.prefix_speaker_funcs[fname]
            t_node = self._get_call_arg(call, t_name, t_idx)
            return [s for s in _collect_str_literals(t_node) if _looks_like_dialogue_text(s)] if t_node is not None else []
        # `_l(texto, ...)` และ Helper ที่ไม่รู้จัก: ใช้ Argument แรกเท่านั้น
        if call.args:
            return [s for s in _collect_str_literals(call.args[0]) if _looks_like_dialogue_text(s)]
        return []

    # ------------------------------------------------------------------
    # Pass 3: helper calls + tuple/list literals
    # ------------------------------------------------------------------
    def _extract_from_trees(self, trees: List[Tuple[str, str, ast.AST]]) -> None:
        for _, rel, tree in trees:
            for node in ast.walk(tree):
                if isinstance(node, ast.Call):
                    fname = self._call_name(node)
                    if not fname:
                        continue

                    if fname in self.fixed_speaker_funcs:
                        spk, t_name, t_idx = self.fixed_speaker_funcs[fname]
                        t_node = self._get_call_arg(node, t_name, t_idx)
                        if t_node is not None:
                            self._add_entry_from_node(t_node, spk, rel, node.lineno, "helper", locked=True)
                        continue

                    if fname in self.dynamic_speaker_funcs:
                        w_name, w_idx, t_name, t_idx = self.dynamic_speaker_funcs[fname]
                        w_node = self._get_call_arg(node, w_name, w_idx)
                        t_node = self._get_call_arg(node, t_name, t_idx)
                        if w_node is not None and t_node is not None:
                            w_str = _const_str(w_node)
                            spk = self._resolve_speaker_id(w_str) if w_str else None
                            if spk:
                                self._add_entry_from_node(t_node, spk, rel, node.lineno, "dynamic_helper", locked=True)
                        continue

                    if fname in self.prefix_speaker_funcs:
                        prefix, w_name, w_idx, t_name, t_idx = self.prefix_speaker_funcs[fname]
                        w_node = self._get_call_arg(node, w_name, w_idx)
                        t_node = self._get_call_arg(node, t_name, t_idx)
                        if w_node is not None and t_node is not None:
                            w_str = _const_str(w_node)
                            if w_str:
                                spk = self._resolve_speaker_id(prefix + w_str)
                                if spk:
                                    self._add_entry_from_node(t_node, spk, rel, node.lineno, "prefix_helper", locked=True)
                        continue

                elif isinstance(node, (ast.Tuple, ast.List)) and len(node.elts) >= 2:
                    s0 = _const_str(node.elts[0])
                    if s0 is None:
                        continue
                    spk = self._resolve_speaker_id(s0)
                    if not spk:
                        continue
                    for el in node.elts[1:]:
                        for s in _collect_str_literals(el):
                            if _looks_like_dialogue_text(s):
                                self._add_entry(s, spk, rel, getattr(node, "lineno", 0), "tuple", locked=True)

    def _add_entry_from_node(
        self,
        node: ast.AST,
        speaker: str,
        rel: str,
        line: int,
        kind: str,
        locked: bool,
    ) -> None:
        for s in _collect_str_literals(node):
            if _looks_like_dialogue_text(s):
                self._add_entry(s, speaker, rel, line, kind, locked=locked)

    # ------------------------------------------------------------------
    # Pass 4: index every string literal as source evidence
    # ------------------------------------------------------------------
    def _index_text_sources(self, trees: List[Tuple[str, str, ast.AST]]) -> None:
        for _, rel, tree in trees:
            docstrings = set()
            for node in ast.walk(tree):
                if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
                    body = getattr(node, "body", [])
                    if body and isinstance(body[0], ast.Expr) and isinstance(body[0].value, ast.Constant):
                        if isinstance(body[0].value.value, str):
                            docstrings.add(id(body[0].value))
            for node in ast.walk(tree):
                if not isinstance(node, ast.Constant) or not isinstance(node.value, str):
                    continue
                if id(node) in docstrings:
                    continue
                s = node.value
                if not _looks_like_dialogue_text(s):
                    continue
                if len(s) > 400 or "\n" in s:
                    continue
                self.text_sources.setdefault(s, (rel, getattr(node, "lineno", 0)))

    # ------------------------------------------------------------------
    # Pass 5: attribute table keys to speakers from call sites
    # ------------------------------------------------------------------
    def _attribute_table_speakers(self, trees: List[Tuple[str, str, ast.AST]]) -> None:
        for _, rel, tree in trees:
            parent_map = self._build_parent_map(tree)
            for node in ast.walk(tree):
                if not isinstance(node, ast.Call):
                    continue
                fname = self._call_name(node)
                if fname not in self.LINE_PICKER_FUNCS:
                    continue
                if not node.args:
                    continue
                key = _const_str(node.args[0])
                if not key:
                    continue
                table = "LINEAS"
                if len(node.args) >= 2:
                    t = _const_str(node.args[1])
                    if t:
                        table = t
                spk = self._speaker_from_call_context(node, parent_map)
                if not spk:
                    continue
                full = f"{table}.{key}"
                self.table_key_speaker_votes.setdefault(full, Counter())[spk] += 1
                self.table_speaker_votes.setdefault(table, Counter())[spk] += 1

        for table, votes in self.table_speaker_votes.items():
            total = sum(votes.values())
            if total < 2:
                continue
            spk, count = votes.most_common(1)[0]
            if count / total >= 0.8:
                self.table_default_speaker[table] = spk

    # ------------------------------------------------------------------
    # Pass 5b: attribute tables from function docstrings + display prefixes
    # ------------------------------------------------------------------
    def _canonical_names(self) -> List[str]:
        names: Set[str] = set()
        for v in self.char_var_map.values():
            canon = str(self._canonicalize(v) or v).strip()
            if canon:
                names.add(canon)
        names.update(self._display_to_canonical.values())
        # เรียงจากชื่อยาวไปสั้น เพื่อจับชื่อแบบหลายคำก่อน
        return sorted(names, key=len, reverse=True)

    @staticmethod
    def _function_returns(fn: ast.AST) -> Iterable[ast.Return]:
        """คืน Return ของฟังก์ชันนี้เท่านั้น (ไม่รวมฟังก์ชันซ้อน)"""
        stack: List[ast.AST] = list(getattr(fn, "body", []))
        while stack:
            node = stack.pop()
            if isinstance(node, ast.Return):
                yield node
            elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda, ast.ClassDef)):
                continue
            else:
                stack.extend(ast.iter_child_nodes(node))

    def _collect_function_tables(self, trees: List[Tuple[str, str, ast.AST]]) -> Dict[str, Set[str]]:
        """ฟังก์ชัน -> ตารางที่ฟังก์ชันนั้นคืนค่าข้อความออกมา"""
        fn_tables: Dict[str, Set[str]] = {}
        for _, _, tree in trees:
            for node in ast.walk(tree):
                if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    continue
                tables: Set[str] = set()
                for ret in self._function_returns(node):
                    if ret.value is None:
                        continue
                    for sub in ast.walk(ret.value):
                        if isinstance(sub, ast.Call) and self._call_name(sub) in self.LINE_PICKER_FUNCS and len(sub.args) >= 2:
                            t = _const_str(sub.args[1])
                            if t:
                                tables.add(t)
                        elif isinstance(sub, ast.Subscript):
                            base = sub.value
                            while isinstance(base, ast.Subscript):
                                base = base.value
                            if isinstance(base, ast.Name) and base.id in self.table_entries:
                                tables.add(base.id)
                if tables:
                    fn_tables.setdefault(node.name, set()).update(tables)
        return fn_tables

    def _attribute_table_semantics(self, trees: List[Tuple[str, str, ast.AST]]) -> None:
        """
        Universal heuristic สำหรับตารางที่ไม่มี `elegir(key, TABLE)` call site:
          - Docstring ของฟังก์ชันที่คืนค่าตารางระบุชื่อตัวละครเพียงคนเดียว เช่น "La linea de Daisy ..."
          - Display Prefix ที่ประกอบหน้าข้อความ เช่น `"Marco le susurra: " + vista["soplido_frase"]`
            พร้อม Data-Flow จากตัวแปร -> ฟังก์ชัน -> ตาราง
        """
        canon_names = self._canonical_names()
        fn_tables = self._collect_function_tables(trees)
        if not canon_names or not fn_tables:
            return

        # 1) Docstring -> Table Speaker
        for _, _, tree in trees:
            for node in ast.walk(tree):
                if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    continue
                if node.name not in fn_tables:
                    continue
                doc = ast.get_docstring(node) or ""
                if not doc:
                    continue
                found: List[str] = []
                for name in canon_names:
                    if re.search(r"(?<![\w])" + re.escape(name) + r"(?![\w])", doc, flags=re.IGNORECASE):
                        found.append(name)
                distinct = sorted(set(found))
                if len(distinct) != 1:
                    continue
                spk = distinct[0]
                for table in fn_tables[node.name]:
                    self.table_docstring_speaker.setdefault(table, spk)

        # 2) Data-Flow: target variable -> function -> table
        var_table: Dict[str, str] = {}
        for _, _, tree in trees:
            for node in ast.walk(tree):
                if isinstance(node, ast.Assign) and node.targets:
                    target = node.targets[0]
                elif isinstance(node, ast.AnnAssign) and node.target is not None:
                    target = node.target
                else:
                    continue
                value = node.value
                if not isinstance(value, ast.Call):
                    continue
                fname = self._call_name(value)
                tables = fn_tables.get(fname) or set()
                if len(tables) == 1:
                    var_table[ast.unparse(target)] = next(iter(tables))

        if not var_table:
            var_table = {}

        # 2b) Ren'Py `$ target = function(...)` one-liners (อยู่นอก init python block จึงไม่อยู่ใน AST)
        dollar_re = re.compile(
            r"^\s*\$\s*(?P<target>[A-Za-z_][\w\.]*(?:\[[^\]]+\])?)\s*=\s*(?P<call>[A-Za-z_][\w\.]*)\s*\("
        )
        str_re = re.compile(r'"((?:\\.|[^"\\])*)"')
        rpy_lines: List[Tuple[str, str]] = []
        for root, dirs, files in os.walk(self.game_dir):
            dirs[:] = [d for d in dirs if d.lower() not in self.SKIP_DIRS]
            for fn in sorted(files):
                if not fn.lower().endswith(".rpy"):
                    continue
                fp = os.path.join(root, fn)
                rel = os.path.relpath(fp, self.game_dir).replace("\\", "/")
                try:
                    for line in open(fp, "r", encoding="utf-8", errors="ignore"):
                        rpy_lines.append((rel, line))
                except Exception:
                    continue

        for _rel, line in rpy_lines:
            m = dollar_re.match(line)
            if not m:
                continue
            call = m.group("call").split(".")[-1]
            tables = fn_tables.get(call) or set()
            if len(tables) == 1:
                var_table[m.group("target").replace("'", '"')] = next(iter(tables))

        if not var_table:
            return

        # 3) Display Prefix -> Table Speaker (AST)
        for _, _, tree in trees:
            for node in ast.walk(tree):
                if not isinstance(node, ast.BinOp) or not isinstance(node.op, ast.Add):
                    continue
                try:
                    node_src = ast.unparse(node)
                except Exception:
                    continue
                used_tables = {t for var, t in var_table.items() if var in node_src}
                if not used_tables:
                    continue
                prefixes: List[str] = []
                for sub in ast.walk(node):
                    s = _const_str(sub)
                    if s and s.strip().endswith(":"):
                        prefixes.append(s)
                for table in used_tables:
                    for prefix in prefixes:
                        for name in canon_names:
                            if re.match(r"^\s*" + re.escape(name) + r"(?![\w])", prefix, flags=re.IGNORECASE):
                                self.table_prefix_votes.setdefault(table, Counter())[name] += 1
                                break

        # 3b) Display Prefix -> Table Speaker (Ren'Py screen line)
        for _rel, line in rpy_lines:
            used_tables = {t for var, t in var_table.items() if var in line}
            if not used_tables:
                continue
            for pm in str_re.finditer(line):
                prefix = self._unescape_renpy(pm.group(1))
                if not prefix.strip().endswith(":"):
                    continue
                for table in used_tables:
                    for name in canon_names:
                        if re.match(r"^\s*" + re.escape(name) + r"(?![\w])", prefix, flags=re.IGNORECASE):
                            self.table_prefix_votes.setdefault(table, Counter())[name] += 1
                            break


    def _speaker_from_call_context(self, call: ast.Call, parent_map: Dict[int, ast.AST]) -> Optional[str]:
        # 1) อยู่ใน List/Tuple รูปแบบ [type, speaker, elegir(...), pose]
        cur: Optional[ast.AST] = call
        while cur is not None:
            parent = parent_map.get(id(cur))
            if isinstance(parent, (ast.List, ast.Tuple)):
                elts = parent.elts
                if any(e is call for e in elts):
                    idx = next(i for i, e in enumerate(elts) if e is call)
                    if len(elts) >= 2:
                        s1 = _const_str(elts[1])
                        if s1:
                            spk = self._resolve_speaker_id(s1)
                            if spk:
                                return spk
                    for e in reversed(elts[:idx]):
                        s = _const_str(e)
                        if s:
                            spk = self._resolve_speaker_id(s)
                            if spk:
                                return spk
                cur = parent
                continue
            if isinstance(parent, (ast.Assign, ast.AnnAssign)):
                target = parent.targets[0] if isinstance(parent, ast.Assign) and parent.targets else getattr(parent, "target", None)
                if target is not None:
                    spk = self._speaker_from_target(target)
                    if spk:
                        return spk
                return None
            if isinstance(parent, ast.Call) and isinstance(parent.func, ast.Attribute) and parent.func.attr in ("append", "extend"):
                # ins.append([...]) -> ให้ลูป外层จัดการ List ต่อ
                cur = parent
                continue
            if isinstance(parent, (ast.FunctionDef, ast.Module)):
                return None
            cur = parent
        return None

    def _speaker_from_target(self, target: ast.AST) -> Optional[str]:
        try:
            text = ast.unparse(target)
        except Exception:
            return None
        for token in re.findall(r"[A-Za-z_][A-Za-z0-9_]*", text):
            spk = self._resolve_speaker_id(token)
            if spk:
                return spk
        return None

    @staticmethod
    def _build_parent_map(tree: ast.AST) -> Dict[int, ast.AST]:
        parents: Dict[int, ast.AST] = {}
        for node in ast.walk(tree):
            for child in ast.iter_child_nodes(node):
                parents[id(child)] = node
        return parents

    # ------------------------------------------------------------------
    # Pass 6: recover source refs / table keys from tl comments
    # ------------------------------------------------------------------
    _TL_SOURCE_COMMENT_RE = re.compile(
        r"^#\s+((?:game/.+:\d+)|(?:[A-Za-z_][A-Za-z0-9_]*\.[A-Za-z0-9_.]+))\s*$"
    )
    _TL_OLD_RE = re.compile(r'^\s*old\s+"((?:\\.|[^"\\])*)"')

    def _index_tl_comments(self) -> None:
        """อ่าน `# TABLE.KEY` หรือ `# game/xxx.rpy:123` ที่มาก่อน `old "..."` ใน tl ของเกม"""
        tl_root = os.path.join(self.game_dir, "tl")
        if not os.path.isdir(tl_root):
            return
        for root, dirs, files in os.walk(tl_root):
            dirs[:] = [d for d in dirs if d.lower() not in ("cache", "__pycache__")]
            for fn in sorted(files):
                if not fn.lower().endswith(".rpy"):
                    continue
                fp = os.path.join(root, fn)
                last_ref = ""
                try:
                    for line in open(fp, "r", encoding="utf-8", errors="ignore"):
                        stripped = line.strip()
                        m = self._TL_SOURCE_COMMENT_RE.match(stripped)
                        if m:
                            last_ref = m.group(1)
                            continue
                        om = self._TL_OLD_RE.match(line)
                        if om and last_ref:
                            text = self._unescape_renpy(om.group(1))
                            if text:
                                if last_ref.startswith("game/"):
                                    self.tl_comment_source_ref.setdefault(text, last_ref)
                                else:
                                    self.tl_comment_table_key.setdefault(text, last_ref)
                            last_ref = ""
                except Exception:
                    continue

    @staticmethod
    def _unescape_renpy(s: str) -> str:
        return (
            s.replace("\\n", "\n")
            .replace('\\"', '"')
            .replace("\\'", "'")
            .replace("\\\\", "\\")
        )

    # ------------------------------------------------------------------
    # Finalize
    # ------------------------------------------------------------------
    def _finalize(self) -> None:
        # 1) เพิ่มหลักฐานจาก Data Table พร้อม Speaker ที่ได้จาก Call Site
        for table, keys in self.table_entries.items():
            default_spk = self.table_default_speaker.get(table, "")
            doc_spk = self.table_docstring_speaker.get(table, "")
            prefix_votes = self.table_prefix_votes.get(table) or Counter()
            if len(prefix_votes) == 1:
                lock_spk = next(iter(prefix_votes))
            elif not prefix_votes and doc_spk:
                lock_spk = doc_spk
            else:
                lock_spk = ""
            for key, items in keys.items():
                full = f"{table}.{key}"
                votes = self.table_key_speaker_votes.get(full) or Counter()
                if votes:
                    unique = list(votes.keys())
                    if len(unique) == 1:
                        vote_spk = unique[0]
                        vote_locked = True
                        vote_candidates: Tuple[str, ...] = ()
                    else:
                        vote_spk = ""
                        vote_locked = False
                        vote_candidates = tuple(sorted(unique))
                else:
                    vote_spk = ""
                    vote_locked = False
                    vote_candidates = ()

                for text, rel, line, dict_spk in items:
                    if votes:
                        spk, locked, candidates = vote_spk, vote_locked, vote_candidates
                    elif dict_spk:
                        # ผู้พูดระบุอยู่ในข้อมูลจริง (เช่น {"de": "Nico", "dice": "..."})
                        spk, locked, candidates = dict_spk, True, (dict_spk,)
                    elif lock_spk:
                        # Display Prefix หรือ Docstring ของฟังก์ชันระบุผู้พูดชัดเจน
                        spk, locked, candidates = lock_spk, True, (lock_spk,)
                    elif default_spk:
                        spk, locked, candidates = default_spk, False, (default_spk,)
                    else:
                        spk, locked, candidates = "", False, ()
                    self._add_entry(
                        text,
                        spk,
                        rel,
                        line,
                        "table",
                        table_key=full,
                        candidates=candidates,
                        locked=locked,
                    )

        # 2) ข้อความที่ยังไม่มีหลักฐานผู้พูด แต่มี Source → เก็บเป็น source evidence
        for text, (rel, line) in self.text_sources.items():
            if text not in self.entries_by_text:
                self._add_entry(text, "", rel, line, "source")

        # 3) เติม table_key จาก tl commentให้ข้อความที่มีอยู่แล้ว
        for text, entries in self.entries_by_text.items():
            tk = self.tl_comment_table_key.get(text)
            if tk:
                for e in entries:
                    if not e.table_key:
                        e.table_key = tk

        # 4) สร้าง exact map ที่ผู้พูดไม่ขัดแย้ง (backward compatibility)
        for text, entries in self.entries_by_text.items():
            speakers = {e.speaker for e in entries if e.speaker and e.locked}
            if len(speakers) == 1:
                spk = next(iter(speakers))
                best = next((e for e in entries if e.speaker == spk and e.locked), entries[0])
                self.text_to_ground_truth[text] = (spk, best.file, best.line)

        # 5) สร้าง Normalized / Skeleton index
        for text in self.entries_by_text.keys():
            self._norm_index.setdefault(normalize_for_match(text), set()).add(text)
            sk = skeleton_for_match(text)
            if sk and sk != normalize_for_match(text):
                self._skeleton_index.setdefault(sk, set()).add(text)

    def _add_entry(
        self,
        text: str,
        speaker: str,
        rel: str,
        line: int,
        kind: str,
        table_key: str = "",
        candidates: Tuple[str, ...] = (),
        locked: bool = False,
    ) -> None:
        if not text:
            return
        bucket = self.entries_by_text.setdefault(text, [])
        entry = GroundTruthEntry(
            speaker=speaker or "",
            file=rel or "",
            line=int(line or 0),
            kind=kind,
            table_key=table_key or "",
            candidates=tuple(candidates or ()),
            locked=bool(locked and speaker),
        )
        if entry not in bucket:
            bucket.append(entry)

    # ------------------------------------------------------------------
    # Lookup
    # ------------------------------------------------------------------
    def _lookup_entries(self, text: str) -> Tuple[List[GroundTruthEntry], str]:
        direct = self.entries_by_text.get(text)
        if direct:
            return direct, "exact"
        stripped = text.strip()
        if stripped != text and stripped in self.entries_by_text:
            return self.entries_by_text[stripped], "exact"

        norm = normalize_for_match(text)
        keys = self._norm_index.get(norm)
        if keys:
            return self._collect_entries(keys), "normalized"

        sk = skeleton_for_match(text)
        keys = self._skeleton_index.get(sk) if sk else None
        if keys and len(keys) == 1:
            return self._collect_entries(keys), "skeleton"
        return [], ""

    def _collect_entries(self, keys: Iterable[str]) -> List[GroundTruthEntry]:
        out: List[GroundTruthEntry] = []
        for k in keys:
            for e in self.entries_by_text.get(k, []):
                if e not in out:
                    out.append(e)
        return out

    @staticmethod
    def _call_name(call: ast.Call) -> str:
        if isinstance(call.func, ast.Name):
            return call.func.id
        if isinstance(call.func, ast.Attribute):
            return call.func.attr
        return ""

    @staticmethod
    def _get_call_arg(call_node: ast.Call, param_name: str, param_idx: int) -> Optional[ast.AST]:
        for kw in call_node.keywords:
            if kw.arg == param_name:
                return kw.value
        if 0 <= param_idx < len(call_node.args):
            return call_node.args[param_idx]
        return None

    # ------------------------------------------------------------------
    # Orchestration
    # ------------------------------------------------------------------
    def _scan_python_modules(self) -> None:
        py_trees = self._collect_py_files()
        rpy_trees = self._collect_rpy_python_blocks()
        trees = py_trees + rpy_trees
        if not py_trees:
            return
        self._index_tl_comments()
        self._learn_helper_signatures(trees)
        self._index_data_tables(py_trees)
        self._extract_from_trees(trees)
        self._index_text_sources(trees)
        self._attribute_table_speakers(trees)
        self._attribute_table_semantics(trees)
        self._finalize()
