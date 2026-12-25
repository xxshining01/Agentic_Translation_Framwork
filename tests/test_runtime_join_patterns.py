import json
import re

from atf.rpgm.lang_table import runtime_join_patterns


def test_plugin_joined_values_get_a_pattern(tmp_path):
    data = tmp_path / "www" / "data"
    plugins = tmp_path / "www" / "js" / "plugins"
    data.mkdir(parents=True)
    plugins.mkdir(parents=True)
    (data / "Shop.json").write_text(json.dumps({"p": [{"a": "卵", "b": "お砂糖"}], "decoy": ["わさびと唐辛子"]}), encoding="utf-8")
    (plugins / "Shop.js").write_text("DataManager._databaseFiles.push({ name: '$s', src: 'Shop.json' });\n"
                                    "var c = pr.a + 'と' + pr.b;", encoding="utf-8")
    strings = {"卵": "ไข่", "お砂糖": "น้ำตาล", "と": "กับ", "わさびと唐辛子": "วาซาบิกับพริก"}
    pats, frags = runtime_join_patterns(str(data), strings)
    assert len(pats) == 1 and frags == {"卵": "ไข่", "お砂糖": "น้ำตาล"}  # ค่าที่มีตัวเชื่อมอยู่แล้วไม่ใช่ส่วนประกอบ
    rx, tpl = pats[0]
    m = re.search(rx, "ซื้อ卵とお砂糖นะ")
    assert m and tpl == "$1กับ$2"
    assert not re.search(rx, "卵とわさび")  # ค่าที่ไม่รู้จักไม่ถูกจับ


def test_plugin_command_labels_with_spaces_in_translation():
    from atf.rpgm.lang_table import _plugin_command_pairs
    o = "MveeChoices 4 卵1パックとマヨネーズ=1|わさびとケチャップ=2|ソースと胡椒=2 pos=1 shuffle cancel=keep"
    t = "MveeChoices 4 ไข่ 1 แพ็กกับมายองเนส=1|วาซาบิกับซอสมะเขือเทศ=2|ซอสกับพริกไทย=2 pos=1 shuffle cancel=keep"
    assert _plugin_command_pairs(o, t) == [("卵1パックとマヨネーズ", "ไข่ 1 แพ็กกับมายองเนส"),
                                          ("わさびとケチャップ", "วาซาบิกับซอสมะเขือเทศ"), ("ソースと胡椒", "ซอสกับพริกไทย")]
    assert _plugin_command_pairs(o, t.replace("pos=1", "pos=2")) == []  # โครงสร้างคำสั่งเปลี่ยน = ไม่ใช้


def test_ocr_filter_keeps_japanese_for_cjk_source_games():
    from atf.core.image_text_detector import ImageTextDetector as D
    assert D.is_valid_game_text("初心者大歓迎", 0.86, 0.55, cjk_source=True)
    assert not D.is_valid_game_text("米", 0.99, 0.55, cjk_source=True)  # ตัวเดี่ยว = มักหลอนจากลายเส้น
    assert not D.is_valid_game_text("業務内容", 0.40, 0.55, cjk_source=True)
    assert not D.is_valid_game_text("業務内容", 0.90)  # เกมต้นฉบับอังกฤษ: พฤติกรรมเดิม
