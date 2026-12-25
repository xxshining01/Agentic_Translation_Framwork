#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Universal Ren'Py Pre-Localization Engine (ATF Ren'Py Prep v1.0)
===============================================================
เครื่องมือเตรียมความพร้อมเกม Ren'Py ก่อนสั่ง Generate Translations ด้วย Ren'Py SDK:
1. LanguageSwitcherInjector: แทรกปุ่มเปลี่ยนภาษา (Original / Thai) ลงใน screen preferences()
2. RenpySmartWrapper:
   - Tier 1 (Auto-Wrap ปลอดภัย 100%): ครอบ _() ให้ Character(), Screen UI (text/textbutton/label/tooltip),
     และ Engine UI Calls (renpy.input, renpy.notify, Confirm) ที่ยังไม่ถูกครอบ
   - Tier 2 (Candidate Review): สกัดสตริงต้องสงสัยในบล็อก Python (เช่น Item("...", ...))
     ออกเป็นรายงาน CSV ให้ผู้ใช้ตรวจสอบก่อน ไม่ครอบทับโค้ดเกมโดยพลการ
3. Atomic Backup & Dry-Run: สำรองไฟล์ต้นฉบับก่อนแก้ไขทุกครั้ง และรองรับโหมด Dry-Run Preview
"""

import os
import re
import csv
import shutil
import datetime
from dataclasses import dataclass, field
from typing import List, Dict, Tuple, Optional, Set


@dataclass
class WrapChange:
    rel_path: str
    line_no: int
    tier: str          # "Tier1_Auto" or "Tier2_Candidate"
    category: str      # e.g. "Character", "ScreenUI", "EngineCall", "PythonCandidate"
    original_str: str
    line_before: str
    line_after: str


@dataclass
class PrepSummary:
    game_dir: str
    files_scanned: int = 0
    files_modified: int = 0
    tier1_changes: List[WrapChange] = field(default_factory=list)
    tier2_candidates: List[WrapChange] = field(default_factory=list)
    lang_menu_status: str = "Skipped"
    backup_dir: str = ""


def find_renpy_game_dir(target_dir: str) -> Optional[str]:
    """ค้นหาโฟลเดอร์ game/ ของเกม Ren'Py จากพาธที่ผู้ใช้ระบุ"""
    if not target_dir:
        return None
    cleaned = os.path.abspath(target_dir.strip().strip('"').strip("'"))
    if not os.path.exists(cleaned):
        return None

    # กรณีชี้มาที่โฟลเดอร์ game/ โดยตรง
    if os.path.basename(cleaned).lower() == "game" and os.path.isdir(cleaned):
        return cleaned

    # กรณีชี้มาที่โฟลเดอร์รากของเกมที่มีโฟลเดอร์ game/ อยู่ข้างใน
    candidate = os.path.join(cleaned, "game")
    if os.path.isdir(candidate):
        return candidate

    # กรณีโฟลเดอร์เกมซ้อนอยู่ 1 ชั้น (เช่น Example Ren'Py Game/<GameName>/game)
    for entry in os.listdir(cleaned):
        sub = os.path.join(cleaned, entry, "game")
        if os.path.isdir(sub):
            return sub

    return None


