import json

from atf.core.taxonomy_pronoun_engine import format_ending_register, format_pronoun_options
from atf.core.scene_context_manager import SceneContextManager


def test_pronoun_options_keep_default_first_and_dedupe():
    assert format_pronoun_options("ผม", ["ผม", "ฉัน"]) == "ผม/ฉัน"
    assert format_pronoun_options("ฉัน/เค้า") == "ฉัน/เค้า"
    assert format_pronoun_options("None") == ""


def test_ending_register_locks_level_not_particle():
    assert format_ending_register("", "", 1).startswith("ท้าย=ไม่ใช้หางเสียงสุภาพ")
    assert "ค่ะ" in format_ending_register("", "FEMALE", 3)
    assert format_ending_register("ครับ", "MALE", 1).startswith("ท้าย=สุภาพ")
    assert format_ending_register("จ้ะ", "", 2).startswith("ท้าย=ไม่ใช้หางเสียงสุภาพ")
    assert "ความคิด" in format_ending_register("ครับ", "MALE", 3, is_self=True)


def test_batch_story_context_from_triad_and_profiles(tmp_path):
    (tmp_path / "rpgm_scenes_v5.json").write_text('{"packets": []}', encoding="utf-8")
    (tmp_path / "logs").mkdir()
    lines = [
        json.dumps({"scene_summary": "A meets B at the gym.", "items": [{"csv_row": 11}, {"csv_row": 12}]}),
        "{truncated",
    ]
    (tmp_path / "logs" / "triad_resolution.jsonl").write_text("\n".join(lines), encoding="utf-8")
    prof = tmp_path / "profiles"
    prof.mkdir()
    (prof / "A.json").write_text(json.dumps({"name": "A", "th_name": "เอ", "character_description": "Gym trainer."}), encoding="utf-8")
    (prof / "B.json").write_text(json.dumps({"name": "B", "character_description": "x", "key_discrepancies": ["LLM_SAFETY_BLOCKED"]}), encoding="utf-8")

    m = SceneContextManager(scenes_path=str(tmp_path / "rpgm_scenes_v5.json"), profiles_dir=str(prof))
    ctx = m.get_batch_story_context([{"row_idx": 10, "speaker": "A", "listener": "B"}])
    assert "A meets B at the gym." in ctx
    assert "A (เอ): Gym trainer." in ctx
    assert "B" not in ctx.split("CHARACTERS")[1].replace("BATCH", "")


def test_pronouns_used_counts_words_not_substrings():
    from atf.core.taxonomy_pronoun_engine import pronouns_used
    assert pronouns_used("ขอบคุณนะ แก้วของแกอยู่ไหน", ["คุณ", "แก"]) == ["แก"]  # ไม่นับ ขอบคุณ/แก้ว
    assert pronouns_used("ผมว่าฉันไม่ได้พูด", ["ฉัน", "ผม"]) == ["ผม", "ฉัน"]


def test_rows_map_to_their_own_scene_and_batches_are_tagged(tmp_path):
    import json
    from atf.core.scene_context_manager import SceneContextManager, scene_tags
    packets = {"packets": [
        {"packet_id": "Map006_Event08_Page01", "filename": "Map006", "dialogues": [{"csv_row": 10, "clean_text": "……。"}]},
        {"packet_id": "Map006_Event52_Page01", "filename": "Map006", "dialogues": [{"csv_row": 11, "clean_text": "……。"}]},
    ]}
    p = tmp_path / "rpgm_scenes_v5.json"
    p.write_text(json.dumps(packets, ensure_ascii=False), encoding="utf-8")
    sm = SceneContextManager(scenes_path=str(p), profiles_dir=str(tmp_path))
    # ข้อความซ้ำกันคนละอีเวนต์ในแมพเดียวกัน ต้องได้ฉากของตัวเอง (เดิมได้ Map006_General ทั้งคู่)
    assert sm.find_scene_for_row(9, "……。", file_name="Map006") == "Map006_Event08_Page01"
    assert sm.find_scene_for_row(10, "……。", file_name="Map006") == "Map006_Event52_Page01"
    items = [{"scene_id": "A"}, {"scene_id": "A"}, {"scene_id": "B"}]
    assert scene_tags(items) == {"A": "S1", "B": "S2"} and scene_tags(items[:2]) == {}
    # batch หลายฉาก: ห้ามมีหัวข้อ Scene ID ของฉากแรกครอบทั้ง batch
    multi = [{"row_idx": 9, "scene_id": "Map006_Event08_Page01"}, {"row_idx": 10, "scene_id": "Map006_Event52_Page01"}]
    assert "Scene ID" not in sm.get_scene_context_for_batch(multi)
    assert "Map006_Event08_Page01" in sm.get_scene_context_for_batch(multi[:1])
