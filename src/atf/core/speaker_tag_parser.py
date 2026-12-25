#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Universal Speaker Tag Parser & Corpus Style Detector for ATF
=============================================================
[RULE_UNIVERSAL_PARADIGM & RULE_ZERO_HARDCODE COMPLIANT]
Auto-detects the game's dominant speaker tag format from its dialogue corpus so
non-speaker XML/plugin tags (e.g. <Info Text Top>...</Info Text Top>, <c:10|...>,
<Mini Label: ...>, [Choice]) are never misclassified as characters.

Supported Speaker Formats:
- rpgm_namebox : \\N<Name>, \\Nr<Name>, \\Nc<Name>, \\Nl<Name>, \\n<Name>, \\nr<Name>
- lenticular   : 【Name】
- angle_colon  : <Name:>
- angle_plain  : <Name> (only when XML closing tag </Name> and plugin syntax are absent)
- square       : [Name] (excluding RPG Maker backslash control tags)
"""

import os
import json
import unicodedata

_MYSTERY_SPEAKER_TAGS = {"", "Untagged", "Choice", "System", "???", "? ? ?"}


def is_masked_speaker(spk: str) -> bool:
    """ชื่อที่ปกปิดผู้พูด: ว่าง/แท็กปริศนา หรือมีแต่เครื่องหมาย ?・.… (รวมแบบเต็มความกว้าง เช่น ？？？ ผ่าน NFKC)"""
    s = unicodedata.normalize("NFKC", spk or "").strip()
    return (
        s in _MYSTERY_SPEAKER_TAGS
        or not s.strip("?.・…*~ ")
        or s.lower() in ("unknown", "anonymous", "stranger", "masked")
    )
import re
from collections import Counter
from typing import Dict, Iterable, Optional, Set, Tuple

_ACTION_SUFFIX_RE = re.compile(
    r"\s+(?:Thinking|Thining|Thikning|Writting|Writing|Writtin|Reading|Whispering|Shouting|Yelling|Laughing|Smiling|Crying|Sighing|Panting|Blushing|Muttering|Wondering)\b[\.\…]*\s*$",
    re.IGNORECASE,
)

_ACTOR_VAR_PREFIX_RE = re.compile(r"^(\\[Nn]\[\d+\])(\s+)(.+)$")

_PLUGIN_ANGLE_TAG_RE = re.compile(
    r"(?:\||\+|-?\d+,\s*-?\d+|:\s*\S|^(?:Mini\s*Label|GabText|Popup|Window|Font|Buffer|Color|Icon|Wait|Script|Eval|b|i|u|s|p|br|hr|center|left|right)\b)",
    re.IGNORECASE,
)

_RPGM_NAMEBOX_RE = re.compile(r"^(\s*)(\\[Nn][a-zA-Z]{0,2}<([^>\r\n]+)>[\s\:\n]*)")
_LENTICULAR_RE = re.compile(r"^(\s*\\n|\s*\n)?【([^】]+)】([\s\:\n]*)")
_ANGLE_COLON_RE = re.compile(r"^(\s*\\n|\s*\n)?<([^>\r\n]+):>([\s\:\n]*)")
_ANGLE_RE = re.compile(r"^(\s*\\n|\s*\n)?<([^>\r\n]+)>([\s\:\n]*)")
_SQUARE_RE = re.compile(r"^(\s*\\n|\s*\n)?\[([^\]\r\n]+)\]([\s\:\n]*)")

ALL_SPEAKER_STYLES: Set[str] = {"rpgm_namebox", "lenticular", "angle_colon", "angle_plain", "square"}


def _has_xml_closing_tag(orig_text: str, inner: str) -> bool:
    """Return True if orig_text contains a matching XML closing tag like </Info Text Top>."""
    tag_name = inner.strip()
    if not tag_name:
        return False
    return f"</{tag_name}>" in orig_text


def load_actor_id_map(game_data_dir: str) -> Dict[str, str]:
    """Load Actor ID -> Name mapping from RPG Maker Actors.json (Data-Driven)."""
    actor_map: Dict[str, str] = {}
    if not game_data_dir:
        return actor_map
    actors_path = os.path.join(game_data_dir, "Actors.json")
    if not os.path.exists(actors_path):
        return actor_map
    try:
        with open(actors_path, "r", encoding="utf-8-sig") as f:
            actors = json.load(f)
        if isinstance(actors, list):
            for actor in actors:
                if isinstance(actor, dict) and actor.get("id") is not None:
                    name = (actor.get("name") or "").strip()
                    if name:
                        actor_map[str(actor["id"])] = name
    except Exception:
        pass
    return actor_map


def split_speaker_and_action(
    raw_inner: str,
    actor_id_map: Optional[Dict[str, str]] = None,
    known_characters: Optional[Iterable[str]] = None,
) -> Tuple[str, str, str]:
    """
    แยกส่วนภายใน Speaker Tag ออกเป็น 3 ส่วนแบบ Universal (Zero Hardcode):
    - raw_speaker_part : ส่วนชื่อหรือตัวแปรเอนจินเดิม (เช่น '\\N[1]', 'Name', '\\C[0]Name\\C')
    - canonical_speaker: ชื่อตัวละครมาตรฐานที่แปลง \\N[id] แล้ว (เช่น 'ActorName', 'Name') หรือ '' หากเป็นแท็กปกปิด ('...')
    - action_suffix    : ส่วนคำกริยา/บริบทต่อท้ายในกล่องชื่อ (เช่น 'Thinking...', 'Reading...', 'plays an audio...') หรือ ''
    """
    if not raw_inner:
        return "", "", ""

    text = raw_inner.strip()
    action_suffix = ""
    raw_speaker_part = text

    # 1. กรณีขึ้นต้นด้วยตัวแปรเอนจิน \N[id] ตามด้วยข้อความต่อท้าย (เช่น "\N[1] Thinking...", "\N[1] Reading...")
    m_var = _ACTOR_VAR_PREFIX_RE.match(text)
    if m_var:
        raw_speaker_part = m_var.group(1).strip()
        action_suffix = m_var.group(3).strip()
    else:
        # 2. กรณีลงท้ายด้วย Action Suffix มาตรฐาน (Thinking..., Writting..., Reading..., Yelling...)
        m_act = _ACTION_SUFFIX_RE.search(text)
        if m_act:
            raw_speaker_part = text[:m_act.start()].strip()
            action_suffix = m_act.group(0).strip()
        elif known_characters and (text.endswith("...") or text.endswith("…") or len(text.split()) >= 3):
            # 3. กรณีชื่อตัวละครที่รู้จัก + วลีการกระทำต่อท้ายแบบ Universal (เช่น "<Name> plays an audio...")
            # เรียงจากชื่อยาวไปสั้นเพื่อไม่ตัดคำผิด (ไม่ตัดกรณีที่ทั้งสตริงตรงกับชื่อที่รู้จักอยู่แล้ว)
            known_list = [k.strip() for k in known_characters if k and k.strip()]
            known_lower_set = {k.lower() for k in known_list}
            if text.lower() not in known_lower_set:
                text_low = text.lower()
                for cand in sorted(known_list, key=len, reverse=True):
                    if len(cand) < 2:
                        continue
                    c_low = cand.lower()
                    if text_low.startswith(c_low + " "):
                        rem = text[len(cand):].strip()
                        # ยืนยันว่าส่วนท้ายเป็นวลีบริบท/การกระทำ (ลงท้ายด้วย ... หรือมีหลายคำที่เป็นกริยาตัวพิมพ์เล็ก)
                        if rem and (rem.endswith("...") or rem.endswith("…") or (rem[0].islower() and len(rem.split()) >= 2)):
                            raw_speaker_part = text[:len(cand)].strip()
                            action_suffix = rem
                            break

    def _replace_actor_var(match: re.Match) -> str:
        aid = match.group(1)
        if actor_id_map and aid in actor_id_map:
            return actor_id_map[aid]
        return f"Actor_{aid}"

    canonical = re.sub(r"\\[Nn]\[(\d+)\]", _replace_actor_var, raw_speaker_part)
    canonical = re.sub(r"\\[A-Za-z]+(?:\[\d+\])?|\\[\.\|\!\^\>\<\{\}]", "", canonical)
    canonical = canonical.replace(":", "").strip()

    if not canonical or re.fullmatch(r"[\.\…\?\!\-\s_]+", canonical):
        canonical = ""

    return raw_speaker_part, canonical, action_suffix


def normalize_speaker_name(
    raw_inner: str,
    actor_id_map: Optional[Dict[str, str]] = None,
    known_characters: Optional[Iterable[str]] = None,
) -> str:
    """
    Resolve \\N[id] actor variables, strip color/control codes and trailing action/state suffixes,
    and return the canonical speaker name (or '' if non-identifying like '...' or '???').
    """
    _, canonical, _ = split_speaker_and_action(raw_inner, actor_id_map=actor_id_map, known_characters=known_characters)
    return canonical


def detect_speaker_tag_style(texts: Iterable[str]) -> Set[str]:
    """
    Scan a game's dialogue corpus and auto-detect the dominant speaker tag format(s).
    Prevents unrelated plugin/XML/bracket tags from leaking as speakers.
    """
    counts: Counter = Counter()
    for raw in texts:
        if not raw:
            continue
        if _RPGM_NAMEBOX_RE.match(raw):
            counts["rpgm_namebox"] += 1
        elif _LENTICULAR_RE.match(raw):
            counts["lenticular"] += 1
        elif _ANGLE_COLON_RE.match(raw):
            counts["angle_colon"] += 1
        else:
            m_ang = _ANGLE_RE.match(raw)
            if m_ang:
                inner = m_ang.group(2)
                if not _has_xml_closing_tag(raw, inner) and not _PLUGIN_ANGLE_TAG_RE.search(inner):
                    counts["angle_plain"] += 1
            elif _SQUARE_RE.match(raw) and not re.match(r"^\\[A-Za-z]+", raw):
                counts["square"] += 1

    if not counts:
        return set(ALL_SPEAKER_STYLES)

    total = sum(counts.values())
    top_style, top_count = counts.most_common(1)[0]

    # If one primary structural format dominates (>= 50% of matches and >= 10 lines),
    # lock strictly to formats with substantial presence (>= 20% of top_count) so stray
    # UI/plugin tags of other bracket styles cannot pollute the character list.
    if top_count >= 10 and (top_count / total) >= 0.5:
        allowed = {s for s, c in counts.items() if c >= max(10, top_count * 0.2)}
        return allowed

    return set(counts.keys())


def parse_speaker_tag(
    orig_text: str,
    actor_id_map: Optional[Dict[str, str]] = None,
    allowed_styles: Optional[Set[str]] = None,
    known_characters: Optional[Iterable[str]] = None,
) -> Tuple[bool, str, str, str]:
    """
    Parse leading speaker tag from a dialogue line.
    Returns: (has_tag, full_prefix, canonical_speaker, pure_dialogue)
    """
    if not orig_text:
        return False, "", "", ""

    styles = allowed_styles if allowed_styles is not None else ALL_SPEAKER_STYLES

    # 1. RPG Maker NameBox: \N<...>, \Nr<...>, \Nc<...>, \n<...>, etc.
    if "rpgm_namebox" in styles:
        m_nb = _RPGM_NAMEBOX_RE.match(orig_text)
        if m_nb:
            full_prefix = m_nb.group(0)
            inner = m_nb.group(3)
            pure_dialogue = orig_text[len(full_prefix):].lstrip("\r\n ")
            clean_name = normalize_speaker_name(inner, actor_id_map, known_characters=known_characters)
            return True, full_prefix, clean_name, pure_dialogue

    # 2. Lenticular Brackets: 【...】
    if "lenticular" in styles:
        m_len = _LENTICULAR_RE.match(orig_text)
        if m_len:
            full_prefix = m_len.group(0)
            inner = m_len.group(2)
            pure_dialogue = orig_text[len(full_prefix):].strip()
            clean_name = normalize_speaker_name(inner, actor_id_map, known_characters=known_characters)
            if clean_name:
                return True, full_prefix, clean_name, pure_dialogue

    # 3. Angle Brackets with Colon: <Name:>
    if "angle_colon" in styles:
        m_ac = _ANGLE_COLON_RE.match(orig_text)
        if m_ac:
            full_prefix = m_ac.group(0)
            inner = m_ac.group(2)
            pure_dialogue = orig_text[len(full_prefix):].strip()
            clean_name = normalize_speaker_name(inner, actor_id_map, known_characters=known_characters)
            if clean_name:
                return True, full_prefix, clean_name, pure_dialogue

    # 4. Plain Angle Brackets: <Name> (reject XML <Tag>...</Tag> pairs and plugin tags)
    if "angle_plain" in styles:
        m_ang = _ANGLE_RE.match(orig_text)
        if m_ang:
            inner = m_ang.group(2)
            if not _has_xml_closing_tag(orig_text, inner) and not _PLUGIN_ANGLE_TAG_RE.search(inner):
                full_prefix = m_ang.group(0)
                pure_dialogue = orig_text[len(full_prefix):].strip()
                clean_name = normalize_speaker_name(inner, actor_id_map, known_characters=known_characters)
                if clean_name:
                    return True, full_prefix, clean_name, pure_dialogue

    # 5. Square Brackets: [...] (exclude RPG Maker backslash codes)
    if "square" in styles:
        m_sq = _SQUARE_RE.match(orig_text)
        if m_sq and not re.match(r"^\\[A-Za-z]+", orig_text):
            full_prefix = m_sq.group(0)
            inner = m_sq.group(2)
            pure_dialogue = orig_text[len(full_prefix):].strip()
            clean_name = normalize_speaker_name(inner, actor_id_map, known_characters=known_characters)
            if clean_name:
                return True, full_prefix, clean_name, pure_dialogue

    return False, "", "", orig_text
