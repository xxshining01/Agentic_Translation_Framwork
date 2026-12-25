# -*- coding: utf-8 -*-
import csv
import json

from atf.core.term_consistency import unify_terms

HEAD = ["Original", "Initial", "Displayable", "Role", "Filename", "Row"]


def _csv(p, rows, nl):
    with open(p, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator=nl)
        w.writerow(HEAD)
        w.writerows(rows)


def test_unify_uses_dic_then_majority_and_records_new_terms(tmp_path):
    a, b = tmp_path / "plugins.csv", tmp_path / "data.csv"
    _csv(a, [["コール", "คอลเซ็นเตอร์", "Yes", "UI/Plugin", "p", "1"], ["回", "ครั้ง", "Yes", "UI/Plugin", "p", "2"], ["中", "กลาง", "Yes", "UI/Plugin", "p", "3"]], "\n")
    _csv(b, [["コール", "ศูนย์บริการ", "Yes", "System", "d", "2"], ["コール", "คอลเซ็นเตอร์", "Yes", "System", "d", "3"],
             ["回", "รอบ", "Yes", "System", "d", "4"],
             ["\\N<A>はい", "ใช่", "Yes", "Dialogue", "d", "5"], ["\\N<A>はい", "จ้ะ", "Yes", "Dialogue", "d", "6"]], "\r\n")
    dic = tmp_path / "dic.json"
    dic.write_text(json.dumps({"dictionary": {"回": {"th": "ครั้ง", "manual": True}, "中": {"th": "ข้างใน", "category": "Adult"}}}, ensure_ascii=False), encoding="utf-8")

    rep = unify_terms([str(a), str(b)], str(dic))
    assert {(o, t, s) for o, t, _, s in rep} == {("コール", "คอลเซ็นเตอร์", "new"), ("回", "ครั้ง", "dic")}
    rows = list(csv.DictReader(open(b, encoding="utf-8", newline="")))
    assert [r["Initial"] for r in rows] == ["คอลเซ็นเตอร์", "คอลเซ็นเตอร์", "ครั้ง", "ใช่", "จ้ะ"]  # บทพูดไม่ถูกแตะ
    assert list(csv.DictReader(open(a, encoding="utf-8", newline="")))[2]["Initial"] == "กลาง"  # คำทั่วไปใน dic ไม่บังคับ
    assert b"\r\n" in b.read_bytes() and b"\r\n" not in a.read_bytes()  # รูปแบบบรรทัดเดิมของแต่ละไฟล์
    d = json.load(open(dic, encoding="utf-8"))["dictionary"]
    assert d["コール"]["th"] == "คอลเซ็นเตอร์" and d["コール"]["prohibited"] == ["ศูนย์บริการ"]
    assert unify_terms([str(a), str(b)], str(dic)) == []  # รอบสองไม่มีอะไรต่าง


def test_japanese_name_links():
    from atf.tools.discover_character_aliases import japanese_name_link
    assert japanese_name_link("ミユキ", "みんなの人妻ミユキ") == "epithet_suffix"
    assert japanese_name_link("ミユキ", "ミユ") == ""
    assert japanese_name_link("Miyuki", "Big Miyuki") == ""  # เฉพาะชื่อญี่ปุ่น (ของละตินมีกฎเดิม)
    try:
        import sudachipy  # noqa: F401
    except ImportError:
        return
    assert japanese_name_link("田中", "タナカ") == "kana_reading"
    assert japanese_name_link("田中", "たなか") == "kana_reading"
    assert japanese_name_link("田中", "サトウ") == ""


def test_runner_canonical_name_from_aliases():
    from types import SimpleNamespace
    from atf.tools.chatgpt_translator_runner import ChatGPTTranslatorRunner as R
    r = R.__new__(R)
    r.glossary_scanner = SimpleNamespace(characters={
        "ミユキ": {"th": "มิยูกิ", "aliases": [{"name": "みんなの人妻ミユキ"}]},
        "田中": {"th": "ทานากะ", "aliases": ["タナカ"]},
    })
    assert r._canonical_name("みんなの人妻ミユキ") == "ミユキ"
    assert r._canonical_name("タナカ") == "田中"
    assert r._canonical_name("クロサキ") == "クロサキ" and r._canonical_name("") == ""


