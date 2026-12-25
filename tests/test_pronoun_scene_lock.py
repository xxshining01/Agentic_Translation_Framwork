"""One pronoun per pair per scene, chosen by code (ADR-039 amendment 2026-12-20). All dialogue here is invented."""
import json

import pytest

from atf.core import triad_extras as tx
from atf.core.lqa_translation_auditor import LQATranslationAuditor
from atf.core.taxonomy_pronoun_engine import DEFAULT_TEMPLATE_TAXONOMY, load_project_taxonomy
from atf.tools.pronoun_report import measure

TAX = load_project_taxonomy(taxonomy_path=DEFAULT_TEMPLATE_TAXONOMY)


def mode(ctx, n, pol, s, t, polite=False):
    return {"context": ctx, "count": n, "vector": {"politeness": pol}, "self": s, "target": t, "polite": polite}


def pair(*modes, self_w="ผม", target_w="คุณ", opts=("ฉัน", "กู"), topts=("แก", "มึง")):
    return {"self_pronoun": self_w, "self_options": [self_w, *opts], "target_pronoun": target_w, "target_options": [target_w, *topts],
            "ending_particle": "ครับ", "formality_level": 3, "modes": list(modes)}


WORK = mode("CTX_PUBLIC", 8, 1, "ผม", "คุณ", True)
LOOK = {("A", "B"): pair(WORK, mode("CTX_CONFLICT", 3, -1, "ฉัน", "แก"), mode("CTX_PRIVATE", 1, -2, "กู", "มึง")),
        ("A", "Self"): {"self_pronoun": "ฉัน", "self_options": ["ฉัน", "กู"]}}


def words(listener="B", **extras):
    st = tx.resolve_line_style(LOOK, "A", listener, extras, "MALE", TAX)
    return st.get("self_options"), st.get("target_options"), st.get("ending_particle")


def test_scene_context_picks_exactly_one_word():
    assert words() == (["ผม"], ["คุณ"], "ครับ")
    assert words(ctx={"A>B": "CTX_CONFLICT"}) == (["ฉัน"], ["แก"], "")
    assert words(ctx={"A>B": "CTX_PRIVATE"})[:2] == (["ผม"], ["คุณ"])  # seen once only: not enough evidence
    assert words(ctx={"B>A": "CTX_CONFLICT"})[:2] == (["ผม"], ["คุณ"])  # the other direction's label


def test_source_register_change_overrides_scene_but_only_to_a_known_mode():
    assert words(switch={"politeness": {"max": -0.5}})[:2] == (["ฉัน"], ["แก"])
    only = {("A", "B"): pair(WORK)}
    st = tx.resolve_line_style(only, "A", "B", {"switch": {"politeness": {"max": -0.5}}}, "MALE", TAX)
    assert st["target_options"] == ["คุณ"]


def test_thoughts_use_the_speakers_usual_word_and_old_matrix_still_locks():
    assert words("Self")[0] == ["ผม"]
    old = {("A", "B"): {k: v for k, v in pair().items() if k != "modes"}}
    assert tx.resolve_line_style(old, "A", "B", {}, "MALE", TAX)["self_options"] == ["ผม"]


def test_word_removed_from_options_is_not_brought_back_by_a_mode():
    lk = {("A", "B"): pair(WORK, mode("CTX_CONFLICT", 3, -1, "กู", "มึง"), opts=(), topts=())}
    st = tx.resolve_line_style(lk, "A", "B", {"ctx": {"A>B": "CTX_CONFLICT"}}, "MALE", TAX)
    assert (st["self_pronoun"], st["target_pronoun"]) == ("ผม", "คุณ")


def write_project(tmp_path, entries, rows):
    (tmp_path / "logs").mkdir()
    (tmp_path / "logs" / "triad_resolution.jsonl").write_text("\n".join(json.dumps(e) for e in entries) + "\n{cut", encoding="utf-8")
    p = tmp_path / "map.json"
    p.write_text(json.dumps({str(k): dict(speaker="A", listener="B", third_person="None", original=o) for k, o in rows.items()}), encoding="utf-8")
    return tx.load_triad_extras(str(p), TAX)