class RenpySafetyFilter:
    """
    ตัวกรองความปลอดภัยระดับสากล (Universal Non-Displayable Guard):
    แยกข้อความที่ผู้เล่นมองเห็นจริงออกจากโค้ด สไตล์ พาธไฟล์ และตัวแปรเกม
    """
    ASSET_EXT_RE = re.compile(
        r"\.(?:png|jpg|jpeg|webp|gif|bmp|ico|svg|ogg|mp3|wav|opus|flac|"
        r"ttf|otf|woff2?|rpy|rpyc|rpa|rpym|rpymc|rpyb|json|txt|md|css|html|webm|ogv|mp4)$",
        re.IGNORECASE,
    )
    HEX_COLOR_RE = re.compile(r"^#[0-9a-fA-F]{3,8}$")
    PURE_NUMERIC_OR_SYMBOL_RE = re.compile(r"^[\d\s\-_.,:;!?@#$%^&*()+=<>/\\|\[\]{}~`'\"*]+$")
    # ลบ Ren'Py tags ({color=#fff}, {/color}, {b}) และ interpolations ([var], %(var)s) เพื่อเช็กว่ามีข้อความมนุษย์เหลือหรือไม่
    RENPY_TAG_RE = re.compile(r"\{[^}]*\}|\[[^\]]*\]|%\([^)]+\)[a-zA-Z]")
    NATURAL_LETTER_RE = re.compile(
        r"[a-zA-Z\u00C0-\u024F\u0400-\u04FF\u0E00-\u0E7F\u3040-\u309F\u30A0-\u30FF\u4E00-\u9FFF\uAC00-\uD7AF]"
    )

    NON_DISPLAYABLE_TOKENS: Set[str] = {
        "true", "false", "none", "null", "auto", "default", "left", "right", "center",
        "top", "bottom", "horizontal", "vertical", "viewport", "gui", "radio", "check",
        "slider", "navigation", "quick", "say", "choice", "confirm", "notify", "history",
        "help", "about", "preferences", "main_menu", "game_menu", "save", "load", "skip",
        "pc", "web", "mobile", "touch", "small", "medium", "large", "window", "fullscreen",
        "music", "sound", "voice", "sfx", "audio", "master", "bg", "cg",
    }

    @classmethod
    def is_safe_displayable_text(cls, raw_text: str, allow_single_word: bool = True) -> bool:
        """ตรวจสอบว่าสตริงนี้เป็นข้อความที่ผู้เล่นมองเห็นและปลอดภัยต่อการครอบ _() หรือไม่"""
        val = raw_text.strip()
        if not val:
            return False

        # ห้ามครอบ asset path / filename / URL / hex color
        if cls.ASSET_EXT_RE.search(val):
            return False
        if cls.HEX_COLOR_RE.match(val):
            return False
        if val.startswith(("http://", "https://", "gui/", "images/", "audio/", "fonts/", "voice/")):
            return False
        if "/" in val and " " not in val:
            return False
        if "\\" in val and not any(esc in val for esc in ("\\n", "\\\"", "\\'", "\\t")):
            return False

        # ลบแท็กควบคุม, ตัวแปร, และ escape sequences (\n, \t, \r, \", \') ออกก่อนตรวจอักขระภาษามนุษย์
        stripped_tags = cls.RENPY_TAG_RE.sub("", val)
        stripped_tags = re.sub(r"\\[ntr\"'\\]", "", stripped_tags).strip()
        if not stripped_tags:
            return False
        if cls.PURE_NUMERIC_OR_SYMBOL_RE.match(stripped_tags):
            return False
        if not cls.NATURAL_LETTER_RE.search(stripped_tags):
            return False

        # กรองคำเทคนิคตัวพิมพ์เล็ก/snake_case ที่มักเป็นชื่อ style, action, variable
        # A direct screen/engine sink is already strong evidence that the value is visible.
        # Keep the reserved-token filter only for Tier 2 Python-call candidates, where the
        # string's display role is inferred rather than explicit.
        if not allow_single_word and stripped_tags.lower() in cls.NON_DISPLAYABLE_TOKENS and stripped_tags.islower():
            return False
        if "_" in stripped_tags and " " not in stripped_tags:
            return False

        if not allow_single_word:
            # สำหรับ Tier 2 Python candidates: ต้องมีช่องว่าง (เป็นวลี/ชื่อหลายคำ) หรือเป็นอักษร CJK/ไทย
            has_cjk_or_th = bool(re.search(r"[\u0E00-\u0E7F\u3040-\u309F\u30A0-\u30FF\u4E00-\u9FFF]", stripped_tags))
            if " " not in stripped_tags and not has_cjk_or_th:
                return False

        return True


