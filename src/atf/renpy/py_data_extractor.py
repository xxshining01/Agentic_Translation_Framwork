#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Universal Ren'Py Python Data-Driven Dialogue & Content Extractor
================================================================
สกัดบทสนทนา, ช้อยส์, โพสต์, คอมเมนต์, และข้อมูลตอนจากบล็อก `init python:` (Dict/List)
สำหรับเกม Ren'Py แนวจำลองมือถือ / Sandbox / Data-Driven โดยไม่ Hardcode ชื่อเกมหรือตัวละคร

รองรับ:
  1. สร้าง/อัปเดต `game/tl/<lang>/atf_py_data.rpy` (รูปแบบ `translate <lang> strings:` มาตรฐานของ Ren'Py)
     แบบ Idempotent (รักษาคำแปลเดิมใน `new "..."` 100%)
  2. คืนค่ารายการ `PyDataItem` พร้อม Scene ID และ Speaker ที่อนุมานจากโครงสร้างข้อมูลจริง
     เพื่อเชื่อมต่อเข้าสู่ `prepare-scenes`, `prepare-glossary`, และ `prepare-table` ของ ATF
"""

import ast
import os
import re
import textwrap
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Set, Tuple

from .tl_parser import RenpyTlParser


# คีย์ข้อมูลที่เป็นข้อความแสดงผลให้ผู้เล่นอ่านจริง
DISPLAYABLE_DICT_KEYS: Set[str] = {
    "text",
    "caption",
    "title",
    "subtitle",
    "bio",
    "question",
    "hint",
    "name",
    "role",
    "tagline",
    "moment",
    "label",
    "description",
    "desc",
    "message",
    "send",
    "body",
    "summary",
    "prompt",
    "header",
    "footer",
    "time",
}

# คีย์ข้อมูลที่เป็นเทคนิค/โลจิก/พาธไฟล์ ห้ามสกัดมาแปลเด็ดขาด
NON_DISPLAYABLE_DICT_KEYS: Set[str] = {
    "id",
    "path",
    "image",
    "avatar",
    "cover",
    "icon",
    "bg",
    "background",
    "if",
    "set",
    "flag",
    "beat",
    "event",
    "type",
    "user",
    "handle",
    "locked",
    "audio",
    "sfx",
    "bgm",
    "music",
    "voice",
    "url",
    "key",
    "var",
    "color",
    "style",
    "font",
    "action",
    "screen",
    "jump",
    "call",
    "target",
    "next",
    "prev",
    "cases",
    "default",
    "defaults",
    "start",
    "preset",
    "script",
}

_ASSET_EXT_RE = re.compile(
    r"\.(?:png|jpg|jpeg|webp|gif|bmp|svg|mp3|ogg|wav|opus|flac|webm|mp4|avi|ttf|otf|ttc|woff|woff2|rpy|rpyc|json|yaml|yml|csv|txt|py)$",
    re.IGNORECASE,
)
_INIT_PY_HEAD_RE = re.compile(r"^(\s*)init(?:\s+-?\d+)?\s+python(?:\s+in\s+[A-Za-z_]\w*)?\s*:\s*(?:#.*)?$")
_DEFAULT_PLAYER_NAME_RE = re.compile(
    r"""^\s*default\s+(?:persistent\.)?(?:player_name|mc_name|protagonist_name|protagonist)\s*=\s*["']([^"']+)["']""",
    re.MULTILINE,
)
_SKIP_DIRS = {"tl", "cache", "__pycache__", "saves", "lib", "renpy", "renpy_common"}


@dataclass
class PyDataItem:
    original: str
    scene_id: str
    scene_label: str
    speaker: str
    role: str
    source_file: str
    source_line: int
    key_name: str


def _is_displayable_py_string(val: str, key_name: str = "") -> bool:
    s = (val or "").strip()
    if not s:
        return False
    if key_name in NON_DISPLAYABLE_DICT_KEYS:
        return False
    if _ASSET_EXT_RE.search(s):
        return False
    if s.startswith(("#", "http://", "https://", "gui/", "images/", "audio/", "fonts/", "voice/", "jump ", "call ")):
        return False
    # ตัดเฉพาะ handle เดี่ยวๆ ที่ไม่มีข้อความตามหลัง (เช่น "@fineville.hotties") แต่คงคอมเมนต์ที่ขึ้นต้นด้วย "@mia ..." ไว้ครบ
    if s.startswith("@") and re.fullmatch(r"@[A-Za-z0-9_.-]+", s):
        return False
    if "/" in s and " / " not in s and "{/" not in s and not any(ch in s for ch in (" ", "?", "!", ".")):
        return False
    plain = re.sub(r"\{[^}]*\}|\[[^\]]*\]", "", s).strip()
    if not plain:
        return False
    if re.fullmatch(r"[A-Za-z0-9_.-]+", plain):
        # กรอง ID/Slug เชิงเทคนิค (snake_case, มีตัวเลข, หรือ kebab-case พิมพ์เล็กล้วนไร้จุดจบประโยค)
        # แต่คงคำอุทาน/คำประสมธรรมชาติที่มีขีดกลาง เช่น "Ta-da.", "Uh-huh.", "Mm-hmm."
        if "_" in plain or any(c.isdigit() for c in plain):
            return False
        if (
            "-" in plain
            and plain == plain.lower()
            and not plain.endswith(".")
            and key_name not in ("text", "caption", "message", "bio", "description", "desc", "send")
        ):
            return False
    if key_name in ("name", "label", "title", "hint") and len(plain) <= 1:
        return False
    return any(ch.isalpha() for ch in plain)


def _extract_init_python_blocks(content: str) -> List[Tuple[int, str]]:
    """แยกบล็อก `init [N] python:` ออกเป็นรายการ (start_line_1based, dedented_python_code)"""
    lines = content.splitlines(keepends=True)
    blocks: List[Tuple[int, str]] = []
    i = 0
    n = len(lines)
    while i < n:
        m = _INIT_PY_HEAD_RE.match(lines[i])
        if not m:
            i += 1
            continue
        head_indent = len(m.group(1))
        body_start = i + 1
        j = body_start
        while j < n:
            ln = lines[j]
            stripped = ln.strip()
            if stripped and not stripped.startswith("#"):
                cur_indent = len(ln) - len(ln.lstrip(" \t"))
                if cur_indent <= head_indent:
                    break
            j += 1
        body_lines = lines[body_start:j]
        # หา indent ขั้นต่ำจากบรรทัดที่ไม่ใช่คอมเมนต์และไม่ว่าง เพื่อไม่ให้คอมเมนต์ที่เยื้องน้อยกว่าทำ textwrap.dedent พัง
        min_ind: Optional[int] = None
        for bl in body_lines:
            bs = bl.strip()
            if bs and not bs.startswith("#"):
                ind = len(bl) - len(bl.lstrip(" "))
                if min_ind is None or ind < min_ind:
                    min_ind = ind
        if min_ind is not None and min_ind > 0:
            cleaned: List[str] = []
            for bl in body_lines:
                bs = bl.strip()
                if not bs or bs.startswith("#"):
                    cleaned.append("\n")
                elif len(bl) >= min_ind and bl[:min_ind].strip() == "":
                    cleaned.append(bl[min_ind:])
                else:
                    cleaned.append(bl.lstrip(" "))
            dedented = "".join(cleaned)
        else:
            dedented = textwrap.dedent("".join(body_lines))
        if dedented.strip():
            blocks.append((body_start + 1, dedented))
        i = j
    return blocks


def _eval_str_node(node: ast.AST, str_consts: Dict[str, str]) -> Optional[str]:
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    if isinstance(node, ast.Name) and node.id in str_consts:
        return str_consts[node.id]
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
        left = _eval_str_node(node.left, str_consts)
        right = _eval_str_node(node.right, str_consts)
        if left is not None and right is not None:
            return left + right
    return None


def _dict_pairs(dnode: ast.Dict, str_consts: Dict[str, str]) -> List[Tuple[Optional[str], ast.AST]]:
    pairs: List[Tuple[Optional[str], ast.AST]] = []
    for k, v in zip(dnode.keys, dnode.values):
        if k is None:
            continue
        ks = _eval_str_node(k, str_consts)
        pairs.append((ks, v))
    return pairs


def _build_user_map(trees: List[Tuple[str, int, ast.Module]], str_consts: Dict[str, str]) -> Dict[str, str]:
    """สร้างแผนที่ id -> ชื่อแสดงผล จาก Dict ที่มีคีย์ 'name' (เช่น THREADS, INSTA_USERS)"""
    user_map: Dict[str, str] = {}
    for _, _, tree in trees:
        for node in ast.walk(tree):
            if not isinstance(node, ast.Assign) or not isinstance(node.value, ast.Dict):
                continue
            for k_node, v_node in zip(node.value.keys, node.value.values):
                if k_node is None or not isinstance(v_node, ast.Dict):
                    continue
                uid = _eval_str_node(k_node, str_consts)
                if not uid:
                    continue
                for fk, fv in _dict_pairs(v_node, str_consts):
                    if fk == "name":
                        uname = _eval_str_node(fv, str_consts)
                        if uname and _is_displayable_py_string(uname, "name"):
                            user_map[uid.strip().lower()] = uname.strip()
                            break
    return user_map


def _infer_speaker_from_id(identifier: str, user_map: Dict[str, str]) -> str:
    tokens = [t for t in re.split(r"[^A-Za-z0-9]+", (identifier or "").lower()) if t]
    matches = []
    for tok in tokens:
        if tok in user_map and user_map[tok] not in matches:
            matches.append(user_map[tok])
    return matches[0] if len(matches) == 1 else ""


def extract_py_data_items(game_dir: str, resolver: Any = None) -> Tuple[List[PyDataItem], Dict[str, str]]:
    """
    สแกนไฟล์ `.rpy` ทั้งหมดใน `game_dir` เพื่อสกัดข้อความแสดงผลจาก `init python:` Dict/List
    คืนค่า (items, user_map)
    """
    if not game_dir or not os.path.isdir(game_dir):
        return [], {}

    str_consts: Dict[str, str] = {}
    parsed_blocks: List[Tuple[str, int, ast.Module]] = []
    detected_player_name = ""

    for root, dirs, files in os.walk(game_dir):
        dirs[:] = [d for d in dirs if d.lower() not in _SKIP_DIRS]
        for fn in sorted(files):
            if not fn.lower().endswith(".rpy"):
                continue
            low = fn.lower()
            if low.startswith(("actioneditor", "atf_")):
                continue
            fp = os.path.join(root, fn)
            rel_p = os.path.relpath(fp, game_dir).replace("\\", "/")
            try:
                with open(fp, "r", encoding="utf-8", errors="ignore") as f:
                    content = f.read()
            except OSError:
                continue
            if not detected_player_name:
                m_pn = _DEFAULT_PLAYER_NAME_RE.search(content)
                if m_pn and _is_displayable_py_string(m_pn.group(1), "name"):
                    detected_player_name = m_pn.group(1).strip()
            for start_line, code in _extract_init_python_blocks(content):
                try:
                    tree = ast.parse(code, filename=rel_p)
                except SyntaxError:
                    continue
                parsed_blocks.append((rel_p, start_line, tree))
                for stmt in tree.body:
                    if isinstance(stmt, ast.Assign) and len(stmt.targets) == 1 and isinstance(stmt.targets[0], ast.Name):
                        val = _eval_str_node(stmt.value, str_consts)
                        if val is not None:
                            str_consts[stmt.targets[0].id] = val

    user_map = _build_user_map(parsed_blocks, str_consts)
    if resolver and getattr(resolver, "char_var_map", None):
        for k, v in resolver.char_var_map.items():
            if k and v:
                user_map.setdefault(k.strip().lower(), str(v).strip())
    if detected_player_name:
        user_map.setdefault("you", detected_player_name)

    items: List[PyDataItem] = []

    def _resolve_user(raw_user: str) -> str:
        ru = (raw_user or "").strip()
        if not ru:
            return ""
        low = ru.lower()
        if low in user_map:
            return user_map[low]
        if resolver:
            canon = resolver.canonicalize(ru)
            if canon:
                return canon
        return ru

    def _walk_value(
        val_node: ast.AST,
        rel_p: str,
        block_start: int,
        container_name: str,
        scene_id: str,
        scene_label: str,
        default_speaker: str,
        in_choices: bool = False,
        in_comments: bool = False,
    ) -> None:
        if isinstance(val_node, ast.Dict):
            pairs = _dict_pairs(val_node, str_consts)
            kv = {k: v for k, v in pairs if k is not None}

            local_scene_id = scene_id
            local_scene_label = scene_label
            if "id" in kv:
                id_val = _eval_str_node(kv["id"], str_consts)
                if id_val and not scene_id.endswith(f":{id_val}"):
                    local_scene_id = f"{container_name}:{id_val}"
                    local_scene_label = id_val

            local_speaker = default_speaker
            for sk in ("speaker", "who", "author", "user"):
                if sk in kv:
                    sv = _eval_str_node(kv[sk], str_consts)
                    if sv:
                        local_speaker = _resolve_user(sv)
                        break
            if not local_speaker and "id" in kv:
                id_for_spk = _eval_str_node(kv["id"], str_consts)
                if id_for_spk and id_for_spk.strip().lower() in user_map:
                    local_speaker = user_map[id_for_spk.strip().lower()]

            msg_type = (_eval_str_node(kv["type"], str_consts) or "").strip().lower() if "type" in kv else ""
            if in_choices or msg_type in ("me", "player", "you"):
                local_speaker = user_map.get("you", "Player")
            elif msg_type == "them" and not local_speaker:
                local_speaker = _infer_speaker_from_id(local_scene_id, user_map)

            for k, v in pairs:
                if k is None or k in NON_DISPLAYABLE_DICT_KEYS:
                    continue
                if k == "choices" and isinstance(v, (ast.List, ast.Tuple)):
                    for ch_node in v.elts:
                        _walk_value(
                            ch_node, rel_p, block_start, container_name,
                            local_scene_id, local_scene_label, local_speaker,
                            in_choices=True, in_comments=False,
                        )
                    continue
                if k == "comments" and isinstance(v, (ast.List, ast.Tuple)):
                    for cm_node in v.elts:
                        _walk_value(
                            cm_node, rel_p, block_start, container_name,
                            local_scene_id, local_scene_label, local_speaker,
                            in_choices=False, in_comments=True,
                        )
                    continue
                if k == "posts" and isinstance(v, (ast.List, ast.Tuple)):
                    for p_node in v.elts:
                        _walk_value(
                            p_node, rel_p, block_start, container_name,
                            local_scene_id, local_scene_label, local_speaker,
                            in_choices=False, in_comments=False,
                        )
                    continue
                if k in ("options",) and isinstance(v, (ast.List, ast.Tuple)):
                    for opt_node in v.elts:
                        _walk_value(
                            opt_node, rel_p, block_start, container_name,
                            local_scene_id, local_scene_label, local_speaker,
                            in_choices=True, in_comments=False,
                        )
                    continue

                if k in DISPLAYABLE_DICT_KEYS:
                    s_val = _eval_str_node(v, str_consts)
                    if s_val is not None and _is_displayable_py_string(s_val, k):
                        # หลีกเลี่ยงการสกัดชื่อซ้ำจากตารางนิยามตัวละคร/รูปภาพอย่างเดียว (ตรวจจากโครงสร้างคีย์ล้วนๆ ไม่ระบุชื่อตัวแปร)
                        if k == "name":
                            has_rich_content = any(
                                ck in kv for ck in ("text", "caption", "posts", "bio", "title", "role", "desc", "description", "decisions", "tagline")
                            )
                            if len(kv) <= 4 and not has_rich_content:
                                continue
                        if in_choices:
                            role = "Choice/Story"
                        elif in_comments or msg_type in ("them", "me", "player", "you") or (k in ("text", "caption", "bio", "message", "body") and local_speaker):
                            role = "Dialogue/Story"
                        else:
                            role = "Narration/Story"
                        abs_line = block_start + getattr(v, "lineno", 1) - 1
                        items.append(PyDataItem(
                            original=s_val,
                            scene_id=local_scene_id,
                            scene_label=local_scene_label,
                            speaker=local_speaker if role != "Narration/Story" else "",
                            role=role,
                            source_file=rel_p,
                            source_line=abs_line,
                            key_name=k,
                        ))
                        continue

                if isinstance(v, (ast.Dict, ast.List, ast.Tuple)):
                    _walk_value(
                        v, rel_p, block_start, container_name,
                        local_scene_id, local_scene_label, local_speaker,
                        in_choices=in_choices, in_comments=in_comments,
                    )
        elif isinstance(val_node, (ast.List, ast.Tuple)):
            for idx, elt in enumerate(val_node.elts):
                sub_id = scene_id
                sub_label = scene_label
                if scene_id == container_name and isinstance(elt, ast.Dict):
                    sub_id = f"{container_name}:item_{idx + 1}"
                    sub_label = f"{container_name} #{idx + 1}"
                _walk_value(
                    elt, rel_p, block_start, container_name,
                    sub_id, sub_label, default_speaker,
                    in_choices=in_choices, in_comments=in_comments,
                )

    for rel_p, block_start, tree in parsed_blocks:
        for stmt in tree.body:
            if isinstance(stmt, ast.Assign) and len(stmt.targets) == 1 and isinstance(stmt.targets[0], ast.Name):
                var_name = stmt.targets[0].id
                if isinstance(stmt.value, ast.Dict):
                    for k_node, v_node in zip(stmt.value.keys, stmt.value.values):
                        if k_node is None:
                            continue
                        entry_key = _eval_str_node(k_node, str_consts) or f"entry_{getattr(v_node, 'lineno', 0)}"
                        sc_id = f"{var_name}:{entry_key}"
                        inf_spk = _infer_speaker_from_id(entry_key, user_map)
                        _walk_value(
                            v_node, rel_p, block_start, var_name,
                            sc_id, entry_key, inf_spk,
                        )
                elif isinstance(stmt.value, (ast.List, ast.Tuple)):
                    _walk_value(
                        stmt.value, rel_p, block_start, var_name,
                        var_name, var_name, "",
                    )
            elif isinstance(stmt, ast.Expr) and isinstance(stmt.value, ast.Call):
                # รองรับ Dict.update({...}) เช่น BEATS.update({...}) และฟังก์ชันลงทะเบียนตอน เช่น register_chapter(...)
                call = stmt.value
                fn_name = ""
                obj_name = ""
                if isinstance(call.func, ast.Name):
                    fn_name = call.func.id
                elif isinstance(call.func, ast.Attribute):
                    fn_name = call.func.attr
                    if isinstance(call.func.value, ast.Name):
                        obj_name = call.func.value.id
                if not fn_name:
                    continue
                if fn_name == "update" and call.args and isinstance(call.args[0], ast.Dict):
                    target_name = obj_name or "UPDATE"
                    for k_node, v_node in zip(call.args[0].keys, call.args[0].values):
                        if k_node is None:
                            continue
                        entry_key = _eval_str_node(k_node, str_consts) or f"entry_{getattr(v_node, 'lineno', 0)}"
                        sc_id = f"{target_name}:{entry_key}"
                        inf_spk = _infer_speaker_from_id(entry_key, user_map)
                        _walk_value(
                            v_node, rel_p, block_start, target_name,
                            sc_id, entry_key, inf_spk,
                        )
                    continue
                sc_label = fn_name
                if call.args:
                    arg0 = _eval_str_node(call.args[0], str_consts)
                    if arg0:
                        sc_label = f"{fn_name}_{arg0}"
                    elif isinstance(call.args[0], ast.Constant) and isinstance(call.args[0].value, int):
                        sc_label = f"{fn_name}_{call.args[0].value}"
                for kw in call.keywords:
                    if kw.arg and kw.arg in DISPLAYABLE_DICT_KEYS:
                        sv = _eval_str_node(kw.value, str_consts)
                        if sv and _is_displayable_py_string(sv, kw.arg):
                            abs_line = block_start + getattr(kw.value, "lineno", 1) - 1
                            items.append(PyDataItem(
                                original=sv,
                                scene_id=f"{fn_name}:{sc_label}",
                                scene_label=sc_label,
                                speaker="",
                                role="Narration/Story",
                                source_file=rel_p,
                                source_line=abs_line,
                                key_name=kw.arg,
                            ))
                    elif isinstance(kw.value, (ast.Dict, ast.List, ast.Tuple)):
                        _walk_value(
                            kw.value, rel_p, block_start, fn_name,
                            f"{fn_name}:{sc_label}", sc_label, "",
                        )

    return items, user_map


def sync_py_data_strings_to_tl(
    game_dir: str,
    lang_name: str = "Thai",
    apply: bool = True,
    resolver: Any = None,
) -> Tuple[int, int]:
    """
    สกัดสตริงแสดงผลจาก `init python:` ของเกมเข้าสู่ `game/tl/<lang_name>/atf_py_data.rpy`
    แบบ Idempotent (รักษาคำแปลเดิมที่มีอยู่แล้ว 100%)
    คืนค่า (total_unique_strings, newly_added_strings)
    """
    if not game_dir or not lang_name:
        return 0, 0
    tl_lang_dir = os.path.join(game_dir, "tl", lang_name)
    if not os.path.isdir(tl_lang_dir):
        return 0, 0

    items, _ = extract_py_data_items(game_dir, resolver=resolver)
    if not items:
        return 0, 0

    out_fp = os.path.join(tl_lang_dir, "atf_py_data.rpy")
    other_tl_strings: Set[str] = set()
    for root, _, files in os.walk(tl_lang_dir):
        for fn in files:
            if not fn.lower().endswith(".rpy"):
                continue
            # ให้ atf_py_data.rpy มีสิทธิ์เหนือ atf_extra_strings.rpy เพื่อไม่ให้คอมเมนต์/บทสนทนาติดอยู่ใน UI/System
            if fn.lower() in ("atf_extra_strings.rpy", "atf_glossary_names.rpy"):
                continue
            fp = os.path.join(root, fn)
            if os.path.abspath(fp) == os.path.abspath(out_fp):
                continue
            try:
                rel_tl = os.path.relpath(fp, tl_lang_dir).replace("\\", "/")
                for oe in RenpyTlParser.parse_tl_file(fp, rel_tl):
                    if oe.entry_type == "string" and oe.original:
                        other_tl_strings.add(oe.original)
            except Exception:
                continue

    existing_trans: Dict[str, str] = {}
    if os.path.exists(out_fp):
        try:
            existing_entries = RenpyTlParser.parse_tl_file(out_fp, "atf_py_data.rpy")
            for ee in existing_entries:
                if ee.entry_type == "string" and ee.original:
                    existing_trans[ee.original] = ee.initial or ee.original
        except Exception:
            existing_trans = {}

    unique_items: List[PyDataItem] = []
    seen_orig: Set[str] = set()
    for it in items:
        if it.original not in seen_orig and it.original not in other_tl_strings:
            seen_orig.add(it.original)
            unique_items.append(it)

    newly_added = sum(1 for it in unique_items if it.original not in existing_trans)
    if not apply:
        return len(unique_items), newly_added

    lines: List[str] = [
        "# [ATF] Auto-extracted Python Data-Driven Strings (init python: dicts/lists)\n",
        "# Do not edit block header manually; existing translations are preserved.\n",
        "\n",
        f"translate {lang_name} strings:\n",
        "\n",
    ]
    for it in unique_items:
        esc_old = RenpyTlParser.escape_renpy_str(it.original, quote='"')
        target_val = existing_trans.get(it.original, "")
        if not target_val:
            target_val = it.original
        esc_new = RenpyTlParser.escape_renpy_str(target_val, quote='"')
        lines.append(f"    # game/{it.source_file}:{it.source_line}\n")
        lines.append(f'    old "{esc_old}"\n')
        lines.append(f'    new "{esc_new}"\n')
        lines.append("\n")

    tmp_fp = out_fp + ".tmp"
    with open(tmp_fp, "w", encoding="utf-8", newline="") as f:
        f.writelines(lines)
    os.replace(tmp_fp, out_fp)
    return len(unique_items), newly_added
