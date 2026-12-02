#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ATF Universal Ren'Py Display-Sink Data-Flow Auditor & _() Wrapper (Pre-SDK)
===========================================================================
วิเคราะห์กระแสข้อมูล (Data-Flow Tracing) ในสคริปต์ .rpy ทั้งเกมแบบ 2-Pass Deterministic:
  - Pass 1 (Sink Discovery):
      1. ตรวจหา UI Display Sinks มาตรฐานของ Ren'Py (`text`, `textbutton`, `tooltip`, `label`,
         `renpy.input`, `renpy.notify`, `Confirm`, `Notify`, `narrator.add_history`)
      2. ไล่ย้อนพารามิเตอร์ของ `screen <name>(params...)` และ `def <func>(params...)` / `class <Cls>`
         ที่ส่งค่าเข้าไปยัง Display Sinks เหล่านั้น (เช่น `centeredbox(said) -> text said`,
         `ReplayItem(..., name) -> text ...name`, `send_phone_message(..., message_text) -> text message_text`)
         โดยอัตโนมัติ 100% ไม่ต้องเดาและไม่ต้องฮาร์ดโค้ดชื่อฟังก์ชันเฉพาะเกม
  - Pass 2 (Call-Site _() Wrapping):
      ครอบ `_("...")` ให้ String Literal ที่ส่งเข้า Display Sinks เหล่านั้นทั้งหมดก่อนสั่ง Ren'Py SDK Generate Translations
