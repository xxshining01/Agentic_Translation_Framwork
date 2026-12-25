# -*- coding: utf-8 -*-
"""ข้อความ UI ที่เขียนไว้ในโค้ดปลั๊กอิน (www/js/plugins/*.js) + pattern จากตารางภาษาของเกม -> plugins_texts.csv -> ตารางภาษา"""
import csv
import json
import os

import pytest

from atf.rpgm import lang_table
from atf.tools import extract_plugin_texts as ep

JS = r'''// コメント 'ダメ'
/* 'これも' */
var re = /['"]/g, half = y / 2;
var SLOTS = ['item|持ち物|icon_bag|持っているアイテムを見る'];
var PHASES = String(prm.phaseNames || '朝,昼,夕,夜').split(',');
this.drawText('お弁当 ' + n + ' 個♪', 0, 0);
var KANA = { 'か': ['ka'], 'きゃ': ['kya'] };
if (cmd === '透明') {}
console.warn('[Mvee] 読めない: ' + e);
var STAND = 'stand/ミユキ_通常';
var LIST = 'お風呂:おふろ,洗濯:せんたく,';
this.drawText('「' + hint + '」');
var hint = `残り ${n} 個`;
'''


def test_js_literals_skip_comments_regex_and_templates():
    got = [(t, tpl) for _, t, tpl, _, _ in ep.js_string_literals(JS) if ep.CJK_RE.search(t)]
    texts = [t for t, _ in got]
    assert "ダメ" not in texts and "これも" not in texts  # อยู่ในคอมเมนต์
    assert "item|持ち物|icon_bag|持っているアイテムを見る" in texts and "お弁当 " in texts
    assert ("残り ${n} 個", True) in got  # template ที่มี ${} ถูกทำเครื่องหมาย ไม่ถูกส่งแปล
    assert ep._js_unescape(r"a\nbあ\'") == "a\nbあ'"


def test_classification_reasons():
    by_text = {}
    for _, t, _, s, e in ep.js_string_literals(JS):
        by_text[t] = ep.classify_js_literal(JS, s, e, t)
    assert by_text["item|持ち物|icon_bag|持っているアイテムを見る"] == (True, "shown")
    assert by_text["お弁当 "] == (True, "shown")
    assert by_text["か"][1] == "object key" and by_text["きゃ"][1] == "object key"
    assert by_text["透明"][1] == "compared as a keyword"
    assert by_text["[Mvee] 読めない: "][1] == "debug/error message"
    assert by_text["stand/ミユキ_通常"][1] == "file/resource path"
    assert by_text["お風呂:おふろ,洗濯:せんたく,"][1] == "text:reading table"
    assert by_text["「"][1] == "punctuation only"


def test_pattern_display_form():
    assert ep.pattern_display_form(r"^(\d+)日目、朝$") == "$1日目、朝"
    assert ep.pattern_display_form(r"^成功  \+(\d+)p  \+(\d+)G$") == "成功  +$1p  +$2G"
    assert ep.pattern_display_form(r"^(.*)（正解は (.+) の(\d+)%OFF）$") == "$1（正解は $2 の$3%OFF）"
    assert ep.pattern_display_form(r"^\d+日$") is None  # regex นอกกลุ่ม: แปลงเป็นข้อความไม่ได้ ไม่ส่งแปล


def _game(tmp_path, csv_rows=None):
    www = tmp_path / "www"
    (www / "js" / "plugins").mkdir(parents=True)
    (www / "data" / "lang").mkdir(parents=True)
    (www / "js" / "plugins.js").write_text(
        'var $plugins =\n[\n{"name":"MveeHud","status":true,"description":"","parameters":{"title":"メニュー"}},\n'
        '{"name":"MveeOff","status":false,"description":"","parameters":{}}\n];\n', encoding="utf-8")
    (www / "js" / "plugins" / "MveeHud.js").write_text(JS, encoding="utf-8")
    (www / "js" / "plugins" / "MveeOff.js").write_text("this.drawText('使わない');", encoding="utf-8")
    ref = {"strings": {"お弁当 ": "Bento "}, "patterns": [[r"^(\d+)日目、朝$", "Day $1, Morning"], [r"^\d+$", "x"]]}
    (www / "data" / "lang" / "en.json").write_text(json.dumps(ref, ensure_ascii=False), encoding="utf-8")
    (www / "data" / "lang" / "th.json").write_text(json.dumps({"patterns": [[r"^(\d+)X$", "ของเก่า"]]}), encoding="utf-8")
    out = tmp_path / "plugins_texts.csv"
    if csv_rows:
        with open(out, "w", encoding="utf-8", newline="") as f:
            w = csv.writer(f)
            w.writerow(ep.ATFPluginCSVBridge.HEADER)
            w.writerows(csv_rows)
    return www, out


