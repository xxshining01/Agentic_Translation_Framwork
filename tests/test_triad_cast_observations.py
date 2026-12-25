import json

from atf.core.taxonomy_pronoun_engine import cast_observations_to_scene_data, load_project_taxonomy
from atf.tools import analyze_character_profiles as acp
from atf.tools import resolve_scene_triad_ai as triad

TAX = load_project_taxonomy(taxonomy_path="templates/taxonomy.template.json")
REL = {"to": "B", "roles": ["ROLE_FAM_SPOUSE"], "context": "CTX_PRIVATE", "politeness": "POL_PLAIN",
       "closeness": "CLO_INTIMATE", "power": "PWR_EQUAL", "attitude": "ATT_WARM", "address_term": "あなた"}
CAST = [{"name": "A", "gender": "FEMALE", "age": "ADULT", "number": "SINGULAR", "social_role": "wife",
         "personality": ["PER_SOC_POLITE"], "relations": [REL]}]


def test_prompt_asks_for_cast_with_taxonomy_tags():
    batch = {"scene_presence": ["A", "B"], "target_dialogues": [{"csv_row": 2, "speaker": "A", "clean_text": "x"}]}
    sys_p, _ = triad.build_triad_prompt(batch, taxonomy=TAX)
    assert '"cast"' in sys_p and "CLO_INTIMATE" in sys_p and "PER_SOC_POLITE" in sys_p
    assert "ROLE_FAM_SPOUSE" in sys_p


def test_extract_cast_and_merge_into_profiles():
    raw = json.dumps({"scene_summary": "s", "triads": [{"csv_row": 2}], "cast": CAST})
    assert triad.extract_cast(raw) == CAST
    assert triad.extract_cast('{"triads": [') == []  # ตัดกลางคัน: ไม่ล้ม
    master = {}
    acp.merge_scene_results_into_master(master, cast_observations_to_scene_data(CAST), {"A", "B"},
                                        scene_id="b1", taxonomy=TAX)
    rel = master["A"]["relationships"]["B"]
    assert master["A"]["gender_votes"] == ["FEMALE"] and rel["roles"] == ["ROLE_FAM_SPOUSE"]
    assert rel["observations"][0]["address_term"] == "あなた" and rel["observations"][0]["vector"]


def test_load_triad_cast_scenes_requires_every_batch(tmp_path):
    log = tmp_path / "triad.jsonl"
    log.write_text(json.dumps({"batch_id": "b1", "items": []}) + "\n" +
                   json.dumps({"batch_id": "b2", "cast": CAST}) + "\n", encoding="utf-8")
    assert acp.load_triad_cast_scenes(str(log), ["b1", "b2"]) is None  # b1 มาจากรุ่นก่อน -> ใช้ AI pass
    with open(log, "a", encoding="utf-8") as f:
        f.write(json.dumps({"batch_id": "b1", "cast": []}) + "\n")  # รันใหม่: รายการหลังสุดชนะ
    scenes = acp.load_triad_cast_scenes(str(log), ["b1", "b2", "b1"])  # id ซ้ำ -> นับครั้งเดียว
    assert [s[0] for s in scenes] == ["b1", "b2"] and "A" in scenes[1][1]["characters"]


def test_measure_agreement():
    t1 = [{"csv_row": 2, "speaker": "A", "listener": "B"}, {"csv_row": 3, "speaker": "B", "listener": "A"}]
    t2 = [{"csv_row": 2, "speaker": "A", "listener": "B"}, {"csv_row": 3, "speaker": "B", "listener": "Self"}]
    cast2 = [dict(CAST[0], relations=[dict(REL, closeness="CLO_FAMILIAR", power="PWR_FAR_HIGHER")])]
    r = triad.measure_agreement([(t1, CAST), (t2, cast2)], taxonomy=TAX)
    assert r["speaker_listener_agree"] == 0.5
    assert r["relation_tags"] == 5 and r["relation_tags_exact"] == 0.6 and r["relation_tags_within_1"] == 0.8


def test_masked_speaker_fullwidth_and_protagonist_mapping():
    assert triad.is_masked_speaker("？？？") and triad.is_masked_speaker("???") and triad.is_masked_speaker("…")
    assert not triad.is_masked_speaker("ミユキ") and not triad.is_locked_speaker({"speaker": "？？？"})
    dlg = [{"csv_row": 5, "speaker": "ミユキ"}, {"csv_row": 6, "speaker": "田中"}]
    res = {"5": {"speaker": "ミユキ", "listener": "Protagonist", "third_person": "None"},
           "6": {"speaker": "田中", "listener": "Protagonist", "third_person": "None"}}
    triad.enforce_triad_guardrails(dlg, res, {}, active_leader="ミユキ")
    assert res["5"]["listener"] == "Self" and res["6"]["listener"] == "ミユキ"


