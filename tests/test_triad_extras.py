import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from atf.core import triad_extras as tx  # noqa: E402
from atf.core.taxonomy_pronoun_engine import DEFAULT_TEMPLATE_TAXONOMY, load_project_taxonomy  # noqa: E402

TAX = load_project_taxonomy(taxonomy_path=DEFAULT_TEMPLATE_TAXONOMY)


def test_group_stance_picks_plural_from_pronoun_space():
    pick = lambda stance, g="": tx.group_style({"stance": stance, "gender": g}, "MALE", TAX)["target_options"]
    assert pick("respect")[0] == "พวกท่าน" and pick("polite")[0] == "พวกคุณ" and pick("senior")[0] == "พวกเธอ"
    assert pick("rough")[0] == "พวกแก" and "พวกนาย" in pick("close", "MALE")


def test_multi_listener_merges_without_fixed_word():
    lk = {("S", "A"): {"self_pronoun": "ผม", "target_pronoun": "นาย"}, ("S", "B"): {"self_pronoun": "ผม", "target_pronoun": "นาย"},
          ("S", "C"): {"self_pronoun": "ผม", "target_pronoun": "เธอ", "target_options": ["เธอ"]}, ("Q", "S"): {"self_pronoun": "หนู"}}
    assert tx.resolve_line_style(lk, "S", "A, B", taxonomy=TAX)["target_pronoun"] == "พวกนาย"  # ทุกคนใช้คำเดียวกัน -> พหูพจน์
    mixed = tx.resolve_line_style(lk, "S", "A, C", taxonomy=TAX)
    assert mixed["target_pronoun"] == "" and set(mixed["target_options"]) == {"นาย", "เธอ"}  # ต่างกัน -> แยกตาม parts
    q = tx.resolve_line_style(lk, "S", "A", {"quotes": [{"src": "x", "voice": "Q"}]}, taxonomy=TAX)
    assert "หนู" in q["self_options"]  # คำพูดที่ยกมาใช้สรรพนามของเจ้าของคำพูดได้


def test_extras_only_apply_to_unshifted_rows(tmp_path):
    p = tmp_path / "m.json"
    p.write_text('{"5": {"original": "\\\\N<A>こんにちは", "channel": "phone"}, "6": {"original": "x"}}', encoding="utf-8")
    ex = tx.load_triad_extras(str(p))
    assert list(ex) == ["5"]
    assert tx.extras_for_row(ex, 4, "こんにちは") == {"channel": "phone"}
    assert tx.extras_for_row(ex, 4, "さようなら") == {}  # แถวเลื่อน: ไม่ใช้


def test_vote_only_disagreeing_rows_and_majority():
    from atf.tools import resolve_scene_triad_ai as triad
    a = {"1": {"listener": "A", "original": "x"}, "2": {"listener": "B, A", "original": "y"}}
    b = {"1": {"listener": "Self", "original": "x"}, "2": {"listener": "A, B", "original": "y"}}
    assert triad.disagreeing_rows([a, b]) == {"1"}  # ลำดับผู้ฟังไม่นับเป็นความต่าง
    new = {"listener": "A", "original": "x", "tag": "new"}
    assert triad.majority_entry([a["1"], b["1"], new])["tag"] == "new"
    assert triad.majority_entry([a["1"], b["1"], {"listener": "Self", "original": "x"}])["listener"] == "Self"
    old = {"5": {"original": "x", "listener": "A"}, "6": {"original": "y", "listener": "A"}}
    newm = {"5": {"original": "x", "listener": "A", "parts": [1]}, "6": {"original": "z", "listener": "B"}}
    assert triad.triad_changed_rows(old, newm) == ["5"]  # ข้อความเปลี่ยน (แถวเลื่อน) ไม่นับ
