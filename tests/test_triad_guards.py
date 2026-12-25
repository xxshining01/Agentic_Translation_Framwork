# -*- coding: utf-8 -*-
"""Triad: Database ไม่ส่ง AI, ชื่อ 1 ตัวอักษรไม่ทำให้ Presence เพี้ยน, Speaker นอกฉากถูกปฏิเสธ, checkpoint resume ได้"""
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from atf.tools import resolve_scene_triad_ai as t  # noqa: E402


def dlg(row, spk, text):
    return {"csv_row": row, "speaker": spk, "clean_text": text, "raw_text": text}


def test_batches_skip_database_and_short_mentions():
    packets = [
        {"packet_id": "Items", "packet_type": "SYSTEM_DATABASE", "is_system_data": True, "filename": "Items",
         "dialogues": [dlg(2, "Untagged", "ミユキの薬草")]},
        {"packet_id": "Map1_E1", "packet_type": "CUTSCENE", "filename": "Map001", "explicit_speakers": ["ミユキ"],
         "dialogues": [dlg(3, "ミユキ", "彼女はケンイチの友達よ")]},
    ]
    pre = {}
    batches = t.build_triad_batches_from_packets(packets, active_leader="ミユキ", glossary_chars=["ミユキ", "ケンイチ", "女"],
                                                 pre_resolved_out=pre)
    assert pre["2"]["speaker"] == "System" and pre["2"]["listener"] == "Player"
    assert len(batches) == 1 and batches[0]["scene_presence"] == ["ミユキ", "ケンイチ"]  # '女' ใน '彼女' ไม่ถูกนับว่าอยู่ในฉาก


def test_ingest_rejects_unknown_speaker_only_for_unlocked_rows():
    items = [{"csv_row": 3, "speaker": "มิยูกิ", "listener": "ケンイチ"},
             {"csv_row": 4, "speaker": "ミユキ", "listener": "นายX", "third_person": "ケンイチ"},
             {"csv_row": 5, "speaker": "แปลแล้ว", "listener": "ミユキ"}]
    out, res = {}, {}
    t._ingest_parsed_triad_items(items, ["ミユキ", "ケンイチ"], {"ミユキ", "ケンイチ"}, out, res, locked_row_ids={"5"})
    assert "3" not in out  # ชื่อที่ไม่มีจริง -> ไม่บันทึก (ไปเข้า Auto-Repair)
    assert out["4"]["listener"] == "None" and out["4"]["third_person"] == "ケンイチ"
    assert "5" in out  # แถวล็อก: Speaker จะถูกแทนด้วยชื่อจาก Engine ใน guardrail
    assert t.is_locked_speaker({"speaker": "ミユキ"}) and not t.is_locked_speaker({"speaker": "Untagged"})


def test_checkpoint_records_schema_for_resume(tmp_path):
    path = str(tmp_path / "ckpt.json")
    t._save_triad_checkpoint(path, ["b1"], {"3": {}}, batch_fingerprints={"b1": "x"})
    assert json.load(open(path, encoding="utf-8"))["schema_version"] == t.TRIAD_CACHE_SCHEMA_VERSION