class RenpySmartWrapper:
    """
    ตัววิเคราะห์และครอบ _() แบบแบ่ง 2 ระดับ (Tier 1 Auto-Wrap + Tier 2 Candidate Review)
    """
    SKIP_DIRS: Set[str] = {"tl", "cache", "__pycache__"}

    # Tier 1 Pattern 1: Character(name="Tanaka", ...) หรือ Character("Tanaka", ...)
    CHAR_NAMED_RE = re.compile(
        r"""(\bCharacter\s*\([^)]*?\bname\s*=\s*)(?!_\s*\()(["'])((?:\\.|(?!\2).)+)\2"""
    )
    CHAR_POS_RE = re.compile(
        r"""(\bCharacter\s*\(\s*)(?!_\s*\()(["'])((?:\\.|(?!\2).)+)\2"""
    )

    # Tier 1 Pattern 2: Screen UI statements: text "...", textbutton "...", label "...", tooltip "..."
    # ไม่จับ property อย่าง text_font หรือ label start: (ที่ไม่มีเครื่องหมายคำพูด)
    SCREEN_UI_RE = re.compile(
        r"""^(\s*(?:text|textbutton|label|tooltip)\s+)(?!_\s*\()(["'])((?:\\.|(?!\2).)+)\2"""
    )

    # Tier 1 Pattern 3: Engine UI calls: renpy.notify("..."), renpy.input("..."), Confirm("...")
    ENGINE_UI_CALL_RE = re.compile(
        r"""(\b(?:renpy\.notify|renpy\.input|Confirm)\s*\(\s*)(?!_\s*\()(["'])((?:\\.|(?!\2).)+)\2"""
    )

    # Tier 2 Pattern: Custom Python constructor/function calls เช่น Item("Superland Tickets", 200)
    PYTHON_CALL_STR_RE = re.compile(
        r"""\b([A-Za-z_][A-Za-z0-9_\.]*)\s*\(\s*(?!_\s*\()(["'])((?:\\.|(?!\2).)+)\2"""
    )
    TIER2_IGNORED_CALLS: Set[str] = {
        "Character", "DynamicCharacter", "Confirm", "renpy.notify", "renpy.input",
        "Preference", "ShowMenu", "Show", "Hide", "Jump", "Call", "Play", "Stop",
        "Queue", "SetVariable", "SetScreenVariable", "ToggleVariable", "FieldValue",
        "SetField", "ToggleField", "Language", "OpenURL", "Image", "Solid", "Frame",
        "Text", "FontGroup", "Dissolve", "Fade", "ImageDissolve", "AlphaDissolve",
        "renpy.show", "renpy.hide", "renpy.call", "renpy.jump", "renpy.play",
        "renpy.music.play", "renpy.sound.play", "renpy.show_screen", "renpy.hide_screen",
        "renpy.predict_screen", "renpy.get_screen", "renpy.loadable", "renpy.file",
        "renpy.variant", "renpy.has_label", "renpy.image", "renpy.define_screen", "renpy.log",
        "getattr", "setattr", "hasattr", "open", "print", "len", "str", "int", "float",
        "re.compile", "re.match", "re.search", "re.sub", "os.path.join", "os.path.exists",
        "config.keymap", "style", "_", "__",
    }

    @classmethod
    def _split_code_and_comment(cls, line: str) -> Tuple[str, str]:
        """แยกส่วนโค้ดออกจากคอมเมนต์ท้ายบรรทัดโดยไม่ตัด # ที่อยู่ในสตริง (เช่น #ffffff)"""
        in_quote: Optional[str] = None
        escaped = False
        for idx, ch in enumerate(line):
            if escaped:
                escaped = False
                continue
            if ch == "\\":
                escaped = True
                continue
            if in_quote:
                if ch == in_quote:
                    in_quote = None
            else:
                if ch in ("'", '"'):
                    in_quote = ch
                elif ch == "#":
                    return line[:idx], line[idx:]
        return line, ""

    @classmethod
    def process_file(cls, file_path: str, rel_path: str) -> Tuple[str, List[WrapChange], List[WrapChange]]:
        """
        วิเคราะห์ไฟล์ .rpy 1 ไฟล์ คืนค่า (new_content, tier1_changes, tier2_candidates)
        """
        with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
            lines = f.readlines()
        return cls.process_lines(lines, rel_path)

    @classmethod
    def process_lines(cls, lines: List[str], rel_path: str) -> Tuple[str, List[WrapChange], List[WrapChange]]:
        """
        วิเคราะห์รายการบรรทัดของไฟล์ .rpy คืนค่า (new_content, tier1_changes, tier2_candidates)
        """

        new_lines: List[str] = []
        tier1_changes: List[WrapChange] = []
        tier2_candidates: List[WrapChange] = []

        for line_no, raw_line in enumerate(lines, start=1):
            stripped = raw_line.strip()
            if not stripped or stripped.startswith("#"):
                new_lines.append(raw_line)
                continue

            code_part, comment_part = cls._split_code_and_comment(raw_line)
            updated_code = code_part
            matched_tier1 = False

            # --- Tier 1.1: Character(name="...") หรือ Character("...") ---
            def _wrap_char(m: re.Match) -> str:
                nonlocal matched_tier1
                prefix, quote, inner = m.group(1), m.group(2), m.group(3)
                if RenpySafetyFilter.is_safe_displayable_text(inner, allow_single_word=True):
                    matched_tier1 = True
                    return f"{prefix}_({quote}{inner}{quote})"
                return m.group(0)

            cand = cls.CHAR_NAMED_RE.sub(_wrap_char, updated_code)
            if cand != updated_code:
                tier1_changes.append(WrapChange(
                    rel_path=rel_path, line_no=line_no, tier="Tier1_Auto",
                    category="Character", original_str=updated_code.strip(),
                    line_before=raw_line.rstrip("\r\n"), line_after=(cand + comment_part).rstrip("\r\n")
                ))
                updated_code = cand
            else:
                cand_pos = cls.CHAR_POS_RE.sub(_wrap_char, updated_code)
                if cand_pos != updated_code:
                    tier1_changes.append(WrapChange(
                        rel_path=rel_path, line_no=line_no, tier="Tier1_Auto",
                        category="Character", original_str=updated_code.strip(),
                        line_before=raw_line.rstrip("\r\n"), line_after=(cand_pos + comment_part).rstrip("\r\n")
                    ))
                    updated_code = cand_pos

            # --- Tier 1.2: Screen UI (text, textbutton, label, tooltip) ---
            def _wrap_screen_ui(m: re.Match) -> str:
                nonlocal matched_tier1
                prefix, quote, inner = m.group(1), m.group(2), m.group(3)
                if RenpySafetyFilter.is_safe_displayable_text(inner, allow_single_word=True):
                    matched_tier1 = True
                    return f"{prefix}_({quote}{inner}{quote})"
                return m.group(0)

            cand_ui = cls.SCREEN_UI_RE.sub(_wrap_screen_ui, updated_code)
            if cand_ui != updated_code:
                tier1_changes.append(WrapChange(
                    rel_path=rel_path, line_no=line_no, tier="Tier1_Auto",
                    category="ScreenUI", original_str=updated_code.strip(),
                    line_before=raw_line.rstrip("\r\n"), line_after=(cand_ui + comment_part).rstrip("\r\n")
                ))
                updated_code = cand_ui

            # --- Tier 1.3: Engine UI Calls (renpy.notify, renpy.input, Confirm) ---
            def _wrap_engine_call(m: re.Match) -> str:
                nonlocal matched_tier1
                prefix, quote, inner = m.group(1), m.group(2), m.group(3)
                if RenpySafetyFilter.is_safe_displayable_text(inner, allow_single_word=True):
                    matched_tier1 = True
                    return f"{prefix}_({quote}{inner}{quote})"
                return m.group(0)

            cand_eng = cls.ENGINE_UI_CALL_RE.sub(_wrap_engine_call, updated_code)
            if cand_eng != updated_code:
                tier1_changes.append(WrapChange(
                    rel_path=rel_path, line_no=line_no, tier="Tier1_Auto",
                    category="EngineCall", original_str=updated_code.strip(),
                    line_before=raw_line.rstrip("\r\n"), line_after=(cand_eng + comment_part).rstrip("\r\n")
                ))
                updated_code = cand_eng

            # --- Tier 2: Candidate Review (สตริงในฟังก์ชัน/คลาส Python เช่น Item("Superland Tickets", 200)) ---
            if not matched_tier1:
                for m in cls.PYTHON_CALL_STR_RE.finditer(updated_code):
                    fn_name, quote, inner = m.group(1), m.group(2), m.group(3)
                    if fn_name in cls.TIER2_IGNORED_CALLS:
                        continue
                    if RenpySafetyFilter.is_safe_displayable_text(inner, allow_single_word=False):
                        suggested = updated_code[:m.start(2)] + f"_({quote}{inner}{quote})" + updated_code[m.end(3) + 1:]
                        tier2_candidates.append(WrapChange(
                            rel_path=rel_path, line_no=line_no, tier="Tier2_Candidate",
                            category=f"PythonCall:{fn_name}", original_str=inner,
                            line_before=raw_line.rstrip("\r\n"),
                            line_after=(suggested + comment_part).rstrip("\r\n")
                        ))

            new_lines.append(updated_code + comment_part)

        return "".join(new_lines), tier1_changes, tier2_candidates


