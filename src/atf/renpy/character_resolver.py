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
from typing import Any, Dict, List, Set, Tuple, Optional


class RenpyCharacterResolver:
    """ถอดรหัสชื่อตัวละครจากตัวแปร Ren'Py แบบไดนามิก"""

    SKIP_DIRS: Set[str] = {"tl", "cache", "__pycache__"}

    # จับ default/define var = "Value" (เช่น default persistent.Kanade = "Kanade")
    VAR_STR_RE = re.compile(
        r"""^\s*(?:default|define)\s+([A-Za-z_][A-Za-z0-9_\.]*)\s*=\s*(?:_\(\s*)?(["'])((?:\\.|(?!\2).)*)\2\s*\)?"""
    )

    # จับ define/default char_var = Character(...) รวมถึงการกำหนดใน init python / dict (เช่น QUIEN_CONV["fer"] = Character(...))
    CHAR_DEF_RE = re.compile(
        r"""^\s*(?:(?:default|define)\s+)?([A-Za-z_][A-Za-z0-9_\[\]"'\.]*)\s*=\s*(?:Dynamic)?Character\s*\((.+)\)"""
    )
    CHAR_NAME_KW_RE = re.compile(
        r"""\bname\s*=\s*(?:_\(\s*)?(["'])((?:\\.|(?!\1).)*)\1\s*\)?"""
    )
    CHAR_POS_ARG_RE = re.compile(
        r"""^\s*(?:_\(\s*)?(["'])((?:\\.|(?!\1).)*)\1\s*\)?"""
    )
    CHAR_IMAGE_KW_RE = re.compile(r"""\bimage\s*=\s*(["'])((?:\\.|(?!\1).)*)\1""")
    CHAR_VOICE_KW_RE = re.compile(r"""\bvoice_tag\s*=\s*(["'])((?:\\.|(?!\1).)*)\1""")
    CHAR_KIND_KW_RE = re.compile(r"""\bkind\s*=\s*([A-Za-z_][A-Za-z0-9_\.]*)""")
    INTERP_RE = re.compile(r"^\[([A-Za-z_][A-Za-z0-9_\.]*)\]$")
    MASKED_NAME_RE = re.compile(r"^(?:[\?\s]+|unknown|anonymous|stranger|masked|\?\?\?)$", re.IGNORECASE)

    def __init__(self, game_dir: str):
        self.game_dir = game_dir
        self.string_vars: Dict[str, str] = {}
        self.char_var_map: Dict[str, str] = {}
        self.char_meta: Dict[str, Dict[str, str]] = {}
        # display_name ของ Character ที่เป็น Alias -> display_name ของตัวละครฐาน
        # เช่น "Desde tu celular" -> "Daisy", "Marco — en el grupo" -> "Marco"
        self.char_alias: Dict[str, str] = {}
        self.image_to_named_chars: Dict[str, List[str]] = {}
        self.canonical_characters: Set[str] = set()
        self.dynamic_name_chars: List[str] = []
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

                            # 2. เก็บ Character(...) definitions พร้อม metadata (image, voice_tag)
                            cm = self.CHAR_DEF_RE.match(line)
                            if cm:
                                cvar, args_str = cm.group(1), cm.group(2)
                                raw_name = self._extract_char_display_name(args_str)
                                if raw_name:
                                    raw_char_defs[cvar] = raw_name
                                    m_img = self.CHAR_IMAGE_KW_RE.search(args_str)
                                    m_voc = self.CHAR_VOICE_KW_RE.search(args_str)
                                    m_kind = self.CHAR_KIND_KW_RE.search(args_str)
                                    self.char_meta[cvar] = {
                                        "image": m_img.group(2).strip() if m_img else "",
                                        "voice_tag": m_voc.group(2).strip() if m_voc else "",
                                        "kind": m_kind.group(1).strip() if m_kind else "",
                                    }
                except Exception:
                    continue

        # 3. Resolve interpolation ใน Character definitions (เช่น "[persistent.Kanade]" -> "Kanade")
        for cvar, raw_name in raw_char_defs.items():
            resolved = self._resolve_interpolated_name(raw_name)
            if resolved:
                self.char_var_map[cvar] = resolved
                # กรองชื่อหัวข้อ UI แบบผสม (เช่น "Marco · en el grupo" หรือวลียาว > 3 คำ) ออกจาก Canonical Characters
                if " · " not in resolved and len(resolved.split()) <= 3:
                    self.canonical_characters.add(resolved)
                # ตัวละครที่ชื่อผูกกับตัวแปร [var] มักเป็นตัวเอกที่ผู้เล่นตั้งชื่อได้ (Zero Hardcode ไม่เดาชื่อตัวแปร)
                if self.INTERP_RE.match(raw_name.strip()) and resolved not in self.dynamic_name_chars:
                    self.dynamic_name_chars.append(resolved)
                meta = self.char_meta.get(cvar)
                if meta is not None:
                    meta["name"] = resolved
                    img_t = meta.get("image", "").lower()
                    if img_t and not self.MASKED_NAME_RE.match(resolved):
                        self.image_to_named_chars.setdefault(img_t, [])
                        if resolved not in self.image_to_named_chars[img_t]:
                            self.image_to_named_chars[img_t].append(resolved)

        # 4. สร้าง Alias Map สำหรับ Character ที่เป็น "ช่องทาง" ของตัวละครฐาน
        #    เช่น QUIEN_CONV["msj_d"] = Character(_("Desde tu celular"), kind=d)
        #    -> "Desde tu celular" ต้องถูก Canonicalize เป็น Daisy เพื่อไม่ให้ Triad/Glossary แยกตัวละครผิด
        self._build_character_aliases(raw_char_defs)

    def _build_character_aliases(self, raw_char_defs: Dict[str, str]) -> None:
        alias: Dict[str, str] = {}

        def _raw_key(cvar: str) -> str:
            if "[" in cvar and "]" in cvar:
                return cvar.split("[", 1)[1].rsplit("]", 1)[0].strip().strip("\"'")
            return cvar

        # ชื่อที่ประกาศตรงๆ และไม่ได้เป็นช่องทาง Alias (Fer, Pau, Lucía, Daisy...)
        # ใช้กันไม่ให้ kind= ทำให้ชื่อจริงถูกยุบเป็นตัวละครอื่น
        simple_displays: Set[str] = set()
        for cvar, display in raw_char_defs.items():
            display = self._resolve_interpolated_name(display)
            raw_key = _raw_key(cvar)
            if (
                re.fullmatch(r"[A-Za-z][A-Za-z0-9]*", raw_key or "")
                and "—" not in display
                and "·" not in display
                and len(display.split()) <= 2
            ):
                simple_displays.add(display)

        for cvar, display in raw_char_defs.items():
            display = self._resolve_interpolated_name(display)
            if not display:
                continue
            # ชื่อจริงที่ประกาศตรงๆ ไม่ใช่ Alias
            if display in simple_displays:
                continue
            base: Optional[str] = None
            raw_key = _raw_key(cvar)

            # 4.1 รหัส Alias ที่มีคำของตัวละครฐานอยู่ในชื่อ เช่น msj_d, msj_fer, pau_mesa, d_lee_conv
            for token in re.split(r"[_\-\s\.]+", raw_key):
                if token and token != raw_key and token in raw_char_defs:
                    base = self._resolve_interpolated_name(raw_char_defs[token])
                    if base and base != display:
                        break
                    base = None

            # 4.2 Display Name ที่มีชื่อฐานนำหน้า เช่น "Marco — en el grupo"
            if not base:
                m = re.match(r"^([^\s—–·]+)\s*(?:[—–·]|\s-\s)", display)
                if m:
                    cand = m.group(1).strip()
                    if cand in self.canonical_characters:
                        base = cand

            # 4.3 kind= ของ Character (ใช้เป็นทางเลือกสุดท้าย)
            if not base:
                kind = (self.char_meta.get(cvar) or {}).get("kind", "")
                if kind and kind in raw_char_defs:
                    cand = self._resolve_interpolated_name(raw_char_defs[kind])
                    if cand and cand != display:
                        base = cand

            if base and display != base:
                alias[display] = base

        # 4.4 ยุบ Alias ซ้อนกันให้ชี้ไปตัวละครฐานสุดท้าย
        for name in list(alias.keys()):
            target = alias[name]
            seen = {name}
            while target in alias and target not in seen:
                seen.add(target)
                target = alias[target]
            alias[name] = target

        self.char_alias = {k: v for k, v in alias.items() if k != v}
        if self.char_alias:
            # Alias ไม่ใช่ Canonical Character แยกต่างหาก
            self.canonical_characters = {
                self.canonicalize(c) for c in self.canonical_characters
            }
            self.canonical_characters.difference_update(self.char_alias.keys())
            self.canonical_characters.update(self.char_alias.values())

    def canonicalize(self, name: str) -> str:
        """แปลง Alias Display Name ให้เป็นชื่อตัวละครฐาน (ถ้ามี)"""
        raw = (name or "").strip()
        if not raw:
            return ""
        seen = set()
        while raw in self.char_alias and raw not in seen:
            seen.add(raw)
            raw = self.char_alias[raw]
        return raw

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
                    return self.canonicalize(self.char_var_map[inner_var])
                if inner_var in self.string_vars:
                    return self.string_vars[inner_var]
                return inner_var.split(".")[-1]
            return self.canonicalize(inner)

        # กรณีเป็นชื่อตัวแปร Character เช่น har, tan, m, k
        if raw in self.char_var_map:
            return self.canonicalize(self.char_var_map[raw])
        if raw in self.string_vars:
            return self.string_vars[raw]

        # กรณี unknown variable ให้คืนชื่อตัวแปรตรงๆ (ไม่เดาเพศหรือบุคลิก)
        return raw

    def is_authoritative_speaker(self, speaker_raw: str, speaker_canonical: str) -> bool:
        """Return whether a parsed say speaker is backed by explicit character evidence.

        ``resolve_speaker`` intentionally preserves unknown identifiers as clues so
        downstream tools can inspect them. That fallback must not make an arbitrary
        Ren'Py variable name a hard speaker fact.
        """
        raw = (speaker_raw or "").strip()
        canonical = self.canonicalize(speaker_canonical)
        if not raw or not canonical or raw.casefold() == "centered":
            return False

        # A literal say speaker is explicit engine evidence, including interpolation.
        if raw[:1] in ("\"", "'") and raw[-1:] == raw[:1]:
            return True

        # Known Character and string variables are direct evidence. `extend` is
        # authoritative only when its inherited speaker resolves to a known cast.
        return (
            raw in self.char_var_map
            or raw in self.string_vars
            or canonical in self.canonical_characters
        )

    def get_speaker_clues(self, speaker_raw: str) -> Dict[str, Any]:
        """
        คืนค่าเบาะแสเชิงโครงสร้าง (var_name, image_tag, voice_tag, candidate_speakers)
        สำหรับตัวละครที่ใช้ชื่อพรางตัว (เช่น `Character(_("???"), image="reina")`)
        เพื่อส่งต่อให้ AI Triad Resolver แยกแยะตัวตนจริงได้แบบ Universal
        """
        raw = (speaker_raw or "").strip()
        if not raw or raw.startswith(('"', "'")):
            return {}
        resolved = self.resolve_speaker(raw)
        if not self.MASKED_NAME_RE.match(resolved):
            return {}
        meta = self.char_meta.get(raw, {})
        img_t = meta.get("image", "")
        voc_t = meta.get("voice_tag", "")
        parts = [f"var={raw}"]
        if img_t:
            parts.append(f"image={img_t}")
        if voc_t:
            parts.append(f"voice={voc_t}")
        cands = list(self.image_to_named_chars.get(img_t.lower(), [])) if img_t else []
        return {
            "speaker_hint": ", ".join(parts),
            "candidate_speakers": cands,
        }
