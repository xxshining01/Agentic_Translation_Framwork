#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Game Language Table Exporter (ADR-038 ขั้น 6)
============================================
สร้างตารางภาษาสำหรับเกม RPG Maker ที่มีระบบเปลี่ยนภาษาในตัว จากคำแปลใน CSV ของ ATF
โดยไม่แตะ `www/data/*.json` ต้นฉบับ

รูปแบบที่รองรับ (`format` ใน rules JSON หัวข้อ `lang_table`):
- "mveelang": `{"lang", "blocks": {sha1[:12] ของข้อความ 101+401 ทั้งก้อน}, "choices": {"c:"+sha1[:12]},
               "strings": {ข้อความต้นฉบับ: คำแปล}, "font", "fontFirst"}`
"""
import csv
import hashlib
import json
import os
import shutil
import re
from typing import Any, Dict, List, Tuple

from atf.rpgm.data_layer import CJK, DisplayRules, build_index, read_translations


def sha12(text: str) -> str:
    return hashlib.sha1(text.encode("utf-8")).hexdigest()[:12]


def _plugin_command_pairs(orig: str, init: str) -> List[Tuple[str, str]]:
    """จับคู่ป้ายข้อความใน plugin command ที่แปลแล้ว (เช่น `Cmd 4 ก=1|ข=2 pos=1`) ทีละ token
    คืนเฉพาะคู่ที่โครงสร้างตรงกัน — คำแปลที่เปลี่ยนโครงสร้างคำสั่งจะไม่ถูกใช้"""
    pairs = []
    o_tok, t_tok = orig.split(" "), init.split(" ")
    if len(o_tok) != len(t_tok):
        return _labeled_list_pairs(orig, init)  # คำแปลมีเว้นวรรคในป้าย (เช่น "ไข่ 1 แพ็ก"): จับคู่ทีละรายการ ป้าย=ค่า แทน
    for o, t in zip(o_tok, t_tok):
        o_parts, t_parts = o.split("|"), t.split("|")
        if len(o_parts) != len(t_parts):
            continue
        for op, tp in zip(o_parts, t_parts):
            ol, tl = op.split("=", 1)[0], tp.split("=", 1)[0]
            if CJK.search(ol) and ol != tl:
                pairs.append((ol, tl))
    return pairs


def _labeled_list_pairs(orig: str, init: str) -> List[Tuple[str, str]]:
    """รายการ `ป้าย=ค่า|ป้าย=ค่า` ที่ป้ายแปลแล้วมีเว้นวรรค: จับคู่ทีละรายการ เมื่อจำนวนรายการเท่ากัน และส่วนหลัง `=`
    (ค่า + อาร์กิวเมนต์ที่ตามมา) ตรงกันทุกตัวอักษร — ตัดคำหน้าที่เหมือนกัน (ชื่อคำสั่ง/เลขตัวแปร) ออกจากป้าย"""
    o_seg, t_seg = orig.split("|"), init.split("|")
    if len(o_seg) != len(t_seg):
        return []
    pairs = []
    for o, t in zip(o_seg, t_seg):
        if "=" not in o or "=" not in t or o.split("=", 1)[1] != t.split("=", 1)[1]:
            return []
        ol, tl = o.split("=", 1)[0].split(" "), t.split("=", 1)[0].split(" ")
        while ol and tl and ol[0] == tl[0]:
            ol.pop(0)
            tl.pop(0)
        o_lab, t_lab = " ".join(ol), " ".join(tl)
        if CJK.search(o_lab) and t_lab and o_lab != t_lab:
            pairs.append((o_lab, t_lab))
    return pairs


def _list_part_pairs(orig: str, init: str) -> List[Tuple[str, str]]:
    """ค่าที่ปลั๊กอินแยกด้วย | หรือ , ก่อนวาด (เช่น `item|持ち物|icon_bag|...`, `朝,昼,夕,夜`): จับคู่ทีละส่วน
    เมื่อจำนวนส่วนเท่ากัน — ตารางภาษาค้นด้วยข้อความที่ถูกวาดจริง ซึ่งเป็นส่วนย่อย ไม่ใช่ทั้งก้อน"""
    for sep in ("|", ","):
        if sep in orig and "\n" not in orig:
            o_parts, t_parts = orig.split(sep), init.split(sep)
            if len(o_parts) == len(t_parts):
                return [(o.strip(), t.strip()) for o, t in zip(o_parts, t_parts)
                        if CJK.search(o) and t.strip() and o.strip() != t.strip()]
    return []


_PLACEHOLDER = re.compile(r"\$\d")


def build_mveelang(data_dir: str, rules: DisplayRules, data_csvs: List[str], extra_csvs: List[str],
                   lang: str, settings: Dict[str, Any]) -> Tuple[Dict[str, Any], Dict[str, int]]:
    """คืน (ตารางภาษา, สถิติ). data_csvs = CSV ที่มี Filename/Row ตรงกับ www/data; extra_csvs = ตารางอื่น
    (เช่น plugins_texts.csv) ที่ใช้เฉพาะแถว Displayable=Yes เป็น strings"""
    index = build_index(data_dir, rules)
    table = {"lang": lang, "blocks": {}, "choices": {}, "strings": {}}
    for k in ("font", "fontFirst"):
        if k in settings:
            table[k] = settings[k]
    stats = {"blocks": 0, "choices": 0, "strings": 0, "conflicts": 0, "mismatch": 0}

    def put_string(o: str, t: str, split: bool = True) -> None:
        prev = table["strings"].get(o)
        if prev is None:
            table["strings"][o] = t
            stats["strings"] += 1
        elif prev != t:
            stats["conflicts"] += 1  # ต้นฉบับเดียวกันแปลต่างกัน: เก็บคำแรก (strings จับคู่ด้วยตัวข้อความ)
            if len(stats.setdefault("conflict_examples", [])) < 5:
                stats["conflict_examples"].append(o[:40])
        if split:
            for po, pt in _list_part_pairs(o, t):
                if po not in table["strings"]:
                    put_string(po, pt, split=False)

    # เลขแถวเลื่อนได้เมื่อกฎการแสดงผลเปลี่ยน (เพิ่ม shown field ที่ไม่ใช่ภาษาญี่ปุ่น เช่นชื่อแผนที่ "BAR"):
    # ถ้าเลขแถวไม่ตรง ให้หาข้อความเดียวกันในไฟล์เดียวกันแทน (ตารางภาษาจับคู่ด้วยตัวข้อความอยู่แล้ว)
    by_text: Dict[Tuple[str, str], set] = {}
    for (fname, _), (text, shown, role) in index.items():
        by_text.setdefault((fname, text), set()).add((text, shown, role))
    for fname, rows in read_translations(data_csvs).items():
        for row, (orig, init) in rows.items():
            hit = index.get((fname, row))
            if hit is None or hit[0] != orig:
                same = by_text.get((fname, orig), set())
                if len(same) != 1:
                    stats["mismatch"] += 1  # ไม่มีข้อความนี้ใน data ปัจจุบัน (หรือมีหลายแบบ): ข้ามแถวนี้
                    continue
                hit = next(iter(same))
                stats["row_shifted"] = stats.get("row_shifted", 0) + 1
            _, shown, role = hit
            if shown != "Yes" or not init or init == orig:
                continue
            if role in ("Dialogue", "ScrollText"):
                table["blocks"][sha12(orig)] = init
                stats["blocks"] += 1
            elif role == "Choice":
                table["choices"]["c:" + sha12(orig)] = init
                stats["choices"] += 1
            elif role == "PluginCommand":
                for o, t in _plugin_command_pairs(orig, init):
                    put_string(o, t)
            else:
                put_string(orig, init)

    for p in extra_csvs:
        with open(p, "r", encoding="utf-8-sig", newline="") as f:
            for r in csv.DictReader(f):
                orig = (r.get("Original") or "").replace("\r\n", "\n")
                init = (r.get("Initial") or "").replace("\r\n", "\n")
                if (r.get("Displayable") or "Yes").strip().lower() == "no" or not init or init == orig or not CJK.search(orig):
                    continue
                if (r.get("Role") or "") == "UI/Pattern":  # Original = รูปที่อ่านได้ ($1日目、朝), Note = regex จริง
                    if sorted(_PLACEHOLDER.findall(init)) == sorted(_PLACEHOLDER.findall(orig)) and r.get("Note"):
                        table.setdefault("patterns", []).append([r["Note"], init])
                        stats["patterns"] = stats.get("patterns", 0) + 1
                    else:
                        stats["pattern_rejected"] = stats.get("pattern_rejected", 0) + 1  # คำแปลทำ $n หาย/เกิน
                    continue
                put_string(orig, init)
    pats, frags = runtime_join_patterns(data_dir, table["strings"])
    if pats:
        table.setdefault("patterns", []).extend(pats)
        table.setdefault("frags", {}).update(frags)
        stats["runtime_joins"] = len(pats)
    return table, stats


_JOIN = re.compile(r"""[\w$.\])]\s*\+\s*(['"])([^'"\\\n]{1,4})\1\s*\+\s*[\w$(]""")
_DATA_SRC = re.compile(r"""src\s*:\s*['"]([\w.\-]+\.json)['"]""")


def _js_re_escape(text: str) -> str:
    return re.sub(r"[.*+?^${}()|\[\]\\/]", lambda m: "\\" + m.group(0), text)


def runtime_join_patterns(data_dir: str, strings: Dict[str, str]) -> Tuple[List[List[str]], Dict[str, str]]:
    """ปลั๊กอินที่เอาค่าจากไฟล์ข้อมูลของตัวเองมาต่อกันตอนเล่น (เช่น `a + 'と' + b` -> 「お醤油とお砂糖」) สร้างข้อความ
    ที่ไม่มีในตารางแปล: หาจากโค้ด JS เอง -> pattern `(ค่า|ค่า)<ตัวเชื่อม>(ค่า|ค่า)` -> `$1<คำแปลตัวเชื่อม>$2`
    (ไม่ผูกต้นและท้าย ใช้ได้ทั้งตัวเลือกและในประโยคที่ปลั๊กอินแทรกคำ) + frags ของค่าทุกตัว (คำ 1 ตัวอักษรก็แปลได้)"""
    plugins_dir = os.path.join(os.path.dirname(os.path.abspath(data_dir)), "js", "plugins")
    pats: List[List[str]] = []
    frags: Dict[str, str] = {}
    if not os.path.isdir(plugins_dir):
        return pats, frags
    for fn in sorted(os.listdir(plugins_dir)):
        if not fn.endswith(".js"):
            continue
        with open(os.path.join(plugins_dir, fn), encoding="utf-8", errors="ignore") as f:
            js = f.read()
        joins = {m.group(2) for m in _JOIN.finditer(js) if CJK.search(m.group(2)) and strings.get(m.group(2))}
        srcs = set(_DATA_SRC.findall(js))
        if not joins or not srcs:
            continue
        vocab = set()
        for src in srcs:
            path = os.path.join(data_dir, src)
            if not os.path.exists(path):
                continue
            with open(path, encoding="utf-8-sig") as f:
                stack = [json.load(f)]
            while stack:  # ค่าข้อความทุกตัวในไฟล์ที่แปลแล้วและไม่มีตัวเชื่อมอยู่ในตัว
                o = stack.pop()
                if isinstance(o, dict):
                    stack.extend(o.values())
                elif isinstance(o, list):
                    stack.extend(o)
                elif isinstance(o, str) and strings.get(o) and CJK.search(o) and not any(j in o for j in joins):
                    vocab.add(o)
        if not vocab:
            continue
        alt = "|".join(_js_re_escape(v) for v in sorted(vocab, key=len, reverse=True))
        for j in sorted(joins):
            pats.append([f"({alt}){_js_re_escape(j)}({alt})", f"$1{strings[j]}$2"])
        frags.update({v: strings[v] for v in vocab})
    return pats, frags


_THAI_RUN = re.compile(r"[฀-๿]+")
ZWSP = "​"
_BRACKETED = re.compile(r"(<[^<>]*>|\[[^\[\]]*\])")


def glossary_words(paths) -> set:
    """ค่า "th" ทุกตัวใน glossary (ชื่อตัวละคร/สถานที่/ศัพท์) = คำที่ห้ามตัดกลางคำ"""
    words = set()

    def walk(o):
        if isinstance(o, dict):
            v = o.get("th")
            if isinstance(v, str) and _THAI_RUN.fullmatch(v):
                words.add(v)
            for x in o.values():
                walk(x)
        elif isinstance(o, list):
            for x in o:
                walk(x)

    for p in paths:
        if p and os.path.exists(p):
            with open(p, "r", encoding="utf-8-sig") as f:
                walk(json.load(f))
    return words


def add_thai_word_breaks(table: Dict[str, Any], keep_words=()) -> int:
    """ใส่ U+200B (มองไม่เห็น) ระหว่างคำไทยในคำแปลทุกค่า ให้ ATF_ThaiSupport ตัดบรรทัดตรงรอยต่อคำได้
    (ภาษาไทยไม่เว้นวรรคระหว่างคำ) — ไม่แตะคีย์ ไม่ตัดกลาง keep_words และไม่ทำอะไรถ้าไม่มี pythainlp"""
    try:
        from pythainlp.corpus.common import thai_words
        from pythainlp.tokenize import word_tokenize
        from pythainlp.util import dict_trie
    except ImportError:
        return 0
    trie = dict_trie(set(thai_words()) | set(keep_words)) if keep_words else None

    def brk(text: str) -> str:  # ไม่แตะข้อความใน <...> [...] (ชื่อใน \N<..> / พารามิเตอร์โค้ด ที่ปลั๊กอินอื่นอาจใช้จับคู่)
        parts = _BRACKETED.split(text.replace(ZWSP, ""))
        return "".join(p if i % 2 else _THAI_RUN.sub(
            lambda m: ZWSP.join(word_tokenize(m.group(0), custom_dict=trie, engine="newmm", keep_whitespace=True)), p)
            for i, p in enumerate(parts))

    n = 0
    for sec in ("blocks", "choices", "strings", "frags"):
        for k, v in (table.get(sec) or {}).items():
            if isinstance(v, str):
                table[sec][k] = brk(v)
                n += 1
    for pat in table.get("patterns") or []:
        pat[1] = brk(pat[1])
    return n


def write_table(table: Dict[str, Any], out_path: str) -> None:
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    tmp = out_path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(table, f, ensure_ascii=False, indent=1)
    os.replace(tmp, out_path)


RUNTIME_PLUGIN = "ATF_ThaiSupport"
CREDITS_IMAGE = "img/atf_donate_cover.jpg"


def write_runtime_plugin(game_plugins_js: str, patch_dir: str, settings: Dict[str, Any],
                         credits_image: str = "") -> Tuple[str, str]:
    """credits_image = ภาพเครดิตที่แสดงตอนเปิดเกม (ว่าง = ไม่แสดง และเอาภาพเดิมออกจาก patch)
    คัดลอกปลั๊กอินภาษาไทยไป patch/www/js/plugins/ และเขียน plugins.js ที่มีรายการปลั๊กอินนี้ต่อท้าย
    (อ่าน plugins.js ใน patch ถ้ามีอยู่แล้ว ไม่อย่างนั้นอ่านของเกม; ไม่แก้ไฟล์ของเกมเอง)"""
    from atf.tools.inject_plugin_texts import PluginASTParser

    js_dir = os.path.join(patch_dir, "www", "js")
    plugin_out = os.path.join(js_dir, "plugins", RUNTIME_PLUGIN + ".js")
    os.makedirs(os.path.dirname(plugin_out), exist_ok=True)
    shutil.copyfile(os.path.join(os.path.dirname(__file__), "assets", RUNTIME_PLUGIN + ".js"), plugin_out)

    cover = os.path.join(patch_dir, "www", *CREDITS_IMAGE.split("/"))
    if credits_image:
        os.makedirs(os.path.dirname(cover), exist_ok=True)
        shutil.copyfile(credits_image, cover)
    elif os.path.exists(cover):
        os.remove(cover)

    plugins_out = os.path.join(js_dir, "plugins.js")
    src = plugins_out if os.path.exists(plugins_out) else game_plugins_js
    plugins = PluginASTParser.parse_plugins_file(src)
    lang = str(settings.get("lang", "th"))
    entry = {
        "name": RUNTIME_PLUGIN,
        "status": True,
        "description": "ATF: Thai text clusters + language registration",
        "parameters": {
            "langId": lang,
            "label": str(settings.get("label", lang)),
            "file": "data/lang/" + os.path.basename(str(settings.get("output", "www/data/lang/" + lang + ".json"))),
            "fontFace": str(settings.get("font_face", "ATFThai")),
            "fontFile": str(settings.get("font_file", "ATFThai.ttf")),
            "credits": CREDITS_IMAGE if credits_image else "",
        },
    }
    plugins = [p for p in plugins if p.get("name") != RUNTIME_PLUGIN] + [entry]  # ท้ายสุด = ครอบปลั๊กอินอื่นทั้งหมด
    with open(plugins_out, "w", encoding="utf-8") as f:
        f.write(PluginASTParser.serialize_plugins_file(plugins))
    return plugin_out, plugins_out