class LanguageSwitcherInjector:
    """
    แทรกปุ่มสลับภาษา (Language(None) / Language("<lang>")) ลงใน screen preferences()
    อย่างปลอดภัย (Idempotent: ไม่แทรกซ้ำหากมีอยู่แล้ว)
    """
    SCREEN_PREF_RE = re.compile(r"^screen\s+preferences\s*\([^)]*\)\s*:")
    CUSTOM_SETTINGS_RE = re.compile(r"^screen\s+[A-Za-z0-9_]*(?:settings|options)[A-Za-z0-9_]*\s*\([^)]*\)\s*:")

    @classmethod
    def _find_screen_file(cls, game_dir: str, screen_re: re.Pattern) -> Optional[str]:
        screens_rpy = os.path.join(game_dir, "screens.rpy")
        if os.path.exists(screens_rpy):
            with open(screens_rpy, "r", encoding="utf-8", errors="ignore") as f:
                if screen_re.search(f.read()):
                    return screens_rpy

        for root, dirs, files in os.walk(game_dir):
            dirs[:] = [d for d in dirs if d.lower() not in RenpySmartWrapper.SKIP_DIRS]
            for fn in sorted(files):
                if fn.lower().endswith(".rpy"):
                    fp = os.path.join(root, fn)
                    with open(fp, "r", encoding="utf-8", errors="ignore") as f:
                        for line in f:
                            if screen_re.match(line):
                                return fp
        return None

    @classmethod
    def find_preferences_file(cls, game_dir: str) -> Optional[str]:
        return cls._find_screen_file(game_dir, cls.SCREEN_PREF_RE)

    @classmethod
    def _find_custom_settings_insertion(
        cls, lines: List[str], screen_re: re.Pattern
    ) -> Tuple[Optional[int], str]:
        """Fallback สำหรับหน้า Settings แบบ Custom (เช่น screen app_settings()) โดยแทรกใน viewport/frame การ์ดแรก"""
        in_scr = False
        scr_indent = 0
        seen_viewport = False
        first_frame_idx: Optional[int] = None
        first_frame_ind = "            "
        fallback_frame_idx: Optional[int] = None
        fallback_frame_ind = "    "
        for idx, line in enumerate(lines):
            stripped = line.strip()
            if not in_scr:
                if screen_re.match(line):
                    in_scr = True
                    scr_indent = len(line) - len(line.lstrip(" "))
                continue
            if stripped and not stripped.startswith("#"):
                cur_indent = len(line) - len(line.lstrip(" "))
                if cur_indent <= scr_indent:
                    break
                if stripped.startswith("viewport:"):
                    seen_viewport = True
                elif stripped.startswith("frame:"):
                    if seen_viewport and first_frame_idx is None:
                        first_frame_idx = idx
                        first_frame_ind = " " * cur_indent
                        break
                    if fallback_frame_idx is None:
                        fallback_frame_idx = idx
                        fallback_frame_ind = " " * cur_indent
        if first_frame_idx is not None:
            return first_frame_idx, first_frame_ind
        return fallback_frame_idx, fallback_frame_ind

    @classmethod
    def _scan_screen_for_insertion(
        cls, lines: List[str], screen_re: re.Pattern
    ) -> Tuple[Optional[int], Optional[int], Optional[str], List[str], Optional[str]]:
        """สแกนภายใน screen เพื่อหา (insert_idx, hbox_indent, vbox_indent_str, used_screens, lang_list_var)"""
        in_scr = False
        scr_indent = 0
        hbox_indent: Optional[int] = None
        insert_idx: Optional[int] = None
        vbox_indent_str: Optional[str] = None
        used_screens: List[str] = []
        for_list_stack: List[Tuple[int, str]] = []
        lang_list_var: Optional[str] = None

        re_use = re.compile(r"^use\s+([A-Za-z_][A-Za-z0-9_]*)\b")
        re_for = re.compile(r"^for\s+.+\s+in\s+([A-Za-z_][A-Za-z0-9_]*)\s*:")

        for idx, line in enumerate(lines):
            stripped = line.strip()
            if not in_scr:
                if screen_re.match(line):
                    in_scr = True
                    scr_indent = len(line) - len(line.lstrip(" "))
                continue

            if stripped and not stripped.startswith("#"):
                cur_indent = len(line) - len(line.lstrip(" "))
                if cur_indent <= scr_indent:
                    if hbox_indent is not None and insert_idx is None:
                        insert_idx = idx
                    break

                while for_list_stack and cur_indent <= for_list_stack[-1][0]:
                    for_list_stack.pop()

                m_use = re_use.match(stripped)
                if m_use:
                    used_screens.append(m_use.group(1))

                m_for = re_for.match(stripped)
                if m_for:
                    for_list_stack.append((cur_indent, m_for.group(1)))

                if "Language(" in stripped and for_list_stack and lang_list_var is None:
                    lang_list_var = for_list_stack[-1][1]

                if hbox_indent is None:
                    if stripped.startswith("hbox:"):
                        hbox_indent = cur_indent
                else:
                    if vbox_indent_str is None and cur_indent > hbox_indent and stripped.startswith("vbox:"):
                        vbox_indent_str = " " * cur_indent
                    if cur_indent <= hbox_indent:
                        insert_idx = idx
                        break

        if in_scr and hbox_indent is not None and insert_idx is None:
            insert_idx = len(lines)
        return insert_idx, hbox_indent, vbox_indent_str, used_screens, lang_list_var

    @classmethod
    def _try_append_language_list(
        cls,
        game_dir: str,
        list_var: str,
        lang_name: str,
        lang_label: str,
        apply: bool,
        backup_dir: str,
    ) -> Optional[Tuple[str, str]]:
        """หากเกมมี list ภาษาแบบ `define <list_var> = [(None, "..."), ...]` ให้เพิ่ม ("<lang_name>", "<lang_label>")"""
        def_re = re.compile(
            rf"^(\s*define\s+{re.escape(list_var)}\s*=\s*\[)(.*?)(\]\s*(?:#.*)?)$",
            re.MULTILINE | re.DOTALL,
        )
        for root, dirs, files in os.walk(game_dir):
            dirs[:] = [d for d in dirs if d.lower() not in RenpySmartWrapper.SKIP_DIRS]
            for fn in sorted(files):
                if not fn.lower().endswith(".rpy"):
                    continue
                fp = os.path.join(root, fn)
                with open(fp, "r", encoding="utf-8", errors="ignore") as f:
                    content = f.read()
                m = def_re.search(content)
                if not m:
                    continue
                inner = m.group(2)
                if f'"{lang_name}"' in inner or f"'{lang_name}'" in inner:
                    return f"Already present: {lang_name} in {list_var} ({os.path.relpath(fp, game_dir)})", fp
                sep = ", " if inner.strip() and not inner.rstrip().endswith(",") else ""
                new_inner = f'{inner}{sep}("{lang_name}", "{lang_label}")'
                if not apply:
                    return f'[DRY-RUN] Ready to append ("{lang_name}", "{lang_label}") to {list_var} in {os.path.relpath(fp, game_dir)}', fp
                if backup_dir:
                    rel = os.path.relpath(fp, game_dir)
                    bak_path = os.path.join(backup_dir, rel)
                    os.makedirs(os.path.dirname(bak_path), exist_ok=True)
                    if not os.path.exists(bak_path):
                        shutil.copy2(fp, bak_path)
                new_content = content[:m.start(2)] + new_inner + content[m.end(2):]
                tmp_path = fp + ".tmp"
                with open(tmp_path, "w", encoding="utf-8", newline="") as f:
                    f.write(new_content)
                os.replace(tmp_path, fp)
                return f'Appended ("{lang_name}", "{lang_label}") to {list_var} in {os.path.relpath(fp, game_dir)}', fp
        return None

    @classmethod
    def inject(
        cls,
        game_dir: str,
        lang_name: str = "Thai",
        lang_label: str = "Thai",
        orig_label: str = "Eng",
        apply: bool = False,
        backup_dir: str = ""
    ) -> Tuple[str, Optional[str]]:
        """
        คืนค่า (status_message, target_file_path)
        """
        active_re = cls.SCREEN_PREF_RE
        pref_file = cls.find_preferences_file(game_dir)
        is_custom_settings = False
        if not pref_file:
            pref_file = cls._find_screen_file(game_dir, cls.CUSTOM_SETTINGS_RE)
            if not pref_file:
                return "Not found: screen preferences() not located in game/*.rpy", None
            active_re = cls.CUSTOM_SETTINGS_RE
            is_custom_settings = True

        with open(pref_file, "r", encoding="utf-8", errors="ignore") as f:
            lines = f.readlines()

        # ตรวจสอบว่ามี Language("<lang_name>") อยู่แล้วหรือไม่
        full_text = "".join(lines)
        if f'Language("{lang_name}")' in full_text or f"Language('{lang_name}')" in full_text:
            return f"Already present: Language(\"{lang_name}\") exists in {os.path.relpath(pref_file, game_dir)}", pref_file

        target_file = pref_file
        target_lines = lines
        insert_idx, hbox_indent, vbox_indent_str, used_screens, lang_list_var = cls._scan_screen_for_insertion(
            lines, active_re
        )

        custom_frame_ind: Optional[str] = None
        if is_custom_settings and insert_idx is None:
            c_idx, c_ind = cls._find_custom_settings_insertion(lines, active_re)
            if c_idx is not None:
                insert_idx = c_idx
                custom_frame_ind = c_ind

        # หาก screen preferences() โยน UI ไปให้ subscreen ผ่าน `use <name>` ให้ตามไปตรวจใน subscreen ด้วย
        if insert_idx is None and not lang_list_var and used_screens:
            cand_files = [pref_file]
            for root, dirs, files in os.walk(game_dir):
                dirs[:] = [d for d in dirs if d.lower() not in RenpySmartWrapper.SKIP_DIRS]
                for fn in sorted(files):
                    if fn.lower().endswith(".rpy"):
                        fp = os.path.join(root, fn)
                        if fp != pref_file:
                            cand_files.append(fp)
            for sub_name in used_screens:
                sub_re = re.compile(rf"^screen\s+{re.escape(sub_name)}\s*(?:\([^)]*\))?\s*:")
                for cf in cand_files:
                    with open(cf, "r", encoding="utf-8", errors="ignore") as f:
                        cf_lines = f.readlines()
                    s_idx, s_hbox, s_vbox, _, s_list_var = cls._scan_screen_for_insertion(cf_lines, sub_re)
                    if s_list_var or s_idx is not None:
                        target_file = cf
                        target_lines = cf_lines
                        insert_idx, hbox_indent, vbox_indent_str, lang_list_var = s_idx, s_hbox, s_vbox, s_list_var
                        break
                if lang_list_var or insert_idx is not None:
                    break

        if lang_list_var:
            res = cls._try_append_language_list(game_dir, lang_list_var, lang_name, lang_label, apply, backup_dir)
            if res:
                return res

        if insert_idx is None:
            return f"Could not locate insertion point inside screen preferences() in {os.path.relpath(pref_file, game_dir)}", pref_file

        if custom_frame_ind is not None:
            inner_v = custom_frame_ind + "    "
            inner_h = inner_v + "    "
            lang_block = [
                f"{custom_frame_ind}## [ATF] Language Switcher\n",
                f"{custom_frame_ind}frame:\n",
                f"{inner_v}xfill True\n",
                f"{inner_v}padding (16, 12)\n",
                f"{inner_v}vbox:\n",
                f"{inner_h}spacing 8\n",
                f'{inner_h}text _("Language") size 20 bold True\n',
                f"{inner_h}hbox:\n",
                f"{inner_h}    spacing 16\n",
                f'{inner_h}    textbutton _("{orig_label}") action Language(None)\n',
                f'{inner_h}    textbutton _("{lang_label}") action Language("{lang_name}")\n',
                "\n",
            ]
        else:
            base_ind = vbox_indent_str if vbox_indent_str is not None else (" " * ((hbox_indent or 8) + 4))
            inner_ind = base_ind + "    "
            lang_block = [
                "\n",
                f"{base_ind}## [ATF] Language Switcher\n",
                f"{base_ind}vbox:\n",
                f'{inner_ind}style_prefix "radio"\n',
                f'{inner_ind}label _("Language")\n',
                f'{inner_ind}textbutton _("{orig_label}") action Language(None)\n',
                f'{inner_ind}textbutton _("{lang_label}") action Language("{lang_name}")\n',
                "\n",
            ]

        if not apply:
            return f"[DRY-RUN] Ready to inject Language(\"{lang_name}\") into {os.path.relpath(target_file, game_dir)} at line {insert_idx + 1}", target_file

        # Backup + Atomic Write
        if backup_dir:
            rel = os.path.relpath(target_file, game_dir)
            bak_path = os.path.join(backup_dir, rel)
            os.makedirs(os.path.dirname(bak_path), exist_ok=True)
            if not os.path.exists(bak_path):
                shutil.copy2(target_file, bak_path)

        new_lines = target_lines[:insert_idx] + lang_block + target_lines[insert_idx:]
        tmp_path = target_file + ".tmp"
        with open(tmp_path, "w", encoding="utf-8", newline="") as f:
            f.writelines(new_lines)
        os.replace(tmp_path, target_file)
        return f"Injected Language(\"{lang_name}\") into {os.path.relpath(target_file, game_dir)} at line {insert_idx + 1}", target_file


