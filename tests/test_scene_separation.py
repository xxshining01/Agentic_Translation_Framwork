import json

from atf.tools.resolve_scene_triad_ai import batch_segments, extract_scene_summaries, nearby_speakers
from atf.tools.chatgpt_translator_runner import ChatGPTTranslatorRunner


def _pkt(pid, eid, x, y, spk):
    return {"packet_id": pid, "filename": "Map003", "event_id": eid, "x": x, "y": y, "explicit_speakers": spk}


def test_nearby_npcs_only_for_single_npc_barks():
    pk = [_pkt("A", 6, 12, 7, ["男"]), _pkt("B", 7, 10, 7, ["女"]), _pkt("C", 10, 7, 16, ["ピアノマン"]),
          _pkt("D", 11, 11, 7, ["クロサキ", "ミユキ"])]
    nb = nearby_speakers(pk, leader="ミユキ")
    assert nb["A"] == ["女", "クロサキ"] and nb["B"] == ["男", "クロサキ"]
    assert "C" not in nb and "D" not in nb  # ไกลเกิน 2 ช่อง / ฉากเนื้อเรื่องที่มีตัวเอก


def test_summaries_map_to_each_scene_and_bisect_keeps_scenes():
    d = lambda r: {"csv_row": r, "clean_text": "x"}
    batch = {"scene_id": "A", "scene_segments": [{"packet_id": "A", "dialogues": [d(1), d(2)]},
                                                 {"packet_id": "B", "dialogues": [d(3)]}]}
    raw = json.dumps({"scene_summaries": [{"scene": "S1", "summary": "a"}, {"scene": "S2", "summary": "b"}], "triads": []})
    assert extract_scene_summaries(raw, batch) == {"A": "a", "B": "b"}
    # คำตอบเก่า (สรุปเดียว) ใช้กับ batch หลายฉากไม่ได้
    assert extract_scene_summaries(json.dumps({"scene_summary": "ab", "triads": []}), batch) == {}
    half = batch_segments(batch, [d(2), d(3)])
    assert [s["packet_id"] for s in half] == ["A", "B"] and len(half[0]["dialogues"]) == 1


def test_packer_fills_batches_without_splitting_small_scenes():
    items = []
    for n, sc in enumerate(["s1", "s2", "s1", "s3"] * 30):  # แถวของฉากเดียวกันไม่ติดกันใน CSV
        items.append({"scene_id": sc, "text": "あ" * 10, "row_idx": n})
    batches = ChatGPTTranslatorRunner.pack_into_scene_batches(items, max_items_per_batch=200, budget_tokens=100000)
    assert len(batches) == 1 and [i["scene_id"] for i in batches[0]][:3] == ["s1"] * 3
    small = ChatGPTTranslatorRunner.pack_into_scene_batches(items, max_items_per_batch=70, budget_tokens=100000)
    where = {}
    for b_no, b in enumerate(small):
        for i in b:
            where.setdefault(i["scene_id"], set()).add(b_no)
    assert all(len(v) == 1 for v in where.values())  # ฉาก 60/30/30 บรรทัด อยู่ batch เดียวทุกฉาก


def test_prepare_table_rerun_keeps_translations_unless_triad_changed():
    from atf.tools.generate_enriched_localization_csv import carry_over_translations
    head = ["Original", "Initial", "Displayable", "Role", "Speaker", "Listener", "Third_Person", "Filename", "Row", "Note"]
    old = [head,
           ["マスター line", "แปลแล้ว", "Yes", "Dialogue", "マスター", "ミユキ", "None", "Map003", "2", ""],
           ["男 line", "แปลเก่า", "Yes", "Dialogue", "男", "ミユキ", "None", "Map003", "6", ""],
           ["HP", "HP", "Yes", "System", "System", "Player", "None", "System", "9", ""]]
    new = [head,
           ["マスター line", "", "Yes", "Dialogue", "マスター", "ミユキ", "None", "Map003", "2", ""],
           ["男 line", "", "Yes", "Dialogue", "男", "女", "None", "Map003", "6", ""],  # Triad ใหม่: ผู้ฟังเปลี่ยน
           ["HP", "", "Yes", "System", "System", "Player", "None", "System", "9", ""]]
    assert carry_over_translations(old, new) == (2, 1)
    assert [r[1] for r in new[1:]] == ["แปลแล้ว", "", "HP"]


def test_line_splitter_keeps_trailing_blank_line_and_ai_breaks():
    from atf.core.smart_line_splitter import SmartLineSplitter as S
    # ต้นฉบับมีบรรทัดว่างท้าย: ห้ามตัดคำแปลกลางประโยคเพื่อเติมบรรทัด
    assert S.split_thai_to_match_original("\\AA[2]結婚してしばらく経つけどさ…\n", "\\AA[2]เราแต่งงานกันมาสักพักแล้วสินะ…") == "\\AA[2]เราแต่งงานกันมาสักพักแล้วสินะ…\n"
    # AI แบ่งบรรทัดเท่าต้นฉบับแล้ว: คงจุดตัดของ AI
    ai = "\\AA[1]~♪\nวันนี้ก็ต้องออกไปทำงานแต่เช้าอีกแล้วสินะ~"
    assert S.split_thai_to_match_original("\\AA[1]～♪\n今日もお仕事早いわね～。", ai) == ai


