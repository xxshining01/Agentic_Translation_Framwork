import json

import pytest

from atf.tools import extract_sfx_and_dic as X


def test_harvest_keeps_only_cross_scene_terms_and_true_template_hits():
    pytest.importorskip("sudachipy")
    lines = [
        r"\F1[stand_MIYUKI_BASE]\M1[jumpjump]今日は淫乱度上昇の日",  # control code args must not become terms
        "ゲームをクリアした",                                          # クリ must not match inside クリア
        "淫乱度上昇だわ",
        "店長に連絡する",
        "店長に連絡した",
        "店長、連絡よ",
    ]
    scenes = ["s1", "s2", "s2", "s3", "s4", "s5"]
    tmpl = {"クリ": {"th": "แตด"}}
    matched, cands = X.harvest_grounded_dic_candidates(lines, set(), tmpl, scene_ids=scenes)
    terms = {c["term"]: c for c in cands}
    assert "クリ" not in matched
    assert "jump" not in terms and "stand" not in terms
    assert "淫乱度上昇" in terms                    # compound in 2 scenes
    assert terms["連絡"]["scenes"] == 3 and len(terms["連絡"]["samples"]) == 3
    assert "ゲーム" not in terms                    # 1 scene only


def test_dic_prompt_asks_for_reason_and_rejects_ordinary_words():
    sys_p, _ = X.build_dic_llm_prompt([{"term": "x"}])
    for reason in X.DIC_REASONS:
        assert reason in sys_p
    assert "REJECT" in sys_p and '"scope"' in sys_p
    assert "never a bare empty object" in sys_p  # คำตอบว่างสั้นกว่า 20 ตัวอักษร userscript ของ Bridge มองไม่เห็นแล้ววนรอใหม่ไม่จบ


def test_promotion_skips_game_scoped_ai_terms(tmp_path, monkeypatch):
    monkeypatch.setattr(X, "TEMPLATE_SFX_PATH", str(tmp_path / "sfx.json"))
    monkeypatch.setattr(X, "TEMPLATE_DIC_PATH", str(tmp_path / "dic.json"))
    dic = {
        "連絡": {"source_origin": "llm_new", "scope": "game", "category": "Expression", "th": "ติดต่อ"},
        "ちんぽ": {"source_origin": "llm_new", "scope": "universal", "category": "Adult / Anatomy", "th": "ควย"},
    }
    X.promote_universal_entries_to_templates({}, dic)
    saved = json.loads((tmp_path / "dic.json").read_text(encoding="utf-8"))["dictionary"]
    assert list(saved) == ["ちんぽ"]


def test_related_terms_reuse_known_renderings():
    known = {"生自画像": "ภาพเหมือนวาดสด", "ピカヌ": "พิคานุ", "クリ": "แตด"}
    assert X.related_renderings("ピカヌの生自画像", known) == {"生自画像": "ภาพเหมือนวาดสด", "ピカヌ": "พิคานุ"}
    assert X.related_renderings("クリア", known) == {}  # ไม่นับคำที่ซ้อนกลางคำคาตาคานะ
    dic = {
        "ピカヌの生自画像": {"source_origin": "llm_new", "th": "ต้นฉบับภาพเหมือนของพิคานุ"},
        "カフェ制服": {"source_origin": "llm_new", "th": "ชุดพนักงานคาเฟ่"},
    }
    issues = X.find_inconsistent_entries(dic, dict(known, カフェ="คาเฟ่"))
    assert len(issues) == 1 and "生自画像" in issues[0]


def test_plugin_texts_skip_hidden_and_config(tmp_path):
    p = tmp_path / "plugins_texts.csv"
    p.write_text("Original,Initial,Filename,Row,Note,Role,Speaker,Displayable\n"
                 "淫乱度,,plugins.js,2,,UI/Plugin,,Yes\n"
                 "\"{\"\"topBar\"\":1}\",,plugins.js,3,,UI/Plugin,,Yes\n"
                 "ラベル,,plugins.js,4,,UI/Plugin,,No\n", encoding="utf-8")
    assert X.load_plugin_texts(str(p)) == [("淫乱度", "plugin:2")]


def test_verb_lemma_keeps_surface_forms_as_variants():
    pytest.importorskip("sudachipy")
    from atf.core.glossary_scanner import term_regex
    lines = ["ここを舐めて", "もっと舐めて…", "舐めたい"]
    _, cands = X.harvest_grounded_dic_candidates(lines, set(), {}, scene_ids=["a", "b", "c"])
    c = {x["term"]: x for x in cands}["舐める"]
    # ตอนแปลจับคำด้วยตัวอักษร: ต้องมีรูปที่ปรากฏจริงไว้ใน variants ไม่เช่นนั้นคำนี้ไม่ถูกส่งให้ AI แปลเลย
    assert not any(term_regex("舐める").search(l) for l in lines)
    assert all(any(term_regex(v).search(l) for v in c["variants"]) for l in lines)