def run_renpy_prep(
    target_dir: str,
    lang_name: str = "Thai",
    apply: bool = False,
    inject_lang_menu: bool = True,
    exclude_patterns: Optional[List[str]] = None,
    report_csv: Optional[str] = None,
) -> PrepSummary:
    """
    รันกระบวนการเตรียมเกม Ren'Py ครบวงจร (Smart _() Wrapper + Language Switcher)
    """
    game_dir = find_renpy_game_dir(target_dir)
    if not game_dir:
        raise FileNotFoundError(f"Could not locate Ren'Py 'game/' directory inside: {target_dir}")

    summary = PrepSummary(game_dir=game_dir)
    excludes = [p.lower() for p in (exclude_patterns or ["actioneditor"])]

    backup_dir = ""
    if apply:
        ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_dir = os.path.join(os.path.dirname(game_dir), f"_atf_renpy_backup_{ts}")
        os.makedirs(backup_dir, exist_ok=True)
        summary.backup_dir = backup_dir

    # 1. สแกนและประมวลผลไฟล์ .rpy ทั้งหมดใน game/ (ข้าม tl/ และ cache/)
    for root, dirs, files in os.walk(game_dir):
        dirs[:] = [d for d in dirs if d.lower() not in RenpySmartWrapper.SKIP_DIRS]
        for fn in sorted(files):
            if not fn.lower().endswith(".rpy"):
                continue
            fn_lower = fn.lower()
            if any(ex in fn_lower for ex in excludes):
                continue

            full_path = os.path.join(root, fn)
            rel_path = os.path.relpath(full_path, game_dir).replace("\\", "/")
            summary.files_scanned += 1

            new_content, t1_list, t2_list = RenpySmartWrapper.process_file(full_path, rel_path)
            summary.tier1_changes.extend(t1_list)
            summary.tier2_candidates.extend(t2_list)

            if t1_list and apply:
                bak_path = os.path.join(backup_dir, rel_path.replace("/", os.sep))
                os.makedirs(os.path.dirname(bak_path), exist_ok=True)
                shutil.copy2(full_path, bak_path)

                tmp_path = full_path + ".tmp"
                with open(tmp_path, "w", encoding="utf-8", newline="") as out_f:
                    out_f.write(new_content)
                os.replace(tmp_path, full_path)
                summary.files_modified += 1
            elif t1_list:
                summary.files_modified += 1

    # 2. แทรก Language Switcher ใน screen preferences()
    if inject_lang_menu:
        status_msg, _ = LanguageSwitcherInjector.inject(
            game_dir=game_dir,
            lang_name=lang_name,
            apply=apply,
            backup_dir=backup_dir,
        )
        summary.lang_menu_status = status_msg

    # 3. ส่งออกรายงาน CSV (Tier 1 + Tier 2 Candidates)
    if report_csv:
        report_csv = os.path.abspath(report_csv)
        os.makedirs(os.path.dirname(report_csv), exist_ok=True)
        with open(report_csv, "w", encoding="utf-8-sig", newline="") as cf:
            writer = csv.writer(cf)
            writer.writerow(["Tier", "Category", "File", "Line", "Original_String", "Before", "After"])
            for ch in summary.tier1_changes + summary.tier2_candidates:
                writer.writerow([
                    ch.tier, ch.category, ch.rel_path, ch.line_no,
                    ch.original_str, ch.line_before, ch.line_after
                ])

    return summary
