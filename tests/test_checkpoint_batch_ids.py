import json

from atf.renpy import entity_extractor as ee


def test_old_checkpoint_does_not_skip_new_places_items(tmp_path, monkeypatch):
    tlas = tmp_path / "tlas"
    (tlas / "checkpoints").mkdir(parents=True)
    # checkpoint จากเกมเวอร์ชันก่อน: batch ลำดับเดียวกันแต่คนละชุดคำ
    (tlas / "checkpoints" / "renpy_places_items_checkpoint.json").write_text(
        json.dumps({"completed_batches": ["ENT_01"], "Places": {"Old Cafe": {"th": "คาเฟ่เก่า"}}, "Items": {}}), encoding="utf-8")
    cands = [{"term": "New Park", "source_kind": "say", "frequency": 3, "samples": ["at New Park"]}]
    monkeypatch.setattr(ee, "harvest_renpy_place_item_candidates", lambda *a: cands)
    sent = []
    monkeypatch.setattr(ee, "call_chatgpt_api", lambda u, **k: sent.append(u) or json.dumps({"Places": {"New Park": {"th": "สวนใหม่"}}, "Items": {}}))
    monkeypatch.setattr(ee, "trigger_new_chat", lambda *a: None)
    monkeypatch.setattr(ee, "wait_for_bridge_ready", lambda *a: True)
    payload = {"Characters": {}}
    man = {"renpy_game_dir": str(tmp_path), "output_tlas_dir": str(tlas)}
    ee.run_renpy_extract_places_items(man, [], payload, str(tlas / "g.json"))
    assert len(sent) == 1 and payload["Places"]["New Park"]["th"] == "สวนใหม่" and "Old Cafe" in payload["Places"]
    # รอบถัดไป: ชุดเดิมเสร็จแล้ว ไม่ส่งซ้ำ
    payload2 = {"Characters": {}}
    ee.run_renpy_extract_places_items(man, [], payload2, str(tlas / "g.json"))
    assert len(sent) == 1


def test_atf_generated_tl_files_do_not_shift_game_rows(tmp_path):
    from atf.renpy.tl_parser import RenpyTlParser
    tl = tmp_path / "Thai"
    (tl / "story").mkdir(parents=True)
    say = 'translate Thai {}:\n\n    # e "{}"\n    e "{}"\n'
    (tl / "script.rpy").write_text(say.format("s_1", "Hi", "Hi"), encoding="utf-8")
    (tl / "story" / "day1.rpy").write_text(say.format("d_1", "Bye", "Bye"), encoding="utf-8")
    before = [(e.tl_file, e.original) for e in RenpyTlParser.parse_tl_dir(str(tl))]
    # prepare-table เขียนไฟล์นี้ทีหลัง: ชื่อเรียงก่อน script.rpy แต่ต้องไม่ทำให้เลขแถวเดิมเลื่อน
    (tl / "atf_extra_strings.rpy").write_text('translate Thai strings:\n\n    old "Menu"\n    new "Menu"\n', encoding="utf-8")
    after = [(e.tl_file, e.original) for e in RenpyTlParser.parse_tl_dir(str(tl))]
    assert before and after[:len(before)] == before and after[-1][0] == "atf_extra_strings.rpy"


def test_masked_speaker_takes_triad_identity_per_line():
    from atf.renpy.pipeline import takes_triad_speaker
    assert takes_triad_speaker("???", "Reina") and takes_triad_speaker("？？？", "Ayumi")  # same tag, different people
    assert not takes_triad_speaker("???", "???")       # triad could not tell: stays unknown
    assert not takes_triad_speaker("Kazou", "Reina")   # a real engine name is never overridden
    assert takes_triad_speaker("", "System") and not takes_triad_speaker("???", "None")