"""

import ast
import os
import re
import shutil
from typing import Any, Dict, List, Optional, Set, Tuple

NON_DISPLAY_EXTENSIONS = (
    ".png", ".jpg", ".jpeg", ".webp", ".gif", ".bmp", ".svg",
    ".mp3", ".ogg", ".wav", ".opus", ".flac", ".webm", ".mp4", ".avi",
    ".ttf", ".otf", ".ttc", ".woff", ".woff2", ".rpy", ".rpyc", ".json", ".txt",
)


def is_displayable_english_text(s: str) -> bool:
    """ตรวจสอบว่าสตริงเป็นข้อความที่แสดงผลให้ผู้เล่นอ่านจริง (ไม่ใช่ path, ID, tag ล้วน, หรือสี hex)"""
    val = (s or "").strip()
    if not val:
        return False
    low = val.lower()
    if low.endswith(NON_DISPLAY_EXTENSIONS) or "/" in val or "\\" in val:
        return False
    if val.startswith(("#", "jump ", "call ", "audio/", "images/", "phone/", "gui/")):
        return False
    if re.fullmatch(r"[A-Za-z0-9_.-]+", val) and ("_" in val or val.islower()):
        return False
    plain = re.sub(r"\{[^}]+\}|\[[^\]]+\]|<[^>]+>", "", val).strip()
    return bool(re.search(r"[A-Za-z]{2,}", plain))


def _collect_rpy_files(game_dir: str) -> List[Tuple[str, str, str]]:
    """คืนค่า [(full_path, rel_path, content), ...] ของไฟล์ .rpy ทั้งเกม (ไม่รวม tl/ และ ActionEditor*)"""
    results: List[Tuple[str, str, str]] = []
    for root, dirs, files in os.walk(game_dir):
        dirs[:] = [d for d in dirs if d.lower() not in ("tl", "cache", "__pycache__")]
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


def _discover_display_sinks(rpy_files: List[Tuple[str, str, str]]) -> Tuple[Dict[str, Set[int]], Dict[str, Set[int]]]:
    """
    Pass 1: วิเคราะห์โครงสร้าง screen และฟังก์ชัน/คลาส Python เพื่อหาว่า:
      - screen_sinks[screen_name] = {arg_idx, ...} ที่ถูกนำไปแสดงใน text/textbutton/tooltip/label
      - func_sinks[func_or_class_name] = {arg_idx, ...} ที่ถูกนำไปแสดงใน UI หรือส่งต่อเข้า Display Sink
    """
    screen_sinks: Dict[str, Set[int]] = {}
    func_sinks: Dict[str, Set[int]] = {
        "renpy.notify": {0},
        "renpy.input": {0, 1},
        "Notify": {0},
        "Confirm": {0},
    }

    # 1. สแกน Screen Definitions และตัวแปรที่ถูก Render บนหน้าจอ
    rendered_identifiers: Set[str] = set()
    rendered_attrs: Set[str] = set()
    re_ui_render = re.compile(
        r'^\s*(?:text|textbutton|tooltip|label)\s+([A-Za-z_][A-Za-z0-9_\.\[\]]*(?:\([^)\n]*\))?)',
        re.MULTILINE,
    )
    re_screen_def = re.compile(r'^screen\s+([A-Za-z_][A-Za-z0-9_]*)\s*\(([^)]*)\)\s*:', re.MULTILINE)

    for _, _, content in rpy_files:
        for m in re_ui_render.finditer(content):
            expr = m.group(1)
            for ident in re.findall(r'\b([A-Za-z_][A-Za-z0-9_]*)\b', expr):
                rendered_identifiers.add(ident)
            for attr in re.findall(r'\.([A-Za-z_][A-Za-z0-9_]*)', expr):
                rendered_attrs.add(attr)

    for _, _, content in rpy_files:
        lines = content.splitlines()
        for m in re_screen_def.finditer(content):
            scr_name = m.group(1)
            params = [p.split("=")[0].strip() for p in m.group(2).split(",") if p.strip()]
            start_line = content[:m.start()].count("\n")
            # อ่านบล็อกภายใน screen (จนกว่าจะเจอ top-level statement ถัดไป)
            block_lines = [lines[start_line]]
            for ln in lines[start_line + 1:]:
                if ln.strip() and not ln.startswith((" ", "\t")):
                    break
                block_lines.append(ln)
            block_txt = "\n".join(block_lines)
            for idx, p_name in enumerate(params):
                if re.search(rf'^\s*(?:text|textbutton|tooltip|label)\s+[^\n#]*\b{re.escape(p_name)}\b', block_txt, re.MULTILINE):
                    screen_sinks.setdefault(scr_name, set()).add(idx)

    # 2. สแกน Python Blocks (init python / python) ด้วย Python AST เพื่อไล่ Data-Flow จาก Parameter -> UI Sink
    re_py_block = re.compile(r'^(init(?:\s+-?\d+)?\s+python|python)\s*:\s*\n((?:[ \t]+.*\n|\s*\n)*)', re.MULTILINE)
    for _, _, content in rpy_files:
        for pm in re_py_block.finditer(content):
            raw_block = pm.group(2)
            # ตัด common leading indent
            non_empty = [ln for ln in raw_block.splitlines() if ln.strip()]
            if not non_empty:
                continue
            min_indent = min(len(ln) - len(ln.lstrip()) for ln in non_empty)
            dedented = "\n".join(ln[min_indent:] if len(ln) >= min_indent else ln for ln in raw_block.splitlines())
            try:
                tree = ast.parse(dedented)
            except SyntaxError:
                continue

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
                                                func_sinks.setdefault(node.name, set()).add(arg_names.index(stmt.value.id))

                elif isinstance(node, ast.FunctionDef) and node.name != "__init__":
                    arg_names = [a.arg for a in node.args.args if a.arg != "self"]
                    if not arg_names:
                        continue
                    sink_vars: Set[str] = set()
                    for sub in ast.walk(node):
                        # ตรวจการเก็บพารามิเตอร์ลง Container/History ที่ถูก Render บน UI (เช่น narrator.add_history(..., what=msg))
                        if isinstance(sub, ast.Call):
                            callee = ""
                            if isinstance(sub.func, ast.Attribute):
                                callee = sub.func.attr
                            elif isinstance(sub.func, ast.Name):
                                callee = sub.func.id
                            if callee in ("notify", "input", "say", "add_history", "Confirm", "Notify"):
                                for a in sub.args:
                                    if isinstance(a, ast.Name) and a.id in arg_names:
                                        sink_vars.add(a.id)
                                for kw in sub.keywords:
                                    if kw.arg in ("what", "message", "prompt", "default") and isinstance(kw.value, ast.Name) and kw.value.id in arg_names:
                                        sink_vars.add(kw.value.id)
                        # ตรวจการเก็บลง Tuple/List ที่ส่งเข้า container ที่ถูก Render ใน screen
                        if isinstance(sub, ast.Subscript) and isinstance(sub.value, ast.Name):
                            if sub.value.id in rendered_identifiers:
                                pass
                        if isinstance(sub, ast.Tuple):
                            for elt in sub.elts:
                                if isinstance(elt, ast.Name) and elt.id in arg_names:
                                    # ตรวจว่า tuple นี้ถูก append เข้า container ที่ screen นำไปวนลูปแสดงผลหรือไม่
                                    for parent_call in ast.walk(node):
                                        if isinstance(parent_call, ast.Call) and isinstance(parent_call.func, ast.Attribute) and parent_call.func.attr == "append":
                                            if isinstance(parent_call.func.value, ast.Subscript) and isinstance(parent_call.func.value.value, ast.Name):
                                                if parent_call.func.value.value.id in rendered_identifiers:
                                                    sink_vars.add(elt.id)

                    for v in sink_vars:
                        if v in arg_names:
                            func_sinks.setdefault(node.name, set()).add(arg_names.index(v))

    return screen_sinks, func_sinks


def _split_top_level_args(args_str: str) -> List[Tuple[int, int, str]]:
    """แยกอาร์กิวเมนต์ระดับบนสุดในวงเล็บ (...) พร้อมตำแหน่ง (start, end, text)"""
    args: List[Tuple[int, int, str]] = []
    cur_start = 0
    depth = 0
    in_q: Optional[str] = None
    esc = False
    for i, ch in enumerate(args_str):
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
        elif ch in ("(", "[", "{"):
            depth += 1
        elif ch in (")", "]", "}"):
            depth = max(0, depth - 1)
        elif ch == "," and depth == 0:
            args.append((cur_start, i, args_str[cur_start:i]))
            cur_start = i + 1
    if cur_start < len(args_str):
        args.append((cur_start, len(args_str), args_str[cur_start:]))
    return args


def _find_matching_paren(s: str, open_idx: int) -> int:
    """หาวงเล็บปิด ')' ที่คู่กับ '(' ณ ตำแหน่ง open_idx โดยข้าม # และวงเล็บที่อยู่ภายใน String Literal"""
    depth = 0
    in_q: Optional[str] = None
    esc = False
    for i in range(open_idx, len(s)):
        ch = s[i]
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
        elif ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
            if depth == 0:
                return i
    return -1


