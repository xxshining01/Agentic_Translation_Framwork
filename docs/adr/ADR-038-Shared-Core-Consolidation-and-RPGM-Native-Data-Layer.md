# ADR-038: Shared Core Consolidation & RPG Maker Native Data Layer

- **Status:** Accepted — ขั้น 1–7 ทำแล้ว (2026-12-16)
- **ผลการตรวจ (sandbox, เกม Miyuki-san):** `rpgm extract` = 4,904 แถว ตรงกับ CSV ของ Translator++ ทุก (Filename, Row, Original); inject ด้วย Initial ว่าง = JSON เหมือนเดิมทั้ง 57 ไฟล์; `prepare-table` จับตำแหน่งได้ 4,904/4,904; `export-lang` จากคำแปลใน `en.json` ได้ blocks/choices ตรงกับ `en.json` 100%; `tests/test_rpgm_data_layer.py` ผ่าน
- **ขั้น 7 ที่ทำแล้ว:** `watchdog_shutdown.py` / `smart_line_splitter.py --file` อ่าน path จาก manifest, docstring export, `export` หยุดเมื่อจำนวนแถวหรือ Original ไม่ตรง, ลบ test ของโมดูลที่ถูกลบ, `test_ocr_detector.test_image` → `check_image` (hardcode 38 → 36)
- **ขั้น 7 รอบสอง:** ลบข้อมูลของเกมก่อนหน้าที่ฝังในโค้ด (แค็ตตาล็อกภาพแชต ~630 บรรทัดใน `image_chat_localizer.py`, คำแปลรายบรรทัดใน runner, แก้รายแถว/ชื่อแท็กใน `clean_enriched_table.py` ซึ่งตอนนี้อ่านชื่อจาก glossary), ลบ `D_TEXT_TIME_MAP` (ใช้ได้แค่ญี่ปุ่น→ไทย; D_TEXT ส่งให้ AI แปลตามบริบทแทน), ตัวตรวจ hardcode ไม่นับคำไทยในพจนานุกรม (ลุง/ผู้ชาย/บาร์ ไม่ใช่ชื่อเฉพาะ) → hardcode 0
- **Scope:** โครงสร้างโค้ด `src/atf/` (ไม่เปลี่ยนรูปแบบไฟล์ผลลัพธ์ / manifest / CLI)

## Context

ตรวจโค้ดจริงเมื่อ 2026-12-16 (AST scan ทุกไฟล์ใน `src/`, `scripts/`, root):

| ปัญหา | หลักฐาน |
| :--- | :--- |
| `load_manifest()` ถูกเขียนซ้ำ | 15 ไฟล์ (มี `core/manifest_loader.get_manifest_path` อยู่แล้วแต่ไม่มี `load_manifest`) |
| ChatGPT Bridge client ถูกคัดลอก | `check_bridge_status` / `wait_for_bridge_ready` / `trigger_new_chat` / `call_chatgpt_api` / `extract_json_object` ซ้ำใน 6 ไฟล์ และ **แต่ละสำเนาไม่เหมือนกันแล้ว** (เช่น `extract_json_object` ยาว 8 / 65 / 82 บรรทัด, `call_chatgpt_api` มี/ไม่มี retry) |
| JSON I/O ซ้ำ | `load_json_safe` 7 ไฟล์ (6 สำเนาเหมือนกันทุกตัวอักษร), `atomic_write_json` 2 ไฟล์ |
| Bootstrap ซ้ำ | `sys.path.insert` 26 ไฟล์, `stdout.reconfigure` 22 ไฟล์; import ปนกันสองแบบ `from atf...` และ `from src.atf...` (โมดูลเดียวกันถูกโหลดเป็นสองตัวได้) |
| ตัวอ่าน `plugins.js` ซ้ำ | `extract_game_plugins.py` (root), `tools/extract_plugin_texts.py`, `tools/inject_plugin_texts.py` ต่างมี `parse_plugins_file` ของตัวเอง |
| RPGM พึ่ง Translator++ ทั้งขาเข้าและขาออก | ไม่มีโค้ดอ่าน/เขียน `www/data/*.json`; `GameDisplayableEngine` จัด Displayable โดย **เทียบตัวข้อความ** กับ JSON (ข้อความเดียวกันต่างบริบทจึงได้ Role ผิดได้); `export` จับคู่แถวด้วย **ลำดับแถว** และทำต่อแม้จำนวนแถวไม่เท่ากัน (แค่เตือน) |
| ของค้างจากเกมอื่น / ชุดทดสอบเสีย | `smart_line_splitter.py --file` ชี้ไฟล์ของเกมอื่น, docstring `export_final_game_patch_csv.py` ระบุ SummerStolen, `watchdog_shutdown.py` มี path เฉพาะเครื่อง, `D_TEXT_TIME_MAP` ฝังคำแปลไทยในโค้ด, `tests/test_tlas_optimization_verification.py` import `cleanup_junk_profiles` ที่ถูกลบแล้ว, `scripts/check_zero_hardcode.py` = FAIL 38 จุด |

