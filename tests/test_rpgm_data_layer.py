# -*- coding: utf-8 -*-
"""ADR-038 ขั้น 6: ทดสอบ RPGM Native Data Layer ด้วยข้อมูลเกมจำลอง (ไม่พึ่งเกมจริง)"""
import csv
import hashlib
import json
import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from atf.rpgm import data_layer as dl  # noqa: E402
from atf.rpgm import lang_table  # noqa: E402


def cmd(code, *params, indent=0):
    return {"code": code, "indent": indent, "parameters": list(params)}


@pytest.fixture
def game(tmp_path):
    data = tmp_path / "data"
    data.mkdir()
    page = [cmd(101, "", 0, 0, 2), cmd(401, "\\N<ミユキ>おはよう"), cmd(401, "いい天気ね"),
            cmd(102, ["はい", "いいえ"], 1, 0, 2, 0), cmd(402, 0, "はい"), cmd(250, {"name": "効果音", "volume": 90}),
            cmd(356, "MveeChoices 4 卵=1|塩=2 pos=1"), cmd(108, "開発メモ"), cmd(0)]
    (data / "Map001.json").write_text(json.dumps({"displayName": "", "events": [None, {"name": "イベント", "pages": [{"list": page}]}]}, ensure_ascii=False), encoding="utf-8")
    (data / "Items.json").write_text(json.dumps([None, {"name": "薬草", "description": "回復する", "note": "<maxItems:1>メモ"}], ensure_ascii=False), encoding="utf-8")
    (data / "Gallery.json").write_text(json.dumps({"scenes": [{"title": "朝の場面", "bgm": {"name": "朝BGM"}}]}, ensure_ascii=False), encoding="utf-8")
    rules = tmp_path / "rules.json"
    rules.write_text(json.dumps({"shown_fields": [["Gallery", r"scenes/\d+/title"]], "shown_plugin_commands": ["MveeChoices "]}), encoding="utf-8")
    return str(data), dl.DisplayRules(str(rules)), tmp_path


def rows_of(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def write_rows(path, rows):
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)


def test_positions_and_displayable(game):
    data, rules, _ = game
    idx = dl.build_index(data, rules)
    got = {v[0]: (v[1], v[2]) for v in idx.values()}
    assert got["\\N<ミユキ>おはよう\nいい天気ね"] == ("Yes", "Dialogue")  # 401 ต่อกันรวมเป็นก้อนเดียว
    assert ("はい", "Yes", "Choice") in idx.values() and ("はい", "No", "ChoiceBranchLabel") in idx.values()
    assert got["効果音"] == ("No", "Resource") and got["開発メモ"][0] == "No"
    assert got["朝の場面"][0] == "Yes" and got["朝BGM"][0] == "No"  # กฎเฉพาะเกมจาก rules JSON
    assert got["<maxItems:1>メモ"][0] == "No" and got["薬草"][0] == "Yes"
    assert dl.atf_role("Items:#/description", "Yes") == "Description"


def test_round_trip_and_inject(game):
    data, rules, tmp = game
    raw = str(tmp / "raw.csv")
    dl.extract(data, raw, rules)
    with pytest.raises(FileExistsError):
        dl.extract(data, raw, rules)  # ไม่เขียนทับไฟล์ที่อาจมีคำแปลแล้ว
    assert dl.inject(data, [raw], str(tmp / "same"), rules) == {}
    for name in os.listdir(data):
        assert json.load(open(os.path.join(data, name), encoding="utf-8")) == json.load(open(tmp / "same" / name, encoding="utf-8"))

    rows = rows_of(raw)
    for r in rows:
        r["Initial"] = {"\\N<ミユキ>おはよう\nいい天気ね": "\\N<ミユキ>อรุณสวัสดิ์\nอากาศดี\nนะ", "効果音": "เสียง",
                        "朝の場面": "ฉากเช้า"}.get(r["Original"], "")
    write_rows(raw, rows)
    out = tmp / "out"
    dl.inject(data, [raw], str(out), rules)
    page = json.load(open(out / "Map001.json", encoding="utf-8"))["events"][1]["pages"][0]["list"]
    assert [c["parameters"][0] for c in page if c["code"] == 401] == ["\\N<ミユキ>อรุณสวัสดิ์", "อากาศดี", "นะ"]
    assert next(c for c in page if c["code"] == 250)["parameters"][0]["name"] == "効果音"  # แถว Displayable=No ไม่ถูกแตะแม้มีคำแปล
    assert json.load(open(out / "Gallery.json", encoding="utf-8"))["scenes"][0]["title"] == "ฉากเช้า"

    rows[0]["Original"] += "X"
    write_rows(raw, rows)
    with pytest.raises(ValueError):
        dl.inject(data, [raw], str(tmp / "bad"), rules)
    assert not (tmp / "bad").exists()  # ตรวจไม่ผ่าน = ไม่เขียนไฟล์ใดเลย
    with pytest.raises(ValueError):
        dl.inject(data, [raw], data, rules)


