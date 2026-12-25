# ADR-039: Multi-Dimensional Pronoun Space & Translation Context

- **Status:** Accepted (2026-12-16)
- **Supersedes:** formality-ladder logic in `taxonomy_pronoun_engine.resolve_pronouns_from_taxonomy`, `pronoun_mapping_rules`, `formality_levels` (taxonomy ≤ v3.5)

## Context
- สรรพนามไทยถูกเลือกจากระดับภาษา 1–5 แกนเดียว ผ่าน if/else ในโค้ด เช่น ระดับ 2 เป็น `ผม` และระดับ 1 เป็น `กู/มึง` ผลจึงแข็งทื่อและไม่ตรงงานแปลวรรณกรรม
- `prepare-profiles` รวมผลรายฉากแบบ "ค่าหลังสุดทับค่าก่อน" (LOVING/HOSTILE ชนะ) ทำให้ข้อมูลแกว่งตามลำดับฉาก
- `prepare-taxonomy` รันเป็นขั้นท้ายๆ ส่วนตัวโหลดแอบไปหยิบ `data/tlas/taxonomy.json` ซึ่งเป็นไฟล์ของเกมก่อนหน้า
- ขั้นแปลได้กฎ "ล็อก 1 คำ" ไม่มีบริบทของฉาก และ AI ต้องตอบ speaker/listener ซ้ำกับที่ Triad ทำไว้แล้ว

## Decision
1. **`taxonomy.json["pronoun_space"]` (v4.0)**
   - มี 4 มิติ ได้แก่ politeness, closeness, power และ attitude แต่ละมิติมีค่า -2..+2
   - AI ตอบเป็น**แท็กที่มีเกณฑ์สังเกตได้** ไม่ตอบเป็นตัวเลข โดยพรอมต์สร้างจาก `dimensions` และ `criteria` ใน taxonomy
   - สรรพนามแต่ละคำมี `regions` ได้หลายก้อน (เกาส์เซียนที่ความกว้างแต่ละมิติไม่เท่ากัน) พร้อม `gate` (เพศ, วัย, `setting`) และตัวคูณ `prefer`
   - คะแนนคิดเฉพาะมิติที่มีหลักฐาน คำที่คะแนนถึง `option_ratio` ของอันดับหนึ่งเป็นตัวเลือกสำรอง สูงสุด `max_options` คำ
   - `setting` (modern/historical/fantasy) ใช้เปิดหรือปิดคำยุคเก่า
2. **การรวมผลที่ทำซ้ำได้**
   - เก็บทุกข้อสังเกตรายฉากไว้ใน checkpoint v8.0
   - รวมด้วย**ค่ามัธยฐานแยกตามบริบท** (`CTX_*`) พร้อมความมั่นใจรายมิติ
   - โหมดหลักให้คำหลัก ส่วนคำหลักของโหมดอื่นต่อท้ายเป็นตัวเลือก
   - `evidence_cues` เป็นตารางรายภาษา แต่ใช้ทุกตารางพร้อมกันได้ ทำหน้าที่บีบค่ามิติจากบทพูดจริงที่นับด้วยโค้ด
   - ภาษาที่ไม่มีตาราง ระบบยังทำงานได้ครบ
3. **ใช้แหล่งเดียว:** `resolve_from_vector` ใช้ร่วมกันทั้งโปรไฟล์ คู่ Self กฎ demographic และ audit ส่วน `resolve_pronouns_from_taxonomy` เดิมแปลงแท็กรุ่นเก่าผ่าน `legacy_tag_vectors` เพื่อให้ `--resynthesize-only` ใช้ checkpoint v7.1 ได้
4. **ลำดับขั้นตอน**
   - `prepare-taxonomy` รันก่อน `prepare-profiles` และเติมส่วนใหม่ของ template ลงไฟล์เดิมโดยไม่ทับค่าที่ผู้ใช้แก้ไว้
   - ตัวโหลดใช้เฉพาะไฟล์ของโปรเจกต์ หรือ template เท่านั้น
5. **ขั้นแปล**
   - ส่งชุดสรรพนาม (คำแรกคือค่าหลัก) และอนุญาตให้ละสรรพนาม
   - `ท้าย=` ล็อกแค่ระดับ สุภาพหรือไม่สุภาพ ตาม `ending_registers`
   - ส่ง `เรียกขานต้นฉบับ=` ไปด้วย
   - ส่งบริบทฉากจาก `scene_summary` ของ Triad และ `character_description`
   - AI ตอบแค่ `id` กับ `th` และเพิ่ม `triad_note` ได้
