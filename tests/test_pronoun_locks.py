import json

from atf.core import pronoun_locks


def _profile(d, name, rels):
    (d / f"{name}.json").write_text(json.dumps({"name": name, "base_state": {"relationships": rels}}, ensure_ascii=False), encoding="utf-8")


def test_matrix_keeps_previous_patch_pronouns(tmp_path, monkeypatch):
    old = tmp_path / "old" / "tlas"
    (old / "profiles").mkdir(parents=True)
    _profile(old / "profiles", "Kento", [
        {"target_name": "Ayumi", "speech_style": {"self_pronoun": "ฉัน", "target_pronoun": "เธอ/คุณ", "third_person_pronoun": "เขา"}},
        {"target_name": "Bert", "speech_style": {"self_pronoun": "ฉัน", "target_pronoun": "นาย"}},
        {"target_name": "Self", "speech_style": {"self_pronoun": "ฉัน", "target_pronoun": "x"}},
    ])
    new = tmp_path / "new" / "tlas"
    assert pronoun_locks.write_from_previous(str(old), str(new)) == 3
    assert pronoun_locks.write_from_previous(str(old), str(new)) == -1  # ไม่ทับไฟล์ที่ผู้ใช้อาจแก้แล้ว
    locks = pronoun_locks.load(str(new))
    assert locks["Kento"]["Ayumi"] == {"self_pronoun": "ฉัน", "target_pronoun": "เธอ", "third_person_pronoun": "เขา"}
    assert locks["Kento"]["Self"] == {"self_pronoun": "ฉัน"}

    from atf.tools import sync_profiles_and_matrix as spm
    monkeypatch.setattr(spm, "PRONOUN_LOCKS", locks)
    monkeypatch.setattr(spm, "MATRIX_FILE", str(tmp_path / "matrix.json"))
    profiles = {"Kento": {"base_state": {"relationships": [
        {"target_name": "Ayumi", "speech_style": {"self_pronoun": "ผม", "target_pronoun": "คุณ", "target_options": ["คุณ", "เธอ"]},
         "evidence_modes": [{"context": "CTX_INTIMATE", "count": 9, "self": "ผม", "target": "ตัวเอง"}]},
        {"target_name": "Ari", "speech_style": {"self_pronoun": "ผม", "target_pronoun": "คุณ"},
         "evidence_modes": [{"context": "CTX_PRIVATE", "count": 3}]},
    ]}}}
    spm.build_unified_matrix(profiles)
    rules = {(r["speaker"], r["listener"]): r["speech_style"] for r in json.load(open(tmp_path / "matrix.json", encoding="utf-8"))["specific_pair_rules"]}
    ay = rules[("Kento", "Ayumi")]
    assert (ay["self_pronoun"], ay["target_pronoun"], ay["target_options"]) == ("ฉัน", "เธอ", ["เธอ"]) and "modes" not in ay
    assert rules[("Kento", "Bert")]["target_pronoun"] == "นาย"  # คู่ที่ profile รอบนี้ไม่มี มาจากล็อก
    ari = rules[("Kento", "Ari")]
    assert ari["target_pronoun"] == "คุณ" and ari.get("modes")  # คู่ใหม่: ผู้ฟังไม่ถูกล็อก
    assert (ari["self_pronoun"], ari["self_options"]) == ("ฉัน", ["ฉัน"])  # แต่คำแทนตัวตามแพตช์ก่อน


def test_locked_self_wins_for_thoughts():
    from atf.core.triad_extras import lock_style
    lookup = {("Kento", "Ari"): {"self_pronoun": "ผม", "modes": [{"count": 50}]},
              ("Kento", "Self"): {"self_pronoun": "ฉัน", "derivation_rule": "PREVIOUS_PATCH_LOCK"}}
    assert lock_style(lookup[("Kento", "Self")], lookup, "Kento", "Self", {}, "MALE", {})["self_pronoun"] == "ฉัน"
    unlocked = {"self_pronoun": "ฉัน"}
    assert lock_style(unlocked, lookup, "Kento", "Self", {}, "MALE", {})["self_pronoun"] == "ผม"  # เดิม: ตามคู่ที่พบบ่อยสุด