def _rows(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        return {r["Original"]: r for r in csv.DictReader(f)}


def test_extract_merges_existing_translations(tmp_path):
    www, out = _game(tmp_path, [["メニュー", "เมนู", "plugins.js", "1", "MveeHud.parameters.title", "UI/Plugin", "MveeHud", "Yes"],
                                ["透明", "โปร่งใส", "js/plugins/MveeHud.js", "9", "js-literal: compared as a keyword",
                                 "UI/Plugin", "MveeHud", "Yes"]])
    ep.extract_plugin_texts(str(www / "js" / "plugins.js"), str(out), "th")
    rows = _rows(out)
    assert rows["メニュー"]["Initial"] == "เมนู"  # สกัดซ้ำไม่ลบคำแปลเดิม
    assert rows["透明"]["Displayable"] == "Yes"  # Displayable ที่ผู้ใช้ตรวจแล้วถูกคงไว้
    assert rows["お弁当 "]["Note"].endswith("(in reference lang table)") and rows["お弁当 "]["Displayable"] == "Yes"
    assert rows["使わない"]["Displayable"] == "No"  # ปลั๊กอินที่ปิดอยู่
    assert rows["か"]["Displayable"] == "No"
    pat = rows["$1日目、朝"]
    assert pat["Role"] == "UI/Pattern" and pat["Note"] == r"^(\d+)日目、朝$"
    assert "ของเก่า" not in json.dumps(rows, ensure_ascii=False)  # ตารางของภาษาเป้าหมายเองไม่ถูกใช้


def test_lang_table_patterns_and_list_parts(tmp_path):
    p = tmp_path / "plugins_texts.csv"
    rows = [
        ["item|持ち物|icon_bag|持っているアイテムを見る", "item|สิ่งของ|icon_bag|ดูไอเทม", "plugins.js", "1", "", "UI/Plugin", "X", "Yes"],
        ["朝,昼,夕,夜", "เช้า, กลางวัน, เย็น, กลางคืน", "js/plugins/X.js", "2", "", "UI/Plugin", "X", "Yes"],
        ["$1日目、朝", "วันที่ $1 ตอนเช้า", "lang/en.json", "1", r"^(\d+)日目、朝$", "UI/Pattern", "Pattern", "Yes"],
        ["成功  +$1p  +$2G", "สำเร็จ +$1p", "lang/en.json", "2", r"^成功  \+(\d+)p  \+(\d+)G$", "UI/Pattern", "Pattern", "Yes"],
        ["使わない", "ไม่ใช้", "js/plugins/X.js", "3", "", "UI/Plugin", "X", "No"],
    ]
    with open(p, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(ep.ATFPluginCSVBridge.HEADER)
        w.writerows(rows)
    data = tmp_path / "data"
    data.mkdir()
    table, stats = lang_table.build_mveelang(str(data), lang_table.DisplayRules(None), [], [str(p)], "th", {})
    s = table["strings"]
    assert s["持ち物"] == "สิ่งของ" and s["持っているアイテムを見る"] == "ดูไอเทม" and "icon_bag" not in s
    assert s["朝"] == "เช้า" and s["夜"] == "กลางคืน"
    assert table["patterns"] == [[r"^(\d+)日目、朝$", "วันที่ $1 ตอนเช้า"]]
    assert stats["pattern_rejected"] == 1  # คำแปลทำ $2 หาย: ไม่ใช้ (เกมแสดงต้นฉบับแทนการแสดงผิด)
    assert "使わない" not in s


def test_rpgm_images_scan_push_and_map(tmp_path):
    import io
    from PIL import Image
    from atf.core.rpgm_image_crypto import RPGMImageCrypto
    from atf.rpgm import image_localizer as il

    key_hex = "3f8dc1175fba8d53d0b9db933a6c5a9e"
    www = tmp_path / "www"
    (www / "data").mkdir(parents=True)
    (www / "img" / "pictures" / "menu").mkdir(parents=True)
    (www / "data" / "System.json").write_text(json.dumps({"hasEncryptedImages": True, "encryptionKey": key_hex}), encoding="utf-8")
    key = bytes.fromhex(key_hex)

    def put(name, colour):
        buf = io.BytesIO()
        Image.new("RGBA", (8, 8), colour).save(buf, "PNG")
        (www / "img" / "pictures" / "menu" / (name + ".rpgmvp")).write_bytes(RPGMImageCrypto.encrypt_bytes(buf.getvalue(), key))

    put("card", (255, 0, 0, 255))
    put("card_en", (0, 255, 0, 255))
    put("plain", (0, 0, 255, 255))
    out = tmp_path / "out"
    assert il.scan_rpgm_images(str(www), str(out), "th") == ["img/pictures/menu/card"]  # มีรุ่นภาษาอื่น = มีตัวอักษร
    png = out / "images_for_photoshop" / "img" / "pictures" / "menu" / "card.png"
    assert Image.open(png).getpixel((0, 0)) == (255, 0, 0, 255)  # ถอดรหัสแล้ว
    assert il.push_rpgm_images(str(www), str(out), "th") == []  # ยังไม่ได้แก้: ไม่ส่ง
    Image.new("RGBA", (8, 8), (9, 9, 9, 255)).save(png)
    assert il.scan_rpgm_images(str(www), str(out), "th") == []  # ไม่เขียนทับภาพที่แก้แล้ว
    assert il.push_rpgm_images(str(www), str(out), "th") == ["img/pictures/menu/card"]
    th = out / "patch" / "www" / "img" / "pictures" / "menu" / "card_th.rpgmvp"
    assert Image.open(io.BytesIO(RPGMImageCrypto.decrypt_bytes(th.read_bytes(), key))).getpixel((0, 0)) == (9, 9, 9, 255)
    assert il.lang_image_map(str(www), str(out / "patch"), "th") == {"img/pictures/menu/card": "card_th"}
    assert not (www / "img" / "pictures" / "menu" / "card_th.rpgmvp").exists()  # ไฟล์เกมไม่ถูกแตะ


def test_thai_word_breaks_skip_keys_and_brackets():
    table = {"blocks": {"k": "\\N<มิยูกิ>\\HC[ff5a5a]สวัสดีตอนเช้า\\HC[-]"}, "strings": {"朝": "ตอนเช้า"},
             "patterns": [["^(\\d+)日目$", "วันที่ $1"]]}
    lang_table.add_thai_word_breaks(table)
    z = lang_table.ZWSP
    v = table["blocks"]["k"]
    assert "<มิยูกิ>" in v and "[ff5a5a]" in v  # ชื่อ/พารามิเตอร์โค้ดไม่ถูกแทรก
    assert v.replace(z, "") == "\\N<มิยูกิ>\\HC[ff5a5a]สวัสดีตอนเช้า\\HC[-]" and z in v
    assert table["strings"]["朝"].replace(z, "") == "ตอนเช้า" and "朝" in table["strings"]
    lang_table.add_thai_word_breaks(table)
    assert v.count(z) == table["blocks"]["k"].count(z)  # รันซ้ำไม่ซ้อน
    t2 = {"blocks": {"k": "อาหารเช้าฝีมือมิยูกิ"}}
    lang_table.add_thai_word_breaks(t2, {"มิยูกิ"})
    assert t2["blocks"]["k"].endswith(z + "มิยูกิ")  # ชื่อใน glossary ไม่ถูกตัดกลางคำ


def test_thai_support_js_wrap():
    """รัน tests/js/thai_wrap_test.js กับ ATF_ThaiSupport.js (ข้ามถ้าไม่มี node)"""
    import shutil
    import subprocess
    node = shutil.which("node")
    if not node:
        pytest.skip("no node")
    here = os.path.dirname(__file__)
    plugin = os.path.join(here, "..", "src", "atf", "rpgm", "assets", "ATF_ThaiSupport.js")
    r = subprocess.run([node, os.path.join(here, "js", "thai_wrap_test.js"), plugin], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