def test_token_budget_splits_batches_by_real_tokens():
    from atf.tools.chatgpt_translator_runner import ITEM_OVERHEAD_TOKENS, SCENE_OVERHEAD_TOKENS, count_tokens
    assert 0 < count_tokens("ミユキ、今日は寝かさねぇぜ…") < 20
    items = [{"scene_id": f"s{n}", "text": "あ" * 40, "row_idx": n} for n in range(100)]
    per = count_tokens("あ" * 40) + ITEM_OVERHEAD_TOKENS + SCENE_OVERHEAD_TOKENS  # ฉากละ 1 บรรทัด
    batches = ChatGPTTranslatorRunner.pack_into_scene_batches(items, max_items_per_batch=200, budget_tokens=per * 30)
    assert [len(b) for b in batches] == [30, 30, 30, 10]
    # ฉากเล็กเติมช่องว่างของ batch ก่อนหน้า (first-fit) แทนเปิด batch ใหม่
    mixed = [{"scene_id": "big", "text": "あ" * 40, "row_idx": n} for n in range(25)]
    mixed += [{"scene_id": "mid", "text": "あ" * 40, "row_idx": 100 + n} for n in range(10)]
    mixed += [{"scene_id": "small", "text": "あ" * 40, "row_idx": 200}]
    item = per - SCENE_OVERHEAD_TOKENS
    packed = ChatGPTTranslatorRunner.pack_into_scene_batches(mixed, max_items_per_batch=200, budget_tokens=item * 30)
    assert [sorted({i["scene_id"] for i in b}) for b in packed] == [["big", "small"], ["mid"]]


def test_split_scene_gets_position_earlier_and_later_lines():
    r = ChatGPTTranslatorRunner.__new__(ChatGPTTranslatorRunner)
    r.scene_recent_lines = {}
    for n in range(10, 30):
        r._remember_scene_line("Map006", "Ev1", n, "ケンイチ", f"\\F1[x]台詞{n}", f"บท{n}")
    r._remember_scene_line("Map006", "Ev2", 5, "ミユキ", "別の場面", "ฉากอื่น")
    r.scene_pending_lines = {("Map006", "Ev1"): {n: ("ミユキ", f"返事{n}") for n in range(30, 50)}}
    batch = [{"file": "Map006", "scene_id": "Ev1", "row_idx": n} for n in range(30, 40)]
    batch.append({"file": "Map006", "scene_id": "Ev3", "row_idx": 60})
    block = r._scene_continuity_block(batch, {"Ev1": "S1", "Ev3": "S2"})
    assert "[S1] This batch holds lines 21–30 of 40" in block and "ฉากอื่น" not in block and "[S2]" not in block
    earlier = block.split("EARLIER (already translated")[1].split("LATER (next batch")[0]
    assert earlier.count("\n- ") == 10 and "- [S1] ケンイチ: 台詞20 → บท20" in earlier
    later = block.split("LATER (next batch, source only):")[1]
    assert later.strip().splitlines() == [f"- [S1] ミユキ: 返事{n}" for n in range(40, 45)]
    whole = [{"file": "Map006", "scene_id": "Ev9", "row_idx": 1}]
    assert r._scene_continuity_block(whole, {}) == ""


def test_bisect_cuts_at_scene_boundary():
    b = [{"scene_id": s} for s in "AAAAABBBBBBBBBBCCC"]
    assert ChatGPTTranslatorRunner._scene_split_point(b) == 5
    assert ChatGPTTranslatorRunner._scene_split_point([{"scene_id": "A"}] * 6) == 3


def test_plugin_codes_survive_translation():
    """โค้ดปลั๊กอิน (\\F1[..] \\AA[1] \\HC[..]) ต้องไม่หายไปกับคำแปล: โค้ดนำหน้าไปอยู่กับ prefix, โค้ดกลางประโยคเป็น token ที่ตรวจครบ"""
    from atf.core.control_code_masker import MessageCodeMasker
    from atf.tools.chatgpt_translator_runner import LEADING_CODES_RE

    src = "\\F1[KEN]\\M1[shake]\\AA[1]ボクが\\HC[4fd0e0]紳士\\HC[-]さん\\N[1]"
    lead = LEADING_CODES_RE.match(src).group(0)
    assert lead == "\\F1[KEN]\\M1[shake]\\AA[1]"
    assert LEADING_CODES_RE.match("\\N[1]は") is None  # ชื่อนักแสดงเป็นข้อความในประโยค ห้ามย้ายออก
    m = MessageCodeMasker()
    r = m.mask(src[len(lead):])
    assert "\\HC" not in r.masked_text and len(r.original_literals) == 2
    ok = m.unmask(r.masked_text.replace("ボクが", "ผม"), expected_tags=r.original_tags, engine="rpgm", expected_literals=r.original_literals)
    assert ok.is_valid_literal_parity and "\\HC[4fd0e0]" in ok.unmasked_text and "\\N[1]" in ok.unmasked_text
    bad = m.unmask("ผม", expected_tags=r.original_tags, engine="rpgm", expected_literals=r.original_literals)
    assert not bad.is_valid_literal_parity


def test_split_point_ignores_boundary_near_the_edge():
    """รอยต่อฉากที่อยู่ริมขอบ (39/1) แบ่งแล้วไม่ช่วยอะไร: ใช้กึ่งกลางแทน"""
    from atf.tools.chatgpt_translator_runner import ChatGPTTranslatorRunner as R
    batch = [{"scene_id": "A"}] * 39 + [{"scene_id": "B"}]
    assert R._scene_split_point(batch) == 20
    batch = [{"scene_id": "A"}] * 18 + [{"scene_id": "B"}] * 22
    assert R._scene_split_point(batch) == 18