def test_auditor_dic_terms(tmp_path):
    from atf.core.lqa_translation_auditor import LQATranslationAuditor as A
    none = str(tmp_path / "none.json")
    a = A(glossary_path=none, pronoun_matrix_path=none, sfx_glossary_path=none)
    a.dic_terms = A._build_dic_terms({"dictionary": {
        "クリ": {"th": "แตด", "category": "Adult / Anatomy", "contexts": {"x": "แตด / เม็ดแตด"}, "prohibited": ["ปุ่ม"]},  # ไม่มี ja: ใช้คีย์
        "中": {"th": "ข้างใน", "category": "Adult / Expression"},  # 1 ตัวอักษร: แปลตามบริบท ไม่บังคับ
        "感じ": {"th": "ความรู้สึก", "category": "Expression"},  # คำทั่วไป: ไม่บังคับ
        "OK": {"th": "ตกลง", "category": "Game UI"},
        "得チケット": {"th": "ตั๋ว", "category": "Game Item"},
        "ポイント": {"th": "แต้ม", "category": "Game Stat"},
        "淫乱ポイント": {"th": "ระดับความร่าน", "manual": True},
        "長い": {"th": "ยาว", "manual": True}}})
    assert sorted(t[1] for t in a.dic_terms) == sorted(["แตด", "ตกลง", "ตั๋ว", "แต้ม", "ระดับความร่าน", "ยาว"])
    a.glossary = {"Items": {"お得チケット": {"th": "คูปอง"}}}
    dims = lambda o, t: [v.message for v in a.audit(o, t).violations if v.dimension == "DIC"]
    assert dims("\\F1[MIYUKI_ODOROKI]はい", "ค่ะ") == []  # ไม่จับ OK ในโค้ด
    assert dims("お得チケット+1", "คูปอง +1") == []  # glossary ชนะ dic
    assert dims("クリいじる", "เล่นปุ่ม") != []
    assert dims("淫乱ポイント+1", "ระดับความร่าน +1") == []  # คำยาวกว่าชนะ
    assert dims("長い夜", "คืนนี้") != []
    try:
        import sudachipy  # noqa: F401
        assert dims("社長いるから", "ประธานอยู่") == []  # 長い ไม่ใช่คำใน 社長いる
    except ImportError:
        pass
    pat, th, acc, bad, _ = next(t for t in a.dic_terms if t[1] == "แตด")
    assert pat.search("クリいじって") and not pat.search("クリアした")  # ไม่จับคำที่เป็นส่วนของคำอื่น
    assert acc == {"แตด", "เม็ดแตด"} and bad == ["ปุ่ม"]


def test_sync_dic_with_glossary(tmp_path):
    from atf.core.term_consistency import sync_dic_with_glossary
    dic, gl = tmp_path / "dic.json", tmp_path / "gl.json"
    dic.write_text(json.dumps({"dictionary": {
        "得チケット": {"th": "ตั๋ว", "contexts": {"a": "ตั๋ว"}},
        "エッチ": {"th": "เซ็กซ์"},
        "人妻": {"th": "ภรรยา", "manual": True},
        "中": {"th": "ข้างใน"}}}, ensure_ascii=False), encoding="utf-8")
    gl.write_text(json.dumps({"Items": {"お得チケット": {"th": "คูปอง"}, "エッチな本": {"th": "หนังสือ"}}, "Characters": {"人妻ミユキ": {"th": "x"}}}, ensure_ascii=False), encoding="utf-8")
    assert sync_dic_with_glossary(str(dic), str(gl)) == [("得チケット", "ตั๋ว", "คูปอง")]
    d = json.load(open(dic, encoding="utf-8"))["dictionary"]
    assert d["得チケット"]["th"] == "คูปอง" and d["得チケット"]["contexts"] == {"a": "คูปอง"} and "ตั๋ว" in d["得チケット"]["prohibited"]
    assert d["人妻"]["th"] == "ภรรยา" and d["中"]["th"] == "ข้างใน" and d["エッチ"]["th"] == "เซ็กซ์"
