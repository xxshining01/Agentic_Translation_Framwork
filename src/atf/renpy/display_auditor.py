#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ATF Universal Ren'Py Display-Sink Data-Flow Auditor & _() Wrapper (Pre-SDK)
===========================================================================
วิเคราะห์กระแสข้อมูล (Data-Flow Tracing) ในสคริปต์ .rpy และโมดูล .py ทั้งเกมแบบ 2-Pass Deterministic
(Multilingual + Multi-line + Positional & Keyword Arguments + Zero Hardcode):
  - Pass 1 (Sink Discovery):
      1. ตรวจหา UI Display Sinks มาตรฐานของ Ren'Py (`text`, `textbutton`, `tooltip`, `label`,
         `renpy.input`, `renpy.notify`, `Confirm`, `Notify`, `narrator.add_history`)
      2. ไล่ย้อนพารามิเตอร์ของ `screen <name>(params...)` (รวม `[param]` และ transitive `use`)
         และ `def <func>(params...)` / `class <Cls>` ใน `.rpy` และ `.py` ทั้งแบบตำแหน่ง (Positional)
         และแบบระบุชื่อพารามิเตอร์ (Keyword Argument) โดยอัตโนมัติ 100%
  - Pass 2 (Multi-Line Call-Site _() Wrapping & UI Guards):
      ครอบ `_("...")` ให้ String Literal ทุกภาษาต้นฉบับ (EN/JP/CN/KR/RU/EU) ที่ส่งเข้า Display Sinks
      พร้อมดูแลบล็อก `input:` และ Viewport Overflow Guard โดยไม่แก้ไขค่าตัวแปร State Logic ของเกม
