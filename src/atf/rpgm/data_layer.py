#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
RPG Maker MV/MZ Native Data Layer (ADR-038 ขั้น 6)
=================================================
อ่าน/เขียน `www/data/*.json` เองโดยไม่ต้องใช้ Translator++

- walk order ตายตัว: แถวที่ k ของไฟล์ = Row k+2 (แถว 1 คือ Header) — แบบเดียวกับ CSV ของ Translator++
- 401/405 ที่ต่อกันรวมเป็นก้อนเดียว (คั่นด้วย \\n); ตอน inject จำนวนบรรทัดเปลี่ยนได้
- Displayable/Role ตัดสินตาม **ตำแหน่ง** (event code / JSON path) ไม่ใช่ตามตัวข้อความ
- ค่าเฉพาะเกม (ไฟล์ JSON พิเศษ, plugin command ที่แสดงผล) มาจาก rules JSON ของโปรเจกต์เท่านั้น
  ดู `templates/rpgm_display_rules.template.json`
"""
import csv
import glob
import json
import os
import re
from typing import Any, Callable, Dict, List, Optional, Tuple

RAW_HEADER = ["Original", "Initial", "Filename", "Row", "Note"]
NEW_FILE_NOTE = "ไฟล์ใหม่"
# ข้อความที่มีอักษรญี่ปุ่น/จีน/full-width ถูกถอดเสมอ (ส่วนที่ไม่แสดงผลได้ Displayable=No)
CJK = re.compile(r"[　-ヿ㐀-鿿＀-￯]")

# ช่องฐานข้อมูลมาตรฐานของ RPG Maker ที่เอนจินวาดขึ้นจอ (ไม่ขึ้นกับเกม)
ENGINE_SHOWN_FIELDS: List[Tuple[str, str]] = [
    (r"Actors", r"\d+/(name|nickname|profile)"),
    (r"(Items|Weapons|Armors|Skills|States|Enemies|Classes)", r"\d+/(name|description|message[1-4])"),
    (r"System", r"(gameTitle|currencyUnit|terms/.*|elements/\d+|(equip|skill|weapon|armor)Types/\d+)"),
    (r"Map\d+", r"displayName"),  # ชื่อแผนที่ที่เอนจินแสดงตอนเข้าแผนที่
]
CMD_ROLE = {
    101: "Message Speaker Name", 401: "Dialogue", 405: "ScrollText", 102: "Choice", 402: "ChoiceBranchLabel",
    108: "Comment", 408: "Comment", 355: "Script", 655: "Script", 356: "PluginCommand", 357: "PluginCommand",
    320: "ActorName", 324: "ActorNickname", 325: "ActorProfile",
}
CMD_SHOWN = {101, 401, 405, 102, 320, 324, 325}  # 101 = ชื่อผู้พูดของ MZ (parameters[4])

Entry = Tuple[str, str, str, Callable[[str], None]]  # (text, Displayable, Role, setter)


class DisplayRules:
    """กฎ Displayable = มาตรฐานเอนจิน + ส่วนเฉพาะเกมจาก rules JSON"""

    def __init__(self, rules_path: Optional[str] = None):
        data: Dict[str, Any] = {}
        if rules_path:
            with open(rules_path, "r", encoding="utf-8-sig") as f:
                data = json.load(f)
        fields = ENGINE_SHOWN_FIELDS + [tuple(x) for x in data.get("shown_fields", [])]
        self.fields = [(re.compile(f + r"$"), re.compile(p + r"$")) for f, p in fields]
        self.plugin_prefixes = tuple(data.get("shown_plugin_commands", []))

    def field_shown(self, filename: str, path: str) -> bool:
        return any(f.match(filename) and p.match(path) for f, p in self.fields)

    def command_shown(self, code: int, text: str) -> bool:
        if code in CMD_SHOWN:
            return True
        return code in (356, 357) and bool(self.plugin_prefixes) and text.startswith(self.plugin_prefixes)


def _is_cmd(o: Any) -> bool:
    return isinstance(o, dict) and "code" in o and "parameters" in o and "indent" in o


def entries(filename: str, root: Any, rules: DisplayRules) -> List[Entry]:
    """ทุกข้อความที่ต้องลง CSV ตามลำดับ walk ที่ตายตัว"""
    out: List[Entry] = []

    def leaf(text: Any, shown: bool, role: str, setter: Callable[[str], None]) -> None:
        if isinstance(text, str) and text and (shown or CJK.search(text)):
            out.append((text, "Yes" if shown else "No", role, setter))

    def walk_params(o: Any, cmd: Dict[str, Any], parent: Any, key: Any) -> None:
        if isinstance(o, str):
            code = cmd["code"]
            leaf(o, rules.command_shown(code, o), CMD_ROLE.get(code, "Resource"),
                 lambda v, p=parent, k=key: p.__setitem__(k, v))
        elif isinstance(o, (list, dict)):
            for k, v in (o.items() if isinstance(o, dict) else enumerate(o)):
                walk_params(v, cmd, o, k)

    def walk(o: Any, path: List[str], parent: Any = None, key: Any = None) -> None:
        if isinstance(o, list) and o and all(_is_cmd(c) for c in o):
            i = 0
            while i < len(o):
                c = o[i]
                if c["code"] in (401, 405):
                    j = i
                    while j < len(o) and o[j]["code"] == c["code"]:
                        j += 1
                    text = "\n".join(str(x["parameters"][0]) for x in o[i:j])

                    def set_block(v: str, lst=o, s=i, n=j - i, code=c["code"], ind=c["indent"]) -> None:
                        lst[s:s + n] = [{"code": code, "indent": ind, "parameters": [ln]} for ln in v.split("\n")]
                    leaf(text, True, CMD_ROLE[c["code"]], set_block)
                    i = j
                else:
                    if c["code"] == 101 and len(c["parameters"]) > 4:  # MZ: ชื่อผู้พูดอยู่ที่ index 4 เท่านั้น
                        leaf(c["parameters"][4], True, CMD_ROLE[101],
                             lambda v, p=c["parameters"]: p.__setitem__(4, v))
                    elif c["code"] != 101:
                        walk_params(c["parameters"], c, c, "parameters")
                    i += 1
        elif isinstance(o, (list, dict)):
            for k, v in (o.items() if isinstance(o, dict) else enumerate(o)):
                walk(v, path + [str(k)], o, k)
        elif isinstance(o, str) and parent is not None:
            p = "/".join(path)
            leaf(o, rules.field_shown(filename, p), filename + ":" + re.sub(r"\d+", "#", p),
                 lambda v, pa=parent, k=key: pa.__setitem__(k, v))

    walk(root, [])
    return out


def _load(path: str) -> Any:
    with open(path, "r", encoding="utf-8-sig") as f:
        return json.load(f)


def _json_files(data_dir: str) -> List[str]:
    return sorted(glob.glob(os.path.join(glob.escape(data_dir), "*.json")))


def build_index(data_dir: str, rules: DisplayRules) -> Dict[Tuple[str, int], Tuple[str, str, str]]:
    """(Filename, Row) -> (Original, Displayable, Role) สำหรับให้ Stage อื่นค้นตามตำแหน่ง"""
    index = {}
    for path in _json_files(data_dir):
        name = os.path.splitext(os.path.basename(path))[0]
        for n, (text, shown, role, _) in enumerate(entries(name, _load(path), rules), start=2):
            index[(name, n)] = (text, shown, role)
    return index


def extract(data_dir: str, out_csv: str, rules: DisplayRules) -> int:
    """เขียน CSV 5 คอลัมน์รูปแบบเดียวกับ Translator++ (raw_pre_csv) — ไฟล์เดียวรวมทุก JSON"""
    if os.path.exists(out_csv):
        raise FileExistsError(f"{out_csv} มีอยู่แล้ว — ไม่เขียนทับไฟล์คำแปล ให้ระบุไฟล์ใหม่หรือย้ายไฟล์เดิมออกก่อน")
    rows = 0
    os.makedirs(os.path.dirname(os.path.abspath(out_csv)), exist_ok=True)
    with open(out_csv, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(RAW_HEADER)
        for path in _json_files(data_dir):
            name = os.path.splitext(os.path.basename(path))[0]
            for n, (text, _, _, _) in enumerate(entries(name, _load(path), rules), start=2):
                w.writerow([text, "", name, n, NEW_FILE_NOTE])
                rows += 1
    return rows


def read_translations(csv_paths: List[str]) -> Dict[str, Dict[int, Tuple[str, str]]]:
    """อ่าน CSV ใดก็ได้ที่มีหัวคอลัมน์ Original/Initial/Filename/Row -> {file: {row: (orig, initial)}}"""
    table: Dict[str, Dict[int, Tuple[str, str]]] = {}
    for p in csv_paths:
        with open(p, "r", encoding="utf-8-sig", newline="") as f:
            for r in csv.DictReader(f):
                if not (r.get("Filename") and str(r.get("Row", "")).isdigit()):
                    continue
                orig = (r.get("Original") or "").replace("\r\n", "\n")
                init = (r.get("Initial") or "").replace("\r\n", "\n")
                table.setdefault(r["Filename"], {})[int(r["Row"])] = (orig, init)
    return table


def inject(orig_data_dir: str, csv_paths: List[str], out_dir: str, rules: DisplayRules) -> Dict[str, int]:
    """เขียนคำแปลกลับ JSON ลง out_dir (ห้ามเป็นโฟลเดอร์ต้นฉบับ) — หยุดทั้งหมดถ้า Original ไม่ตรงแม้แถวเดียว
    แถว Displayable=No จะไม่ถูกแตะแม้มีค่าใน Initial (ชื่อไฟล์/สคริปต์/คอมเมนต์ที่ถูกแปลทำให้เกมพัง)"""
    if os.path.abspath(orig_data_dir) == os.path.abspath(out_dir):
        raise ValueError("out_dir ต้องไม่ใช่โฟลเดอร์ต้นฉบับ: inject ต้องอ่านจาก JSON ที่ยังไม่แปลเสมอ")
    table = read_translations(csv_paths)
    plans = []
    for path in _json_files(orig_data_dir):
        name = os.path.splitext(os.path.basename(path))[0]
        root = _load(path)
        rows = entries(name, root, rules)
        todo = []
        for row, (orig, init) in sorted(table.get(name, {}).items()):
            i = row - 2
            if not 0 <= i < len(rows) or rows[i][0] != orig:
                raise ValueError(f"{name} Row {row}: Original ไม่ตรงกับข้อความในเกม — "
                                 f"CSV มาจากเกมเวอร์ชันอื่นหรือ {orig_data_dir} ถูกแปลไปแล้ว (ไม่มีไฟล์ใดถูกเขียน)")
            if init and init != orig and rows[i][1] == "Yes":
                todo.append((i, rows[i][3], init))
        plans.append((name, root, todo))
    os.makedirs(out_dir, exist_ok=True)
    done = {}
    for name, root, todo in plans:  # ตรวจครบทุกไฟล์ก่อน แล้วจึงเขียน
        for _, setter, text in sorted(todo, key=lambda t: t[0], reverse=True):  # ท้ายไปหน้า: splice ไม่ทำให้ index ก่อนหน้าเลื่อน
            setter(text)
        with open(os.path.join(out_dir, name + ".json"), "w", encoding="utf-8", newline="") as f:
            json.dump(root, f, ensure_ascii=False, separators=(",", ":"))
        if todo:
            done[name] = len(todo)
    return done


_ATF_CMD_ROLE = {
    "Dialogue": "Dialogue/Story", "ScrollText": "Dialogue/Story", "Choice": "Choices Option",
    "ChoiceBranchLabel": "Choice Branch", "Comment": "Developer Comment", "Script": "Script Code",
    "Resource": "Asset Name", "ActorName": "Change Name", "ActorNickname": "Change Nickname",
    "ActorProfile": "Change Profile", "Message Speaker Name": "Message Speaker Name",
}


def atf_role(role: str, shown: str) -> str:
    """แปลง Role ของ native layer เป็นคำศัพท์ Role ที่ Stage อื่นของ ATF ใช้ (GameDisplayableEngine.ROLE_PRIORITY)"""
    if role == "PluginCommand":
        return "Plugin Dialogue" if shown == "Yes" else "Plugin Command"
    if role in _ATF_CMD_ROLE:
        return _ATF_CMD_ROLE[role]
    filename, _, path = role.partition(":")
    leaf = path.rsplit("/", 1)[-1]
    if shown != "Yes":
        return "Event Name" if leaf == "name" and filename.startswith("Map") else f"Field: {leaf}"
    if filename == "System":
        return "Game Title" if leaf == "gameTitle" else "System Term"
    return {"name": "Entity Name", "nickname": "Entity Name", "description": "Description",
            "profile": "Profile"}.get(leaf, "Battle Message" if leaf.startswith("message") else "System Term")
