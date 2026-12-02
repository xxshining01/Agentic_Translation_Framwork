#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Universal Ren'Py Character & Variable Resolver (Zero-Hardcode)
==============================================================
สแกนไฟล์สคริปต์ .rpy ในโฟลเดอร์ game/ ของเกม Ren'Py เพื่อสร้างตารางจับคู่:
  - ตัวแปรตัวละคร (เช่น har -> Haruto, k -> Kanade, m -> Kakuo)
  - ตัวแปรชื่อที่ผู้เล่นตั้ง / persistent (เช่น [persistent.Kanade] -> Kanade, [m] -> Kakuo)
  - ชื่อตัวละครแบบ String Literal (เช่น "Denji" -> Denji)
โดยขับเคลื่อนจากซอร์สโค้ดของเกมนั้นๆ 100% ปราศจากการฮาร์ดโค้ด
"""

import os
import re
from typing import Dict, Set, Tuple, Optional


class RenpyCharacterResolver:
    """ถอดรหัสชื่อตัวละครจากตัวแปร Ren'Py แบบไดนามิก"""

    SKIP_DIRS: Set[str] = {"tl", "cache", "__pycache__"}

    # จับ default/define var = "Value" (เช่น default persistent.Kanade = "Kanade")
    VAR_STR_RE = re.compile(
        r"""^\s*(?:default|define)\s+([A-Za-z_][A-Za-z0-9_\.]*)\s*=\s*(?:_\(\s*)?(["'])((?:\\.|(?!\2).)*)\2\s*\)?"""
    )

    # จับ define/default char_var = Character(...)
    CHAR_DEF_RE = re.compile(
        r"""^\s*(?:default|define)\s+([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(?:Dynamic)?Character\s*\((.+)\)"""
    )
    CHAR_NAME_KW_RE = re.compile(
        r"""\bname\s*=\s*(?:_\(\s*)?(["'])((?:\\.|(?!\1).)*)\1\s*\)?"""
    )
    CHAR_POS_ARG_RE = re.compile(
        r"""^\s*(?:_\(\s*)?(["'])((?:\\.|(?!\1).)*)\1\s*\)?"""
    )
    INTERP_RE = re.compile(r"^\[([A-Za-z_][A-Za-z0-9_\.]*)\]$")

    def __init__(self, game_dir: str):
        self.game_dir = game_dir
        self.string_vars: Dict[str, str] = {}
        self.char_var_map: Dict[str, str] = {}
        self.canonical_characters: Set[str] = set()
        if game_dir and os.path.isdir(game_dir):
            self._scan_game_scripts()

    def _scan_game_scripts(self) -> None:
        raw_char_defs: Dict[str, str] = {}

        for root, dirs, files in os.walk(self.game_dir):
            dirs[:] = [d for d in dirs if d.lower() not in self.SKIP_DIRS]
            for fn in sorted(files):
                if not fn.lower().endswith(".rpy"):
                    continue
                fp = os.path.join(root, fn)
                try:
                    with open(fp, "r", encoding="utf-8", errors="ignore") as f:
                        for line in f:
                            # 1. เก็บ string variables (เช่น persistent.Kanade = "Kanade")
                            vm = self.VAR_STR_RE.match(line)
                            if vm:
                                vname, vval = vm.group(1), vm.group(3).strip()
                                if vval and not vval.startswith("#"):
                                    self.string_vars[vname] = vval

                            # 2. เก็บ Character(...) definitions
                            cm = self.CHAR_DEF_RE.match(line)
                            if cm:
                                cvar, args_str = cm.group(1), cm.group(2)
                                raw_name = self._extract_char_display_name(args_str)
                                if raw_name:
                                    raw_char_defs[cvar] = raw_name
                except Exception:
                    continue

        # 3. Resolve interpolation ใน Character definitions (เช่น "[persistent.Kanade]" -> "Kanade")
        for cvar, raw_name in raw_char_defs.items():
            resolved = self._resolve_interpolated_name(raw_name)
            if resolved:
                self.char_var_map[cvar] = resolved
                self.canonical_characters.add(resolved)

    @classmethod
    def _extract_char_display_name(cls, args_str: str) -> Optional[str]:
        kw = cls.CHAR_NAME_KW_RE.search(args_str)
        if kw:
            return kw.group(2).strip()
        pos = cls.CHAR_POS_ARG_RE.match(args_str)
        if pos:
            return pos.group(2).strip()
        return None

    def _resolve_interpolated_name(self, name_expr: str) -> str:
        val = name_expr.strip()
        m = self.INTERP_RE.match(val)
        if m:
            inner_var = m.group(1)
            if inner_var in self.string_vars:
                return self.string_vars[inner_var]
            if inner_var in self.char_var_map:
                return self.char_var_map[inner_var]
            # Fallback ปลอดภัย: ใช้ชื่อท้ายหลังจุด (เช่น persistent.Kanade -> Kanade)
            return inner_var.split(".")[-1]
        return val

    def resolve_speaker(self, speaker_raw: str) -> str:
        """
        แปลงตัวระบุผู้พูดใน Ren'Py เป็นชื่อ Canonical:
          - ""            -> "" (Unattributed / Narrator / MC)
          - "k"           -> "Kanade"
          - '"Denji"'     -> "Denji"
          - '"[m]"'       -> "Kakuo"
        """
        raw = (speaker_raw or "").strip()
        if not raw:
            return ""

        # กรณีเป็น String Literal เช่น "Denji" หรือ "[m]"
        if (raw.startswith('"') and raw.endswith('"')) or (raw.startswith("'") and raw.endswith("'")):
            inner = raw[1:-1].strip()
            m = self.INTERP_RE.match(inner)
            if m:
                inner_var = m.group(1)
                if inner_var in self.char_var_map:
                    return self.char_var_map[inner_var]
                if inner_var in self.string_vars:
                    return self.string_vars[inner_var]
                return inner_var.split(".")[-1]
            return inner

        # กรณีเป็นชื่อตัวแปร Character เช่น har, tan, m, k
        if raw in self.char_var_map:
            return self.char_var_map[raw]
        if raw in self.string_vars:
            return self.string_vars[raw]

        # กรณี unknown variable ให้คืนชื่อตัวแปรตรงๆ (ไม่เดาเพศหรือบุคลิก)
        return raw