def test_prompt_separates_spoken_lines_from_thoughts():
    plain = {"scene_presence": ["A", "B"], "target_dialogues": [{"csv_row": 2, "speaker": "A", "clean_text": "x"}]}
    sys_p, _ = triad.build_triad_prompt(plain, taxonomy=TAX)
    assert "SPOKEN ALOUD" in sys_p and "text markers" not in sys_p  # ไม่มีธรรมเนียมที่เรียนแล้ว: ไม่สมมติความหมายให้
    conv = {"wrap:（…）": {"count": 50, "meaning": "inner_thought", "confidence": "high"}}
    br = {"scene_presence": ["A", "B"], "conventions": conv, "target_dialogues": [{"csv_row": 2, "speaker": "A", "clean_text": "（考え中…）"}]}
    sys_p, up = triad.build_triad_prompt(br, taxonomy=TAX)
    assert "wrap:（…） = inner_thought" in sys_p and "⟨wrap:（…）⟩" in up


def test_recheck_self_targets_and_self_is_monologue():
    batch = {"target_dialogues": [
        {"csv_row": 2, "speaker": "A", "clean_text": "いや私ね…"},
        {"csv_row": 3, "speaker": "A", "clean_text": "（考え中）"},
        {"csv_row": 4, "speaker": "B", "clean_text": "はい"}]}
    old = {"2": {"listener": "Self"}, "3": {"listener": "Self"}, "4": {"listener": "A"}}
    assert triad.spoken_self_rows(batch, old) == {"2"}
    res = {"2": {"csv_row": 2, "speaker": "A", "listener": "Self", "third_person": "None", "role": "Dialogue"}}
    out = {}
    triad.enforce_triad_guardrails(batch["target_dialogues"][:1], res, out)
    assert out["2"]["role"] == "Monologue"


def test_bracket_thought_rule_and_locks():
    dl = [{"csv_row": 2, "speaker": "A", "clean_text": "（考え中）"},
          {"csv_row": 3, "speaker": "B", "clean_text": "（ふむ）"},
          {"csv_row": 4, "speaker": "A", "clean_text": "はい"}]
    res = {str(n): {"csv_row": n, "speaker": s, "listener": "B" if s == "A" else "A", "third_person": "None", "role": "Dialogue"}
           for n, s in ((2, "A"), (3, "B"), (4, "A"))}
    locks = {"4": {"speaker": "A", "listener": "Self", "third_person": "None", "role": "Monologue", "original": "はい"}}
    out = {}
    triad.enforce_triad_guardrails(dl, res, out, locks=locks)
    assert out["2"]["listener"] == "B"  # ไม่มีธรรมเนียมที่เรียนจากเกม: ไม่เดาว่าวงเล็บคือความคิด
    conv = {"wrap:（…）": {"meaning": "inner_thought", "confidence": "high"}}
    out = {}
    triad.enforce_triad_guardrails(dl, res, out, locks=locks, conventions=conv)
    assert (out["2"]["listener"], out["2"]["role"]) == ("Self", "Monologue")  # เกมนี้ยืนยันแล้วว่าวงเล็บคือความคิด
    assert out["4"]["listener"] == "Self"  # ล็อกชนะผล LLM
    locks["4"]["original"] = "いいえ"  # ข้อความแถวเปลี่ยน (แถวเลื่อน): ไม่ใช้ล็อก
    res["4"]["listener"] = "B"; out = {}
    triad.enforce_triad_guardrails(dl, res, out, locks=locks)
    assert out["4"]["listener"] == "B"
    lk = triad.build_triad_locks({"4": dict(res["4"], original="はい"), "5": {"listener": "A"}}, "all")
    assert list(lk) == ["4"] and lk["4"]["original"] == "はい"


def test_stage_learning_and_wordless_rule():
    pk = [{"dialogues": [{"speaker": "A", "clean_text": "\\F1[imgA]\\F2[imgB]\\AA[1]hi"} for _ in range(20)]
           + [{"speaker": "B", "clean_text": "\\F1[imgA]\\F2[imgB]\\AA[2]yo"} for _ in range(20)]
           + [{"speaker": "A", "clean_text": "\\C[3]（thinking）\\C[0]"} for _ in range(12)]}]
    assert triad.learn_portrait_owners(pk) == {"imgA": "A", "imgB": "B"}  # หาโค้ดช่องผู้พูดจากสถิติเอง
    dl = [{"csv_row": 2, "speaker": "A", "clean_text": "\\AA[1]……！？"}]
    res = {"2": {"csv_row": 2, "speaker": "A", "listener": "B", "third_person": "None", "role": "Dialogue"}}
    triad.enforce_triad_guardrails(dl, res, {})
    assert (res["2"]["listener"], res["2"]["role"]) == ("None", "Monologue")