6. **คงคำอธิบายจาก `enrich-profiles` ไว้เมื่อสังเคราะห์ใหม่**

## Consequences
- การปรับจูนทำที่ข้อมูล (`regions` ใน taxonomy) โดยมี `tests/test_pronoun_space.py` เป็นชุดสถานการณ์มาตรฐานคุมไม่ให้กรณีอื่นพัง
- โครงการที่ใช้ `pronoun_mapping_rules` เดิมต้องย้ายกฎไปเขียนเป็น `regions` หรือ `gate`
- `prepare-profiles` รุ่นนี้ยังเรียก AI แยกจาก Triad อยู่ การรวมเข้ากับรอบ Triad (ลด API call) เลื่อนไปทำภายหลัง เพราะต้องรัน Triad ใหม่ทั้งเกม

## Amendment 2026-12-16 — literary register & scene consistency (taxonomy v4.1)
- กู/มึง: one narrow region at politeness≈-2 & attitude≈-2 (was also a "buddies" region); ฉัน gains a rude region and แก becomes the main rude address → crude-but-not-extreme speech renders ฉัน/แก as in Thai fiction.
- มัน (third person): non-human by default (gate target_species; HUMAN ×0.25, only surfaces as an option at extreme contempt). New contemptuous referents หมอนั่น (male/unknown) / ยัยนั่น (female).
- ตัวเอง needs politeness≈0 (crude sexual scenes tagged closeness/attitude +2 no longer yield lover-talk).
- Evidence cues bound only the primary mode; minority modes keep their own vector (ties → mode least moved by cues).
- Translation keeps a per-scene memory of the first pronoun each pair used (pythainlp tokens) and marks it `(ฉากนี้ใช้ X)` for later batches of the same scene.
- Real-data effect (Miyuki-san, 26 pairs): crude words as default 3→1 pair (田中→ミユキ, who calls her ババア), มัน 4→1, ตัวเอง only between the spouses.

## Amendment 2026-12-20 — code picks one word per scene from the option set
**Why (history, so this is not reversed again by accident):**

| Design | Who picks | Failure |
|---|---|---|
| Before ADR-039: one word per pair | code, once for the whole game | stiff: a quarrel and small talk use the same word |
| ADR-039: option set sent to the LLM | the LLM, on every line | words flip inside a scene with no mood change |
| This amendment | code, once per pair per scene, from the same option set | a mood turn inside a scene is followed only if the source shows it |

This is **not** a return to the first design: options, the pronoun space and `modes` stay; they are now the input of the choice.

**Causes of the flipping under the option-set design:**
- `option_ratio` 0.6 gives a male→female pair more than one word in 377 of 625 tag combinations.
- One minority scene added its word to the pair's options for the whole game.
- `modes` (which word belongs to which context) was computed, then dropped before translation.
- The per-scene memory copied the LLM's first pick (even a wrong one), was filled only after a batch, was lost on resume, and kept thoughts (`Self`) apart from speech.
- The audit accepted any word in the set, and missed กู/มึง/เธอ/แก even when the set had one word. Until now this was written only in `session_history.md`.

**Decision:**
1. `prepare-matrix` keeps `modes` in each pair rule. `load_triad_extras` reads each scene's `CTX_*` label per pair from `logs/triad_resolution.jsonl` (no new AI call).
2. `triad_extras.lock_style`, used by both translator and auditor, returns exactly one word per slot: the mode seen in the same context at least `min_mode_count` times (2), otherwise the pair's main word. Group listeners also get one word. Several listeners with different words still show `A/B`.
3. The source may override the scene only by changing register itself (`register_switch_cues`, per language). It then holds for that speaker→listener until a polite cue or the end of the scene, and only moves to a mode the pair already has.
4. Thoughts use the speaker's usual self word, from the pair with the most observations.
5. The audit checks `audit_words` against the locked word. Words that can also mean a third person (`audit_words_third`) are checked only when Triad says no third person is mentioned.
6. `scene_pronoun_memory` is removed: the lock is recomputed from files, so a resumed run gives the same word.
7. `python atf.py pronoun-report` counts flips and off-lock rows without AI, to compare before and after.

**Known limits:**
- A wrong `CTX_*` label makes the whole scene wrong, consistently. The report cannot see that; a person has to read samples.
- A batch that packs several scenes has one shared label, so it is ignored and the main word is used.
- Languages without `register_switch_cues` follow the scene label only.
- Tests use invented dialogue. Quality on a real game has not been measured yet.
- Tests: `tests/test_pronoun_scene_lock.py`.