def test_minor_characters_get_triad_identity_but_placeholders_do_not():
    from atf.tools.analyze_character_profiles import record_minor_identities
    gl = {"Characters": {"Hideo": {}, "???": {}, "Kazou": {"gender": "MALE"}, "Ayumi": {}}}
    scene = {"characters": {n: {"identity": {"gender": g, "age": "ADULT"}} for n, g in
                            [("Hideo", "MALE"), ("???", "MALE"), ("Kazou", "FEMALE"), ("Ayumi", "FEMALE")]}}
    record_minor_identities([("s1", scene)], gl, {"Ayumi"}, {})
    c = gl["Characters"]
    assert (c["Hideo"].get("gender"), c["Hideo"].get("age")) == ("MALE", "ADULT")
    assert "gender" not in c["???"] and "gender" not in c["Ayumi"] and c["Kazou"]["gender"] == "MALE"


def test_whitelist_story_signals_and_overrides(tmp_path):
    from atf.tools.build_character_whitelist import story_signals, load_overrides
    ck = tmp_path / "ck.json"
    row = lambda s, l, tp="None": {"speaker": s, "listener": l, "third_person": tp}
    ck.write_text(json.dumps({"resolved_triads": {"1": row("Rei", "Kazou"), "2": row("Kazou", "Reina", "Kai"),
                                                  "3": row("Note", "Player")},
                              "running_summaries": {"s1": "Kazou teases Reina in the car.", "s2": "Kaito leaves."}}),
                  encoding="utf-8")
    sig = story_signals(str(ck), {"Rei": "Reina"})
    assert sig["speaks"]["Reina"] == 1 and sig["engaged"]["Reina"] == 1 and sig["engaged"]["Kai"] == 1
    assert sig["summary"]["Reina"] == 1 and sig["summary"]["Kai"] == 0  # "Kaito" is not "Kai"
    assert sig["engaged"]["Note"] == 0  # nobody talks to or about it: not a story character
    assert story_signals(str(tmp_path / "missing.json"), {}) == {}
    (tmp_path / "character_overrides.json").write_text('{"exclude": ["DISCLAIMER"]}', encoding="utf-8")
    assert load_overrides(str(tmp_path)) == {"include": set(), "exclude": {"DISCLAIMER"}}
    assert load_overrides(str(tmp_path / "missing")) == {"include": set(), "exclude": set()}


def test_numbered_extras_need_siblings():
    from atf.tools.build_character_whitelist import extra_bases, is_numbered_extra
    names = ["Guy A", "Guy B", "Girl 1", "Girl 2", "村人Ａ", "村人Ｂ", "Thug #1", "Thug #3",
             "Agent 47", "R2", "Kai", "Professor Oswald", "DJ", "Reina"]
    b = extra_bases(names)
    assert all(is_numbered_extra(n, b) for n in ["Guy A", "Girl 2", "村人Ａ", "Thug #3"])
    assert not any(is_numbered_extra(n, b) for n in ["Agent 47", "R2", "Kai", "Professor Oswald", "DJ", "Reina"])


def test_superior_to_male_subordinate_and_context_keeps_self_word():
    from atf.core.taxonomy_pronoun_engine import load_project_taxonomy, rank_words, resolve_pair_from_observations
    tax = load_project_taxonomy(taxonomy_path="templates/taxonomy.template.json")
    demo = {"speaker_gender": "MALE", "target_gender": "MALE", "target_age": "ADULT"}
    boss = {"politeness": 0.0, "closeness": 0.0, "power": 1.0, "attitude": 0.5}   # master -> driver
    servant = {"politeness": 1.0, "closeness": 0.0, "power": -1.0, "attitude": 0.5}
    assert rank_words("target", boss, demo, tax)[0][0] == "นาย"
    assert rank_words("target", servant, demo, tax)[0][0] == "คุณ"
    # main voice blunt-ish; a slightly more polite public scene must not flip ฉัน -> ผม
    obs = [{"context": "CTX_PRIVATE", "vector": {"politeness": -0.5, "closeness": 1.0}}] * 3 + \
          [{"context": "CTX_PUBLIC", "vector": {"politeness": 0.5, "closeness": 1.0}}]
    st = resolve_pair_from_observations(obs, demo, (), tax)
    assert {m["self"] for m in st["modes"]} == {st["self_pronoun"]}


def test_mode_self_follows_allowed_options():
    from atf.tools.sync_profiles_and_matrix import align_mode_self
    modes = [{"self": "ผม"}, {"self": "ฉัน"}]
    align_mode_self(modes, {"self_pronoun": "ฉัน", "self_options": ["ฉัน"]})
    assert [m["self"] for m in modes] == ["ฉัน", "ฉัน"]