def audit_and_wrap_renpy_scripts(
    game_dir: str,
    out_dir: Optional[str] = None,
    wrap: bool = True,
) -> Dict[str, Any]:
    """
    สแกนไฟล์ .rpy ทั้งเกมแบบ 2-Pass Display-Sink Data-Flow Tracing:
    ครอบ `_("...")` ให้ข้อความที่ไหลเข้า Display Sink จริงทุกจุด (ไม่มีการเดาแบบ "จุดต้องสงสัย")
    """
    if not game_dir or not os.path.isdir(game_dir):
        raise FileNotFoundError(f"ไม่พบ renpy_game_dir: {game_dir}")

    rpy_files = _collect_rpy_files(game_dir)
    screen_sinks, func_sinks = _discover_display_sinks(rpy_files)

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
    re_screen_call_head = re.compile(r'^\s*(?:show|call)\s+screen\s+([A-Za-z_][A-Za-z0-9_]*)\s*\(')
    re_str_lit = re.compile(r'^\s*(?:"((?:[^"\\]|\\.)+)"|\'((?:[^\'\\]|\\.)+)\')\s*$')

    # สร้าง pattern จับเฉพาะชื่อฟังก์ชัน/คลาส + '(' แล้วใช้ _find_matching_paren หา ')' ที่แท้จริง
    sink_names = sorted(func_sinks.keys(), key=len, reverse=True)
    re_func_head = re.compile(
        r'\b(' + '|'.join(re.escape(n) for n in sink_names) + r')\s*\('
    ) if sink_names else None

    for fp, rel_p, content in rpy_files:
        lines = content.splitlines(keepends=True)
        changed = False
        new_lines: List[str] = []

        for ln_no, line in enumerate(lines, start=1):
            stripped = line.lstrip()
            if stripped.startswith("#"):
                new_lines.append(line)
                continue

            cur = line

            def _apply_ui_re(pat: re.Pattern, category: str, tail_idx: int) -> None:
                nonlocal cur, changed
                def _sub(m: re.Match) -> str:
                    nonlocal changed
                    q = '"' if m.group(2) is not None else "'"
                    val = m.group(2) if m.group(2) is not None else (m.group(3) or "")
                    if not is_displayable_english_text(val):
                        return m.group(0)
                    wrapped_items.append({"file": rel_p, "line": str(ln_no), "category": category, "text": val})
                    if not wrap:
                        return m.group(0)
                    changed = True
                    return f"{m.group(1)}_({q}{val}{q}){m.group(tail_idx)}"
                cur = pat.sub(_sub, cur)

            _apply_ui_re(re_btn, "textbutton", 4)
            _apply_ui_re(re_ui_kw, "ui_keyword", 4)

            # ครอบอาร์กิวเมนต์ของ show/call screen ที่ไหลเข้า Display Sink
            def _wrap_call_args(args_str: str, target_indices: Set[int], category: str) -> str:
                nonlocal changed
                parsed_args = _split_top_level_args(args_str)
                if not parsed_args:
                    return args_str
                out_parts: List[str] = []
                last_pos = 0
                for idx_a, (st, ed, raw_arg) in enumerate(parsed_args):
                    out_parts.append(args_str[last_pos:st])
                    sm = re_str_lit.match(raw_arg)
                    if idx_a in target_indices and sm and not raw_arg.lstrip().startswith("_("):
                        q = '"' if sm.group(1) is not None else "'"
                        val = sm.group(1) if sm.group(1) is not None else (sm.group(2) or "")
                        if is_displayable_english_text(val):
                            wrapped_items.append({"file": rel_p, "line": str(ln_no), "category": category, "text": val})
                            if wrap:
                                lead_ws = raw_arg[:len(raw_arg) - len(raw_arg.lstrip())]
                                trail_ws = raw_arg[len(raw_arg.rstrip()):]
                                raw_arg = f"{lead_ws}_({q}{val}{q}){trail_ws}"
                                changed = True
                    out_parts.append(raw_arg)
                    last_pos = ed
                out_parts.append(args_str[last_pos:])
                return "".join(out_parts)

            sm_scr = re_screen_call_head.match(cur)
            if sm_scr and sm_scr.group(1) in screen_sinks:
                scr_name = sm_scr.group(1)
                open_p = sm_scr.end() - 1
                close_p = _find_matching_paren(cur, open_p)
                if close_p > open_p:
                    orig_args = cur[open_p + 1:close_p]
                    new_args = _wrap_call_args(orig_args, screen_sinks[scr_name], f"screen:{scr_name}")
                    if new_args != orig_args:
                        cur = cur[:open_p + 1] + new_args + cur[close_p:]

            if re_func_head:
                search_pos = 0
                while True:
                    fm = re_func_head.search(cur, search_pos)
                    if not fm:
                        break
                    fname = fm.group(1)
                    open_p = fm.end() - 1
                    close_p = _find_matching_paren(cur, open_p)
                    if close_p <= open_p:
                        search_pos = fm.end()
                        continue
                    orig_args = cur[open_p + 1:close_p]
                    new_args = _wrap_call_args(orig_args, func_sinks.get(fname, set()), f"call:{fname}")
                    if new_args != orig_args:
                        cur = cur[:open_p + 1] + new_args + cur[close_p:]
                        search_pos = open_p + 1 + len(new_args) + 1
                    else:
                        search_pos = close_p + 1

            new_lines.append(cur)

        if changed and wrap:
            if out_dir:
                bak_dir = os.path.join(out_dir, "backups", "scripts")
                os.makedirs(bak_dir, exist_ok=True)
                bak_p = os.path.join(bak_dir, rel_p.replace("/", "__"))
                if not os.path.exists(bak_p):
                    shutil.copy2(fp, bak_p)
            tmp_fp = fp + ".tmp"
            with open(tmp_fp, "w", encoding="utf-8", newline="") as f:
                f.writelines(new_lines)
            os.replace(tmp_fp, fp)
            files_modified += 1

    report_path = ""
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)
        report_path = os.path.join(out_dir, "renpy_display_audit.md")
        md_lines = [
            "# 🔍 Ren'Py Display-Sink Data-Flow Report",
            "",
            f"- **Display Sinks ที่ตรวจพบจากโค้ดเกม:** Screens={len(screen_sinks)}, Functions/Classes={len(func_sinks)}",
            f"- **จุดที่ครอบ `_(\"...\")` แล้ว:** {len(wrapped_items):,} จุด (ใน {files_modified:,} ไฟล์)",
            "",
            "## 🎯 Confirmed Display Sinks",
            "",
        ]
        for s_name, idxs in sorted(screen_sinks.items()):
            md_lines.append(f"- `screen {s_name}` -> args `{sorted(idxs)}`")
        for f_name, idxs in sorted(func_sinks.items()):
            md_lines.append(f"- `func/class {f_name}` -> args `{sorted(idxs)}`")
        md_lines.extend(["", "## ✅ รายการที่ครอบ `_(\"...\")` เรียบร้อยแล้ว", ""])
        for it in wrapped_items[:250]:
            md_lines.append(f"- `{it['file']}:{it['line']}` [{it['category']}]: `{it['text']}`")
        if len(wrapped_items) > 250:
            md_lines.append(f"- ... และอีก {len(wrapped_items) - 250:,} รายการ")

        with open(report_path, "w", encoding="utf-8") as rf:
            rf.write("\n".join(md_lines))

    print(
        f"🛡️ [Ren'Py Display-Sink Tracer] พบ Sinks (Screens={len(screen_sinks)}, Funcs={len(func_sinks)}) "
        f"| ครอบ _(\"...\") {len(wrapped_items):,} จุด ใน {files_modified:,} ไฟล์"
    )
    if report_path:
        print(f"📄 รายงานฉบับเต็ม: {report_path}")

    return {
        "wrapped": len(wrapped_items),
        "files_modified": files_modified,
        "screen_sinks": len(screen_sinks),
        "func_sinks": len(func_sinks),
        "report_path": report_path,
    }