def cast(ctx):
    return [{"name": "A", "relations": [{"to": "B", "context": ctx}]}]


def test_labels_load_from_triad_log_and_register_switch_holds_until_polite(tmp_path):
    items = lambda *n: [{"csv_row": x} for x in n]
    ex = write_project(tmp_path, [
        {"items": items(2), "cast": cast("CTX_PUBLIC"), "scene_summaries": {"s1": ""}},
        {"items": items(2, 3, 4, 5, 6), "cast": cast("CTX_CONFLICT"), "scene_summaries": {"s1": ""}},
        {"items": items(7), "cast": cast("CTX_CONFLICT"), "scene_summaries": {"s2": "", "s3": ""}},
    ], {2: "資料はどこ", 3: "お前が持ってるのか", 4: "早く", 5: "すみません、探します", 6: "うん", 7: "さあ"})
    assert ex["2"]["ctx"] == {"A>B": "CTX_CONFLICT"}  # the newest run of a row wins
    assert ["switch" in ex[str(n)] for n in (2, 3, 4, 5, 6, 7)] == [False, True, True, False, False, False]
    assert "ctx" not in ex["7"]  # several scenes share one label: do not trust it


@pytest.fixture
def auditor():
    a = LQATranslationAuditor()
    a.taxonomy, a.character_genders, a.pairwise_lookup = TAX, {"A": "MALE", "B": "FEMALE"}, LOOK
    return a


def bad(auditor, th, listener="B", **extras):
    return any(v.dimension == "PRONOUN" for v in auditor.audit("資料を渡す", th, speaker="A", listener=listener, extras=extras).violations)


@pytest.mark.parametrize("th", ["ฉันจะส่งเอกสารให้คุณ", "กูจะส่งเอกสารให้คุณ", "ผมจะส่งเอกสารให้มึง", "ผมจะส่งเอกสารให้เธอ", "ผมจะส่งเอกสารให้แก"])
def test_audit_catches_every_word_outside_the_lock(auditor, th):
    assert bad(auditor, th, no_third=True)


def test_audit_has_no_false_alarms(auditor):
    assert not bad(auditor, "ผมจะส่งเอกสารให้คุณครับ", no_third=True)
    assert not bad(auditor, "ผมจะแก้ไขเอกสาร ขอบคุณครับ", no_third=True)
    assert not bad(auditor, "ผมจะส่งเอกสารให้เธอ")  # may mean "her": Triad did not rule out a third person
    assert not bad(auditor, "ฉันจะส่งเอกสารให้แก", no_third=True, ctx={"A>B": "CTX_CONFLICT"})


def test_report_counts_flips_but_not_locked_changes(auditor):
    head = ["Original", "Initial", "Displayable", "Speaker", "Listener", "Filename"]
    table = [head] + [["x", th, "Yes", "A", "B", "M"] for th in ("ผมไปก่อน", "ฉันไปก่อน", "ผมไปก่อน")]
    res = measure(table, auditor, {}, lambda i, o, f: "s1", TAX)
    assert res["flips"] == {("A", "B", "self"): 2} and res["off_lock"] == [3]
    fight = {"3": {"ctx": {"A>B": "CTX_CONFLICT"}}}
    assert measure(table[:3], auditor, fight, lambda i, o, f: "s1", TAX)["flips"] == {}


def test_matrix_keeps_modes(tmp_path, monkeypatch):
    from atf.tools import sync_profiles_and_matrix as sync
    (tmp_path / "A.json").write_text(json.dumps({"name": "A", "relationships": [
        {"target_name": "B", "speech_style": pair(), "evidence_modes": [WORK]}]}), encoding="utf-8")
    monkeypatch.setattr(sync, "PROFILES_DIR", str(tmp_path), raising=False)
    monkeypatch.setattr(sync, "MATRIX_FILE", str(tmp_path / "out" / "m.json"))
    sync.build_unified_matrix(sync.clean_profiles_and_enrich())
    rule = json.loads((tmp_path / "out" / "m.json").read_text(encoding="utf-8"))["specific_pair_rules"][0]
    assert rule["speech_style"]["modes"][0]["context"] == "CTX_PUBLIC"


