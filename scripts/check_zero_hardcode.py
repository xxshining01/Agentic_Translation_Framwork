#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ATF Mechanical Zero-Hardcode Gate & Static Auditor
==================================================
ตรวจสอบอัตโนมัติว่าโค้ดใน `src/atf/` ไม่มีการ Hardcode ชื่อตัวละคร, ชื่อเกม, ชื่อฟังก์ชันเฉพาะเกม,
ชื่อตัวแปร/คอนเทนเนอร์เฉพาะเกม, ชื่อ Screen เฉพาะเกม, หรือพาธไฟล์เฉพาะเครื่อง

รองรับ 2 โหมดการทำงาน:
  1. Antigravity PreToolUse Hook (`--hook`):
     รับ JSON payload ทาง stdin ก่อน `edit_file` / `write_file` ลงใน `src/atf/`
     หากตรวจพบ Hardcode จะคืน `{"decision": "deny", "reason": "..."}` บล็อกการแก้ไขทันที
  2. Standalone CLI Auditor (สำหรับผู้ใช้สั่งตรวจเอง):
     - `python scripts/check_zero_hardcode.py`          (สแกนทั้ง `src/atf/`)
     - `python scripts/check_zero_hardcode.py --diff`   (สแกนเฉพาะบรรทัดที่แก้ใน `git diff`)
     - `python scripts/check_zero_hardcode.py --file <path>`