## Decision

ทำเป็นขั้น แต่ละขั้นจบในตัว ตรวจผ่านก่อนไปขั้นถัดไป:

1. **`core/manifest_loader.load_manifest()`** — ย้าย logic เดียว (อ่าน `get_manifest_path()`, เตือนเมื่ออ่านไม่ได้, คืน `{}`) แล้วลบสำเนา 15 จุด
2. **`core/jsonio.py`** — `load_json_safe`, `atomic_write_json` (คงพฤติกรรม atomic `os.replace` เดิม)
3. **`core/bridge_client.py`** — รวม client ของ Bridge โดยใช้สำเนาที่ทนทานที่สุดเป็นฐาน (`extract_json_object` 82 บรรทัดจาก `analyze_character_profiles.py`, retry จาก `resolve_scene_triad_ai.py`); พารามิเตอร์ที่ต่างกันจริงให้เป็น argument ไม่ใช่สำเนาใหม่
4. **Bootstrap เดียว** — `atf.py run_script` ตั้ง `PYTHONPATH=src` และ `PYTHONIOENCODING=utf-8` ให้ทุก Stage; มาตรฐาน import เป็น `from atf...` อย่างเดียว; ลบ `sys.path.insert`/`reconfigure` ออกเมื่อไฟล์นั้นไม่ถูกเรียกตรงอีก
5. **`core/rpgm_plugins.py`** — ตัวอ่าน/เขียน `plugins.js` ตัวเดียวให้ทั้ง 3 เครื่องมือ
6. **`src/atf/rpgm/` (Native Data Layer)** — คู่กับ `src/atf/renpy/`:
   - `extract`: อ่าน `www/data/*.json` เดินตามโครงสร้าง (event command code + JSON path) เขียน CSV 10 คอลัมน์ `Original, Initial, Displayable, Role, Speaker, Listener, Third_Person, Filename, Row, Note` — Displayable/Role ตัดสิน **ตามตำแหน่ง** ไม่ใช่ตัวข้อความ; รวม 401/405 ต่อเนื่องเป็นก้อนเดียว
   - `inject`: เขียนคำแปลกลับ JSON โดยจับคู่ `Filename+Row` และ **หยุดทันทีถ้า Original ไม่ตรง** (ไม่มีการเลื่อนแถวเงียบ)
   - `export-lang`: ส่งออกเป็นตารางภาษาสำหรับเกมที่มีระบบเปลี่ยนภาษาในตัว (เช่น `data/lang/<lang>.json`) — แยกเป็น adapter ต่อรูปแบบ ไม่ผูกกับเกมใดเกมหนึ่ง
   - ต้นแบบที่ผ่าน round-trip test แล้ว: `rpgm_csv.py` (โฟลเดอร์เกม Miyuki-san)
7. **เก็บกวาด** — แก้ค่าเริ่มต้น/ข้อความที่ค้างจากเกมอื่น, ซ่อมหรือลบ test ที่ import โมดูลที่ไม่มีแล้ว, ย้าย `D_TEXT_TIME_MAP` ไปเป็นข้อมูลใน glossary/template, แก้ `export` ให้ใช้ `output_enriched_csv` และหยุดเมื่อจำนวนแถวไม่ตรง

## Verification (ทุกขั้น)

- `python scripts/check_zero_hardcode.py` ต้องไม่เพิ่มจาก baseline 38 (ขั้น 7 ต้องลดลง)
- ทดสอบ Read-only บนสำเนา: `prepare-*` / `translate --dry-run` / `verify` ให้ผลเท่าเดิม (diff ไฟล์ผลลัพธ์ก่อน–หลัง)
- ขั้น 6: round-trip (`extract` → `inject` ด้วย Initial ว่าง) ต้องได้ JSON เท่าต้นฉบับทุกไฟล์

## Consequences

- ลดโค้ดซ้ำราว 600+ บรรทัด และพฤติกรรม Bridge จะเหมือนกันทุก Stage (ปัจจุบันแต่ละ Stage retry/parse ไม่เท่ากัน)
- ความเสี่ยง: การรวม client อาจเปลี่ยนพฤติกรรมของ Stage ที่เคยใช้สำเนาที่อ่อนกว่า — ต้อง diff ผลลัพธ์จริง
- RPGM ไม่ต้องพึ่ง Translator++ อีก แต่ยังรองรับ CSV 5 คอลัมน์เดิมเป็นทางเลือก