def test_translator_sends_the_locked_word_and_repairs_a_wrong_one(tmp_path, monkeypatch):
    """Whole translate_batch with a fake bridge: office talk, then a quarrel, in an invented project."""
    tlas = tmp_path / "tlas"
    (tlas / "logs").mkdir(parents=True)
    (tlas / "profiles").mkdir()
    rows = {"2": "資料はどこですか", "3": "もう我慢できない"}
    (tlas / "triad_resolution_map.json").write_text(json.dumps(
        {k: dict(speaker="A", listener="B", third_person="None", original=o) for k, o in rows.items()}), encoding="utf-8")
    (tlas / "logs" / "triad_resolution.jsonl").write_text("\n".join(json.dumps(e) for e in [
        {"items": [{"csv_row": 2}], "cast": cast("CTX_PUBLIC")}, {"items": [{"csv_row": 3}], "cast": cast("CTX_CONFLICT")}]), encoding="utf-8")
    (tlas / "global_pronoun_matrix.json").write_text(json.dumps(
        {"specific_pair_rules": [{"speaker": s, "listener": l, "speech_style": st} for (s, l), st in LOOK.items()]}), encoding="utf-8")
    (tlas / "tlas_glossary.json").write_text(json.dumps({"Characters": {"A": {"th": "เอ", "gender": "MALE"}, "B": {"th": "บี", "gender": "FEMALE"}}}), encoding="utf-8")
    (tlas / "scenes.json").write_text('{"packets": []}', encoding="utf-8")
    man = tmp_path / "manifest.json"
    man.write_text(json.dumps({"engine": "rpgm", "output_dir": str(tmp_path), "output_tlas_dir": str(tlas), "output_profiles_dir": str(tlas / "profiles"),
                               "output_pronoun_matrix_json": str(tlas / "global_pronoun_matrix.json"), "output_glossary_json": str(tlas / "tlas_glossary.json"),
                               "output_scenes_json": str(tlas / "scenes.json")}), encoding="utf-8")
    monkeypatch.setenv("ATF_MANIFEST_PATH", str(man))
    from atf.tools import chatgpt_translator_runner as ctr
    cls = next(c for c in vars(ctr).values() if isinstance(c, type) and hasattr(c, "translate_batch"))
    runner = cls()
    prompts = []

    def bridge(messages):
        prompts.append(messages[-1]["content"])
        out = [{"id": 2, "th": "ฉันจะถามคุณเรื่องเอกสาร"}] if "VIOLATION REPAIR" in prompts[-1] else \
            [{"id": 1, "th": "เอกสารของคุณอยู่ไหนครับ"}, {"id": 2, "th": "ฉันทนมึงไม่ไหวแล้ว"}]
        return {"choices": [{"message": {"content": json.dumps(out, ensure_ascii=False)}}]}
    monkeypatch.setattr(runner, "_call_bridge_completions", bridge)
    monkeypatch.setattr(runner, "wait_for_bridge_ready", lambda *_, **__: True)
    monkeypatch.setattr(runner, "trigger_new_chat", lambda *_, **__: True)
    monkeypatch.setattr(ctr.time, "sleep", lambda *_: None)
    runner.translate_batch([dict(id=i, row_idx=i, speaker="A", listener="B", text=rows[str(i + 1)], role="Dialogue/Story", file="M",
                                 scene_id="S", triad_extras=tx.extras_for_row(runner.triad_extras, i, rows[str(i + 1)])) for i in (1, 2)])
    assert "ตัว=ผม, เรียก=คุณ" in prompts[0] and "ตัว=ฉัน, เรียก=แก" in prompts[0]
    assert "ผม/ฉัน" not in prompts[0] and "คุณ/แก" not in prompts[0]
    assert len(prompts) == 2 and "มึง" in prompts[1]  # the word outside the lock goes to the existing repair round