def test_peer_friends_keep_their_word_when_superior_rule_added():
    from atf.core.taxonomy_pronoun_engine import load_project_taxonomy, rank_words
    tax = load_project_taxonomy(taxonomy_path="templates/taxonomy.template.json")
    demo = {"speaker_gender": "FEMALE", "target_gender": "MALE", "target_age": "ADULT"}
    friends = {"politeness": 0.0, "closeness": 1.0, "power": 0.0, "attitude": 1.0}
    assert rank_words("target", friends, demo, tax)[0][0] == "นาย"


def test_vulgar_pronouns_only_in_full_rage():
    from atf.core.taxonomy_pronoun_engine import load_project_taxonomy, rank_words
    tax = load_project_taxonomy(taxonomy_path="templates/taxonomy.template.json")
    demo = {"speaker_gender": "MALE", "speaker_age": "ADULT", "target_gender": "MALE", "target_age": "ADULT"}
    thug = {"politeness": -1.5, "attitude": -1.5, "closeness": 0.0}   # habitual rough talk
    rage = {"politeness": -2.0, "attitude": -2.0, "closeness": 0.0}   # cursing and hostile at once
    assert rank_words("target", thug, demo, tax)[0][0] == "แก" and rank_words("self", thug, demo, tax)[0][0] == "ฉัน"
    assert rank_words("target", rage, demo, tax)[0][0] == "มึง"


def test_quarrel_between_warm_friends_or_one_misread_scene_keeps_words():
    from atf.core.taxonomy_pronoun_engine import load_project_taxonomy, resolve_pair_from_observations
    tax = load_project_taxonomy(taxonomy_path="templates/taxonomy.template.json")
    demo = {"speaker_gender": "FEMALE", "speaker_age": "ADULT", "target_gender": "MALE", "target_age": "ADULT"}
    warm = {"politeness": 0.0, "closeness": 1.0, "attitude": 1.0}
    fight = {"politeness": -2.0, "closeness": 0.0, "attitude": -2.0}
    ob = lambda ctx, v, sc: {"context": ctx, "vector": v, "scene": sc}
    base = [ob("CTX_PRIVATE", warm, f"s{i}") for i in range(10)]
    # teasing mis-read as hostile, both parts of one scene
    st = resolve_pair_from_observations(base + [ob("CTX_CONFLICT", fight, "day3__scene_002_Part01"),
                                                ob("CTX_CONFLICT", fight, "day3__scene_002_Part02")], demo, (), tax)
    assert {(m["self"], m["target"]) for m in st["modes"]} == {(st["self_pronoun"], st["target_pronoun"])}
    # real fights in two scenes, still warm friends overall: words kept
    st = resolve_pair_from_observations(base + [ob("CTX_CONFLICT", fight, "a"), ob("CTX_CONFLICT", fight, "b")], demo, (), tax)
    assert {m["target"] for m in st["modes"]} == {st["target_pronoun"]}
    # a cold pair that fights in two scenes may drop to rougher words
    cold = {"politeness": -0.5, "closeness": -1.0, "attitude": -1.0}
    st = resolve_pair_from_observations([ob("CTX_PUBLIC", cold, f"c{i}") for i in range(4)] +
                                        [ob("CTX_CONFLICT", fight, "a"), ob("CTX_CONFLICT", fight, "b")], demo, (), tax)
    conflict = next(m for m in st["modes"] if m["context"] == "CTX_CONFLICT")
    assert conflict["target"] != st["target_pronoun"]


def test_several_listeners_keep_the_pairs_politeness():
    from atf.core.triad_extras import resolve_line_style
    from atf.core.taxonomy_pronoun_engine import load_project_taxonomy
    tax = load_project_taxonomy(taxonomy_path="templates/taxonomy.template.json")
    casual = {"self_pronoun": "ฉัน", "target_pronoun": "นาย", "ending_particle": "", "formality_level": 2}
    polite = {"self_pronoun": "ฉัน", "target_pronoun": "คุณ", "ending_particle": "", "formality_level": 4}
    lookup = {("T", "K"): dict(casual), ("T", "A"): dict(casual, target_pronoun="เธอ"), ("T", "B"): dict(polite)}
    assert resolve_line_style(lookup, "T", "K, A", {}, "MALE", tax)["formality_level"] == 2   # friends: no ครับ/ค่ะ
    assert resolve_line_style(lookup, "T", "K, B", {}, "MALE", tax)["formality_level"] == 2   # mixed: the casual pair wins
    assert resolve_line_style({("T", "B"): dict(polite), ("T", "C"): dict(polite)}, "T", "B, C", {}, "MALE", tax)["formality_level"] == 4