def test_notes_and_on_stage_reach_prompt():
    pk = [{"packet_id": "M_E1", "filename": "M", "explicit_speakers": ["Ann"], "dialogues": [
        {"csv_row": 2, "speaker": "Ann", "clean_text": "hello there!", "notes_before": ["Ann watches Bob from the door", "[cmd] spawn chip_Bob", "[cmd] bgm 1"]},
        {"csv_row": 3, "speaker": "Ann", "clean_text": "ok!"}]}]
    b = triad.build_triad_batches_from_packets(pk, glossary_chars=["Ann", "Bob"])[0]
    assert "Bob" in b["scene_segments"][0]["on_stage"]
    _, up = triad.build_triad_prompt(b, taxonomy=TAX)
    assert "(note: Ann watches Bob from the door)" in up and "spawn chip_Bob" in up and "bgm 1" not in up
    assert "On stage (may stay silent): [Bob]" in up


def test_none_never_joins_a_listener_list():
    assert triad.normalize_triad_listener("None, A, B", "C", ["A", "B", "C"]) == "A, B"
    assert triad.normalize_triad_listener("None", "C", ["A"]) == "None"
    sys_p, _ = triad.build_triad_prompt({"scene_presence": ["A"], "target_dialogues": [{"csv_row": 2, "speaker": "A", "clean_text": "x"}]}, taxonomy=TAX)
    assert "NO receiver" in sys_p


def test_conventions_are_learned_per_game_not_assumed():
    from atf.core import text_conventions as tc
    # เกมหนึ่งใช้วงเล็บเป็นความคิด อีกเกมใช้ "" เป็น SMS และป้ายชื่อ "Text from X"
    pk = [{"dialogues": [{"speaker": "Ann", "clean_text": "（hmm）"} for _ in range(9)]
           + [{"speaker": "Text from Bob", "clean_text": "\"see you\""} for _ in range(9)]
           + [{"speaker": "Ann", "clean_text": "\\C[4]far away voice\\C[4]"} for _ in range(9)]}]
    found = tc.discover_markers(pk, ["Ann", "Bob"])
    assert {"wrap:（…）", 'wrap:"…"', "tag:Text from {name}", "style:\\C[4]"} <= set(found)
    raw = '{"wrap:（…）":{"meaning":"inner_thought","confidence":"high"},"tag:Text from {name}":{"meaning":"text_message","confidence":"high"},"wrap:\\"…\\"":{"meaning":"bogus"}}'
    got = tc.parse_interpretation(raw, found)
    assert got["wrap:（…）"]["meaning"] == "inner_thought" and got["tag:Text from {name}"]["meaning"] == "text_message"
    assert 'wrap:"…"' not in got  # ความหมายนอกรายการถูกทิ้ง
    dl = [{"csv_row": 2, "speaker": "Text from Bob", "clean_text": "\"see you\""}]
    res = {"2": {"csv_row": 2, "speaker": "Text from Bob", "listener": "Ann", "third_person": "None", "role": "Dialogue"}}
    triad.enforce_triad_guardrails(dl, res, {}, conventions=got, cast=["Ann", "Bob"])
    assert res["2"]["channel"] == "text_message" and res["2"]["listener"] == "Ann"


def test_extra_fields_are_validated_against_source():
    names = {"A", "B"}
    item = {"parts": [{"src": "ちがう、A", "to": "A"}, {"src": "わかるよね B？", "to": "B"}, {"src": "made up", "to": "A"}],
            "quotes": [{"src": "知るかよ", "voice": "A"}], "group": {"who": "fans", "stance": "polite"},
            "channel": "telepathy", "speaker_fix": {"name": "Z"}}
    out = triad.validate_triad_extras(item, "くそっ、ちがう、A！わかるよね B？『知るかよ』", names, "A, B")
    assert [p["to"] for p in out["parts"]] == ["A", "B"]  # src ที่ไม่มีในต้นฉบับถูกตัด
    assert out["quotes"][0]["voice"] == "A" and "group" not in out and "channel" not in out and "speaker_fix" not in out
    g = triad.validate_triad_extras({"group": {"who": "fans", "stance": "polite"}}, "みんな！", names, "Group")
    assert g["group"]["stance"] == "polite"