"""

import ast
import os
import re
import shutil
from typing import Any, Dict, List, Optional, Set, Tuple

NON_DISPLAY_EXTENSIONS = (
    ".png", ".jpg", ".jpeg", ".webp", ".gif", ".bmp", ".svg",
    ".mp3", ".ogg", ".wav", ".opus", ".flac", ".webm", ".mp4", ".avi",
    ".ttf", ".otf", ".ttc", ".woff", ".woff2", ".rpy", ".rpyc", ".json",
    ".yaml", ".yml", ".csv", ".txt", ".py",
)

def is_displayable_source_text(s: str) -> bool:
    """
    ตรวจสอบว่าสตริงที่ส่งเข้า Display Sink มีอักษรภาษามนุษย์หรือไม่ โดยไม่จำกัดรายชื่อภาษา
    รองรับป้ายข้อความสั้น/ตัวอักษรเดียว และอักษร Unicode ทุกชุด พร้อมกรอง path และรูปแบบ ID ชัดเจน
    """
    val = (s or "").strip()
    if not val:
        return False
    low = val.lower()
    if low.endswith(NON_DISPLAY_EXTENSIONS):
        return False
    if val.startswith(("#", "http://", "https://", "jump ", "call ", "audio/", "images/", "gui/", "fonts/", "voice/")):
        return False
    # Preserve ordinary text such as "he/she" and escaped Ren'Py text codes.
    # Reject clear absolute paths here; known asset extensions and asset roots
    # were already excluded above.
    if re.match(r"^(?:[A-Za-z]:[\\/]|[\\/]{1,2})", val):
        return False
    plain = re.sub(r"\{[^}]*\}|\[[^\]]*\]|<[^>]+>|%(?:\([^)]+\))?[#0\- +]*(?:\d+|\*)?(?:\.(?:\d+|\*))?[hlL]?[diouxXeEfFgGcrsa%]", "", val).strip()
    if not plain:
        return False
    if re.fullmatch(r"[A-Za-z0-9_.-]+", plain):
        if "_" in plain or any(c.isdigit() for c in plain):
            return False
        if "-" in plain and plain == plain.lower() and not plain.endswith("."):
            return False
    # Unicode's alphabetic classification covers single-letter labels and
    # scripts beyond Latin/Cyrillic/CJK without maintaining a language list.
    return any(char.isalpha() for char in plain)


# คงชื่อเดิมเป็น Alias เพื่อความเข้ากันได้ย้อนหลังหากมีโมดูลอื่นเรียกใช้
is_displayable_english_text = is_displayable_source_text


def _collect_rpy_files(game_dir: str) -> List[Tuple[str, str, str]]:
    """คืนค่า [(full_path, rel_path, content), ...] ของไฟล์ .rpy ทั้งเกม (ไม่รวม tl/ และ ActionEditor*)"""
    results: List[Tuple[str, str, str]] = []
    for root, dirs, files in os.walk(game_dir):
        dirs[:] = [d for d in dirs if d.lower() not in ("tl", "cache", "__pycache__", "saves")]
        for fn in sorted(files):
            if not fn.lower().endswith(".rpy") or fn.lower().startswith("actioneditor"):
                continue
            fp = os.path.join(root, fn)
            rel_p = os.path.relpath(fp, game_dir).replace("\\", "/")
            try:
                with open(fp, "r", encoding="utf-8", errors="ignore") as f:
                    results.append((fp, rel_p, f.read()))
            except Exception:
                continue
    return results


def _collect_game_py_files(game_dir: str) -> List[Tuple[str, str, str]]:
    """คืนค่า [(full_path, rel_path, content), ...] ของไฟล์โมดูล .py ใน game/ (ไม่รวม python-packages/tl/cache)"""
    results: List[Tuple[str, str, str]] = []
    skip_dirs = {"tl", "cache", "__pycache__", "saves", "python-packages", "lib"}
    for root, dirs, files in os.walk(game_dir):
        dirs[:] = [d for d in dirs if d.lower() not in skip_dirs]
        for fn in sorted(files):
            if not fn.lower().endswith(".py") or fn.lower().startswith("actioneditor"):
                continue
            fp = os.path.join(root, fn)
            rel_p = os.path.relpath(fp, game_dir).replace("\\", "/")
            try:
                with open(fp, "r", encoding="utf-8", errors="ignore") as f:
                    results.append((fp, rel_p, f.read()))
            except Exception:
                continue
    return results


def _find_matching_paren(s: str, open_idx: int) -> int:
    """หาวงเล็บปิด ')' ที่คู่กับ '(' ณ ตำแหน่ง open_idx (รองรับ Multi-line และข้าม # comment / String Literal)"""
    depth = 0
    in_q: Optional[str] = None
    in_comment = False
    esc = False
    n = len(s)
    i = open_idx
    while i < n:
        ch = s[i]
        if in_comment:
            if ch == "\n":
                in_comment = False
            i += 1
            continue
        if esc:
            esc = False
            i += 1
            continue
        if ch == "\\" and in_q:
            esc = True
            i += 1
            continue
        if in_q:
            if ch == in_q:
                in_q = None
            i += 1
            continue
        if ch in ('"', "'"):
            in_q = ch
        elif ch == "#":
            in_comment = True
        elif ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
            if depth == 0:
                return i
        i += 1
    return -1


def _split_top_level_args(args_str: str) -> List[Tuple[int, int, str]]:
    """แยกอาร์กิวเมนต์ระดับบนสุดในวงเล็บ (...) รองรับ Multi-line และ # comment"""
    args: List[Tuple[int, int, str]] = []
    cur_start = 0
    depth = 0
    in_q: Optional[str] = None
    in_comment = False
    esc = False
    for i, ch in enumerate(args_str):
        if in_comment:
            if ch == "\n":
                in_comment = False
            continue
        if esc:
            esc = False
            continue
        if ch == "\\" and in_q:
            esc = True
            continue
        if in_q:
            if ch == in_q:
                in_q = None
            continue
        if ch in ('"', "'"):
            in_q = ch
        elif ch == "#":
            in_comment = True
        elif ch in ("(", "[", "{"):
            depth += 1
        elif ch in (")", "]", "}"):
            depth = max(0, depth - 1)
        elif ch == "," and depth == 0:
            args.append((cur_start, i, args_str[cur_start:i]))
            cur_start = i + 1
    if cur_start < len(args_str) and args_str[cur_start:].strip():
        args.append((cur_start, len(args_str), args_str[cur_start:]))
    return args


def _add_sink(sink_map: Dict[str, Dict[str, Set[Any]]], name: str, pos_idx: Optional[int] = None, kw_name: Optional[str] = None) -> bool:
    entry = sink_map.setdefault(name, {"pos": set(), "kw": set()})
    changed = False
    if pos_idx is not None and pos_idx not in entry["pos"]:
        entry["pos"].add(pos_idx)
        changed = True
    if kw_name and kw_name not in entry["kw"]:
        entry["kw"].add(kw_name)
        changed = True
    return changed


def _discover_display_sinks(
    rpy_files: List[Tuple[str, str, str]],
    py_files: Optional[List[Tuple[str, str, str]]] = None,
) -> Tuple[Dict[str, Dict[str, Set[Any]]], Dict[str, Dict[str, Set[Any]]]]:
    """
    Pass 1: วิเคราะห์โครงสร้าง screen และฟังก์ชัน/คลาส Python (ทั้ง .rpy และ .py) เพื่อหา:
      - screen_sinks[screen_name] = {"pos": {idx, ...}, "kw": {param_name, ...}}
      - func_sinks[func_or_class_name] = {"pos": {idx, ...}, "kw": {param_name, ...}}
    """
    screen_sinks: Dict[str, Dict[str, Set[Any]]] = {}
    func_sinks: Dict[str, Dict[str, Set[Any]]] = {
        "renpy.notify": {"pos": {0}, "kw": {"message"}},
        "renpy.input": {"pos": {0, 1}, "kw": {"prompt", "default"}},
        "Notify": {"pos": {0}, "kw": {"message"}},
        "Confirm": {"pos": {0}, "kw": {"prompt"}},
    }

    rendered_identifiers: Set[str] = set()
    rendered_attrs: Set[str] = set()
    re_ui_render = re.compile(
        r'^\s*(?:text|textbutton|tooltip|label)\s+([A-Za-z_][A-Za-z0-9_\.\[\]]*(?:\([^)\n]*\))?)',
        re.MULTILINE,
    )
    re_for_iter = re.compile(r'^\s*for\s+[^\n:]+\s+in\s+([^\n:]+):', re.MULTILINE)
    re_ui_interp = re.compile(
        r'^\s*(?:text|textbutton|tooltip|label)\s+(?:"((?:[^"\\]|\\.)*)"|\'((?:[^\'\\]|\\.)*)\')',
        re.MULTILINE,
    )
    re_bracket_var = re.compile(r'\[([A-Za-z_][A-Za-z0-9_]*)(?:![a-z]+)?(?::[^\]]+)?\]')
    re_screen_def = re.compile(r'^screen\s+([A-Za-z_][A-Za-z0-9_]*)\s*\(([^)]*)\)\s*:', re.MULTILINE)
    re_use_call = re.compile(r'^\s*(?:(?:show|call)\s+screen|use)\s+([A-Za-z_][A-Za-z0-9_]*)\s*\(', re.MULTILINE)
    re_kw_arg = re.compile(r'^\s*([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.+)$', re.DOTALL)

    for _, _, content in rpy_files:
        for m in re_ui_render.finditer(content):
            expr = m.group(1)
            for ident in re.findall(r'\b([A-Za-z_][A-Za-z0-9_]*)\b', expr):
                rendered_identifiers.add(ident)
            for attr in re.findall(r'\.([A-Za-z_][A-Za-z0-9_]*)', expr):
                rendered_attrs.add(attr)

    screen_defs: List[Tuple[str, List[str], str]] = []
    for _, _, content in rpy_files:
        lines = content.splitlines()
        for m in re_screen_def.finditer(content):
            scr_name = m.group(1)
            params = [
                p.split("=")[0].strip().lstrip("*")
                for p in _split_top_level_args(m.group(2))
                for p in [p[2]]
                if p.strip()
            ]
            start_line = content[:m.start()].count("\n")
            block_lines = [lines[start_line]]
            for ln in lines[start_line + 1:]:
                if ln.strip() and not ln.startswith((" ", "\t")):
                    break
                block_lines.append(ln)
            block_txt = "\n".join(block_lines)
            screen_defs.append((scr_name, params, block_txt))

            interp_vars: Set[str] = set()
            for um in re_ui_interp.finditer(block_txt):
                lit = um.group(1) if um.group(1) is not None else (um.group(2) or "")
                for bm in re_bracket_var.finditer(lit):
                    interp_vars.add(bm.group(1))
                    rendered_identifiers.add(bm.group(1))
            for fm_it in re_for_iter.finditer(block_txt):
                for ident in re.findall(r'\b([A-Za-z_][A-Za-z0-9_]*)\b', fm_it.group(1)):
                    rendered_identifiers.add(ident)

            for idx, p_name in enumerate(params):
                if (
                    p_name in interp_vars
                    or re.search(rf'^\s*(?:text|textbutton|tooltip|label)\s+(?!["\'])[^\n#]*\b{re.escape(p_name)}\b', block_txt, re.MULTILINE)
                ):
                    _add_sink(screen_sinks, scr_name, pos_idx=idx, kw_name=p_name)

    # Transitive Sink Propagation ข้ามการเรียก `use <sub_screen>(...)` ทั้งแบบ Positional และ Keyword
    while True:
        progressed = False
        for scr_name, params, block_txt in screen_defs:
            if not params:
                continue
            param_idx_map = {p: idx for idx, p in enumerate(params)}
            for um in re_use_call.finditer(block_txt):
                callee_scr = um.group(1)
                if callee_scr not in screen_sinks:
                    continue
                open_p = um.end() - 1
                close_p = _find_matching_paren(block_txt, open_p)
                if close_p <= open_p:
                    continue
                callee_spec = screen_sinks[callee_scr]
                call_args = _split_top_level_args(block_txt[open_p + 1:close_p])
                for arg_i, (_, _, raw_arg) in enumerate(call_args):
                    km = re_kw_arg.match(raw_arg)
                    if km:
                        kw_k, kw_v = km.group(1), km.group(2).strip()
                        if kw_k in callee_spec["kw"] and kw_v in param_idx_map:
                            if _add_sink(screen_sinks, scr_name, pos_idx=param_idx_map[kw_v], kw_name=kw_v):
                                progressed = True
                    else:
                        ident = raw_arg.strip()
                        if arg_i in callee_spec["pos"] and ident in param_idx_map:
                            if _add_sink(screen_sinks, scr_name, pos_idx=param_idx_map[ident], kw_name=ident):
                                progressed = True
        if not progressed:
            break

    # 2. สแกน Python AST ทั้งจากบล็อก python ใน .rpy (รองรับ unrpyc multi-line) และไฟล์โมดูล .py ใน game/
    from .pipeline import _extract_python_blocks
    py_trees: List[ast.AST] = []
    for _, _, content in rpy_files:
        for _, dedented in _extract_python_blocks(content):
            try:
                py_trees.append(ast.parse(dedented))
            except SyntaxError:
                continue

    for _, _, py_content in (py_files or []):
        try:
            py_trees.append(ast.parse(py_content))
        except SyntaxError:
            continue

    for tree in py_trees:
        for node in ast.walk(tree):
            if isinstance(node, ast.ClassDef):
                for item in node.body:
                    if isinstance(item, ast.FunctionDef) and item.name == "__init__":
                        arg_names = [a.arg for a in item.args.args if a.arg != "self"]
                        for stmt in ast.walk(item):
                            if isinstance(stmt, ast.Assign):
                                for tgt in stmt.targets:
                                    if isinstance(tgt, ast.Attribute) and isinstance(tgt.value, ast.Name) and tgt.value.id == "self":
                                        if tgt.attr in rendered_attrs and isinstance(stmt.value, ast.Name) and stmt.value.id in arg_names:
                                            v_name = stmt.value.id
                                            _add_sink(func_sinks, node.name, pos_idx=arg_names.index(v_name), kw_name=v_name)

            elif isinstance(node, ast.FunctionDef) and node.name != "__init__":
                arg_names = [a.arg for a in node.args.args if a.arg != "self"]
                if not arg_names:
                    continue
                sink_vars: Set[str] = set()
                for sub in ast.walk(node):
                    if isinstance(sub, ast.Call):
                        callee = ""
                        if isinstance(sub.func, ast.Attribute):
                            callee = sub.func.attr
                        elif isinstance(sub.func, ast.Name):
                            callee = sub.func.id
                        if callee in ("notify", "input", "say", "add_history", "Confirm", "Notify", "Text"):
                            for a in sub.args:
                                if isinstance(a, ast.Name) and a.id in arg_names:
                                    sink_vars.add(a.id)
                            for kw in sub.keywords:
                                if kw.arg in ("what", "message", "prompt", "default") and isinstance(kw.value, ast.Name) and kw.value.id in arg_names:
                                    sink_vars.add(kw.value.id)
                        elif callee in ("show_screen", "call_screen") and sub.args:
                            if isinstance(sub.args[0], ast.Constant) and isinstance(sub.args[0].value, str):
                                scr_target = sub.args[0].value
                                if scr_target in screen_sinks:
                                    s_spec = screen_sinks[scr_target]
                                    for idx_s, s_arg in enumerate(sub.args[1:]):
                                        if idx_s in s_spec["pos"] and isinstance(s_arg, ast.Name) and s_arg.id in arg_names:
                                            sink_vars.add(s_arg.id)
                                    for kw in sub.keywords:
                                        if kw.arg in s_spec["kw"] and isinstance(kw.value, ast.Name) and kw.value.id in arg_names:
                                            sink_vars.add(kw.value.id)
                    if isinstance(sub, ast.Assign):
                        # กรณีเก็บพารามิเตอร์ (หรือ list comprehension จากพารามิเตอร์) ลงตัวแปร Global ที่ Screen นำไปวนลูปแสดงผล
                        writes_rendered_global = any(
                            (isinstance(t, ast.Name) and t.id in rendered_identifiers)
                            or (isinstance(t, ast.Subscript) and isinstance(t.value, ast.Name) and t.value.id in rendered_identifiers)
                            for t in sub.targets
                        )
                        if writes_rendered_global:
                            for vn in ast.walk(sub.value):
                                if isinstance(vn, ast.Name) and vn.id in arg_names:
                                    sink_vars.add(vn.id)
                    if isinstance(sub, ast.Tuple):
                        for elt in sub.elts:
                            if isinstance(elt, ast.Name) and elt.id in arg_names:
                                for parent_call in ast.walk(node):
                                    if isinstance(parent_call, ast.Call) and isinstance(parent_call.func, ast.Attribute) and parent_call.func.attr == "append":
                                        tgt_val = parent_call.func.value
                                        if isinstance(tgt_val, ast.Name) and tgt_val.id in rendered_identifiers:
                                            sink_vars.add(elt.id)
                                        elif isinstance(tgt_val, ast.Subscript) and isinstance(tgt_val.value, ast.Name) and tgt_val.value.id in rendered_identifiers:
                                            sink_vars.add(elt.id)
                    if isinstance(sub, ast.Dict):
                        # กรณีฟังก์ชันสร้าง Dict แจ้งเตือน/ข้อความ (เช่น {"title": title or "", "text": text or ""}) เพื่อส่งเข้าคิวแสดงผล
                        has_append_or_render = any(
                            (isinstance(pc, ast.Call) and isinstance(pc.func, ast.Attribute) and pc.func.attr in ("append", "insert", "extend"))
                            or (
                                isinstance(pc, ast.Assign)
                                and any(
                                    (isinstance(t, ast.Name) and t.id in rendered_identifiers)
                                    or (isinstance(t, ast.Attribute) and (t.attr in rendered_identifiers or (isinstance(t.value, ast.Name) and t.value.id == "store")))
                                    for t in pc.targets
                                )
                            )
                            for pc in ast.walk(node)
                        )
                        if has_append_or_render:
                            for dk, dv in zip(sub.keys, sub.values):
                                if isinstance(dk, ast.Constant) and isinstance(dk.value, str) and dk.value.lower() in ("text", "title", "message", "caption", "subtitle", "description", "desc", "hint"):
                                    for vn in ast.walk(dv):
                                        if isinstance(vn, ast.Name) and vn.id in arg_names:
                                            sink_vars.add(vn.id)

                for v in sink_vars:
                    if v in arg_names:
                        _add_sink(func_sinks, node.name, pos_idx=arg_names.index(v), kw_name=v)

    return screen_sinks, func_sinks


def _discover_ui_returning_funcs(rpy_files: List[Tuple[str, str, str]]) -> Set[str]:
    """
    ค้นหาชื่อฟังก์ชัน Python ที่ถูกเรียกโดยตรงบนบรรทัดแสดงผลของ Screen
    (เช่น `text helper(n):`, `textbutton helper(x) action ...`)
    เพื่อให้รู้ว่าสตริงที่ฟังก์ชันเหล่านั้น `return` ออกมาเป็น Displayable Text จริง 100%
    """
    ui_funcs: Set[str] = set()
    skip_names = {
        "_", "__", "_atf_tr", "str", "int", "float", "bool", "len", "max", "min",
        "abs", "round", "format", "range", "sorted", "list", "dict", "set", "tuple",
        "getattr", "hasattr", "isinstance", "type", "repr", "chr", "ord", "sum",
        "Confirm", "Notify", "Function", "Return", "Jump", "Call", "Show", "Hide",
        "ShowMenu", "OpenURL", "SetVariable", "ToggleVariable", "Preference", "Language",
    }
    re_screen_head = re.compile(r'^([ \t]*)screen\s+[A-Za-z_][A-Za-z0-9_]*\s*(?:\([^)]*\))?\s*:')
    re_ui_call = re.compile(r'^(?:text|textbutton|tooltip|label)\s+(.+)$')
    re_fn_call = re.compile(r'(?<![.\w])([A-Za-z_][A-Za-z0-9_]*)\s*\(')

    for _, _, content in rpy_files:
        lines = content.splitlines()
        in_scr_ind: Optional[int] = None
        for ln in lines:
            st = ln.strip()
            if not st or st.startswith("#"):
                continue
            ind = len(ln[:len(ln) - len(st)].expandtabs(4))
            sm = re_screen_head.match(ln)
            if sm:
                in_scr_ind = len(sm.group(1).expandtabs(4))
                continue
            if in_scr_ind is not None:
                if ind <= in_scr_ind:
                    in_scr_ind = None
                    continue
                um = re_ui_call.match(st)
                if um:
                    rhs = um.group(1)
                    rhs_vis = re.split(r'\b(?:action|hovered|unhovered|at|style|color|size|xalign|yalign)\b', rhs, maxsplit=1)[0]
                    for fm in re_fn_call.finditer(rhs_vis):
                        fname = fm.group(1)
                        if fname not in skip_names:
                            ui_funcs.add(fname)
    return ui_funcs


def _discover_gui_int(game_dir: str, gui_name: str) -> Optional[int]:
    """อ่านค่า `define gui.<gui_name> = <int>` จากสคริปต์เกมจริง (ไม่สมมติค่า Default ใดๆ หากไม่พบจะคืน None)"""
    if not game_dir or not os.path.isdir(game_dir):
        return None
    re_def = re.compile(r'^\s*define\s+gui\.' + re.escape(gui_name) + r'\s*=\s*(\d+)\s*(?:#.*)?$', re.MULTILINE)
    found: Optional[int] = None
    for root, dirs, files in os.walk(game_dir):
        dirs[:] = [d for d in dirs if d.lower() not in ("tl", "cache", "__pycache__", "saves", "python-packages")]
        for fn in files:
            if not fn.lower().endswith(".rpy"):
                continue
            try:
                with open(os.path.join(root, fn), "r", encoding="utf-8", errors="ignore") as f:
                    m = re_def.search(f.read())
            except Exception:
                continue
            if m:
                found = int(m.group(1))
    return found


def _balance_flanked_hbox_bars(
    lines: List[str],
    orig_backup_text: str = "",
    scrollbar_size: Optional[int] = None,
) -> Tuple[List[str], int]:
    """
    Universal Layout Guard สำหรับ Fixed-Height Scrollable Viewports (Data-Driven 100%):
    1. เติม `scrollbars "vertical"` ให้ `viewport` ที่มี `mousewheel True` + `ysize` ตายตัว (เพื่อให้เลื่อนกดปุ่มด้านล่างได้)
    2. หากทราบขนาดแถบเลื่อนจริงจาก `define gui.scrollbar_size` ของเกม จะลด `xsize` ของลูก `vbox:` ที่กว้างเกินพื้นที่จริง
       ให้เท่ากับ `viewport_xsize - scrollbar_size` พอดี (`# [atf_vp_fit]`) — หากไม่พบค่า จะไม่แตะต้อง (ไม่เดาค่า)
    หมายเหตุ: การปรับความกว้าง Slider/Bar ที่ขนาบด้วยข้อความ ทำตอน Export ด้วย `fit_flanked_elastic_widgets()`
    ซึ่งคำนวณจากเรขาคณิตจริงของ Screen + Font Metrics ของคำแปลจริง 100% (Zero Magic Numbers)
    """
    _ = orig_backup_text
    out = list(lines)
    changes = 0

    re_vp_head = re.compile(r'^([ \t]*)(has\s+viewport\b|viewport\b.*:)\s*(?:#.*)?$')
    re_child_blk = re.compile(
        r'^[ \t]*(?:vbox|hbox|fixed|frame|grid\b|vpgrid\b|side\b|window\b|button\b|textbutton\b|imagebutton\b|for\b|if\b|python\b).*:\s*(?:#.*)?$'
    )
    re_xsize_prop = re.compile(r'^([ \t]*xsize\s+)(\d+)(\s*)$')

    idx = 0
    while idx < len(out):
        mvp = re_vp_head.match(out[idx])
        if not mvp:
            idx += 1
            continue
        vp_ind = len(mvp.group(1).expandtabs(4))
        is_has_vp = mvp.group(2).lstrip().startswith("has ")

        prop_end = len(out)
        first_vbox_idx: Optional[int] = None
        for k in range(idx + 1, len(out)):
            st_k = out[k].strip()
            if not st_k or st_k.startswith("#"):
                continue
            ind_k = len(out[k][:len(out[k]) - len(out[k].lstrip())].expandtabs(4))
            if (is_has_vp and ind_k < vp_ind) or (not is_has_vp and ind_k <= vp_ind):
                prop_end = k
                break
            if re_child_blk.match(out[k]):
                prop_end = k
                if re.match(r'^[ \t]*vbox\s*:\s*(?:#.*)?$', out[k]):
                    first_vbox_idx = k
                break

        has_mw = False
        has_sb = False
        mw_idx: Optional[int] = None
        vp_xsize: Optional[int] = None
        vp_ysize: Optional[int] = None
        for k in range(idx + 1, prop_end):
            st_k = out[k].strip()
            if re.match(r'^mousewheel\s+True\b', st_k):
                has_mw = True
                mw_idx = k
            elif re.match(r'^scrollbars\s+', st_k):
                has_sb = True
            else:
                mx_vp = re.match(r'^xsize\s+(\d+)\b', st_k)
                my_vp = re.match(r'^ysize\s+(\d+)\b', st_k)
                if mx_vp:
                    vp_xsize = int(mx_vp.group(1))
                elif my_vp:
                    vp_ysize = int(my_vp.group(1))

        if has_mw and vp_ysize is not None and not has_sb and mw_idx is not None:
            mw_line = out[mw_idx]
            mw_ws = mw_line[:len(mw_line) - len(mw_line.lstrip())]
            nl_mw = "\r\n" if mw_line.endswith("\r\n") else ("\n" if mw_line.endswith("\n") else "\n")
            out.insert(mw_idx + 1, f'{mw_ws}scrollbars "vertical"{nl_mw}')
            has_sb = True
            changes += 1
            if first_vbox_idx is not None:
                first_vbox_idx += 1
            prop_end += 1

        # หากมี vertical scrollbar และลูกตรงตัวแรกเป็น vbox ที่กว้างเกินพื้นที่จริง (viewport - gui.scrollbar_size)
        if has_sb and scrollbar_size and vp_xsize is not None and first_vbox_idx is not None:
            vbox_ind = len(out[first_vbox_idx][:len(out[first_vbox_idx]) - len(out[first_vbox_idx].lstrip())].expandtabs(4))
            for vk in range(first_vbox_idx + 1, len(out)):
                st_v = out[vk].strip()
                if not st_v or st_v.startswith("#"):
                    continue
                ind_v = len(out[vk][:len(out[vk]) - len(out[vk].lstrip())].expandtabs(4))
                if ind_v <= vbox_ind or re_child_blk.match(out[vk]):
                    break
                if "[atf_vp_fit" in out[vk]:
                    break
                nl_v = "\r\n" if out[vk].endswith("\r\n") else ("\n" if out[vk].endswith("\n") else "")
                body_v = out[vk][:-len(nl_v)] if nl_v else out[vk]
                mx_v = re_xsize_prop.match(body_v)
                if mx_v:
                    orig_vw = int(mx_v.group(2))
                    avail_vw = vp_xsize - scrollbar_size
                    if 0 < avail_vw < orig_vw:
                        out[vk] = f"{mx_v.group(1)}{avail_vw}  # [atf_vp_fit orig={orig_vw}]{nl_v}"
                        changes += 1
                    break

        idx = prop_end

    return out, changes


# =====================================================================================
# Universal Elastic-Widget Fitter (คำนวณจากเรขาคณิตจริงของ Screen + Font Metrics ของคำแปล)
# =====================================================================================
_FIT_TAG_RE = re.compile(r'#\s*\[atf_(?:bar_)?fit\s+orig=(\d+)\]')
_ELASTIC_WIDGET_RE = re.compile(r'^(?:bar|slider)\b')
_TEXT_LIT_RE = re.compile(r'''^text\s+(?:__?\(\s*)?(?:"((?:[^"\\]|\\.)*)"|'((?:[^'\\]|\\.)*)')\s*\)?(.*)$''')


def _line_indent(ln: str) -> int:
    return len(ln[:len(ln) - len(ln.lstrip())].expandtabs(4))


def _parse_padding_x(st: str) -> Optional[int]:
    """คืนค่า padding แนวนอนรวม (ซ้าย+ขวา) จาก property line ของ Ren'Py"""
    m = re.match(r'^padding\s*\(\s*(\d+)\s*,\s*\d+\s*(?:,\s*(\d+)\s*,\s*\d+\s*)?\)', st)
    if m:
        left = int(m.group(1))
        right = int(m.group(2)) if m.group(2) else left
        return left + right
    m = re.match(r'^(?:padding|xpadding)\s+(\d+)\b', st)
    if m:
        return int(m.group(1)) * 2
    return None


def _block_props(out: List[str], head_idx: int) -> Dict[str, int]:
    """อ่าน property ตัวเลขของบล็อก (xsize/xmaximum/padding/spacing) จนกว่าจะเจอบล็อกลูกตัวแรก"""
    props: Dict[str, int] = {}
    head_ind = _line_indent(out[head_idx])
    pad_left = pad_right = None
    for k in range(head_idx + 1, len(out)):
        st = out[k].strip()
        if not st or st.startswith("#"):
            continue
        ind = _line_indent(out[k])
        if ind <= head_ind:
            break
        if st.endswith(":") and not st.startswith(("has ",)):
            break
        mfit = _FIT_TAG_RE.search(st)
        m = re.match(r'^(xsize|xmaximum|spacing)\s+(\d+)\b', st)
        if m:
            val = int(mfit.group(1)) if (mfit and m.group(1) == "xsize") else int(m.group(2))
            props.setdefault(m.group(1), val)
            continue
        m = re.match(r'^xysize\s*\(\s*(\d+)\s*,', st)
        if m:
            props.setdefault("xsize", int(m.group(1)))
            continue
        p = _parse_padding_x(st)
        if p is not None:
            props.setdefault("padx", p)
            continue
        m = re.match(r'^left_padding\s+(\d+)\b', st)
        if m:
            pad_left = int(m.group(1))
        m = re.match(r'^right_padding\s+(\d+)\b', st)
        if m:
            pad_right = int(m.group(1))
    if "padx" not in props and (pad_left is not None or pad_right is not None):
        props["padx"] = (pad_left or 0) + (pad_right or 0)
    return props


def _find_available_width(out: List[str], hbox_idx: int) -> Optional[int]:
    """เดินขึ้นหาบรรพบุรุษที่กำหนดความกว้างตายตัว แล้วหัก padding ออก (ไม่พบ = None, ไม่เดาค่า)"""
    own = _block_props(out, hbox_idx)
    if "xsize" in own or "xmaximum" in own:
        return own.get("xsize", own.get("xmaximum"))
    cur_ind = _line_indent(out[hbox_idx])
    for k in range(hbox_idx - 1, -1, -1):
        st = out[k].strip()
        if not st or st.startswith("#"):
            continue
        ind = _line_indent(out[k])
        if ind >= cur_ind:
            continue
        cur_ind = ind
        if re.match(r'^screen\b', st) or ind == 0:
            return None
        if not st.endswith(":"):
            continue
        props = _block_props(out, k)
        width = props.get("xsize", props.get("xmaximum"))
        if width:
            return width - props.get("padx", 0)
    return None


def _load_tl_string_map(tl_dir: str) -> Dict[str, str]:
    from atf.renpy.tl_parser import RenpyTlParser
    mapping: Dict[str, str] = {}
    for root, _, files in os.walk(tl_dir):
        for fn in files:
            if not fn.lower().endswith(".rpy"):
                continue
            fp = os.path.join(root, fn)
            try:
                ents = RenpyTlParser.parse_tl_file(fp, os.path.relpath(fp, tl_dir).replace("\\", "/"))
            except Exception:
                continue
            for e in ents:
                if e.entry_type == "string" and e.initial and e.initial != e.original:
                    mapping.setdefault(e.original, e.initial.replace("\u200b", ""))
    return mapping


def fit_flanked_elastic_widgets(
    game_dir: str,
    tl_dir: str,
    out_dir: Optional[str] = None,
    dry_run: bool = False,
) -> int:
    """
    Universal Elastic-Widget Fitter (ทำงานตอน Export หลังมีคำแปลและฟอนต์จริงแล้ว):
    สำหรับทุก `hbox:` ในทุก Screen ที่มีลูกเป็น `text` ค่าคงที่ + Widget ยืดหดได้ (`bar`/`slider`) ที่ล็อก `xsize` ตายตัว:
      required_bar = available_width(บรรพบุรุษ xsize - padding) - Σ width(คำแปล วัดด้วยฟอนต์จริง)
                     - spacing * (จำนวนลูก - 1) - Σ xsize(ลูกความกว้างตายตัวอื่น)
    หาก bar กว้างเกินพื้นที่ว่างจริง จะลดลงพอดี (`# [atf_fit orig=N]`) โดยคำนวณใหม่จาก orig ทุกครั้ง (Idempotent)
    หากคำแปลสั้นลงจนพอดีแล้ว จะคืนค่า orig อัตโนมัติ / ข้อมูลไม่ครบ (ไม่รู้ความกว้าง/ขนาดฟอนต์/ข้อความเป็นตัวแปร) = ไม่แตะต้อง
    """
    if not game_dir or not tl_dir or not os.path.isdir(game_dir) or not os.path.isdir(tl_dir):
        return 0
    try:
        from PIL import ImageFont  # type: ignore
    except ImportError:
        print("⚠️ [Ren'Py Layout Fit] ไม่พบ Pillow (PIL) — ไม่สามารถวัดความกว้างคำแปลจริงได้ จึงไม่ปรับ Layout")
        return 0

    from atf.renpy.tl_parser import RenpyTlParser

    fonts_dir = os.path.join(tl_dir, "fonts")
    font_files = sorted(
        os.path.join(fonts_dir, f) for f in (os.listdir(fonts_dir) if os.path.isdir(fonts_dir) else [])
        if f.lower().endswith((".ttf", ".otf", ".ttc"))
    )
    if not font_files:
        print(f"⚠️ [Ren'Py Layout Fit] ไม่พบฟอนต์ใน {fonts_dir} — ข้ามการปรับ Layout")
        return 0
    font_cache: Dict[int, List[Any]] = {}

    def _measure(txt: str, size: int) -> float:
        if size not in font_cache:
            font_cache[size] = [ImageFont.truetype(fp_f, size) for fp_f in font_files]
        # ตัด Custom Icon/Symbol Tags ทุกชนิดที่ห่อสัญลักษณ์ล้วน + แท็กสี/ขนาดของ Ren'Py ออกก่อนวัดความกว้างข้อความ
        clean = re.sub(
            r"\{([A-Za-z_][A-Za-z0-9_]*)\}[^A-Za-z\u00C0-\u024F\u0400-\u04FF\u0E00-\u0E7F\u3040-\u309F\u30A0-\u30FF\u4E00-\u9FFF\uAC00-\uD7AF{}]{1,8}\{/\1\}|\{[^}]*\}",
            "",
            txt,
            flags=re.DOTALL,
        )
        widest = 0.0
        for line in clean.split("\n"):
            widest = max(widest, max(f.getlength(line) for f in font_cache[size]))
        return widest

    default_text_size = _discover_gui_int(game_dir, "text_size")
    tl_map = _load_tl_string_map(tl_dir)
    total_changes = 0

    for fp, rel_p, content in _collect_rpy_files(game_dir):
        out = content.splitlines(keepends=True)
        if not any(_ELASTIC_WIDGET_RE.match(ln.strip()) for ln in out):
            continue
        file_changes = 0

        for i, ln in enumerate(out):
            if not re.match(r'^[ \t]*hbox\s*:\s*(?:#.*)?$', ln):
                continue
            hbox_ind = _line_indent(ln)
            end_i = len(out)
            for k in range(i + 1, len(out)):
                st_k = out[k].strip()
                if st_k and not st_k.startswith("#") and _line_indent(out[k]) <= hbox_ind:
                    end_i = k
                    break
            hprops = _block_props(out, i)
            spacing = hprops.get("spacing", 0)

            child_ind: Optional[int] = None
            children: List[Tuple[str, int]] = []
            for k in range(i + 1, end_i):
                st_k = out[k].strip()
                if not st_k or st_k.startswith("#"):
                    continue
                ind_k = _line_indent(out[k])
                if child_ind is None:
                    if not re.match(r'^(?:text|bar|slider|null|add|frame|button|textbutton|imagebutton|vbox|hbox|fixed)\b', st_k):
                        continue
                    child_ind = ind_k
                if ind_k != child_ind:
                    continue
                kind = st_k.split()[0].rstrip(":")
                children.append((kind, k))

            elastic = [k for kind, k in children if _ELASTIC_WIDGET_RE.match(kind)]
            texts = [k for kind, k in children if kind == "text"]
            if not elastic or not texts:
                continue

            text_total = 0.0
            measurable = True
            for tk in texts:
                mt = _TEXT_LIT_RE.match(out[tk].strip())
                if not mt:
                    measurable = False
                    break
                raw_t = mt.group(1) if mt.group(1) is not None else (mt.group(2) or "")
                src_t = RenpyTlParser.unescape_renpy_str(raw_t)
                if re.search(r"\[[^\]]+\]", src_t):
                    measurable = False
                    break
                shown = tl_map.get(src_t, src_t)
                msz = re.search(r'\bsize\s+(\d+)\b', mt.group(3) or "")
                size_v = int(msz.group(1)) if msz else None
                if size_v is None and out[tk].rstrip().endswith(":"):
                    for k2 in range(tk + 1, end_i):
                        st2 = out[k2].strip()
                        if not st2 or st2.startswith("#"):
                            continue
                        if _line_indent(out[k2]) <= child_ind:
                            break
                        ms2 = re.match(r'^size\s+(\d+)\b', st2)
                        if ms2:
                            size_v = int(ms2.group(1))
                            break
                size_v = size_v or default_text_size
                if not size_v:
                    measurable = False
                    break
                text_total += _measure(shown, size_v)
            if not measurable:
                continue

            avail = _find_available_width(out, i)
            if not avail:
                continue

            fixed_other = 0
            elastic_info: List[Tuple[int, int]] = []
            for kind, k in children:
                if kind == "text":
                    continue
                p = _block_props(out, k) if out[k].rstrip().endswith(":") else {}
                inline_w = re.search(r'\b(?:xsize|width)\s+(\d+)\b', out[k])
                w = p.get("xsize") or (int(inline_w.group(1)) if inline_w else None)
                if k in elastic:
                    xs_idx = None
                    for k2 in range(k + 1, end_i):
                        st2 = out[k2].strip()
                        if not st2 or st2.startswith("#"):
                            continue
                        if _line_indent(out[k2]) <= child_ind:
                            break
                        if re.match(r'^xsize\s+\d+\b', st2):
                            xs_idx = k2
                            break
                    if xs_idx is None or not w:
                        elastic_info = []
                        break
                    elastic_info.append((xs_idx, w))
                elif w:
                    fixed_other += w
            if not elastic_info:
                continue

            n_children = len(children)
            free_for_elastic = avail - text_total - fixed_other - spacing * max(0, n_children - 1)
            per_elastic = int(free_for_elastic // len(elastic_info))
            for xs_idx, orig_w in elastic_info:
                target_w = orig_w if per_elastic >= orig_w else per_elastic
                if target_w <= 0:
                    continue
                cur = out[xs_idx]
                nl = "\r\n" if cur.endswith("\r\n") else ("\n" if cur.endswith("\n") else "")
                ws = cur[:len(cur) - len(cur.lstrip())]
                new_line = (
                    f"{ws}xsize {orig_w}{nl}" if target_w == orig_w
                    else f"{ws}xsize {target_w}  # [atf_fit orig={orig_w}]{nl}"
                )
                if new_line != cur:
                    out[xs_idx] = new_line
                    file_changes += 1

        if file_changes:
            total_changes += file_changes
            print(f"   📐 [Layout Fit] {rel_p}: ปรับความกว้าง Elastic Widget {file_changes} จุดตามความกว้างคำแปลจริง")
            if not dry_run:
                _backup_script_file(fp, rel_p, out_dir)
                tmp_fp = fp + ".tmp"
                with open(tmp_fp, "w", encoding="utf-8", newline="") as f:
                    f.write("".join(out))
                os.replace(tmp_fp, fp)

    if total_changes > 0:
        print(f"📐 [Ren'Py Layout Fit] ปรับสมดุล Elastic Widgets ตาม Font Metrics ของคำแปลจริง: {total_changes} จุด")
    return total_changes


def _is_in_comment_or_string_on_line(doc: str, pos: int) -> bool:
    """ตรวจสอบว่าตำแหน่ง pos อยู่ภายใน # comment หรือ String Literal ในบรรทัดนั้นหรือไม่"""
    line_start = doc.rfind("\n", 0, pos) + 1
    in_q: Optional[str] = None
    esc = False
    for ch in doc[line_start:pos]:
        if esc:
            esc = False
            continue
        if ch == "\\" and in_q:
            esc = True
            continue
        if in_q:
            if ch == in_q:
                in_q = None
            continue
        if ch in ('"', "'"):
            in_q = ch
        elif ch == "#":
            return True
    return in_q is not None


def _backup_script_file(fp: str, rel_p: str, out_dir: Optional[str]) -> None:
    """สำรองไฟล์ต้นฉบับไว้ที่ <out_dir>/backups/scripts/ พร้อมบันทึก _backup_index.json แบบ 1:1"""
    if not out_dir or not os.path.exists(fp):
        return
    import json
    bak_dir = os.path.join(out_dir, "backups", "scripts")
    os.makedirs(bak_dir, exist_ok=True)
    bak_fn = rel_p.replace("/", "__")
    bak_p = os.path.join(bak_dir, bak_fn)
    if not os.path.exists(bak_p):
        shutil.copy2(fp, bak_p)
    idx_path = os.path.join(bak_dir, "_backup_index.json")
    idx_data: Dict[str, str] = {}
    if os.path.exists(idx_path):
        try:
            with open(idx_path, "r", encoding="utf-8") as f:
                idx_data = json.load(f)
        except Exception:
            idx_data = {}
    if idx_data.get(bak_fn) != rel_p:
        idx_data[bak_fn] = rel_p
        tmp_idx = idx_path + ".tmp"
        with open(tmp_idx, "w", encoding="utf-8") as f:
            json.dump(idx_data, f, ensure_ascii=False, indent=2)
        os.replace(tmp_idx, idx_path)


def sync_cross_language_tl_strings(
    game_dir: str,
    lang_name: str = "Thai",
    apply: bool = True,
) -> Tuple[int, int]:
    """
    [Universal Cross-Language TL Carryover]
    หากใน game/tl/<other_lang>/ มีไฟล์ strings ที่เกมสร้างไว้จากโมดูล Python หรือสคริปต์พิเศษ
    (ซึ่ง Ren'Py SDK Generate Translations ปกติสกัดไม่ถึง) ให้นำรายการที่ยังไม่มีใน tl/<lang_name>/
    มาสร้างเป็นไฟล์ translate <lang_name> strings: อัตโนมัติ (Idempotent 100%)
    """
    from atf.renpy.tl_parser import RenpyTlParser

    tl_root = os.path.join(game_dir, "tl")
    if not os.path.isdir(tl_root):
        return 0, 0

    target_tl_dir = os.path.join(tl_root, lang_name)
    existing_originals: Set[str] = set()
    if os.path.isdir(target_tl_dir):
        for root, _, files in os.walk(target_tl_dir):
            for fn in sorted(files):
                if not fn.lower().endswith(".rpy"):
                    continue
                fp = os.path.join(root, fn)
                rel = os.path.relpath(fp, target_tl_dir).replace("\\", "/")
                for entry in RenpyTlParser.parse_tl_file(fp, rel):
                    if entry.original:
                        existing_originals.add(entry.original)

    skip_boilerplate = {"common.rpy", "screens.rpy", "options.rpy"}
    carried_count = 0
    files_written = 0

    for lang_entry in sorted(os.listdir(tl_root)):
        other_dir = os.path.join(tl_root, lang_entry)
        if not os.path.isdir(other_dir):
            continue
        if lang_entry.lower() in {"none", lang_name.lower()}:
            continue

        for root, _, files in os.walk(other_dir):
            for fn in sorted(files):
                if not fn.lower().endswith(".rpy") or fn.lower() in skip_boilerplate:
                    continue
                fp = os.path.join(root, fn)
                rel = os.path.relpath(fp, other_dir).replace("\\", "/")
                if rel.startswith("atf_carried_"):
                    continue

                missing_entries = []
                for entry in RenpyTlParser.parse_tl_file(fp, rel):
                    if entry.entry_type != "string" or not entry.original:
                        continue
                    if entry.original in existing_originals:
                        continue
                    existing_originals.add(entry.original)
                    missing_entries.append(entry)

                if not missing_entries:
                    continue

                carried_count += len(missing_entries)
                files_written += 1
                if not apply:
                    continue

                os.makedirs(target_tl_dir, exist_ok=True)
                out_name = f"atf_carried_{lang_entry}_{rel.replace('/', '__')}"
                out_path = os.path.join(target_tl_dir, out_name)
                out_lines = [
                    f"# [ATF] Carried over untranslated strings from tl/{lang_entry}/{rel}\n",
                    f"translate {lang_name} strings:\n\n",
                ]
                for entry in missing_entries:
                    if entry.source_ref:
                        out_lines.append(f"    # {entry.source_ref}\n")
                    esc = RenpyTlParser.escape_renpy_str(entry.original, quote='"')
                    out_lines.append(f'    old "{esc}"\n')
                    out_lines.append(f'    new "{esc}"\n\n')

                tmp_path = out_path + ".tmp"
                with open(tmp_path, "w", encoding="utf-8", newline="") as f:
                    f.writelines(out_lines)
                os.replace(tmp_path, out_path)

    return carried_count, files_written


def find_residual_unwrapped_sinks(game_dir: str) -> List[Dict[str, str]]:
    """
    Post-Audit Self-Check: สแกนไฟล์ .rpy หลังครอบ _() เพื่อตรวจหาจุด Display Sink
    ที่ยังหลงเหลือสตริงดิบ (เช่น text/textbutton, Show("screen", ...), Notify/Confirm/renpy.notify)
    """
    if not game_dir or not os.path.isdir(game_dir):
        return []
    rpy_files = _collect_rpy_files(game_dir)
    py_files = _collect_game_py_files(game_dir)
    screen_sinks, func_sinks = _discover_display_sinks(rpy_files, py_files=py_files)

    findings: List[Dict[str, str]] = []
    re_ui = re.compile(r'^[ \t]*(?:text|textbutton|tooltip|label)\s+(?:"((?:[^"\\]|\\.)+)"|\'((?:[^\'\\]|\\.)+)\')', re.MULTILINE)
    re_act = re.compile(r'\b(?:Show|renpy\.show_screen|renpy\.call_screen)\s*\(\s*(["\'])([A-Za-z_][A-Za-z0-9_]*)\1\s*,')
    re_builtin = re.compile(r'\b(Notify|Confirm|renpy\.notify|renpy\.input)\s*\(')
    re_bare_arg = re.compile(r'(?:^|,)\s*(?:[A-Za-z_]\w*\s*=\s*)?(?<!_\()(?<!__\()(?:"((?:[^"\\]|\\.)+)"|\'((?:[^\'\\]|\\.)+)\')')

    for _, rel_p, content in rpy_files:
        for m in re_ui.finditer(content):
            val = m.group(1) if m.group(1) is not None else (m.group(2) or "")
            if is_displayable_source_text(val):
                ln = 1 + content[:m.start()].count("\n")
                findings.append({"file": rel_p, "line": str(ln), "sink": "ui_stmt", "text": val})

        for m in re_act.finditer(content):
            scr = m.group(2)
            if scr not in screen_sinks:
                continue
            paren_p = content.find("(", m.start())
            close_p = _find_matching_paren(content, paren_p) if paren_p != -1 else -1
            if close_p <= m.end():
                continue
            args_s = content[m.end():close_p]
            kw_targets = screen_sinks[scr]["kw"]
            for am in re.finditer(r'([A-Za-z_]\w*)\s*=\s*(?<!_\()(?<!__\()(?:"((?:[^"\\]|\\.)+)"|\'((?:[^\'\\]|\\.)+)\')', args_s):
                if am.group(1) in kw_targets:
                    val = am.group(2) if am.group(2) is not None else (am.group(3) or "")
                    if is_displayable_source_text(val):
                        ln = 1 + content[:m.start() + am.start()].count("\n")
                        findings.append({"file": rel_p, "line": str(ln), "sink": f"Show({scr})[{am.group(1)}]", "text": val})

        for m in re_builtin.finditer(content):
            op = m.end() - 1
            cp = _find_matching_paren(content, op)
            if cp <= op:
                continue
            args_s = content[op + 1:cp]
            bm = re_bare_arg.match(args_s)
            if bm:
                val = bm.group(1) if bm.group(1) is not None else (bm.group(2) or "")
                if is_displayable_source_text(val):
                    ln = 1 + content[:m.start()].count("\n")
                    findings.append({"file": rel_p, "line": str(ln), "sink": m.group(1), "text": val})

    return findings


def audit_and_wrap_renpy_scripts(
    game_dir: str,
    out_dir: Optional[str] = None,
    wrap: bool = True,
    inject_lang_menu: bool = True,
    lang_name: str = "Thai",
) -> Dict[str, Any]:
    """
    สแกนไฟล์ .rpy และโมดูล .py ทั้งเกมแบบ 2-Pass Universal Data-Flow Tracing + Multi-line & Keyword Wrapper:
    ครอบ `_("...")` ให้ข้อความที่ไหลเข้า Display Sink จริงทุกจุด (รองรับทุกภาษาต้นฉบับ)
    โดยไม่แตะต้องค่าตัวแปร State Logic ภายในของเกม
    """
    if not game_dir or not os.path.isdir(game_dir):
        raise FileNotFoundError(f"ไม่พบ renpy_game_dir: {game_dir}")

    from atf.renpy.prep_engine import LanguageSwitcherInjector, RenpySmartWrapper

    rpy_files = _collect_rpy_files(game_dir)
    py_files = _collect_game_py_files(game_dir)
    screen_sinks, func_sinks = _discover_display_sinks(rpy_files, py_files=py_files)
    ui_returning_funcs = _discover_ui_returning_funcs(rpy_files)
    gui_scrollbar_size = _discover_gui_int(game_dir, "scrollbar_size")

    wrapped_items: List[Dict[str, str]] = []
    files_modified = 0

    re_btn = re.compile(
        r'^(\s*textbutton\s+)(?<!_\()(?:"((?:[^"\\]|\\.)+)"|\'((?:[^\'\\]|\\.)+)\')(\s*:|\s+action\b)',
        re.MULTILINE,
    )
    re_ui_kw = re.compile(
        r'^(\s*(?:tooltip|label)\s+)(?<!_\()(?:"((?:[^"\\]|\\.)+)"|\'((?:[^\'\\]|\\.)+)\')(\s*(?:#.*)?)$',
        re.MULTILINE,
    )
    re_screen_call_multi = re.compile(r'^[ \t]*(?:(?:show|call)\s+screen|use)\s+([A-Za-z_][A-Za-z0-9_]*)\s*\(', re.MULTILINE)
    re_action_screen_call = re.compile(
        r'\b(?:Show|renpy\.show_screen|renpy\.call_screen)\s*\(\s*(["\'])([A-Za-z_][A-Za-z0-9_]*)\1\s*,'
    )
    re_str_lit = re.compile(r'^(\s*)(?:"((?:[^"\\]|\\.)+)"|\'((?:[^\'\\]|\\.)+)\')(\s*(?:#[^\n]*)?)$', re.DOTALL)
    re_str_fmt_lit = re.compile(r'^(\s*)(?:"((?:[^"\\]|\\.)+)"|\'((?:[^\'\\]|\\.)+)\')(\s*%\s*.+)$', re.DOTALL)
    re_kw_pair = re.compile(r'^(\s*([A-Za-z_][A-Za-z0-9_]*)\s*=\s*)(.+)$', re.DOTALL)
    re_input_block_head = re.compile(r'^([ \t]*)input\s*:\s*(?:#.*)?$')
    re_input_default = re.compile(
        r'^(\s*default\s+)(?<!_\()(?:"((?:[^"\\]|\\.)+)"|\'((?:[^\'\\]|\\.)+)\')(\s*(?:#.*)?)$'
    )
    re_input_allow = re.compile(
        r'^(\s*allow\s+)(["\'])((?:\\.|(?!\2).)+)\2(\s*(?:#.*)?)$'
    )
    re_layout_tex = re.compile(r'^(\s*layout\s+)(["\'])tex\2(\s*(?:#.*)?)$')
    re_non_ui_action_call = re.compile(
        r'\b(?:Jump|Call|Show|Hide|ShowMenu|SetVariable|SetScreenVariable|SetDict|SetField|ToggleVariable|Play|Stop|Queue|Function|FileAction|Language|Preference)\s*\('
    )
    re_inner_quoted = re.compile(r'(?<!_\()(?<!__\( )(["\'])((?:\\.|(?!\1).)+)\1')
    thai_allow_chars = "".join(chr(c) for c in list(range(0x0E01, 0x0E3B)) + list(range(0x0E40, 0x0E4F)))

    def _wrap_container_arg_strings(container_src: str, category: str, rel_p: str, arg_line: int) -> Tuple[str, bool]:
        """ครอบ _() ให้สตริงที่ซ้อนอยู่ใน List/Tuple ที่ส่งเข้า Sink (เช่น choices=[("...", Jump("lbl"))]) โดยข้ามสตริงใน Action"""
        # หาช่วงตำแหน่งของ Action calls (เช่น Jump("...")) เพื่อไม่ให้เผลอครอบชื่อ label/variable
        protected_spans: List[Tuple[int, int]] = []
        for am in re_non_ui_action_call.finditer(container_src):
            op = am.end() - 1
            cp = _find_matching_paren(container_src, op)
            if cp > op:
                protected_spans.append((am.start(), cp + 1))

        def _in_protected(pos: int) -> bool:
            return any(s <= pos < e for s, e in protected_spans)

        did_change = False
        out_chunks: List[str] = []
        last_i = 0
        for qm in re_inner_quoted.finditer(container_src):
            st_q, ed_q = qm.start(), qm.end()
            prefix_before = container_src[max(0, st_q - 4):st_q]
            if _in_protected(st_q) or re.search(r'__?\(\s*$', prefix_before):
                continue
            q_ch, inner_val = qm.group(1), qm.group(2)
            if is_displayable_source_text(inner_val):
                out_chunks.append(container_src[last_i:st_q])
                out_chunks.append(f"_({q_ch}{inner_val}{q_ch})")
                last_i = ed_q
                ln_here = arg_line + container_src[:st_q].count("\n")
                wrapped_items.append({"file": rel_p, "line": str(ln_here), "category": f"{category}:container", "text": inner_val})
                did_change = True
        if not did_change:
            return container_src, False
        out_chunks.append(container_src[last_i:])
        return "".join(out_chunks), True

    sink_names = sorted(func_sinks.keys(), key=len, reverse=True)
    re_func_head = re.compile(
        r'(?<![A-Za-z0-9_\.])(' + '|'.join(re.escape(n) for n in sink_names) + r')\s*\('
    ) if sink_names else None

    def _wrap_call_args_universal(
        args_str: str,
        sink_spec: Dict[str, Set[Any]],
        category: str,
        rel_p: str,
        base_line: int,
    ) -> Tuple[str, bool]:
        parsed_args = _split_top_level_args(args_str)
        if not parsed_args:
            return args_str, False
        out_parts: List[str] = []
        last_pos = 0
        any_wrapped = False
        pos_targets = sink_spec.get("pos", set())
        kw_targets = sink_spec.get("kw", set())

        for idx_a, (st, ed, raw_arg) in enumerate(parsed_args):
            out_parts.append(args_str[last_pos:st])
            arg_line = base_line + args_str[:st].count("\n")
            km = re_kw_pair.match(raw_arg)
            if km:
                kw_prefix, kw_name, kw_rhs = km.group(1), km.group(2), km.group(3)
                if kw_name in kw_targets and not kw_rhs.lstrip().startswith(("_(" , "__(")):
                    sm = re_str_lit.match(kw_rhs) or re_str_fmt_lit.match(kw_rhs)
                    if sm:
                        q = '"' if sm.group(2) is not None else "'"
                        val = sm.group(2) if sm.group(2) is not None else (sm.group(3) or "")
                        if is_displayable_source_text(val):
                            wrapped_items.append({"file": rel_p, "line": str(arg_line), "category": f"{category}[{kw_name}=]", "text": val})
                            raw_arg = f"{kw_prefix}{sm.group(1)}_({q}{val}{q}){sm.group(4)}"
                            any_wrapped = True
                    elif kw_rhs.lstrip().startswith(("[", "(")):
                        new_rhs, c_ch = _wrap_container_arg_strings(kw_rhs, f"{category}[{kw_name}=]", rel_p, arg_line)
                        if c_ch:
                            raw_arg = f"{kw_prefix}{new_rhs}"
                            any_wrapped = True
            else:
                if idx_a in pos_targets and not raw_arg.lstrip().startswith(("_(" , "__(")):
                    sm = re_str_lit.match(raw_arg) or re_str_fmt_lit.match(raw_arg)
                    if sm:
                        q = '"' if sm.group(2) is not None else "'"
                        val = sm.group(2) if sm.group(2) is not None else (sm.group(3) or "")
                        if is_displayable_source_text(val):
                            wrapped_items.append({"file": rel_p, "line": str(arg_line), "category": category, "text": val})
                            raw_arg = f"{sm.group(1)}_({q}{val}{q}){sm.group(4)}"
                            any_wrapped = True
                    elif raw_arg.lstrip().startswith(("[", "(")):
                        new_c_arg, c_ch = _wrap_container_arg_strings(raw_arg, category, rel_p, arg_line)
                        if c_ch:
                            raw_arg = new_c_arg
                            any_wrapped = True
            out_parts.append(raw_arg)
            last_pos = ed
        out_parts.append(args_str[last_pos:])
        return "".join(out_parts), any_wrapped

    for fp, rel_p, content in rpy_files:
        lines = content.splitlines(keepends=True)
        changed = False
        stage1_lines: List[str] = []
        in_input_indent: Optional[int] = None
        in_def_indent: Optional[int] = None
        in_def_name: str = ""
        in_def_return_vars: Set[str] = set()
        re_ui_ret_str = re.compile(r'^(\s*return\s+)(?<!_\()(?:"((?:[^"\\]|\\.)+)"|\'((?:[^\'\\]|\\.)+)\')(\s*(?:%.*|#.*)?)$')
        re_ui_var_str = re.compile(r'^(\s*([A-Za-z_]\w*)\s*=\s*)(?<!_\()(?:"((?:[^"\\]|\\.)+)"|\'((?:[^\'\\]|\\.)+)\')(\s*(?:#.*)?)$')
        re_ui_var_paren_start = re.compile(r'^(\s*([A-Za-z_]\w*)\s*=\s*)\(\s*"((?:[^"\\]|\\.)+)"\s*$')

        for ln_no, line in enumerate(lines, start=1):
            stripped = line.lstrip()
            if stripped.startswith("#") or not stripped:
                stage1_lines.append(line)
                continue

            cur_indent = len(line[:len(line) - len(stripped)].expandtabs(4))
            if in_input_indent is not None and cur_indent <= in_input_indent:
                in_input_indent = None
            if in_def_indent is not None and cur_indent <= in_def_indent:
                in_def_indent = None
                in_def_name = ""
                in_def_return_vars = set()
            m_def_head = re.match(r'^def\s+([A-Za-z_][A-Za-z0-9_]*)\s*\(', stripped)
            if m_def_head:
                in_def_indent = cur_indent
                in_def_name = m_def_head.group(1)
                in_def_return_vars = set()
                if in_def_name in ui_returning_funcs:
                    for look_ln in lines[ln_no:]:
                        ls = look_ln.lstrip()
                        if not ls or ls.startswith("#"):
                            continue
                        li = len(look_ln[:len(look_ln) - len(ls)].expandtabs(4))
                        if li <= cur_indent:
                            break
                        if ls.startswith("return "):
                            in_def_return_vars.update(re.findall(r'\b([A-Za-z_]\w*)\b', ls[7:]))
            m_inp = re_input_block_head.match(line)
            if m_inp:
                in_input_indent = len(m_inp.group(1).expandtabs(4))
                stage1_lines.append(line)
                continue

            cur = line
            nl_ch = "\r\n" if cur.endswith("\r\n") else ("\n" if cur.endswith("\n") else "")
            cur_no_nl = cur[:-len(nl_ch)] if nl_ch else cur

            # บล็อก `input:` ของ Screen Language: ครอบ `default "..."` และขยาย `allow` อักษรไทย
            if in_input_indent is not None:
                m_def = re_input_default.match(cur_no_nl)
                if m_def:
                    q = '"' if m_def.group(2) is not None else "'"
                    val = m_def.group(2) if m_def.group(2) is not None else (m_def.group(3) or "")
                    if is_displayable_source_text(val):
                        wrapped_items.append({"file": rel_p, "line": str(ln_no), "category": "input_default", "text": val})
                        cur = f"{m_def.group(1)}_({q}{val}{q}){m_def.group(4)}{nl_ch}"
                        changed = True
                else:
                    m_alw = re_input_allow.match(cur_no_nl)
                    if m_alw and re.search(r'[A-Za-z]', m_alw.group(3)) and "\u0e01" not in m_alw.group(3):
                        q = m_alw.group(2)
                        cur = f"{m_alw.group(1)}{q}{m_alw.group(3)}{thai_allow_chars}{q}{m_alw.group(4)}{nl_ch}"
                        wrapped_items.append({"file": rel_p, "line": str(ln_no), "category": "input_allow_thai", "text": "Expanded allow charset for Thai input"})
                        changed = True

            # เปลี่ยน `layout "tex"` (Knuth-Plass ที่ตัดบรรทัดภาษาไทยในกล่องแชทแคบเพี้ยน) เป็น `layout "greedy"` แบบ Universal
            m_ltex = re_layout_tex.match(cur_no_nl)
            if m_ltex:
                q_lt = m_ltex.group(2)
                cur = f"{m_ltex.group(1)}{q_lt}greedy{q_lt}{m_ltex.group(3)}{nl_ch}"
                wrapped_items.append({"file": rel_p, "line": str(ln_no), "category": "thai_layout_guard", "text": 'layout "tex" -> layout "greedy"'})
                changed = True

            def _apply_ui_re(pat: re.Pattern, category: str, tail_idx: int) -> None:
                nonlocal cur, changed
                def _sub(m: re.Match) -> str:
                    nonlocal changed
                    q = '"' if m.group(2) is not None else "'"
                    val = m.group(2) if m.group(2) is not None else (m.group(3) or "")
                    if not is_displayable_source_text(val):
                        return m.group(0)
                    wrapped_items.append({"file": rel_p, "line": str(ln_no), "category": category, "text": val})
                    changed = True
                    return f"{m.group(1)}_({q}{val}{q}){m.group(tail_idx)}"
                cur = pat.sub(_sub, cur)

            _apply_ui_re(re_btn, "textbutton", 4)
            _apply_ui_re(re_ui_kw, "ui_keyword", 4)

            # ครอบ _("...") ให้ String Literal ภายในนิพจน์วงเล็บของ text / textbutton (เช่น ternary if/else หรือ "%d ..." % ...)
            m_paren_ui = re.match(r"^(\s*(?:textbutton|text)\s+)\(", cur)
            if m_paren_ui:
                p_open = len(m_paren_ui.group(1))
                p_close = _find_matching_paren(cur, p_open)
                if p_close > p_open:
                    inner_expr = cur[p_open + 1:p_close]
                    def _sub_paren_lit(ml: re.Match) -> str:
                        nonlocal changed
                        prefix_ch = ml.group(1) or ""
                        q = ml.group(2)
                        val = ml.group(3)
                        # ข้ามสตริงที่ถูกครอบอยู่แล้ว หรือสตริงใน .get("key") / ["key"]
                        before = inner_expr[:ml.start()]
                        if re.search(r'(?:_atf_tr|_|__|\.get|\.pop|\[)\s*\(?\s*$', before):
                            return ml.group(0)
                        if not is_displayable_source_text(val):
                            return ml.group(0)
                        no_pct = re.sub(r"%[-+0-9.*]*[a-zA-Z]", "", val).strip()
                        if not re.search(r"[A-Za-z\u00C0-\u024F\u0400-\u04FF]{2,}|[\u3040-\u30FF\u4E00-\u9FFF\uAC00-\uD7AF]", no_pct):
                            return ml.group(0)
                        wrapped_items.append({"file": rel_p, "line": str(ln_no), "category": "ui_expr_literal", "text": val})
                        changed = True
                        return f"{prefix_ch}_({q}{val}{q})"
                    new_inner_expr = re.sub(
                        r'(^|[^A-Za-z0-9_])(["\'])((?:\\.|(?!\2).)+)\2',
                        _sub_paren_lit,
                        inner_expr,
                    )
                    if new_inner_expr != inner_expr:
                        cur = cur[:p_open + 1] + new_inner_expr + cur[p_close:]

            # Universal Data-Driven Python Dict Expression Wrapping:
            # ครอบ _atf_tr(...) รอบการดึงข้อความจาก Dict (เช่น m.get("text", ""), p.get("caption", ""), m.get("role", ""))
            # ทั้งบนบรรทัด text/textbutton และในฟังก์ชัน def (เช่น return / string formatting)
            stripped_cur = cur.lstrip(" ")
            is_ui_dyn_line = stripped_cur.startswith(("text ", "textbutton ")) or (
                stripped_cur.startswith("$ ") and "=" in stripped_cur and in_def_indent is None
            )
            is_def_rhs_line = (
                in_def_indent is not None
                and cur_indent > in_def_indent
                and not stripped_cur.startswith(("if ", "elif ", "while ", "for ", "del ", "assert "))
                and not re.match(r"^[A-Za-z_]\w*\s*\[[^\]]+\]\s*=", stripped_cur)
                and (stripped_cur.startswith("return ") or "=" in stripped_cur)
            )
            if (is_ui_dyn_line or is_def_rhs_line) and "_atf_tr(" not in cur:
                re_dyn_dict = re.compile(
                    r'(?<!_atf_tr\()(?<!_\()(?<!__\()'
                    r'('
                    r'[A-Za-z_]\w*(?:\.[A-Za-z_]\w*)?\.get\(\s*["\']'
                    r'(?:text|caption|title|subtitle|bio|question|hint|name|role|tagline|moment|description|desc|message|send|body|summary)'
                    r'["\'](?:\s*,\s*[^)]*)?\)'
                    r'|'
                    r'[A-Za-z_]\w*\[\s*["\']'
                    r'(?:text|caption|title|subtitle|bio|question|hint|name|role|tagline|moment|description|desc|message|send|body|summary|who)'
                    r'["\']\s*\]'
                    r')'
                )
                def _sub_dyn(m_dyn: re.Match) -> str:
                    nonlocal changed
                    expr = m_dyn.group(1)
                    before_dyn = cur[:m_dyn.start()].rstrip()
                    after_dyn = cur[m_dyn.end():].lstrip()
                    # ห้ามครอบ _atf_tr() ถ้าค่าถูกใช้เป็นคีย์ Dict lookup (เช่น d[o["hint"]]) หรือเปรียบเทียบลอจิก (in / == / != / bool())
                    if before_dyn.endswith("[") or before_dyn.endswith("bool("):
                        return expr
                    if re.match(r'^(?:in\b|not\s+in\b|==|!=)', after_dyn):
                        return expr
                    if re.search(r'\bbool\s*\([^)]*$', cur[:m_dyn.start()]):
                        return expr
                    wrapped_items.append({"file": rel_p, "line": str(ln_no), "category": "py_data_expr", "text": expr})
                    changed = True
                    return f"_atf_tr({expr})"
                cur = re_dyn_dict.sub(_sub_dyn, cur)

            # Universal UI-Returning Helper Wrapping:
            # ครอบ _("...") ในฟังก์ชัน def ที่ถูกเรียกตรงจาก `text helper(...)` ของ Screen
            if in_def_indent is not None and in_def_name in ui_returning_funcs and cur_indent > in_def_indent:
                m_ret = re_ui_ret_str.match(cur.rstrip("\r\n"))
                if m_ret:
                    q = '"' if m_ret.group(2) is not None else "'"
                    val = m_ret.group(2) if m_ret.group(2) is not None else (m_ret.group(3) or "")
                    if is_displayable_source_text(val) and not m_ret.group(1).endswith("_("):
                        eol = "\r\n" if cur.endswith("\r\n") else ("\n" if cur.endswith("\n") else "")
                        cur = f"{m_ret.group(1)}_({q}{val}{q}){m_ret.group(4)}{eol}"
                        wrapped_items.append({"file": rel_p, "line": str(ln_no), "category": f"ui_helper_return[{in_def_name}]", "text": val})
                        changed = True
                else:
                    m_var = re_ui_var_str.match(cur.rstrip("\r\n"))
                    if m_var and m_var.group(2) in in_def_return_vars:
                        q = '"' if m_var.group(3) is not None else "'"
                        val = m_var.group(3) if m_var.group(3) is not None else (m_var.group(4) or "")
                        if is_displayable_source_text(val) and " " in val:
                            eol = "\r\n" if cur.endswith("\r\n") else ("\n" if cur.endswith("\n") else "")
                            cur = f"{m_var.group(1)}_({q}{val}{q}){m_var.group(5)}{eol}"
                            wrapped_items.append({"file": rel_p, "line": str(ln_no), "category": f"ui_helper_var[{in_def_name}]", "text": val})
                            changed = True
                    else:
                        m_vp = re_ui_var_paren_start.match(cur.rstrip("\r\n"))
                        if m_vp and m_vp.group(2) in in_def_return_vars and is_displayable_source_text(m_vp.group(3)) and " " in m_vp.group(3):
                            eol = "\r\n" if cur.endswith("\r\n") else ("\n" if cur.endswith("\n") else "")
                            cur = f'{m_vp.group(1)}_("{m_vp.group(3)}"{eol}'
                            wrapped_items.append({"file": rel_p, "line": str(ln_no), "category": f"ui_helper_var[{in_def_name}]", "text": m_vp.group(3)})
                            changed = True

            stage1_lines.append(cur)

        # Multi-line Call-Site Pass: รองรับทั้ง `use`/`show screen`/`call screen` และฟังก์ชัน/คลาสที่เขียนข้ามบรรทัด
        doc_text = "".join(stage1_lines)

        search_pos = 0
        while True:
            sm_scr = re_screen_call_multi.search(doc_text, search_pos)
            if not sm_scr:
                break
            scr_name = sm_scr.group(1)
            open_p = sm_scr.end() - 1
            if scr_name not in screen_sinks:
                search_pos = sm_scr.end()
                continue
            close_p = _find_matching_paren(doc_text, open_p)
            if close_p <= open_p:
                search_pos = sm_scr.end()
                continue
            base_ln = 1 + doc_text[:sm_scr.start()].count("\n")
            orig_args = doc_text[open_p + 1:close_p]
            new_args, did_wrap = _wrap_call_args_universal(orig_args, screen_sinks[scr_name], f"screen:{scr_name}", rel_p, base_ln)
            if did_wrap:
                doc_text = doc_text[:open_p + 1] + new_args + doc_text[close_p:]
                changed = True
                search_pos = open_p + 1 + len(new_args) + 1
            else:
                search_pos = close_p + 1

        search_pos = 0
        while True:
            sm_act = re_action_screen_call.search(doc_text, search_pos)
            if not sm_act:
                break
            if _is_in_comment_or_string_on_line(doc_text, sm_act.start()):
                search_pos = sm_act.end()
                continue
            scr_name = sm_act.group(2)
            paren_p = doc_text.find("(", sm_act.start())
            if scr_name not in screen_sinks or paren_p == -1:
                search_pos = sm_act.end()
                continue
            close_p = _find_matching_paren(doc_text, paren_p)
            if close_p <= sm_act.end():
                search_pos = sm_act.end()
                continue
            base_ln = 1 + doc_text[:sm_act.start()].count("\n")
            args_start = sm_act.end()
            orig_args = doc_text[args_start:close_p]
            new_args, did_wrap = _wrap_call_args_universal(orig_args, screen_sinks[scr_name], f"screen:{scr_name}", rel_p, base_ln)
            if did_wrap:
                doc_text = doc_text[:args_start] + new_args + doc_text[close_p:]
                changed = True
                search_pos = args_start + len(new_args) + 1
            else:
                search_pos = close_p + 1

        if re_func_head:
            search_pos = 0
            while True:
                fm = re_func_head.search(doc_text, search_pos)
                if not fm:
                    break
                if _is_in_comment_or_string_on_line(doc_text, fm.start()):
                    search_pos = fm.end()
                    continue
                fname = fm.group(1)
                open_p = fm.end() - 1
                close_p = _find_matching_paren(doc_text, open_p)
                if close_p <= open_p:
                    search_pos = fm.end()
                    continue
                base_ln = 1 + doc_text[:fm.start()].count("\n")
                orig_args = doc_text[open_p + 1:close_p]
                new_args, did_wrap = _wrap_call_args_universal(orig_args, func_sinks[fname], f"call:{fname}", rel_p, base_ln)
                if did_wrap:
                    doc_text = doc_text[:open_p + 1] + new_args + doc_text[close_p:]
                    changed = True
                    search_pos = open_p + 1 + len(new_args) + 1
                else:
                    search_pos = close_p + 1

        new_lines = doc_text.splitlines(keepends=True)

        # โหลดสำเนาต้นฉบับ (หากเคยสำรองไว้) เพื่อถอน scrollbars ที่กินความกว้างและปรับสมดุลความกว้าง Slider Bar ใน hbox
        orig_bak_txt = ""
        if out_dir:
            cand_bak = os.path.join(out_dir, "backups", "scripts", rel_p.replace("/", "__"))
            if os.path.exists(cand_bak):
                try:
                    with open(cand_bak, "r", encoding="utf-8", errors="ignore") as bf:
                        orig_bak_txt = bf.read()
                except Exception:
                    orig_bak_txt = ""

        new_lines, bar_changes = _balance_flanked_hbox_bars(
            new_lines,
            orig_backup_text=orig_bak_txt,
            scrollbar_size=gui_scrollbar_size,
        )
        if bar_changes > 0:
            wrapped_items.append({
                "file": rel_p,
                "line": "hbox_bar",
                "category": "hbox_bar_width_guard",
                "text": f"Balanced flanked slider bar / viewport width ({bar_changes} adjustment(s))",
            })
            changed = True

        # เก็บตก Tier 1 (Character(...), text "...") ผ่าน RenpySmartWrapper โดยไม่ซ้ำกับจุดที่ครอบไปแล้ว
        final_content, t1_list, _ = RenpySmartWrapper.process_lines(new_lines, rel_p)
        for ch in t1_list:
            wrapped_items.append({
                "file": ch.rel_path,
                "line": str(ch.line_no),
                "category": f"Tier1:{ch.category}",
                "text": ch.original_str,
            })
            changed = True

        if changed:
            if wrap:
                _backup_script_file(fp, rel_p, out_dir)
                tmp_fp = fp + ".tmp"
                with open(tmp_fp, "w", encoding="utf-8", newline="") as f:
                    f.write(final_content)
                os.replace(tmp_fp, fp)
            files_modified += 1

    lang_menu_status = "Skipped"
    if inject_lang_menu:
        lang_backup_dir = os.path.join(out_dir, "backups", "scripts") if (wrap and out_dir) else ""
        if lang_backup_dir:
            pref_file = LanguageSwitcherInjector.find_preferences_file(game_dir)
            if pref_file:
                _backup_script_file(pref_file, os.path.relpath(pref_file, game_dir).replace("\\", "/"), out_dir)
        lang_menu_status, _ = LanguageSwitcherInjector.inject(
            game_dir=game_dir,
            lang_name=lang_name,
            apply=wrap,
            backup_dir=lang_backup_dir,
        )

    carried_strings, carried_files = sync_cross_language_tl_strings(
        game_dir=game_dir,
        lang_name=lang_name,
        apply=wrap,
    )

    from atf.renpy.py_data_extractor import sync_py_data_strings_to_tl
    py_data_total, py_data_added = sync_py_data_strings_to_tl(
        game_dir=game_dir,
        lang_name=lang_name,
        apply=wrap,
    )

    # สร้าง game/atf_i18n_helper.rpy หากมีการครอบ _atf_tr(...) สำหรับเกมแนว Data-Driven
    if wrap and any(it.get("category") == "py_data_expr" for it in wrapped_items):
        helper_fp = os.path.join(game_dir, "atf_i18n_helper.rpy")
        if not os.path.exists(helper_fp):
            helper_code = (
                "# [ATF] Universal Runtime i18n Helper for Data-Driven Python Dicts\n"
                "init -100 python:\n"
                "    def _atf_tr(s):\n"
                "        if isinstance(s, str) and s:\n"
                "            return renpy.translate_string(s)\n"
                "        return s\n"
            )
            with open(helper_fp, "w", encoding="utf-8", newline="") as hf:
                hf.write(helper_code)

    report_path = ""
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)
        report_path = os.path.join(out_dir, "renpy_display_audit.md")
        md_lines = [
            "# 🔍 Ren'Py Display-Sink Data-Flow & Pre-SDK Report",
            "",
            f"- **Display Sinks ที่ตรวจพบจากโค้ดเกม:** Screens={len(screen_sinks)}, Functions/Classes={len(func_sinks)}",
            f"- **จุดที่ครอบ `_(\"...\")` แล้ว:** {len(wrapped_items):,} จุด (ใน {files_modified:,} ไฟล์)",
            f"- **เมนูเปลี่ยนภาษา (Preferences):** `{lang_menu_status}`",
            f"- **Cross-Language TL Carryover (`tl/{lang_name}`):** {carried_strings:,} รายการ (ใน {carried_files:,} ไฟล์)",
            "",
            "## 🎯 Confirmed Display Sinks",
            "",
        ]
        for s_name, spec in sorted(screen_sinks.items()):
            md_lines.append(f"- `screen {s_name}` -> pos `{sorted(spec['pos'])}`, kw `{sorted(spec['kw'])}`")
        for f_name, spec in sorted(func_sinks.items()):
            md_lines.append(f"- `func/class {f_name}` -> pos `{sorted(spec['pos'])}`, kw `{sorted(spec['kw'])}`")
        md_lines.extend(["", "## ✅ รายการที่ครอบ `_(\"...\")` เรียบร้อยแล้ว", ""])
        for it in wrapped_items[:250]:
            md_lines.append(f"- `{it['file']}:{it['line']}` [{it['category']}]: `{it['text']}`")
        if len(wrapped_items) > 250:
            md_lines.append(f"- ... และอีก {len(wrapped_items) - 250:,} รายการ")

    residual_sinks = find_residual_unwrapped_sinks(game_dir)
    if out_dir and report_path:
        md_lines.extend(["", f"## ⚠️ Post-Audit Residual Unwrapped Display-Sinks ({len(residual_sinks):,})", ""])
        if not residual_sinks:
            md_lines.append("- ✅ ไม่พบจุด Display-Sink ที่ยังไม่ถูกครอบ `_(\"...\")` หลงเหลือ")
        else:
            for rs in residual_sinks[:50]:
                md_lines.append(f"- `{rs['file']}:{rs['line']}` [{rs['sink']}]: `{rs['text']}`")
            if len(residual_sinks) > 50:
                md_lines.append(f"- ... และอีก {len(residual_sinks) - 50:,} รายการ")
        with open(report_path, "w", encoding="utf-8") as rf:
            rf.write("\n".join(md_lines))

    print(
        f"🛡️ [Ren'Py Pre-SDK Audit] พบ Sinks (Screens={len(screen_sinks)}, Funcs={len(func_sinks)}) "
        f"| ครอบ _(\"...\") {len(wrapped_items):,} จุด ใน {files_modified:,} ไฟล์"
    )
    if not residual_sinks:
        print("✅ [Post-Audit Self-Check] 0 unwrapped display-sink literals remaining.")
    else:
        print(f"⚠️ [Post-Audit Self-Check] พบจุด Display-Sink ที่ยังไม่ครอบ _(\"...\") เหลือ {len(residual_sinks):,} จุด:")
        for rs in residual_sinks[:8]:
            print(f"   - {rs['file']}:{rs['line']} [{rs['sink']}] -> {rs['text']!r}")
    if carried_strings > 0:
        print(f"📦 [Cross-Lang TL Carryover] นำเข้าข้อความจาก tl/ ภาษาอื่น -> tl/{lang_name}: {carried_strings:,} รายการ (ใน {carried_files:,} ไฟล์)")
    if py_data_total > 0:
        print(f"🐍 [Python Data-Driven TL] สกัดข้อความจาก init python: -> tl/{lang_name}/atf_py_data.rpy: {py_data_total:,} รายการ (ใหม่ {py_data_added:,})")
    print(f"🌐 [Language Switcher] {lang_menu_status}")
    if report_path:
        print(f"📄 รายงานฉบับเต็ม: {report_path}")

    return {
        "wrapped": len(wrapped_items),
        "files_modified": files_modified,
        "screen_sinks": len(screen_sinks),
        "func_sinks": len(func_sinks),
        "residual_unwrapped": len(residual_sinks),
        "lang_menu_status": lang_menu_status,
        "carried_strings": carried_strings,
        "carried_files": carried_files,
        "report_path": report_path,
    }