def test_leading_bracket_is_text_when_row_already_names_another_speaker():
    from atf.tools.chatgpt_translator_runner import ChatGPTTranslatorRunner as R
    r = R.__new__(R)
    r.glossary_scanner = None
    line = "[protagonist] seriously undersold how gorgeous you are"
    assert r.extract_speaker_tag(line, row_speaker="Ari")[0] is False            # name variable inside Ari's line
    assert r.extract_speaker_tag("[Ari] hello there", row_speaker="Ari")[2] == "Ari"  # real tag of the same speaker
    assert r.extract_speaker_tag(line)[0] is True                                 # no structural speaker: unchanged


def test_untranslated_word_left_between_tag_markers_is_found():
    from atf.core.control_code_masker import untranslated_between_markers
    src = "It's not like ⟦ATF_KEEP_0001⟧you⟦ATF_KEEP_0002⟧ were the one."
    assert untranslated_between_markers(src, "ไม่ใช่ว่านาย⟦ATF_KEEP_0001⟧you⟦ATF_KEEP_0002⟧เป็นคนเปลือย") == ["you"]
    assert untranslated_between_markers(src, "ไม่ใช่ว่า⟦ATF_KEEP_0001⟧นาย⟦ATF_KEEP_0002⟧เป็นคนเปลือย") == []
    # acronyms / proper names / kept terms stay as they are
    assert untranslated_between_markers("a ⟦ATF_KEEP_0001⟧[[TQ]⟦ATF_KEEP_0002⟧ tag", "ป้าย ⟦ATF_KEEP_0001⟧[[TQ]⟦ATF_KEEP_0002⟧") == []
    assert untranslated_between_markers("on ⟦ATF_KEEP_0001⟧Patreon⟦ATF_KEEP_0002⟧", "ผ่าน ⟦ATF_KEEP_0001⟧Patreon⟦ATF_KEEP_0002⟧") == []
    assert untranslated_between_markers("The ⟦ATF_KEEP_0001⟧log.txt⟦ATF_KEEP_0002⟧ file", "ไฟล์ ⟦ATF_KEEP_0001⟧log.txt⟦ATF_KEEP_0002⟧") == []
    assert untranslated_between_markers("⟦ATF_KEEP_0001⟧ok go⟦ATF_KEEP_0002⟧", "⟦ATF_KEEP_0001⟧ok go⟦ATF_KEEP_0002⟧", keep={"ok go"}) == []


def test_voice_nobody_in_the_story_talks_to_is_player_facing():
    from collections import Counter
    from atf.tools.build_character_whitelist import player_facing_voices
    sig = {"speaks": Counter({"DISCLAIMER": 47, "Crowd": 3, "Ayumi": 900, "Tip": 6, "Ayumi, Ari": 9, "Unknown": 12, "???": 30}),
           "engaged": Counter({"Crowd": 14, "Ayumi": 800}), "summary": Counter({"Ayumi": 30, "DISCLAIMER": 4})}
    assert player_facing_voices(sig) == ["DISCLAIMER", "Tip"]
    assert player_facing_voices({}) == []


def test_renpy_interpolation_is_a_protected_runtime_literal():
    from atf.core.control_code_masker import MessageCodeMasker, classify_renpy_literal
    m = MessageCodeMasker(engine_type="renpy")
    src = "You're okay with that, right [protagonist]?~{emoji}♪{/emoji} see [[TQ] and [tl.filename]"
    res = m.mask(src)
    assert "[protagonist]" not in res.masked_text and "[tl.filename]" not in res.masked_text
    assert "[[TQ]" in res.masked_text                       # escaped bracket is plain text
    assert classify_renpy_literal("[protagonist]") == "runtime_placeholder"
    dropped = res.masked_text.replace(next(k for k, v in res.original_literals if v == "[protagonist]"), "")
    assert not m.unmask(dropped, expected_tags=res.original_tags, engine="renpy",
                        expected_literals=res.original_literals).is_valid_literal_parity