"""

import argparse
import ast
import json
import os
import re
import subprocess
import sys
from typing import Dict, List, Set, Tuple

if sys.stdout and hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

WORKSPACE_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
MANIFEST_PATH = os.path.join(WORKSPACE_ROOT, "data", "project_manifest.json")

# ชื่อ Screen มาตรฐานของ Ren'Py SDK (ไม่ใช่ Screen เฉพาะเกม)
STANDARD_RENPY_SCREENS: Set[str] = {
    "say", "input", "choice", "quick_menu", "navigation", "main_menu",
    "game_menu", "about", "save", "load", "file_slots", "preferences",
    "history", "help", "keyboard_help", "mouse_help", "gamepad_help",
    "confirm", "skip_indicator", "notify", "nvl", "nvl_dialogue",
    "bubble", "text", "tooltip", "viewport",
}

# คำภาษาอังกฤษสามัญ/คำศัพท์เทคนิคที่อาจซ้ำกับชื่อในเกม แต่ใช้ได้ใน Framework สากล
GENERIC_SAFE_WORDS: Set[str] = {
    "system", "narrator", "player", "protagonist", "unknown", "group", "self",
    "none", "default", "boss", "hero", "heroine", "friend", "mother", "father",
    "sister", "brother", "teacher", "student", "doctor", "nurse", "police",
    "guard", "shop", "bar", "park", "gym", "home", "room", "house", "school",
    "office", "city", "town", "street", "train", "station", "hotel", "beach",
    "name", "title", "text", "label", "role", "hint", "note", "bio", "caption",
    "images", "audio", "music", "sound", "voice", "fonts", "gui", "game",
    "chapters", "chapter", "contacts", "routes", "settings", "gallery",
    "messages", "message", "comments", "comment", "posts", "post", "threads",
    "beats", "events", "event", "choices", "choice", "options", "option",
    "state", "flags", "flag", "config", "store", "persistent", "screen",
    "update", "reset", "load", "save", "start", "init", "main", "open", "close",
    "show", "hide", "play", "stop", "back", "next", "prev", "done", "cancel",
    "continue", "skip", "auto", "menu", "history", "help", "about", "quit",
    "yes", "no", "ok", "true", "false", "null", "str", "int", "list", "dict",
    "set", "get", "pop", "add", "remove", "clear", "copy", "merge", "split",
    "format", "parse", "check", "verify", "audit", "export", "import",
    "you", "me", "him", "her", "them", "they", "she", "he", "we", "us",
}

# ไฟล์เก่าใน src/atf/ ที่มีการอ้างอิงตัวอย่างเดิม (ไม่ใช้กับไฟล์ที่กำลังถูกแก้ใน --hook)
ALLOWED_ABS_PATH_PREFIXES = (
    r"c:\windows\fonts",
    r"c:/windows/fonts",
)


def _load_manifest() -> Dict:
    if os.path.exists(MANIFEST_PATH):
        try:
            with open(MANIFEST_PATH, "r", encoding="utf-8-sig") as f:
                return json.load(f) or {}
        except Exception:
            pass
    return {}


def harvest_active_game_fingerprint(manifest: Dict) -> Dict[str, Set[str]]:
    """
    สกัดลายนิ้วมือของเกมเป้าหมายปัจจุบันอัตโนมัติจากดิสก์ (Zero Hardcode):
      - game_names:      ชื่อโฟลเดอร์เกม / ชื่อเกม
      - glossary_names:  ชื่อตัวละคร สถานที่ ไอเทม (EN & TH) จาก tlas_glossary.json
      - game_funcs:      ชื่อฟังก์ชัน `def <name>(` เฉพาะเกมใน game/*.rpy, game/*.py
      - game_consts:     ชื่อตัวแปร/คอนเทนเนอร์ `ALL_CAPS` เฉพาะเกมใน game/*.rpy
      - game_screens:    ชื่อ `screen <name>(` เฉพาะเกมใน game/*.rpy
    """
    fp: Dict[str, Set[str]] = {
        "game_names": set(),
        "glossary_names": set(),
        "game_funcs": set(),
        "game_consts": set(),
        "game_screens": set(),
    }

    # 1. ชื่อโฟลเดอร์เกม
    game_dir_root = manifest.get("game_directory") or ""
    if game_dir_root:
        base = os.path.basename(os.path.normpath(game_dir_root))
        if len(base) >= 4:
            fp["game_names"].add(base)
            # ดึงชื่อเกมหลักก่อนเวอร์ชัน เช่น "Fineville-1.7-win" -> "Fineville"
            head = re.split(r"[-_\s]+\d", base, maxsplit=1)[0].strip()
            if len(head) >= 4 and head.lower() not in GENERIC_SAFE_WORDS:
                fp["game_names"].add(head)

    # 2. ชื่อเอนทิตีทั้งหมดจาก tlas_glossary.json (EN & TH)
    try:
        from pythainlp.corpus import thai_words
        thai_dict = thai_words()
    except ImportError:  # ไม่มี pythainlp: ตรวจแบบเดิม (เข้มกว่า)
        thai_dict = frozenset()
    glossary_path = manifest.get("output_glossary_json") or ""
    if glossary_path and os.path.exists(glossary_path):
        try:
            with open(glossary_path, "r", encoding="utf-8-sig") as f:
                gdoc = json.load(f) or {}
            for sec in ("Characters", "Places", "Items", "Terms"):
                sec_map = gdoc.get(sec)
                if not isinstance(sec_map, dict):
                    continue
                for en_name, info in sec_map.items():
                    en_clean = (en_name or "").strip()
                    if len(en_clean) >= 3 and en_clean.lower() not in GENERIC_SAFE_WORDS:
                        # ชื่อที่มีตัวอักษรพิมพ์ใหญ่หรือภาษาอื่น (ไม่เอาคำสั้น/รหัสทั่วไป)
                        if re.search(r"[A-Z\u0E00-\u0E7F\u3040-\u30FF\u4E00-\u9FFF]", en_clean):
                            fp["glossary_names"].add(en_clean)
                    if isinstance(info, dict):
                        th_clean = str(info.get("th") or "").strip()
                        # ชื่อไทย >= 3 อักขระ (รวมคำนามเฉพาะที่ขึ้นต้นด้วย คุณ... ให้สกัดส่วนชื่อหลัง 'คุณ' ด้วย)
                        # คำไทยทั่วไปที่อยู่ในพจนานุกรม (ลุง, ผู้ชาย, บาร์) ไม่ใช่ชื่อเฉพาะของเกม: ไม่นับ
                        if len(th_clean) >= 3 and re.search(r"[\u0E00-\u0E7F]", th_clean) and th_clean not in thai_dict:
                            fp["glossary_names"].add(th_clean)
                            if th_clean.startswith("คุณ") and len(th_clean) >= 6:
                                fp["glossary_names"].add(th_clean[3:])
        except Exception:
            pass

    # 3. สกัดชื่อฟังก์ชัน, ตัวแปร ALL_CAPS, และ Screen จากสคริปต์ของเกมเป้าหมาย
    data_dir = manifest.get("renpy_game_dir") or manifest.get("game_data_directory") or ""
    if data_dir and os.path.isdir(data_dir):
        skip_dirs = {"tl", "cache", "__pycache__", "saves", "lib", "renpy", "renpy_common"}
        re_def = re.compile(r"^\s+def\s+([A-Za-z_][A-Za-z0-9_]{3,})\s*\(", re.MULTILINE)
        re_const = re.compile(r"^\s+([A-Z][A-Z0-9_]{4,})\s*=", re.MULTILINE)
        re_scr = re.compile(r"^\s*screen\s+([A-Za-z_][A-Za-z0-9_]{3,})\s*(?:\([^)]*\))?\s*:", re.MULTILINE)

        for root, dirs, files in os.walk(data_dir):
            dirs[:] = [d for d in dirs if d.lower() not in skip_dirs]
            for fn in files:
                low = fn.lower()
                if not low.endswith((".rpy", ".py")) or low.startswith(("atf_", "actioneditor")):
                    continue
                fpath = os.path.join(root, fn)
                try:
                    with open(fpath, "r", encoding="utf-8", errors="ignore") as f:
                        txt = f.read()
                except OSError:
                    continue
                for m in re_def.finditer(txt):
                    fn_name = m.group(1)
                    if not fn_name.startswith("__") and fn_name.lower() not in GENERIC_SAFE_WORDS:
                        # เน้นชื่อฟังก์ชันที่มี prefix เฉพาะเกม (เช่น มี _ หรือยาว >= 6)
                        if "_" in fn_name or len(fn_name) >= 7:
                            fp["game_funcs"].add(fn_name)
                for m in re_const.finditer(txt):
                    c_name = m.group(1)
                    if c_name.lower() not in GENERIC_SAFE_WORDS and "_" in c_name:
                        fp["game_consts"].add(c_name)
                for m in re_scr.finditer(txt):
                    s_name = m.group(1)
                    if s_name.lower() not in STANDARD_RENPY_SCREENS and s_name.lower() not in GENERIC_SAFE_WORDS:
                        if "_" in s_name or len(s_name) >= 7:
                            fp["game_screens"].add(s_name)

    return fp


def _extract_executable_code_and_strings(source: str) -> List[Tuple[int, str, str]]:
    """
    แยกเฉพาะโค้ดและ String Literal ที่รันจริง (ข้ามคอมเมนต์ # และ Docstring)
    คืนค่า [(line_no, kind, text), ...]
    """
    results: List[Tuple[int, str, str]] = []
    try:
        tree = ast.parse(source)
        docstring_nodes: Set[int] = set()
        for node in ast.walk(tree):
            if isinstance(node, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                if (
                    node.body
                    and isinstance(node.body[0], ast.Expr)
                    and isinstance(node.body[0].value, ast.Constant)
                    and isinstance(node.body[0].value.value, str)
                ):
                    docstring_nodes.add(id(node.body[0].value))

        for node in ast.walk(tree):
            if isinstance(node, ast.Constant) and isinstance(node.value, str):
                if id(node) not in docstring_nodes:
                    results.append((getattr(node, "lineno", 1), "STR_LITERAL", node.value))
            elif isinstance(node, ast.Name):
                results.append((getattr(node, "lineno", 1), "IDENT", node.id))
            elif isinstance(node, ast.Attribute):
                results.append((getattr(node, "lineno", 1), "ATTR", node.attr))
        return results
    except SyntaxError:
        # กรณีเป็น Snippet บางส่วนจาก edit_file ที่ไม่ใช่ทั้งไฟล์ Python
        for idx, line in enumerate(source.splitlines(), start=1):
            stripped = line.strip()
            if not stripped or stripped.startswith("#"):
                continue
            code_part = re.sub(r"#.*$", "", line)
            results.append((idx, "SNIPPET_LINE", code_part))
        return results


def scan_code_for_hardcodes(
    source: str,
    rel_path: str,
    fingerprint: Dict[str, Set[str]],
) -> List[Dict[str, str]]:
    """สแกนโค้ดหรือ Snippet เพื่อหาการ Hardcode ค่าเฉพาะเกม"""
    violations: List[Dict[str, str]] = []
    seen: Set[Tuple[int, str, str]] = set()
    items = _extract_executable_code_and_strings(source)

    abs_path_re = re.compile(r"(?<![A-Za-z0-9_])[A-Za-z]:(?:\\(?![sSdDwWbBnrt0-9()\[\]])|/[^/\s\"'])[^\s\"']{3,}")

    # สร้าง Lookup เร็ว
    categories = [
        ("GAME_NAME", fingerprint.get("game_names", set())),
        ("GLOSSARY_ENTITY", fingerprint.get("glossary_names", set())),
        ("GAME_FUNC", fingerprint.get("game_funcs", set())),
        ("GAME_CONST", fingerprint.get("game_consts", set())),
        ("GAME_SCREEN", fingerprint.get("game_screens", set())),
    ]

    for line_no, kind, val in items:
        if not val:
            continue

        # 1. ตรวจ Absolute Path เฉพาะเครื่องใน String Literal
        if kind in ("STR_LITERAL", "SNIPPET_LINE"):
            for pm in abs_path_re.finditer(val):
                p_low = pm.group(0).lower()
                if any(p_low.startswith(ap) for ap in ALLOWED_ABS_PATH_PREFIXES):
                    continue
                if "file:///" in val.lower():
                    continue
                key = (line_no, "ABS_PATH", pm.group(0))
                if key not in seen:
                    seen.add(key)
                    violations.append({
                        "file": rel_path,
                        "line": str(line_no),
                        "category": "ABS_PATH",
                        "token": pm.group(0),
                        "detail": f"พบพาธเฉพาะเครื่อง '{pm.group(0)}' ในโค้ด {kind}",
                    })

        # 2. ตรวจชื่อเฉพาะจากลายนิ้วมือเกมปัจจุบัน
        for cat, tokens in categories:
            for tok in tokens:
                if tok not in val:
                    continue
                # เช็กขอบเขตคำสำหรับภาษาอังกฤษ/รหัส เพื่อไม่ให้ชนคำย่อย (เช่น "Mia" ใน "familiar")
                if re.search(r"[\u0E00-\u0E7F]", tok):
                    matched = tok in val
                else:
                    matched = bool(re.search(rf"(?<![A-Za-z0-9_]){re.escape(tok)}(?![A-Za-z0-9_])", val))
                if matched:
                    key = (line_no, cat, tok)
                    if key not in seen:
                        seen.add(key)
                        violations.append({
                            "file": rel_path,
                            "line": str(line_no),
                            "category": cat,
                            "token": tok,
                            "detail": f"พบค่าเฉพาะเกม [{cat}] '{tok}' ภายใน {kind}",
                        })

    return violations


def _is_src_atf_python(path_str: str) -> bool:
    if not path_str:
        return False
    norm = os.path.abspath(path_str).replace("\\", "/").lower()
    root_norm = WORKSPACE_ROOT.replace("\\", "/").lower()
    if not norm.startswith(root_norm + "/src/atf/"):
        return False
    return norm.endswith(".py")


def run_hook_mode() -> None:
    """โหมด Antigravity PreToolUse Hook: บล็อก edit_file/write_file ทันทีเมื่อพบ Hardcode ใน src/atf/"""
    try:
        raw_in = sys.stdin.read()
        payload = json.loads(raw_in) if raw_in.strip() else {}
    except Exception:
        print(json.dumps({"decision": "allow"}))
        return

    tool_call = payload.get("toolCall") or {}
    t_name = str(tool_call.get("name") or "").lower()
    t_args = tool_call.get("args") or {}

    if t_name not in ("edit_file", "write_file"):
        print(json.dumps({"decision": "allow"}))
        return

    target_path = str(t_args.get("Path") or t_args.get("path") or "")
    if not _is_src_atf_python(target_path):
        print(json.dumps({"decision": "allow"}))
        return

    manifest = _load_manifest()
    fingerprint = harvest_active_game_fingerprint(manifest)
    rel_p = os.path.relpath(os.path.abspath(target_path), WORKSPACE_ROOT).replace("\\", "/")

    snippets: List[str] = []
    if t_name == "write_file":
        snippets.append(str(t_args.get("Content") or ""))
    elif t_name == "edit_file":
        if "Replacement" in t_args and t_args["Replacement"] is not None:
            snippets.append(str(t_args["Replacement"]))
        for ed in t_args.get("Edits") or []:
            if isinstance(ed, dict) and ed.get("Replacement") is not None:
                snippets.append(str(ed["Replacement"]))

    all_violations: List[Dict[str, str]] = []
    for sn in snippets:
        if sn.strip():
            all_violations.extend(scan_code_for_hardcodes(sn, rel_p, fingerprint))

    if all_violations:
        lines = [
            f"🚫 [ZERO-HARDCODE GATE BLOCKED] ไม่อนุญาตให้เขียนค่าเฉพาะเกมลงใน {rel_p}:",
        ]
        for v in all_violations[:10]:
            lines.append(f"  - [{v['category']}] '{v['token']}' (snippet line {v['line']}): {v['detail']}")
        lines.append("กรุณาเปลี่ยนเป็นอัลกอริทึมสากลที่ขับเคลื่อนจากโครงสร้างข้อมูล/Manifest/Glossary แทน")
        print(json.dumps({"decision": "deny", "reason": "\n".join(lines)}, ensure_ascii=False))
        return

    print(json.dumps({"decision": "allow"}))


def run_cli_mode(args: argparse.Namespace) -> int:
    manifest = _load_manifest()
    fingerprint = harvest_active_game_fingerprint(manifest)

    print("=" * 78)
    print("🛡️  ATF ZERO-HARDCODE STATIC AUDITOR (Dynamic Active-Game Fingerprint)")
    print("=" * 78)
    print(
        f"📌 Active Game Fingerprint: "
        f"GameNames={len(fingerprint['game_names'])} | "
        f"Glossary={len(fingerprint['glossary_names'])} | "
        f"Funcs={len(fingerprint['game_funcs'])} | "
        f"Consts={len(fingerprint['game_consts'])} | "
        f"Screens={len(fingerprint['game_screens'])}"
    )

    target_files: List[str] = []
    if args.file:
        target_files = [os.path.abspath(args.file)]
    elif args.diff:
        try:
            out = subprocess.check_output(
                ["git", "diff", "--name-only", "HEAD"],
                cwd=WORKSPACE_ROOT,
                text=True,
                stderr=subprocess.DEVNULL,
            )
            for ln in out.splitlines():
                full = os.path.join(WORKSPACE_ROOT, ln.strip())
                if _is_src_atf_python(full) and os.path.exists(full):
                    target_files.append(full)
        except Exception:
            print("⚠️ ไม่สามารถรัน git diff ได้ — สลับไปสแกนทั้ง src/atf/")
    if not target_files and not args.file:
        src_atf = os.path.join(WORKSPACE_ROOT, "src", "atf")
        for root, _, files in os.walk(src_atf):
            for fn in sorted(files):
                if fn.endswith(".py"):
                    target_files.append(os.path.join(root, fn))

    all_violations: List[Dict[str, str]] = []
    for fpath in target_files:
        rel_p = os.path.relpath(fpath, WORKSPACE_ROOT).replace("\\", "/")
        try:
            with open(fpath, "r", encoding="utf-8", errors="ignore") as f:
                src = f.read()
        except OSError:
            continue
        all_violations.extend(scan_code_for_hardcodes(src, rel_p, fingerprint))

    print(f"📂 Scanned Files: {len(target_files)} | Violations Found: {len(all_violations)}")
    print("-" * 78)
    if not all_violations:
        print("✅ PASS: 0 Game-Specific Hardcodes Detected in Scanned Files!")
        return 0

    for v in all_violations:
        print(f"❌ {v['file']}:{v['line']} [{v['category']}] '{v['token']}' -> {v['detail']}")
    print("-" * 78)
    print(f"🚫 FAIL: พบจุดต้องสงสัย Hardcode ทั้งหมด {len(all_violations)} จุด กรุณาตรวจสอบและแก้ไข!")
    return 1


def main() -> None:
    parser = argparse.ArgumentParser(description="ATF Zero-Hardcode Gate & Static Auditor")
    parser.add_argument("--hook", action="store_true", help="Run as Antigravity PreToolUse Hook (JSON stdin/stdout)")
    parser.add_argument("--diff", action="store_true", help="Audit only git-modified files under src/atf/")
    parser.add_argument("--file", type=str, default="", help="Audit a specific Python file")
    args = parser.parse_args()

    if args.hook:
        run_hook_mode()
        sys.exit(0)

    sys.exit(run_cli_mode(args))


if __name__ == "__main__":
    main()