def test_mveelang_table(game):
    data, rules, tmp = game
    raw = str(tmp / "raw.csv")
    dl.extract(data, raw, rules)
    rows = rows_of(raw)
    tr = {"\\N<ミユキ>おはよう\nいい天気ね": "สวัสดี", "はい": "ใช่", "薬草": "สมุนไพร", "MveeChoices 4 卵=1|塩=2 pos=1": "MveeChoices 4 ไข่=1|เกลือ=2 pos=1"}
    for r in rows:
        r["Initial"] = tr.get(r["Original"], "")
    write_rows(raw, rows)
    table, stats = lang_table.build_mveelang(data, rules, [raw], [], "th", {"font": "Tahoma"})
    key = hashlib.sha1("\\N<ミユキ>おはよう\nいい天気ね".encode("utf-8")).hexdigest()[:12]
    assert table["blocks"] == {key: "สวัสดี"} and table["font"] == "Tahoma"
    assert table["choices"] == {"c:" + hashlib.sha1("はい".encode("utf-8")).hexdigest()[:12]: "ใช่"}
    assert table["strings"] == {"薬草": "สมุนไพร", "卵": "ไข่", "塩": "เกลือ"} and stats["mismatch"] == 0

    for r in rows:  # กฎเปลี่ยนจนเลขแถวเลื่อน: ยังจับคู่ด้วยข้อความในไฟล์เดียวกันได้
        r["Row"] = str(int(r["Row"]) + 1)
    write_rows(raw, rows)
    table2, stats2 = lang_table.build_mveelang(data, rules, [raw], [], "th", {})
    assert table2["blocks"] == table["blocks"] and table2["strings"] == table["strings"]
    assert stats2["mismatch"] == 2 and stats2["row_shifted"] > 0  # はい = ตัวเลือก+ป้าย 402 (สองบทบาท) ไม่เดา


def test_runtime_plugin_added_to_patch_without_touching_game(tmp_path):
    from atf.tools.inject_plugin_texts import PluginASTParser
    game_js = tmp_path / "plugins.js"
    game_js.write_text('var $plugins =\n[\n{"name":"MveeLang","status":true,"description":"","parameters":{}}\n];\n', encoding="utf-8")
    before = game_js.read_bytes()
    settings = {"lang": "th", "label": "ไทย", "output": "www/data/lang/th.json"}
    for _ in range(2):  # รันซ้ำต้องไม่เพิ่มรายการซ้ำ
        plugin_out, plugins_out = lang_table.write_runtime_plugin(str(game_js), str(tmp_path / "patch"), settings)
    assert game_js.read_bytes() == before
    names = [p["name"] for p in PluginASTParser.parse_plugins_file(plugins_out)]
    assert names == ["MveeLang", lang_table.RUNTIME_PLUGIN]
    entry = PluginASTParser.parse_plugins_file(plugins_out)[-1]
    assert entry["parameters"]["file"] == "data/lang/th.json" and entry["parameters"]["label"] == "ไทย"
    assert os.path.getsize(plugin_out) > 500
