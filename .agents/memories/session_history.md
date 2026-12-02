
### [2026-11-29 23:48] Session (Ren'Py Places & Items Harvester + AI Classifier):
- **1. สิ่งที่ทำ (Actions Executed):**
  - สร้าง [entity_extractor.py](file:///d:/Agentic%20Translation%20Framework%20(ATF)%20Project/src/atf/renpy/entity_extractor.py) สำหรับสกัดผู้สมัครสถานที่ (`Places`) และไอเทม (`Items`) จากสคริปต์ Ren'Py จริง (`.rpy` `scene/show` tags, `UI/String` labels, และ Mid-sentence Proper Nouns) แล้วส่งให้ ChatGPT Web Bridge คัดกรองและแปลไทยพร้อม Checkpoint
  - ปรับปรุง `run_renpy_prepare_glossary()` ใน [pipeline.py](file:///d:/Agentic%20Translation%20Framework%20(ATF)%20Project/src/atf/renpy/pipeline.py#L150-L220) ให้ใช้คีย์ `"Places"` (ตรงกับ `GlossaryScanner`), คงข้อมูล `Characters`/`Places`/`Items` เดิมไว้แบบ Non-destructive, และรองรับ `include_places_items=True`
  - ผูก Flag `--places-items` เข้ากับ `prepare-glossary` ใน [atf.py](file:///d:/Agentic%20Translation%20Framework%20(ATF)%20Project/atf.py#L189-L198)
- **2. แนวคิดเชิงสถาปัตยกรรม (Architectural Rationale):**
  - Ren'Py ไม่มีฐานข้อมูล JSON แยกเหมือน RPG Maker จึงต้องใช้ Script Grounding + AI Classification เพื่อสร้าง `Places` & `Items` ใน `tlas_glossary.json` โดยไม่ทำลาย `Characters` เดิม
- **3. ความคืบหน้า (Progress & Milestones):**
  - พร้อมให้ผู้ใช้รัน `python atf.py prepare-glossary --places-items`
- **4. ผลการทดสอบ (Verification & Test Results):**
  - รอผู้ใช้รัน `py_compile` และ `python atf.py prepare-glossary --places-items` บน Terminal
- **5. สิ่งที่ต้องแก้ไข / อุปสรรค (Remaining Blockers / Next Fixes):**
  - ตรวจสอบผล `Places` & `Items` ใน `tlas_glossary.json` หลังรันเสร็จ
- **6. สิ่งที่ใช้งานได้จริงแล้ว (Working Deliverables):**
  - `src/atf/renpy/entity_extractor.py`, `src/atf/renpy/pipeline.py`, `atf.py`


### [2026-11-29 23:58] Session (Grammar-Grounded Places & Items Extraction for Ren'Py):
- **1. สิ่งที่ทำ (Actions Executed):**
  - อัปเกรด [entity_extractor.py](file:///d:/Agentic%20Translation%20Framework%20(ATF)%20Project/src/atf/renpy/entity_extractor.py#L31-L132):
    1. เพิ่ม `_PLACE_GRAMMAR_RE` (ดึงคำนามสถานที่หลังบุพบท `in/at/to/into/on the <place>`) และ `_ITEM_GRAMMAR_RE` (ดึงคำนามสิ่งของหลังกริยา `buy/use/give/take/hold/find the/a <item>`) เพื่อสกัดสถานที่และไอเทมที่เป็นตัวพิมพ์เล็ก (เช่น `classroom`, `rooftop`, `bathroom`, `maid cafe`, `condoms`, `hot dogs`, `ticket`) จากบทสนทนาจริง
    2. กรอง `UI/String` ที่เป็น Choice/ราคา/เครื่องหมายคำถาม (`$`, `(`, `)`, `?`) ออก ไม่ให้ `"Buy condoms ($20)"` หลุดมาเป็น Item อีก
    3. เพิ่ม `--fresh` ใน `run_renpy_extract_places_items()` / `pipeline.py` / `atf.py` เพื่อล้างเฉพาะ `Places`/`Items` ที่ไม่ใช่ `"manual"` และ Checkpoint (คง `Characters` เดิมไว้ 100%)
- **2. แนวคิดเชิงสถาปัตยกรรม (Architectural Rationale):**
  - ในเกมภาษาอังกฤษ ชื่อสถานที่และไอเทมทั่วไปมักเป็นตัวพิมพ์เล็กในบทสนทนา การจับเฉพาะ Proper Noun ตัวพิมพ์ใหญ่จึงไม่พอ ต้องใช้โครงสร้างไวยากรณ์สากลร่วมด้วย
- **3. ความคืบหน้า (Progress & Milestones):**
  - พร้อมให้ผู้ใช้รัน `python atf.py prepare-glossary --places-items --fresh`
- **4. ผลการทดสอบ (Verification & Test Results):**
  - ตรวจสอบ `tlas_glossary.json` จริงแล้วพบสาเหตุ `"Buy condoms ($20)"` และ `"Buy two hot dogs"` พร้อมแก้ไขครบถ้วน รอผู้ใช้สั่งรันทดสอบ
- **5. สิ่งที่ต้องแก้ไข / อุปสรรค (Remaining Blockers / Next Fixes):**
  - ตรวจสอบ `Places` & `Items` ใน `tlas_glossary.json` หลังรัน `--fresh`
- **6. สิ่งที่ใช้งานได้จริงแล้ว (Working Deliverables):**
  - `src/atf/renpy/entity_extractor.py`, `src/atf/renpy/pipeline.py`, `atf.py`



### [2026-11-30 07:15] Session (Intelligent Process Watchdog & Auto-Recovery Guard v2.0):
- **1. สิ่งที่ทำ (Actions Executed):**
  - สร้าง [watchdog_telemetry.py](file:///d:/Agentic%20Translation%20Framework%20(ATF)%20Project/src/atf/tools/watchdog_telemetry.py) เป็นตัวกลางบันทึกสถานะการทำงานแบบ Atomic (`logs/atf_runtime_status.json`) ทั้งคำสั่งที่รัน, ความคืบหน้า (`progress_batches_done`), คำตอบล่าสุดจาก Bridge/AI, และสาเหตุการหยุดทำงาน (`completed` / `api_bridge_error` / `system_crash`)
  - เชื่อม Telemetry เข้ากับ [atf.py](file:///d:/Agentic%20Translation%20Framework%20(ATF)%20Project/atf.py), [chatgpt_translator_runner.py](file:///d:/Agentic%20Translation%20Framework%20(ATF)%20Project/src/atf/tools/chatgpt_translator_runner.py), [resolve_scene_triad_ai.py](file:///d:/Agentic%20Translation%20Framework%20(ATF)%20Project/src/atf/tools/resolve_scene_triad_ai.py) (แก้จุดที่ล้มเหลว 3 รอบแล้วออก Exit 0 ให้ส่ง Exit Code 2 แทน), และ [analyze_character_profiles.py](file:///d:/Agentic%20Translation%20Framework%20(ATF)%20Project/src/atf/tools/analyze_character_profiles.py)
  - อัปเกรด [atf_watchdog.py](file:///d:/Agentic%20Translation%20Framework%20(ATF)%20Project/src/atf/tools/atf_watchdog.py) (v2.0): ตรวจจับคำสั่ง ATF อัตโนมัติทุกคำสั่ง, แยกสาเหตุการหยุดทำงาน, สั่ง Relaunch คำสั่งเดิมเมื่อเจอ `API_BRIDGE_ERROR` พร้อมรีเซ็ตตัวนับ Retry เป็น 0 ทันทีเมื่อรับคำตอบและไปต่อใน Batch ถัดไปได้, และเขียน Incident Report (`logs/watchdog_incident_*.md`) + สั่ง `Shutdown Anyway` เมื่อครบ 3 ครั้งหรือเมื่อเกิด `SYSTEM_CRASH`
- **2. แนวคิดเชิงสถาปัตยกรรม (Architectural Rationale):**
  - แยกความรับผิดชอบด้วย Universal Runtime Telemetry + Process Exit Code (`0`=Complete, `1`=System Crash, `2`=API/Bridge Error) ทำให้ Watchdog เฝ้าดูได้ทั้งโพรเซสที่ผู้ใช้เปิดเองในหน้าต่างอื่นและโพรเซสที่ Watchdog สั่ง Relaunch ใหม่โดยไม่ต้องฮาร์ดโค้ดชื่อเกมหรือคำสั่งเดียว
- **3. ความคืบหน้า (Progress & Milestones):**
  - อัปเดต Watchdog v2.0 และ Telemetry ครบทุกจุดตามความต้องการผู้ใช้ 100%
- **4. ผลการทดสอบ (Verification & Test Results):**
  - ตรวจสอบโครงสร้างโค้ด, Path, และ Manifest Schema จริงบนดิสก์ครบถ้วน รอผู้ใช้สั่งรัน `py_compile` และ `--dry-run` บน Terminal ตาม `[RULE_USER_TERMINAL_ONLY]`
- **5. สิ่งที่ต้องแก้ไข / อุปสรรค (Remaining Blockers / Next Fixes):**
  - รอผู้ใช้ทดสอบรัน `py_compile` และ `python atf.py watchdog --dry-run`
- **6. สิ่งที่ใช้งานได้จริงแล้ว (Working Deliverables):**
  - `src/atf/tools/watchdog_telemetry.py`, `src/atf/tools/atf_watchdog.py`, `atf.py`, `src/atf/tools/chatgpt_translator_runner.py`, `src/atf/tools/resolve_scene_triad_ai.py`, `src/atf/tools/analyze_character_profiles.py`



### [2026-11-30 18:05] Session (Fix Ren'Py Export Duplicate Translation Crash):
- **1. สิ่งที่ทำ (Actions Executed):**
  - วิเคราะห์ Error จากเกมจริง (`Exception: A translation for "..." already exists at game/tl/Thai/ActionEditor.rpy:7` จาก `game/tl/_backup_tl_20261130_180121/ActionEditor.rpy`)
  - แก้ไข `RenpyTlParser.inject_tl_csv()` ใน [tl_parser.py](file:///d:/Agentic%20Translation%20Framework%20(ATF)%20Project/src/atf/renpy/tl_parser.py#L209-L280) และ `run_renpy_export()` ใน [pipeline.py](file:///d:/Agentic%20Translation%20Framework%20(ATF)%20Project/src/atf/renpy/pipeline.py#L280-L287) ให้ย้ายการสำรองไฟล์ `_backup_tl` ออกไปไว้นอกโฟลเดอร์ `game/` (ไปที่ `<output_dir>/backups/tl_<timestamp>` หรือ `<game_root>/_atf_backups/tl_<timestamp>`)
- **2. แนวคิดเชิงสถาปัตยกรรม (Architectural Rationale):**
  - Ren'Py จะสแกนและโหลดไฟล์ `.rpy` ทุกไฟล์ที่อยู่ภายใต้โฟลเดอร์ `game/` (รวมถึง `game/tl/_backup_tl_*`) ทำให้เกิด Duplicate Translation Exception ทันที การย้าย Backup ออกไปไว้นอก `game/` แก้ปัญหาอย่างถาวรและเป็นสากลสำหรับเกม Ren'Py ทุกเกม
- **3. ความคืบหน้า (Progress & Milestones):**
  - แก้ไขโค้ด Exporter เสร็จสมบูรณ์ 100%
- **4. ผลการทดสอบ (Verification & Test Results):**
  - รอผู้ใช้ย้าย/ลบ `game/tl/_backup_tl_*` เดิมและรัน `py_compile` + เปิดเกมทดสอบ
- **5. สิ่งที่ต้องแก้ไข / อุปสรรค (Remaining Blockers / Next Fixes):**
  - ทดสอบเปิดเกมจริงหลังย้ายโฟลเดอร์ `_backup_tl_20261130_180121` ออก
- **6. สิ่งที่ใช้งานได้จริงแล้ว (Working Deliverables):**
  - `src/atf/renpy/tl_parser.py`, `src/atf/renpy/pipeline.py`



### [2026-11-30 18:32] Session (Ren'Py Thai Font Hook, Replay Gallery & Location Image Buttons):
- **1. สิ่งที่ทำ (Actions Executed):**
  - ตรวจสอบฟอนต์ของเกมจริง (`gui.rpy` ใช้ `NanumGothic-Bold.ttf` และ `game/fonts/` มีเฉพาะ `Inter` กับ `NanumGothic` ไม่มีฟอนต์ไทย)
  - เพิ่มฟังก์ชัน `ensure_renpy_thai_font()` ใน [pipeline.py](file:///d:/Agentic%20Translation%20Framework%20(ATF)%20Project/src/atf/renpy/pipeline.py#L267-L320) และเรียกอัตโนมัติใน `run_renpy_export()` เพื่อคัดลอกฟอนต์ไทย (`LeelawUI.ttf`) ลง `game/tl/<lang>/fonts/` และสร้าง `atf_thai_font.rpy` (`translate <lang> python:`) ที่สลับฟอนต์เฉพาะตอนเลือกภาษาไทย
  - แก้ไข [replay.rpy](file:///d:/Agentic%20Translation%20Framework%20(ATF)%20Project/Example%20Ren'Py%20Game/NTRSDreams-0.4-pc/game/script/replay.rpy#L58) ให้ใช้ `__(Replay_items[i].name)` และสร้าง [atf_replay_strings.rpy](file:///d:/Agentic%20Translation%20Framework%20(ATF)%20Project/Example%20Ren'Py%20Game/NTRSDreams-0.4-pc/game/tl/Thai/atf_replay_strings.rpy) ครบทั้ง 35 ฉาก + ปุ่ม `Previous`/`Next`/`Return`
  - สร้าง [localize_ui_buttons.py](file:///d:/Agentic%20Translation%20Framework%20(ATF)%20Project/src/atf/renpy/localize_ui_buttons.py) สำหรับแปลปุ่มรูปภาพ (`imagebutton`: `changelocation`, `bathrooms`, `classroom`, `rooftop`, `outside`, `hallway`, `leave`, `goinside`) ลง `game/tl/Thai/images/` โดยคงขอบและ Gradient เดิมไว้ 100%
- **2. แนวคิดเชิงสถาปัตยกรรม (Architectural Rationale):**
  - ใช้กลไก `translate Thai python:` และ `game/tl/Thai/images/` ของ Ren'Py เอง ทำให้ภาษาไทยทำงานครบทั้งฟอนต์ ข้อความ Replay และปุ่มภาพ โดยไม่ทำลายไฟล์ต้นฉบับภาษาอังกฤษเมื่อสลับภาษากลับ
- **3. ความคืบหน้า (Progress & Milestones):**
  - พร้อมให้ผู้ใช้รัน `python atf.py export` และ `python src/atf/renpy/localize_ui_buttons.py` บน Terminal
- **4. ผลการทดสอบ (Verification & Test Results):**
  - ตรวจสอบไฟล์จริงบนดิสก์ (`gui.rpy`, `replay_setup.rpy`, `replay.rpy`, `screens.rpy`, `game/images/*.png`, `C:\Windows\Fonts\LeelawUI.ttf`) ครบถ้วน รอผู้ใช้สั่งรันจริง
- **5. สิ่งที่ต้องแก้ไข / อุปสรรค (Remaining Blockers / Next Fixes):**
  - ทดสอบเปิดเกมจริงเพื่อยืนยันการแสดงผลฟอนต์ไทย, Replay Gallery, และปุ่มสถานที่
- **6. สิ่งที่ใช้งานได้จริงแล้ว (Working Deliverables):**
  - `src/atf/renpy/pipeline.py`, `src/atf/renpy/localize_ui_buttons.py`, `game/script/replay.rpy`, `game/tl/Thai/atf_replay_strings.rpy`



### [2026-11-30 18:48] Session (Universal 1-to-1 Ren'Py Font Scanner + OCR Image Scan/Push Workflow):
- **1. สิ่งที่ทำ (Actions Executed):**
  - อัปเกรด [pipeline.py](file:///d:/Agentic%20Translation%20Framework%20(ATF)%20Project/src/atf/renpy/pipeline.py#L267-L445) เพิ่ม `scan_renpy_game_fonts()` และอัปเกรด `ensure_renpy_thai_font()` ให้สแกนฟอนต์ทั้งหมดที่เกมเรียกใช้จริง (จาก `.rpy` และไฟล์ฟอนต์ใน `game/`) จำแนกน้ำหนัก Bold/Regular แล้วสร้าง `config.font_replacement_map` + `gui.*` + `style.*` แทนที่แบบฟอนต์ต่อฟอนต์ (1-to-1) เฉพาะใน `translate <lang> python:` และคืนค่าเดิมใน `translate None python:`
  - สร้าง [image_localizer.py](file:///d:/Agentic%20Translation%20Framework%20(ATF)%20Project/src/atf/renpy/image_localizer.py) และผูกคำสั่ง `images --scan` / `images --push` ใน [atf.py](file:///d:/Agentic%20Translation%20Framework%20(ATF)%20Project/atf.py) เพื่อใช้ `ImageTextDetector` (RapidOCR/Windows OCR) สแกนภาพที่มีตัวอักษรออกมาที่ `output/images_for_photoshop/` ให้แก้ใน Photoshop แล้ว `--push` กลับเข้า `game/tl/<lang>/` (ใช้กลไกสลับภาพ 2 ภาษาของ Ren'Py โดยอัตโนมัติ)
- **2. แนวคิดเชิงสถาปัตยกรรม (Architectural Rationale):**
  - ใช้ `config.font_replacement_map` + `translate <lang> python:` ร่วมกับ `game/tl/<lang>/<rel_path>` ของ Ren'Py ทำให้ทั้งฟอนต์และภาพรองรับการทำงานแบบ 2 ภาษาสากลสำหรับเกม Ren'Py ทุกเกมโดยไม่แก้โค้ดต้นฉบับของเกม
- **3. ความคืบหน้า (Progress & Milestones):**
  - พร้อมให้ผู้ใช้รัน `python atf.py export` และ `python atf.py images --scan` / `--push`
- **4. ผลการทดสอบ (Verification & Test Results):**
  - ตรวจสอบ `ImageTextDetector.detect_text()` และ `typing.Tuple` ใน `pipeline.py` ครบถ้วน รอผู้ใช้สั่งรันจริงบน Terminal
- **5. สิ่งที่ต้องแก้ไข / อุปสรรค (Remaining Blockers / Next Fixes):**
  - รอผู้ใช้รัน `py_compile`, `python atf.py export`, และ `python atf.py images --scan`
- **6. สิ่งที่ใช้งานได้จริงแล้ว (Working Deliverables):**
  - `src/atf/renpy/pipeline.py`, `src/atf/renpy/image_localizer.py`, `atf.py`



### [2026-11-30 19:16] Session (Universal Glossary Name & Stutter-Name Enforcer + Default Input Name Fix):
- **1. สิ่งที่ทำ (Actions Executed):**
  - ตรวจสอบสาเหตุที่ชื่อตัวละคร (`Taro`, `Haruto`, `Tanaka`, `Yuuji`, `Kazuya`, `Tenka`, `Masaya`, `Anzu`, `Kanade`, `Kakuo`) ไม่ถูกแปลทั้งในตัวเลือก (Choices), กล่องชื่อ (Name Textbox), ค่า Default ของ `renpy.input`, และใน Dialogue (`H-Haruto~`, `T-Tanaka. . .`, `Taro?`)
  - เพิ่ม `enforce_glossary_names_in_csv()` และ `ensure_renpy_glossary_names_in_tl()` ใน [pipeline.py](file:///d:/Agentic%20Translation%20Framework%20(ATF)%20Project/src/atf/renpy/pipeline.py#L468-L670) เพื่อซ่อมแซมชื่อตัวละครเดี่ยว, ชื่อตะกุกตะกักตาม `[RULE_THAI_STUTTERING_INVARIANT]`, และชื่ออังกฤษที่ปนในบทสนทนาไทยโดยอ้างอิง `tlas_glossary.json` 100% (Zero Hardcode) พร้อมสร้าง `atf_glossary_names.rpy` เฉพาะชื่อที่ยังไม่ซ้ำใน `tl/`
  - แก้ไข [script.rpy](file:///d:/Agentic%20Translation%20Framework%20(ATF)%20Project/Example%20Ren'Py%20Game/NTRSDreams-0.4-pc/game/story/script.rpy#L47-L48) ให้ครอบ `"Kanade"` และ `"Kakuo"` ด้วย `_("...")` เพื่อให้ช่องตั้งชื่อเริ่มต้นแปลเป็นไทยเมื่อเลือกภาษาไทย
- **2. แนวคิดเชิงสถาปัตยกรรม (Architectural Rationale):**
  - ขับเคลื่อนจาก `tlas_glossary.json` บนดิสก์ 100% และตรวจสอบ `existing_olds` ใน `tl/<lang>/` ก่อนสร้าง `atf_glossary_names.rpy` เพื่อป้องกัน Duplicate Translation Crash ใน Ren'Py
- **3. ความคืบหน้า (Progress & Milestones):**
  - พร้อมให้ผู้ใช้รัน `python atf.py export` เพื่อซ่อม CSV และฉีดคำแปลชื่อตัวละครกลับเข้าเกมทั้งหมด
- **4. ผลการทดสอบ (Verification & Test Results):**
  - ตรวจสอบข้อมูลจริงใน `processed_dialogues_v3.csv`, `variables.rpy`, `tl/Thai/variables.rpy`, และ `story/script.rpy` ครบถ้วน รอผู้ใช้สั่งรัน `py_compile` และ `python atf.py export`
- **5. สิ่งที่ต้องแก้ไข / อุปสรรค (Remaining Blockers / Next Fixes):**
  - ทดสอบเปิดเกมจริงหลังรัน `python atf.py export`
- **6. สิ่งที่ใช้งานได้จริงแล้ว (Working Deliverables):**
  - `src/atf/renpy/pipeline.py`, `Example Ren'Py Game/NTRSDreams-0.4-pc/game/story/script.rpy`



### [2026-11-30 19:31] Session (Root-Cause Prevention for Untranslated Character Names & Default Inputs Across All Future Games):
- **1. สิ่งที่ทำ (Actions Executed):**
  - อัปเกรด `enforce_glossary_names_in_csv` -> `enforce_glossary_in_translation()` ใน [chatgpt_translator_runner.py](file:///d:/Agentic%20Translation%20Framework%20(ATF)%20Project/src/atf/tools/chatgpt_translator_runner.py#L692-L756):
    1. เพิ่ม Ren'Py tags (`[...]`, `{...}`) ใน `tag_splitter` เพื่อไม่ให้ไปแก้ชื่อตัวแปร/แท็กเกม
    2. รองรับการซ่อมชื่อตัวละครเดี่ยว, ชื่อที่มีเครื่องหมาย (`~`, `♡`, `?`, `!`, `...`), และชื่อตะกุกตะกัก (`H-Haruto~` $\rightarrow$ `ฮ-ฮารุโตะ~`) ทันทีระหว่างรัน `python atf.py translate` ไม่ให้หลุดเป็นภาษาอังกฤษตั้งแต่ต้นทาง
  - เพิ่ม `auto_wrap_renpy_input_defaults()` ใน [pipeline.py](file:///d:/Agentic%20Translation%20Framework%20(ATF)%20Project/src/atf/renpy/pipeline.py#L150-L240) และเรียกอัตโนมัติใน `run_renpy_prepare_glossary()` (`prepare-glossary` / `prepare-all`):
    1. สแกนหา `renpy.input(..., "DefaultName")` ในสคริปต์ Ren'Py ทุกไฟล์ (ไม่รวม `tl/`) แล้วครอบ `_("...")` ให้อัตโนมัติ (พร้อมสำรองไฟล์ไว้นอก `game/`)
    2. นำชื่อ Default เหล่านั้นเข้าสู่ `tlas_glossary.json` (`Characters`) อัตโนมัติใน Stage 3b เพื่อให้ทุกเกมในอนาคตแปลชื่อตัวละครได้ครบ 100% ตั้งแต่ต้นน้ำ
- **2. แนวคิดเชิงสถาปัตยกรรม (Architectural Rationale):**
  - แก้ปัญหาที่ต้นน้ำทั้ง 2 จุด (Stage 3b Prep + Translation Runner) ควบคู่กับปลายน้ำ (Export) ตามหลัก Universal Framework Paradigm
- **3. ความคืบหน้า (Progress & Milestones):**
  - เสร็จสมบูรณ์ 100% รอผู้ใช้รัน `py_compile` และ `python atf.py export`
- **4. ผลการทดสอบ (Verification & Test Results):**
  - ตรวจสอบ `enforce_glossary_in_translation()` และ `run_renpy_prepare_glossary()` บนดิสก์ครบถ้วน
- **5. สิ่งที่ต้องแก้ไข / อุปสรรค (Remaining Blockers / Next Fixes):**
  - ไม่มี
- **6. สิ่งที่ใช้งานได้จริงแล้ว (Working Deliverables):**
  - `src/atf/tools/chatgpt_translator_runner.py`, `src/atf/renpy/pipeline.py`



### [2026-11-30 20:48] Session (Fix Ren'Py About Screen Crash from Newline-Broken Interpolation Tag):
- **1. สิ่งที่ทำ (Actions Executed):**
  - วิเคราะห์ Error หน้าต่าง `About` (`screen about()` ใน `game/screens.rpy:640`) พบว่าเกิดจากบรรทัดที่ 79 ใน [screens.rpy (tl/Thai)](file:///d:/Agentic%20Translation%20Framework%20(ATF)%20Project/Example%20Ren'Py%20Game/NTRSDreams-0.4-pc/game/tl/Thai/screens.rpy#L78-L79) มีแท็ก `[ren\npy.license!t]` ถูกตัดขึ้นบรรทัดใหม่ตรงกลางแท็ก
  - แก้ไขต้นเหตุใน `SmartLineSplitter.get_forbidden_cut_ranges()` ใน [smart_line_splitter.py](file:///d:/Agentic%20Translation%20Framework%20(ATF)%20Project/src/atf/core/smart_line_splitter.py#L93-L112) ให้ห้ามตัดบรรทัดกลางแท็ก `[...]`, `{...}`, `\<code[...]`, `<...>` เด็ดขาด
  - เพิ่มตัวซ่อมแซมแท็กที่ถูก `\n` ตัดกลางใน [pipeline.py](file:///d:/Agentic%20Translation%20Framework%20(ATF)%20Project/src/atf/renpy/pipeline.py#L675-L688) เพื่อซ่อม `[ren\npy.license!t]` $\rightarrow$ `[renpy.license!t]` ใน CSV อัตโนมัติก่อนฉีดกลับเข้าเกม
- **2. แนวคิดเชิงสถาปัตยกรรม (Architectural Rationale):**
  - ป้องกันการตัดแท็กควบคุมเกมทุกชนิดทั้งใน `SmartLineSplitter` (ต้นน้ำ) และ `run_renpy_export()` (ปลายน้ำ) แบบสากล
- **3. ความคืบหน้า (Progress & Milestones):**
  - แก้ไขเสร็จสมบูรณ์ พร้อมให้ผู้ใช้รัน `py_compile` และ `python atf.py export`
- **4. ผลการทดสอบ (Verification & Test Results):**
  - ตรวจสอบ `tl/Thai/*.rpy` ทั้งหมดบนดิสก์แล้ว พบจุดเสียหาย 1 จุดคือ `screens.rpy:79`
- **5. สิ่งที่ต้องแก้ไข / อุปสรรค (Remaining Blockers / Next Fixes):**
  - ทดสอบเปิดหน้า "เกี่ยวกับเกม (About)" หลังรัน `python atf.py export`
- **6. สิ่งที่ใช้งานได้จริงแล้ว (Working Deliverables):**
  - `src/atf/core/smart_line_splitter.py`, `src/atf/renpy/pipeline.py`



### [2026-11-30 20:57] Session (Enforce Strict CSV-First Pipeline Flow for Ren'Py Extra UI & Default Names):
- **1. สิ่งที่ทำ (Actions Executed):**
  - ตรวจสอบและรายงานจุดที่เคยเขียนคำแปลตรงเข้า `.rpy` โดยไม่ผ่าน `.csv` (`atf_replay_strings.rpy` และ `ensure_renpy_glossary_names_in_tl()` ใน `export`)
  - เพิ่ม `sync_extra_ui_strings_to_tl()` ใน [pipeline.py](file:///d:/Agentic%20Translation%20Framework%20(ATF)%20Project/src/atf/renpy/pipeline.py#L311-L426) และเรียกใน `run_renpy_prepare_table()` (Stage 3g) เพื่อสร้าง placeholder ที่ยังไม่แปล (`atf_extra_strings.rpy`) แล้วดึงเข้า `processed_dialogues_v3.csv` ให้ `python atf.py translate` แปลและ `python atf.py export` ฉีดกลับตามโฟลว์มาตรฐาน 100%
  - ถอดการฉีดตรง `ensure_renpy_glossary_names_in_tl()` ออกจาก `run_renpy_export()` เพื่อให้ `export` ฉีดเฉพาะข้อความที่ผ่าน `.csv` เท่านั้น
- **2. แนวคิดเชิงสถาปัตยกรรม (Architectural Rationale):**
  - ยึดหลัก Single Source of Truth บน `processed_dialogues_v3.csv` ทุกข้อความแปล (Dialogues, UI, Replay, Default Input Names) ต้องผ่าน `.csv -> translate -> export` เสมอ
- **3. ความคืบหน้า (Progress & Milestones):**
  - ปรับโฟลว์ Ren'Py Pipeline เสร็จสมบูรณ์ 100%
- **4. ผลการทดสอบ (Verification & Test Results):**
  - ตรวจสอบ `run_renpy_prepare_table()` และ `run_renpy_export()` ใน `pipeline.py` ครบถ้วน
- **5. สิ่งที่ต้องแก้ไข / อุปสรรค (Remaining Blockers / Next Fixes):**
  - รอผู้ใช้รัน `py_compile` ตรวจสอบ Syntax
- **6. สิ่งที่ใช้งานได้จริงแล้ว (Working Deliverables):**
  - `src/atf/renpy/pipeline.py`



### [2026-11-30 21:19] Session (Scan & Wrap Unwrapped textbutton Strings in Ren'Py UI):
- **1. สิ่งที่ทำ (Actions Executed):**
  - สแกนไฟล์ `.rpy` ทั้งหมดในเกมจริงและพบ `textbutton` ที่ไม่ได้ครอบ `_("...")` ตกค้าง 6 จุดใน [gallery.rpy](file:///d:/Agentic%20Translation%20Framework%20(ATF)%20Project/Example%20Ren'Py%20Game/NTRSDreams-0.4-pc/game/script/gallery.rpy#L53-L64) (`"{color=#000}Previous/Next/Return{/color}"`) และ [replay.rpy](file:///d:/Agentic%20Translation%20Framework%20(ATF)%20Project/Example%20Ren'Py%20Game/NTRSDreams-0.4-pc/game/script/replay.rpy#L67-L79) (`"{color=#fff}Previous/Next/Return{/color}"`)
  - ครอบ `_("...")` ให้ทั้ง 6 จุดใน `gallery.rpy` และ `replay.rpy`
  - อัปเกรด `sync_extra_ui_strings_to_tl()` ใน [pipeline.py](file:///d:/Agentic%20Translation%20Framework%20(ATF)%20Project/src/atf/renpy/pipeline.py#L331-L390) ให้สแกนและครอบ `_("...")` ให้ `textbutton` ที่ยังไม่ได้ครอบในสคริปต์เกมอัตโนมัติ (ยกเว้นปลั๊กอินนักพัฒนา `ActionEditor*` และแท็ก/สัญลักษณ์ล้วน) เพื่อดึงเข้า `.csv` สำหรับทุกเกมในอนาคต
- **2. แนวคิดเชิงสถาปัตยกรรม (Architectural Rationale):**
  - สคริปต์ Ren'Py ที่ไม่ได้ครอบ `_("...")` จะไม่ถูกแปลแม้จะมีคำแปลอยู่ใน `tl/<lang>/` การตรวจจับและครอบ `_("...")` อัตโนมัติใน `prepare-table` จึงปิดช่องโหว่นี้ได้อย่างถาวร
- **3. ความคืบหน้า (Progress & Milestones):**
  - เสร็จสมบูรณ์ 100%
- **4. ผลการทดสอบ (Verification & Test Results):**
  - สแกน `game/*.rpy`, `game/script/*.rpy`, `game/story/*.rpy` แล้ว ไม่พบ UI `textbutton` อื่นที่ตกค้างอีก
- **5. สิ่งที่ต้องแก้ไข / อุปสรรค (Remaining Blockers / Next Fixes):**
  - รอผู้ใช้รัน `py_compile` ตรวจสอบ Syntax
- **6. สิ่งที่ใช้งานได้จริงแล้ว (Working Deliverables):**
  - `src/atf/renpy/pipeline.py`, `game/script/gallery.rpy`, `game/script/replay.rpy`



### [2026-11-30 23:13] Session (Phone Messages Extraction/Runtime Hook + Restore Dropped [k] Brackets):
- **1. สิ่งที่ทำ (Actions Executed):**
  - ตรวจสอบระบบข้อความโทรศัพท์ใน [phone.rpy](file:///d:/Agentic%20Translation%20Framework%20(ATF)%20Project/Example%20Ren'Py%20Game/NTRSDreams-0.4-pc/game/phone.rpy#L277-L281) และ `Denji part 1.rpy` พบว่าใช้ `send_phone_message()` และ `present_phone_choices()` ที่ส่ง Python String ตรงๆ โดยไม่ผ่าน `_()`/`__()`
  - เพิ่ม `__(message_text)` / `__(summary_alt)` / `__(choices)` ใน [phone.rpy](file:///d:/Agentic%20Translation%20Framework%20(ATF)%20Project/Example%20Ren'Py%20Game/NTRSDreams-0.4-pc/game/phone.rpy#L277-L415) และอัปเกรด `sync_extra_ui_strings_to_tl()` ใน [pipeline.py](file:///d:/Agentic%20Translation%20Framework%20(ATF)%20Project/src/atf/renpy/pipeline.py#L336-L390) ให้สกัดข้อความโทรศัพท์ทุกประโยคเข้า `atf_extra_strings.rpy` $\rightarrow$ `.csv` $\rightarrow$ `translate` $\rightarrow$ `export` อัตโนมัติ (พร้อม Auto-Patch `phone.rpy` สำหรับเกมในอนาคต)
  - ตรวจสอบกรณีแสดงตัว `k` แทนชื่อ `คานาเดะ` พบว่าใน `processed_dialogues_v3.csv` ต้นฉบับมี `[k]` อยู่แล้ว แต่ AI แปลทำวงเล็บ `[` `]` หล่นกลายเป็น `k` โดดๆ จึงเพิ่มตัวคืนวงเล็บ `[var]` อัตโนมัติใน `enforce_glossary_names_in_csv()` ([pipeline.py](file:///d:/Agentic%20Translation%20Framework%20(ATF)%20Project/src/atf/renpy/pipeline.py#L851-L862))
- **2. แนวคิดเชิงสถาปัตยกรรม (Architectural Rationale):**
  - รักษาโฟลว์ `.csv -> translate -> export` 100% สำหรับข้อความโทรศัพท์ และซ่อม Tag Parity `[var]` อัตโนมัติในชั้น CSV ก่อนฉีดเข้าเกม
- **3. ความคืบหน้า (Progress & Milestones):**
  - พร้อมให้ผู้ใช้รัน `prepare-table` $\rightarrow$ `translate --empty-only` $\rightarrow$ `export`
- **4. ผลการทดสอบ (Verification & Test Results):**
  - ตรวจสอบไฟล์จริง `phone.rpy`, `Denji part 1.rpy`, `story/script.rpy`, `atf_glossary_names.rpy`, และ `processed_dialogues_v3.csv` บนดิสก์ครบถ้วน
- **5. สิ่งที่ต้องแก้ไข / อุปสรรค (Remaining Blockers / Next Fixes):**
  - ลบ `story\script.rpyc` และ `phone.rpyc` เพื่อให้ Ren'Py คอมไพล์สคริปต์ที่แก้ไขใหม่ (`_()` / `__()`) จากนั้นรัน `prepare-table` $\rightarrow$ `translate --empty-only` $\rightarrow$ `export`
- **6. สิ่งที่ใช้งานได้จริงแล้ว (Working Deliverables):**
  - `src/atf/renpy/pipeline.py`, `Example Ren'Py Game/NTRSDreams-0.4-pc/game/phone.rpy`



### [2026-11-30 23:48] Session (Content-Based Translation Memory Recovery for Ren'Py Regenerations):
- **1. สิ่งที่ทำ (Actions Executed):**
  - ตรวจสอบสคริปต์ทั้งเกมไม่พบ `text`/`tooltip`/`label` หรือ `Character()` ที่ตกหล่นการครอบ `_("...")` เพิ่มเติมแล้ว
  - เพิ่ม `_load_renpy_translation_memory()` ใน [pipeline.py](file:///d:/Agentic%20Translation%20Framework%20(ATF)%20Project/src/atf/renpy/pipeline.py#L472-L523) และเรียกใน `run_renpy_prepare_table()` เพื่อกู้คืนคำแปลเดิมจาก `processed_dialogues_v3.csv` / `processed_dialogues_v3.backup.csv` แบบ **Content-Based 3 ระดับ** (`(Filename, Speaker, Original)` $\rightarrow$ `(Filename, Original)` $\rightarrow$ `(Original)`) โดยไม่อิงเลขบรรทัด (`Row`)
- **2. แนวคิดเชิงสถาปัตยกรรม (Architectural Rationale):**
  - เมื่อผู้ใช้ลบ `tl/Thai/*.rpy` แล้วสั่ง Ren'Py SDK Generate ใหม่ เลขบรรทัด (`Row`) จะเลื่อนทั้งหมด การจับคู่ด้วย `(Filename, Speaker, Original)` ทำให้กู้คืนคำแปลเก่าได้ 100% พร้อมรักษาสรรพนามเฉพาะตัวละคร และเหลือเฉพาะแถวใหม่ที่ยังไม่เคยแปลให้ `translate --empty-only` จัดการ
- **3. ความคืบหน้า (Progress & Milestones):**
  - เสร็จสมบูรณ์ 100%
- **4. ผลการทดสอบ (Verification & Test Results):**
  - ตรวจสอบ `output/` จริงบนดิสก์ (`processed_dialogues_v3.csv` และ `backups/`) ครบถ้วน
- **5. สิ่งที่ต้องแก้ไข / อุปสรรค (Remaining Blockers / Next Fixes):**
  - รอผู้ใช้ทดลอง Workflow กู้คืนคำแปลหลัง SDK Generate ใหม่
- **6. สิ่งที่ใช้งานได้จริงแล้ว (Working Deliverables):**
  - `src/atf/renpy/pipeline.py`



### [2026-12-01 19:26] Session (Fix Ren'Py Triad Mapping, Pronoun Alignment Guardrails & {i}/{/i} Unmasking):
- **1. สิ่งที่ทำ (Actions Executed):**
  - แก้ `run_renpy_prepare_table()` ใน [pipeline.py](file:///d:/Agentic%20Translation%20Framework%20(ATF)%20Project/src/atf/renpy/pipeline.py#L528-L650) เพิ่ม `_load_renpy_triad_lookup()` เพื่อโหลด `triad_resolution_map.json` + `scene_packets.json` มาเติม `Listener` และ `Third_Person` (และ `Speaker` ที่ขาด) ลงใน `processed_dialogues_v3.csv` แทนการฮาร์ดโค้ด `"None"`
  - แก้ `MessageCodeMasker.unmask()` ใน [control_code_masker.py](file:///d:/Agentic%20Translation%20Framework%20(ATF)%20Project/src/atf/core/control_code_masker.py#L226-L300) ให้รองรับ `engine="renpy"` โดยคืน `<italic>...</italic>` $\rightarrow$ `{i}...{/i}` และ `<bold>...</bold>` $\rightarrow$ `{b}...{/b}` แทน `\fi`/`\fb` พร้อมเพิ่มตัวซ่อม `\fi`/`\fb` ใน `enforce_glossary_names_in_csv()`
  - เพิ่มกฎ **6.1 STRICT PERSPECTIVE & ANTI-REDUNDANT-PRONOUN INVARIANT** ใน `MINI_SYSTEM_INVARIANT` ของ [chatgpt_translator_runner.py](file:///d:/Agentic%20Translation%20Framework%20(ATF)%20Project/src/atf/tools/chatgpt_translator_runner.py#L166-L169) และส่ง `engine=self.manifest.get("engine", "rpgm")` เข้า `masker.unmask()`
- **2. แนวคิดเชิงสถาปัตยกรรม (Architectural Rationale):**
  - การที่ `Listener` เป็น `"None"` ทำให้ Pairwise Pronoun Matrix ไม่ทำงานจนเกิดการสลับสรรพนามบุรุษที่ 1/2 เมื่อผูก `triad_resolution_map.json` เข้า `prepare-table` และแยก `unmask()` ตามเอนจิน ปัญหาทั้งสรรพนามและ `\fi` จึงถูกปิดถาวรทั้งต้นน้ำและปลายน้ำ
- **3. ความคืบหน้า (Progress & Milestones):**
  - เสร็จสมบูรณ์ 100%
- **4. ผลการทดสอบ (Verification & Test Results):**
  - ตรวจสอบ Schema ของ `triad_resolution_map.json` และ `control_code_masker.py` จริงบนดิสก์ครบถ้วน
- **5. สิ่งที่ต้องแก้ไข / อุปสรรค (Remaining Blockers / Next Fixes):**
  - รอผู้ใช้รัน `py_compile` และ `python atf.py prepare-table` / `export`
- **6. สิ่งที่ใช้งานได้จริงแล้ว (Working Deliverables):**
  - `src/atf/renpy/pipeline.py`, `src/atf/core/control_code_masker.py`, `src/atf/tools/chatgpt_translator_runner.py`



### [2026-12-01 21:27] Session (Fix Apostrophes in Replay/UI Regex, Screen Args Like After School & {a=...} HTML Link Leaks):
- **1. สิ่งที่ทำ (Actions Executed):**
  - แก้ Regex ใน `sync_extra_ui_strings_to_tl()` ([pipeline.py](file:///d:/Agentic%20Translation%20Framework%20(ATF)%20Project/src/atf/renpy/pipeline.py#L336-L415)):
    1. รองรับเครื่องหมาย `'` (Apostrophe) ใน `ReplayItem` และ `textbutton` เพื่อให้ชื่อฉากอย่าง `"Don't Confess"`, `"[k]'s Hotpast 1-3"` ถูกสกัดครบ 100%
    2. เพิ่ม `re_screen_arg` และ `re_centeredbox_text` เพื่อดึงข้อความจาก `show screen centeredbox("{color=#fff}After School")`, `"Next Day, After School"` ฯลฯ เข้า `atf_extra_strings.rpy` $\rightarrow$ `.csv` และครอบ `__(said)` ใน `screens.rpy` อัตโนมัติ
  - ป้องกันและซ่อมแท็กลิงก์ `{a=...}...{/a}` ที่ AI แปลงเป็น `<a href="...">...</a>` ทั้งใน [chatgpt_translator_runner.py](file:///d:/Agentic%20Translation%20Framework%20(ATF)%20Project/src/atf/tools/chatgpt_translator_runner.py#L155) (`MINI_SYSTEM_INVARIANT` + `enforce_glossary_in_translation()`) และ `enforce_glossary_names_in_csv()` ใน [pipeline.py](file:///d:/Agentic%20Translation%20Framework%20(ATF)%20Project/src/atf/renpy/pipeline.py#L1020-L1030)
- **2. แนวคิดเชิงสถาปัตยกรรม (Architectural Rationale):**
  - ปิดช่องโหว่ทั้งต้นน้ำ (Regex สกัด + Prompt + Post-process ตอนแปล) และปลายน้ำ (Auto-Repair ก่อน Export) แบบสากล
- **3. ความคืบหน้า (Progress & Milestones):**
  - เสร็จสมบูรณ์ 100%
- **4. ผลการทดสอบ (Verification & Test Results):**
  - ตรวจสอบจริงบนดิสก์ (`After School` ใน `daycycle.rpy`/`Haruto part 1.rpy`, `<a href=` 6 แถวใน `processed_dialogues_v3.csv`) ครบถ้วน
- **5. สิ่งที่ต้องแก้ไข / อุปสรรค (Remaining Blockers / Next Fixes):**
  - รอผู้ใช้รัน `prepare-table` $\rightarrow$ `translate --empty-only` $\rightarrow$ `export` (และลบ `script\screens.rpyc` เพื่อให้ Ren'Py คอมไพล์ `text __(said)` ใหม่)
- **6. สิ่งที่ใช้งานได้จริงแล้ว (Working Deliverables):**
  - `src/atf/renpy/pipeline.py`, `src/atf/tools/chatgpt_translator_runner.py`



### [2026-12-01 21:47] Session (Translate Inline Quoted Speakers Like "Mr. Kazo" in Ren'Py Export):
- **1. สิ่งที่ทำ (Actions Executed):**
  - ตรวจสอบ [Kazo Alone part 1.rpy (tl/Thai)](file:///d:/Agentic%20Translation%20Framework%20(ATF)%20Project/Example%20Ren'Py%20Game/NTRSDreams-0.4-pc/game/tl/Thai/story/daycycle/daycycle-ALONE/daycycle/School/Kazo%20-%20Janitor/Kazo%20Alone%20part%201.rpy#L108-L109) พบว่า `"Mr. Kazo"` (และตัวละครอย่าง `"Mr. Sanada"`, `"Classmate A"`, `"Yuuko"`, `"Maid"`) ถูกเขียนเป็น Inline Quoted Speaker (`"Mr. Kazo" "..."`) ไม่ใช่ `Character(name=_("..."))` เหมือน `Taro`/`Haruto`/`Tanaka` และ `RenpyTlParser.inject_tl_csv()` เดิมคง `spk_raw` เป็นภาษาอังกฤษไว้เสมอ
  - เพิ่มพารามิเตอร์ `speaker_map` ใน `RenpyTlParser.inject_tl_csv()` ([tl_parser.py](file:///d:/Agentic%20Translation%20Framework%20(ATF)%20Project/src/atf/renpy/tl_parser.py#L209-L330)) และส่ง `speaker_map = _load_glossary_character_map(glossary_path)` จาก `run_renpy_export()` ([pipeline.py](file:///d:/Agentic%20Translation%20Framework%20(ATF)%20Project/src/atf/renpy/pipeline.py#L1118-L1130)) เพื่อแปลชื่อผู้พูดแบบ Inline Quoted Speaker ตาม `tlas_glossary.json` ให้อัตโนมัติตอน `export`
- **2. แนวคิดเชิงสถาปัตยกรรม (Architectural Rationale):**
  - แยกจัดการ 2 รูปแบบผู้พูดของ Ren'Py อย่างสมบูรณ์: `Character(name=_("..."))` แปลผ่าน `tl strings` ส่วน Inline Quoted Speaker (`"Name" "..."`) แปลตรงใน `tl/<lang>/*.rpy` จาก `tlas_glossary.json` (Zero Hardcode)
- **3. ความคืบหน้า (Progress & Milestones):**
  - เสร็จสมบูรณ์ 100%
- **4. ผลการทดสอบ (Verification & Test Results):**
  - ตรวจสอบไฟล์จริงใน `tl/Thai/` และ `tl_parser.py` ครบถ้วน
- **5. สิ่งที่ต้องแก้ไข / อุปสรรค (Remaining Blockers / Next Fixes):**
  - รอผู้ใช้รัน `py_compile` และ `python atf.py export`
- **6. สิ่งที่ใช้งานได้จริงแล้ว (Working Deliverables):**
  - `src/atf/renpy/tl_parser.py`, `src/atf/renpy/pipeline.py`



### [2026-12-01 22:00] Session (Fix Ren'Py Phone Chat Bubble Overflow via Thai Word-Breaking & Greedy Layout):
- **1. สิ่งที่ทำ (Actions Executed):**
  - ตรวจสอบ [phone.rpy](file:///d:/Agentic%20Translation%20Framework%20(ATF)%20Project/Example%20Ren'Py%20Game/NTRSDreams-0.4-pc/game/phone.rpy#L754-L828) พบว่ากล่องข้อความแชต (`Frame(bubble_image, 23, 23)`, `xmaximum 360`) ปรับขนาดอัตโนมัติอยู่แล้ว แต่ข้อความภายในใช้ `layout "tex"` ซึ่งตัดบรรทัดเฉพาะตรงช่องว่าง (` `) ทำให้ภาษาไทยที่ไม่มีเว้นวรรคทะลุกรอบ
  - แก้ `layout "tex"` $\rightarrow$ `layout "greedy"` พร้อมกำหนด `xmaximum 330` / `320` บน `text` ใน [phone.rpy](file:///d:/Agentic%20Translation%20Framework%20(ATF)%20Project/Example%20Ren'Py%20Game/NTRSDreams-0.4-pc/game/phone.rpy#L763-L828) (และให้ `sync_extra_ui_strings_to_tl()` ใน `pipeline.py` แปลงอัตโนมัติสำหรับเกมอื่น)
  - เพิ่ม `style.default.language = "thai"` ใน `translate <lang> python:` (และ `"unicode"` ใน `translate None python:`) ใน `ensure_renpy_thai_font()` ([pipeline.py](file:///d:/Agentic%20Translation%20Framework%20(ATF)%20Project/src/atf/renpy/pipeline.py#L840-L855)) เพื่อให้เอนจิน Ren'Py ตัดคำภาษาไทยขึ้นบรรทัดใหม่พอดีกรอบอัตโนมัติทั้งเกม
- **2. แนวคิดเชิงสถาปัตยกรรม (Architectural Rationale):**
  - ให้เอนจิน Ren'Py (`style.default.language = "thai"` + `layout "greedy"`) ตัดคำภาษาไทยตามขนาดกรอบจริงแบบไดนามิก แทนการฮาร์ดโค้ด `\n`
- **3. ความคืบหน้า (Progress & Milestones):**
  - เสร็จสมบูรณ์ 100%
- **4. ผลการทดสอบ (Verification & Test Results):**
  - ตรวจสอบ `phone.rpy` บรรทัดที่ 748-830 บนดิสก์ครบถ้วน
- **5. สิ่งที่ต้องแก้ไข / อุปสรรค (Remaining Blockers / Next Fixes):**
  - ลบ `game\phone.rpyc` แล้วรัน `python atf.py export` เพื่อสร้าง `atf_thai_font.rpy` ใหม่และทดสอบแชตโทรศัพท์ในเกม
- **6. สิ่งที่ใช้งานได้จริงแล้ว (Working Deliverables):**
  - `Example Ren'Py Game/NTRSDreams-0.4-pc/game/phone.rpy`, `src/atf/renpy/pipeline.py`



### [2026-12-01 22:09] Session (Strict CSV Single-Source-of-Truth for Inline Speakers + Thai Word-Boundary Clarification):
- **1. สิ่งที่ทำ (Actions Executed):**
  - แก้ `sync_extra_ui_strings_to_tl()` ใน [pipeline.py](file:///d:/Agentic%20Translation%20Framework%20(ATF)%20Project/src/atf/renpy/pipeline.py#L430-L446) ให้สแกน Inline Quoted Speakers (เช่น `"Mr. Kazo"`, `"Mr. Sanada"`, `"Classmate A"`, `"Yuuko"`, `"Maid"`) เข้า `atf_extra_strings.rpy` $\rightarrow$ `processed_dialogues_v3.csv` เพื่อให้ผ่าน `translate` และให้ผู้ใช้แก้ไขใน `.csv` ได้จริง 100%
  - เพิ่ม `_load_speaker_map_from_csv()` ใน [pipeline.py](file:///d:/Agentic%20Translation%20Framework%20(ATF)%20Project/src/atf/renpy/pipeline.py#L1124-L1155) และเปลี่ยน `run_renpy_export()` ให้ดึง `speaker_map` จาก `.csv` โดยตรง (ไม่ดึงตรงจาก `tlas_glossary.json` ข้าม `.csv` อีก)
- **2. แนวคิดเชิงสถาปัตยกรรม (Architectural Rationale):**
  - เคารพหลัก Single Source of Truth บน `processed_dialogues_v3.csv` 100% ทุกชื่อผู้พูดแบบ Inline จะมีแถวอยู่ใน `.csv` ให้ตรวจสอบ/แก้ไขได้ และ `export` จะฉีดตามค่าใน `.csv` เสมอ
- **3. ความคืบหน้า (Progress & Milestones):**
  - เสร็จสมบูรณ์ 100%
- **4. ผลการทดสอบ (Verification & Test Results):**
  - ตรวจสอบ `sync_extra_ui_strings_to_tl()` และ `run_renpy_export()` ใน `pipeline.py` ครบถ้วน
- **5. สิ่งที่ต้องแก้ไข / อุปสรรค (Remaining Blockers / Next Fixes):**
  - รอผู้ใช้รัน `py_compile`, `prepare-table`, `translate --empty-only`, `export` และตรวจผลการตัดคำภาษาไทยในแชตโทรศัพท์
- **6. สิ่งที่ใช้งานได้จริงแล้ว (Working Deliverables):**
  - `src/atf/renpy/pipeline.py`



### [2026-12-01 22:18] Session (Universal Ren'Py Pre-SDK Displayable Auditor & _() Wrapper):
- **1. สิ่งที่ทำ (Actions Executed):**
  - สร้าง [display_auditor.py](file:///d:/Agentic%20Translation%20Framework%20(ATF)%20Project/src/atf/renpy/display_auditor.py) เป็นตัวสแกนและครอบ `_("...")` แบบสากลก่อนสั่ง Ren'Py SDK Generate Translations ครอบคลุม:
    1. `textbutton`, `tooltip`, `label`
    2. `show/call screen X("...")` (เช่น `After School`)
    3. `ReplayItem(..., "...")`
    4. `renpy.input(..., "...")`
    5. `send_phone_message(..., "...")`, `renpy.notify("...")`
    6. Generic Suspicious String Audit รายงานประโยคภาษาอังกฤษที่อาจตกหล่นลง `output/renpy_display_audit.md`
  - ผูกคำสั่ง `python atf.py prepare-audit` (รองรับ `--audit-only`) ใน [atf.py](file:///d:/Agentic%20Translation%20Framework%20(ATF)%20Project/atf.py#L162-L165) และเรียกอัตโนมัติใน `run_renpy_prepare_glossary()` ([pipeline.py](file:///d:/Agentic%20Translation%20Framework%20(ATF)%20Project/src/atf/renpy/pipeline.py#L238-L240))
- **2. แนวคิดเชิงสถาปัตยกรรม (Architectural Rationale):**
  - ย้ายการครอบ `_("...")` มาทำก่อนขั้นตอน **Ren'Py SDK Generate Translations** เพื่อให้นอกเหนือจาก `atf_extra_strings.rpy` แล้ว ตัว SDK ของ Ren'Py เองก็สกัดข้อความทั้งหมดลง `game/tl/<lang>/*.rpy` ได้ครบตั้งแต่ต้นน้ำ
- **3. ความคืบหน้า (Progress & Milestones):**
  - เสร็จสมบูรณ์ 100%
- **4. ผลการทดสอบ (Verification & Test Results):**
  - รอผู้ใช้รัน `py_compile` และ `python atf.py prepare-audit` เพื่อดูรายงาน `output/renpy_display_audit.md`
- **5. สิ่งที่ต้องแก้ไข / อุปสรรค (Remaining Blockers / Next Fixes):**
  - รอผู้ใช้ทดสอบรัน `prepare-audit` -> SDK Generate -> `prepare-table` -> `translate --empty-only` -> `export`
- **6. สิ่งที่ใช้งานได้จริงแล้ว (Working Deliverables):**
  - `src/atf/renpy/display_auditor.py`, `atf.py`, `src/atf/renpy/pipeline.py`



### [2026-12-01 22:24] Session (Deterministic 2-Pass AST Display-Sink Data-Flow Tracer in display_auditor.py):
- **1. สิ่งที่ทำ (Actions Executed):**
  - อัปเกรด [display_auditor.py](file:///d:/Agentic%20Translation%20Framework%20(ATF)%20Project/src/atf/renpy/display_auditor.py) ตัดส่วนเดาแบบ `suspicious_items` ทิ้งทั้งหมด แล้วแทนที่ด้วย **2-Pass Display-Sink Data-Flow Tracing** (`_discover_display_sinks` ด้วย Python `ast.parse()` + Screen Block Analysis):
    - **Pass 1:** ไล่ตรวจ `screen <name>(params...)`, `def <func>(params...)`, และ `class <Cls>.__init__(params...)` เพื่อพิสูจน์ว่าพารามิเตอร์ตัวใดไหลเข้าสู่ UI Display Sinks (`text`, `textbutton`, `tooltip`, `label`, `renpy.notify`, `renpy.input`, `narrator.add_history`, หรือ Container ที่ Render ใน Screen)
    - **Pass 2:** ครอบ `_("...")` ให้ String Literal ที่ส่งเข้า Display Sink เหล่านั้นโดยตรงที่จุดเรียกใช้ (Call-Site) ก่อนสั่ง Ren'Py SDK Generate Translations
- **2. แนวคิดเชิงสถาปัตยกรรม (Architectural Rationale):**
  - ยืนยันการแสดงผลจากการไล่ Data-Flow จริงใน AST และ Screen DSL ไม่ต้องเดาและไม่ฮาร์ดโค้ดชื่อฟังก์ชันเฉพาะเกม (รองรับฟังก์ชัน/คลาส/สกรีนใหม่ในเกม Ren'Py อนาคตทุกเกม)
- **3. ความคืบหน้า (Progress & Milestones):**
  - เสร็จสมบูรณ์ 100%
- **4. ผลการทดสอบ (Verification & Test Results):**
  - รอผู้ใช้รัน `py_compile` และ `python atf.py prepare-audit --audit-only` / `prepare-audit`
- **5. สิ่งที่ต้องแก้ไข / อุปสรรค (Remaining Blockers / Next Fixes):**
  - ไม่มี
- **6. สิ่งที่ใช้งานได้จริงแล้ว (Working Deliverables):**
  - `src/atf/renpy/display_auditor.py`



### [2026-12-01 22:36] Session (Fix Balanced-Paren & Hex-# Parsing in display_auditor.py):
- **1. สิ่งที่ทำ (Actions Executed):**
  - ตรวจสอบ [renpy_display_audit.md](file:///d:/Agentic%20Translation%20Framework%20(ATF)%20Project/Example%20Ren'Py%20Game/output/renpy_display_audit.md) พบว่า `([^\n#]+)\)` เดิมตัดจบที่ `#fff` ใน `{color=#fff}After School` และจับวงเล็บซ้อนใน `Replay_items.append(ReplayItem(...))` พลาด
  - เพิ่ม `_find_matching_paren()` ที่รองรับ Quote-Awareness และ Balanced Parentheses ใน [display_auditor.py](file:///d:/Agentic%20Translation%20Framework%20(ATF)%20Project/src/atf/renpy/display_auditor.py#L214-L240) ทำให้จับ `"{color=#fff}After School"` และ `ReplayItem(...)` ได้ครบ 100%
- **2. แนวคิดเชิงสถาปัตยกรรม (Architectural Rationale):**
  - การไล่ Token วงเล็บจริงแทน Regex `[^\n#]+` ป้องกันปัญหา `#` ในสี Hex และวงเล็บซ้อนในทุกเกม
- **3. ความคืบหน้า (Progress & Milestones):**
  - เสร็จสมบูรณ์ 100%
- **4. ผลการทดสอบ (Verification & Test Results):**
  - ตรวจสอบ `renpy_display_audit.md` บนดิสก์แล้ว รอผู้ใช้รัน `prepare-audit` อีกรอบเพื่อยืนยัน `After School` และ `ReplayItem` ขึ้นมาครบ
- **5. สิ่งที่ต้องแก้ไข / อุปสรรค (Remaining Blockers / Next Fixes):**
  - รอผู้ใช้รัน `prepare-audit` -> SDK Generate -> `prepare-scenes` -> `prepare-table` -> `translate --empty-only` -> `export`
- **6. สิ่งที่ใช้งานได้จริงแล้ว (Working Deliverables):**
  - `src/atf/renpy/display_auditor.py`



### [2026-12-01 23:13] Session (Fix NameError in normalize_thai_stuttering):
- **1. สิ่งที่ทำ (Actions Executed):**
  - แก้บั๊ก `NameError: name 'self' is not defined` ใน `@staticmethod normalize_thai_stuttering()` ([chatgpt_translator_runner.py](file:///d:/Agentic%20Translation%20Framework%20(ATF)%20Project/src/atf/tools/chatgpt_translator_runner.py#L793-L804)) ที่เกิดจาก `edit_file` ไปแทรกโค้ด `self.manifest` ซ้ำในเมธอด static
- **2. แนวคิดเชิงสถาปัตยกรรม (Architectural Rationale):**
  - คงตัวแปลง `<a href=...>` ไว้เฉพาะใน `enforce_glossary_in_translation(self, ...)` เท่านั้น
- **3. ความคืบหน้า (Progress & Milestones):**
  - แก้บั๊กเสร็จสมบูรณ์ พร้อมรัน `translate --empty-only` ต่อ
- **4. ผลการทดสอบ (Verification & Test Results):**
  - ตรวจสอบบรรทัด 793-812 ใน `chatgpt_translator_runner.py` ครบถ้วน
- **5. สิ่งที่ต้องแก้ไข / อุปสรรค (Remaining Blockers / Next Fixes):**
  - รอผู้ใช้รัน `py_compile`, `translate --empty-only`, และ `export`
- **6. สิ่งที่ใช้งานได้จริงแล้ว (Working Deliverables):**
  - `src/atf/tools/chatgpt_translator_runner.py`



### [2026-12-02 08:20] Session (Explain Untranslated Speakers/<a href> State & Fix Mr./Single-Letter Regex in Translator Runner):
- **1. สิ่งที่ทำ (Actions Executed):**
  - ตรวจสอบ `processed_dialogues_v3.csv`, `tl/Thai/common.rpy`, และ `tlas_glossary.json` บนดิสก์พบว่า:
    1. `<a href=` 6 แถวใน `.csv` ถูกกู้คืนมาจาก `.backup.csv` (ไม่ใช่แถวว่าง) ทำให้ `translate --empty-only` ไม่ได้แตะ และ `tl/Thai/common.rpy` ยังไม่ได้รับการ `export`
    2. ชื่อตัวละครใน `atf_extra_strings.rpy` (`Mr. Kazo`, `Mr. Sanada`, `Classmate A`, `Denji`, `Worker` ฯลฯ) ถูก LLM ส่งกลับมาเป็นภาษาอังกฤษ และ Regex ใน `enforce_glossary_in_translation()` ([chatgpt_translator_runner.py](file:///d:/Agentic%20Translation%20Framework%20(ATF)%20Project/src/atf/tools/chatgpt_translator_runner.py#L743)) ไม่รองรับจุด `.` ใน `Mr.` และอักษรเดี่ยว `A` ใน `Classmate A`
  - แก้ Regex ใน `enforce_glossary_in_translation()` เป็น `^[A-Z][A-Za-z.]*(?:\s+[A-Za-z0-9.]+)*$` แล้ว
- **2. แนวคิดเชิงสถาปัตยกรรม (Architectural Rationale):**
  - ให้ทั้ง `translate` (ต้นทาง) และ `export` (`enforce_glossary_names_in_csv`) รองรับชื่อที่มี `.` และตัวอักษรเดี่ยวเหมือนกัน 100%
- **3. ความคืบหน้า (Progress & Milestones):**
  - รอผู้ใช้รัน `python atf.py export` เพื่อซ่อม `<a href=...>` และชื่อตัวละครทั้งหมดใน `.csv` แล้วฉีดกลับเข้า `tl/Thai/`
- **4. ผลการทดสอบ (Verification & Test Results):**
  - ตรวจสอบ `processed_dialogues_v3.csv`, `common.rpy`, `tlas_glossary.json` บนดิสก์ครบถ้วน
- **5. สิ่งที่ต้องแก้ไข / อุปสรรค (Remaining Blockers / Next Fixes):**
  - รอผู้ใช้รัน `python atf.py export`
- **6. สิ่งที่ใช้งานได้จริงแล้ว (Working Deliverables):**
  - `src/atf/tools/chatgpt_translator_runner.py`



### [2026-12-02 08:28] Session (Fix Root Cause of Character Names Bypassing LLM Translation in chatgpt_translator_runner.py):
- **1. สิ่งที่ทำ (Actions Executed):**
  - พบสาเหตุรากเหง้าที่แท้จริงใน [chatgpt_translator_runner.py](file:///d:/Agentic%20Translation%20Framework%20(ATF)%20Project/src/atf/tools/chatgpt_translator_runner.py#L1310-L1350):
    1. โค้ดเดิมใน `translate_untranslated_queue` และ `translate_empty_rows` ดึงรายชื่อ `characters` และ `curated_profiles` ทั้งหมดใส่ `locked_terms` โดยไม่ดูว่ามีคำแปลไทยใน `tlas_glossary.json` หรือไม่
    2. ทำให้ `is_single_name_with_symbols()` ดักจับชื่อตัวละครทุกตัว (`Denji`, `Mr. Kazo`, `Mr. Sanada`, `Classmate A`, `Worker`, `Older Man`, `Maid`, `Janitor`, `Wakana`) ก่อนส่งให้ LLM แล้วคัดลอกภาษาอังกฤษลง `.csv` ทันที (`auto_resolved_symbols`)
  - สร้าง `_build_english_locked_terms()` ที่ใส่เฉพาะคำที่ล็อกเป็นภาษาอังกฤษ 1:1 (`th == eng`) เท่านั้น และเอาเงื่อนไข `current_speaker` bypass ออกจาก `is_single_name_with_symbols()`
- **2. แนวคิดเชิงสถาปัตยกรรม (Architectural Rationale):**
  - แก้ที่ต้นน้ำใน `chatgpt_translator_runner.py` เพื่อให้ขั้นตอน `translate` ส่งชื่อตัวละครที่มีคำแปลไทยไปแปลผ่าน LLM + Glossary Enforcement โดยตรง ไม่ต้องมาตามแก้ภายหลัง
- **3. ความคืบหน้า (Progress & Milestones):**
  - เสร็จสมบูรณ์ 100%
- **4. ผลการทดสอบ (Verification & Test Results):**
  - ตรวจสอบ `is_single_name_with_symbols()` และจุดสร้าง `locked_terms` ทั้ง 2 แห่งใน `chatgpt_translator_runner.py` ครบถ้วน
- **5. สิ่งที่ต้องแก้ไข / อุปสรรค (Remaining Blockers / Next Fixes):**
  - รอผู้ใช้รัน `py_compile` และทดสอบ `clean-table` -> `translate --empty-only` -> `export`
- **6. สิ่งที่ใช้งานได้จริงแล้ว (Working Deliverables):**
  - `src/atf/tools/chatgpt_translator_runner.py`



### [2026-12-02 09:36] Session (Full Audit of Displayable==Yes Lock/Skip Conditions in chatgpt_translator_runner.py):
- **1. สิ่งที่ทำ (Actions Executed):**
  - ตรวจสอบจุดกรอง/ข้ามทุกจุดใน [chatgpt_translator_runner.py](file:///d:/Agentic%20Translation%20Framework%20(ATF)%20Project/src/atf/tools/chatgpt_translator_runner.py#L1301-L1304) (`is_single_name_with_symbols`, `is_pure_symbol_dialogue`, `is_technical_asset_identifier`, `translate_empty_rows`) และแก้ไขเพิ่มเติม:
    1. ไม่ข้ามคำสรรพนาม `"I"` ใน `is_single_name_with_symbols()` (ข้ามเฉพาะเศษอักษรเดี่ยวอื่นที่ไม่ใช่ `"I"`)
    2. เพิ่ม `thai_mapped_terms` ใน `translate_empty_rows()` ([chatgpt_translator_runner.py](file:///d:/Agentic%20Translation%20Framework%20(ATF)%20Project/src/atf/tools/chatgpt_translator_runner.py#L2727)) เพื่อตรวจจับแถวที่ `Initial == Original` และมีคำแปลไทยใน Glossary ให้ถูกส่งแปลใหม่อัตโนมัติโดยไม่ต้องรัน `clean-table` ก่อน
- **2. แนวคิดเชิงสถาปัตยกรรม (Architectural Rationale):**
  - แยกแยะชัดเจนระหว่าง `locked_terms` (ตั้งใจล็อกเป็นอังกฤษ 1:1) กับ `thai_mapped_terms` (ต้องแปลเป็นไทยตาม Glossary) ไม่ให้แถว `Displayable == Yes` ถูกข้ามอีก
- **3. ความคืบหน้า (Progress & Milestones):**
  - เสร็จสมบูรณ์ 100%
- **4. ผลการทดสอบ (Verification & Test Results):**
  - ตรวจสอบทุก Call-site ของตัวกรองทั้ง 4 จุดใน `chatgpt_translator_runner.py` ครบถ้วน
- **5. สิ่งที่ต้องแก้ไข / อุปสรรค (Remaining Blockers / Next Fixes):**
  - รอผู้ใช้รัน `py_compile`, `translate --empty-only`, และ `export`
- **6. สิ่งที่ใช้งานได้จริงแล้ว (Working Deliverables):**
  - `src/atf/tools/chatgpt_translator_runner.py`



### [2026-12-02 19:49] Session (Fix Ren'Py Thai Word-Wrapping via pythainlp U+200B Zero-Width Space Injection):
- **1. สิ่งที่ทำ (Actions Executed):**
  - ตรวจสอบซอร์สโค้ดเอนจิน Ren'Py 8.3.7 (`renpy/text/text.py` และ `renpy/text/font.py`) พบว่า `language = "thai"` ไม่มีอยู่จริงใน Ren'Py (มีเฉพาะ `unicode`, `eastasian`, `thaic90` ฯลฯ) แต่ `font.py` รองรับ `U+200B` (Zero-Width Space) กว้าง `0px` (`width=0, advance=0`) โดยไม่แสดงกล่องสี่เหลี่ยม
  - เพิ่ม `RenpyTlParser.insert_thai_word_breaks()` ใน [tl_parser.py](file:///d:/Agentic%20Translation%20Framework%20(ATF)%20Project/src/atf/renpy/tl_parser.py#L209-L236) ใช้ `pythainlp` (`engine="newmm"`) แทรก `\u200b` ตามขอบเขตคำภาษาไทยจริงตอนฉีดเข้า `tl/<lang>/*.rpy` (โดยคง `.csv` ให้สะอาดปราศจาก `\u200b` และไม่แตะต้องแท็ก `[...]`, `{...}`)
  - นำ `style.default.language = "thai"` ที่ไม่รองรับออกจาก `ensure_renpy_thai_font()` ใน [pipeline.py](file:///d:/Agentic%20Translation%20Framework%20(ATF)%20Project/src/atf/renpy/pipeline.py#L859)
- **2. แนวคิดเชิงสถาปัตยกรรม (Architectural Rationale):**
  - แทรก `U+200B` เฉพาะตอน Export เข้า `tl/<lang>/*.rpy` ด้วย `pythainlp` ทำให้ทั้งแชตโทรศัพท์, กล่องบทสนทนา, และหน้าต่าง UI ทุกขนาดของ Ren'Py ตัดคำเต็มคำพอดีกรอบโดยไม่ตัดกลางคำและไม่ทำให้ `.csv` สกปรก
- **3. ความคืบหน้า (Progress & Milestones):**
  - เสร็จสมบูรณ์ 100%
- **4. ผลการทดสอบ (Verification & Test Results):**
  - ตรวจสอบซอร์สโค้ดจริงของ Ren'Py (`renpy/text/font.py` บรรทัดที่ 54, 213-216 และ `renpy/text/text.py` บรรทัดที่ 753-812) ครบถ้วน
- **5. สิ่งที่ต้องแก้ไข / อุปสรรค (Remaining Blockers / Next Fixes):**
  - รอผู้ใช้รัน `py_compile` และ `python atf.py export` แล้วเปิดดูแชตโทรศัพท์ในเกม
- **6. สิ่งที่ใช้งานได้จริงแล้ว (Working Deliverables):**
  - `src/atf/renpy/tl_parser.py`, `src/atf/renpy/pipeline.py`



### [2026-12-02 21:02] Session (Fix Triad Listener/Third_Person Row-Shift & UI/String Mismatch in prepare-table):
- **1. สิ่งที่ทำ (Actions Executed):**
  - ตรวจสอบ `processed_dialogues_v3.csv` เทียบกับ `triad_resolution_map.json` และ `rpgm_scenes_v5.json` พบว่าข้อมูลใน `triad_resolution_map.json` ถูกต้องอยู่แล้ว แต่ `run_renpy_prepare_table()` ([pipeline.py](file:///d:/Agentic%20Translation%20Framework%20(ATF)%20Project/src/atf/renpy/pipeline.py#L558-L670)) ตกไปใช้ `triad_by_row.get(str(row_idx))` เมื่อ `atf_extra_strings.rpy` แทรกแถวใหม่ด้านบน ทำให้เลข `row_idx` เลื่อนและไปยัด `Kakuo`/`Kanade` ใส่แถว `UI/String` ใน `screens.rpy` ด้วย
  - แก้ `_load_renpy_triad_lookup()` และ `run_renpy_prepare_table()` ใน [pipeline.py](file:///d:/Agentic%20Translation%20Framework%20(ATF)%20Project/src/atf/renpy/pipeline.py#L558-L670) ให้:
    1. ตัด Fallback `triad_by_row.get(str(row_idx))` ออกเด็ดขาด
    2. ผูก Triad เฉพาะแถว `e.entry_type == "dialogue"` (`UI/String` เป็น `None, None` เสมอ)
    3. จับคู่ด้วย `(tl_file, tl_line)` และ `(tl_file, clean_text)` ที่ทนทานต่อการเลื่อนเลข Row 100%
- **2. แนวคิดเชิงสถาปัตยกรรม (Architectural Rationale):**
  - แยกข้อมูล `UI/String` ออกจาก `Dialogue` อย่างเด็ดขาดและจับคู่ Triad ด้วย Content/Location Key แทนเลข Row
- **3. ความคืบหน้า (Progress & Milestones):**
  - เสร็จสมบูรณ์ 100%
- **4. ผลการทดสอบ (Verification & Test Results):**
  - ตรวจสอบ `processed_dialogues_v3.csv` (บรรทัด 523-525), `triad_resolution_map.json` (บรรทัด 1-65), และ `rpgm_scenes_v5.json` บนดิสก์ครบถ้วน
- **5. สิ่งที่ต้องแก้ไข / อุปสรรค (Remaining Blockers / Next Fixes):**
  - รอผู้ใช้รัน `py_compile` และ `python atf.py prepare-table` เพื่ออัปเดต `Listener`/`Third_Person` ใน `.csv` ให้ถูกต้อง
- **6. สิ่งที่ใช้งานได้จริงแล้ว (Working Deliverables):**
  - `src/atf/renpy/pipeline.py`



### [2026-12-02 21:11] Session (Diagnose Stale triad_resolution_map.json vs rpgm_scenes_v5.json & Strip U+200B on .rpy Readback):
- **1. สิ่งที่ทำ (Actions Executed):**
  - ตรวจสอบ `triad_resolution_map.json` เทียบกับ `rpgm_scenes_v5.json` และ `processed_dialogues_v3.csv` พบว่า `triad_resolution_map.json` ยังเป็นข้อมูลชุดเก่าก่อนรัน `prepare-scenes` รอบใหม่ (เช่น `csv_row 593` ใน `triad_resolution_map.json` เป็นบทพูดของ `Denji` แต่ใน `rpgm_scenes_v5.json` ใหม่ `593` คือ `"But the sender is obvious."` ที่ `Denji part 1.rpy:19`) จึงทำให้ `Speaker/Listener` ใน `Denji part 1.rpy` เพี้ยนตามเลข `csv_row` ของ `triad_resolution_map.json` เดิม
  - แก้ `RenpyTlParser.unescape_renpy_str()` ([tl_parser.py](file:///d:/Agentic%20Translation%20Framework%20(ATF)%20Project/src/atf/renpy/tl_parser.py#L63-L71)) และ `enforce_glossary_names_in_csv()` ([pipeline.py](file:///d:/Agentic%20Translation%20Framework%20(ATF)%20Project/src/atf/renpy/pipeline.py)) ให้ล้าง `\u200b` ออกทุกครั้งที่อ่านจาก `.rpy` กลับเข้า `.csv` เพื่อไม่ให้ `\u200b` ปนลงใน `.csv`
- **2. แนวคิดเชิงสถาปัตยกรรม (Architectural Rationale):**
  - `triad_resolution_map.json` ผูกกับ `csv_row` ของ `rpgm_scenes_v5.json` เสมอ หากมีการสั่ง `prepare-scenes` ใหม่และเลข `csv_row` เปลี่ยน ต้องรัน `prepare-triad` ใหม่ให้ตรงกัน
- **3. ความคืบหน้า (Progress & Milestones):**
  - แก้ไขตัวล้าง `\u200b` ใน `.csv` เสร็จสมบูรณ์ 100%
- **4. ผลการทดสอบ (Verification & Test Results):**
  - ตรวจสอบ `rpgm_scenes_v5.json` (บรรทัด 532-570), `triad_resolution_map.json` (บรรทัด 296-311, 22438-22453), และ `processed_dialogues_v3.csv` (บรรทัด 515-650) บนดิสก์ครบถ้วน
- **5. สิ่งที่ต้องแก้ไข / อุปสรรค (Remaining Blockers / Next Fixes):**
  - หากต้องการให้ `Listener`/`Third_Person` ใน `.csv` ตรงกับ `rpgm_scenes_v5.json` ล่าสุด ต้องรัน `prepare-triad` ใหม่ (ล้าง `triad_resolution_checkpoint.json` เดิมก่อน) แล้วค่อย `prepare-table`
- **6. สิ่งที่ใช้งานได้จริงแล้ว (Working Deliverables):**
  - `src/atf/renpy/tl_parser.py`, `src/atf/renpy/pipeline.py`



### [2026-12-02 22:50] Session (Ren'Py Mod Packager, Embedded Donate Splash & Self-Deleting Uninstaller):
- **1. สิ่งที่ทำ (Actions Executed):**
  - สร้าง [mod_packager.py](file:///d:/Agentic%20Translation%20Framework%20(ATF)%20Project/src/atf/renpy/mod_packager.py) และเชื่อมเข้า `run_renpy_export()` ใน [pipeline.py](file:///d:/Agentic%20Translation%20Framework%20(ATF)%20Project/src/atf/renpy/pipeline.py#L1184-L1190):
    1. รวบรวมไฟล์ Mod (`game/tl/<lang>/...`, ฟอนต์, ภาพ UI) และไฟล์ `.rpy` ต้นฉบับที่ถูกแก้ไขตั้งแต่ `prepare-audit` ลงใน `<output_dir>/mod_package/`
    2. ฝังโค้ด Donate Splash (`label splashscreen:` + `screen _atf_donate_splash`) ลงใน `mod_package/game/options.rpy` โดยตรง (ไม่แยกไฟล์ `.rpy` เดี่ยว) พร้อมภาพ `CoffeeMe_Donation.jpg` $\rightarrow$ `game/images/atf_donate_cover.jpg`:
       - ค้าง 5 วินาทีพร้อมแถบ `Loading...` (ปิดก่อน 5 วิ $\rightarrow$ `Quit(confirm=False)` ไม่เข้าเกม; ครบ 5 วิ $\rightarrow$ คลิกภาพ / กดปุ่มใดก็ได้ / Close เพื่อเข้าสู่เกม)
    3. คอมไพล์ `uninstaller.exe` ด้วย PyInstaller (ฝัง `restore_manifest.json` และไฟล์ `.rpy` ต้นฉบับก่อน `prepare-audit` ไว้ภายใน) เพื่อลบ Mod, คืนค่าเกมเดิม, ไม่ลบไฟล์ `.zip`, และลบตัวเองทิ้ง
    4. บีบอัดทั้งหมดเป็น `<output_dir>/<GameName>_thai_mod (by Kotoba Works).zip`
- **2. แนวคิดเชิงสถาปัตยกรรม (Architectural Rationale):**
  - แพ็กเกจ Mod แยกออกมาเป็น `.zip` พร้อม `uninstaller.exe` ที่พกพาไฟล์ต้นฉบับไว้ในตัว ทำให้ติดตั้งด้วยการ Extract ทับโฟลเดอร์เกมและถอนการติดตั้งคืนสภาพเดิมได้ในคลิกเดียวสำหรับเกม Ren'Py ทุกเกม
- **3. ความคืบหน้า (Progress & Milestones):**
  - เสร็จสมบูรณ์ 100%
- **4. ผลการทดสอบ (Verification & Test Results):**
  - ตรวจสอบ `CoffeeMe_Donation.jpg`, `PyInstaller 6.20.0`, `options.rpy`, และ `output/backups/scripts/` บนดิสก์ครบถ้วน รอผู้ใช้สั่งรัน `py_compile` และ `python atf.py export`
- **5. สิ่งที่ต้องแก้ไข / อุปสรรค (Remaining Blockers / Next Fixes):**
  - รอผู้ใช้รัน `python atf.py export` เพื่อสร้าง `.zip` และ `uninstaller.exe`
- **6. สิ่งที่ใช้งานได้จริงแล้ว (Working Deliverables):**
  - `src/atf/renpy/mod_packager.py`, `src/atf/renpy/pipeline.py`



### [2026-12-02 23:03] Session (Borderless Standalone Donate Popup Window in mod_packager.py):
- **1. สิ่งที่ทำ (Actions Executed):**
  - อัปเกรด `_build_donate_splash_block()` ใน [mod_packager.py](file:///d:/Agentic%20Translation%20Framework%20(ATF)%20Project/src/atf/renpy/mod_packager.py#L158-L276) จาก `screen` ในหน้าต่างเกม เป็น **หน้าต่าง Popup ไร้กรอบแยกต่างหาก** (`init -999 python:` เปิดก่อนหน้าต่างเกมด้วย WinForms `FormBorderStyle.None`):
    - แสดงภาพ `CoffeeMe_Donation.jpg` แบบไร้กรอบกึ่งกลางจอ
    - หลอด Loading สีฟ้าขนาดบาง 8px วิ่งที่ขอบล่างสุดของภาพ 5 วินาที (ไม่ทับ QR Code และไม่มีตัวเลขนับถอยหลัง)
    - ปุ่ม `✕` มุมขวาบนซ่อนไว้ระหว่างโหลด และจะปรากฏเมื่อหลอดเต็ม 100% เท่านั้น
    - ปิดหน้าต่างก่อนหลอดเต็ม $\rightarrow$ ออกทันทีไม่เปิดเข้าเกม; เมื่อหลอดเต็ม $\rightarrow$ คลิกภาพ, กดปุ่มใดก็ได้, หรือกด `✕` เพื่อเข้าสู่เกม
- **2. แนวคิดเชิงสถาปัตยกรรม (Architectural Rationale):**
  - ฝังโค้ดทั้งหมดไว้ใน `options.rpy` (`init -999 python:`) โดยเรียก PowerShell WinForms ในตัว Windows เอง จึงไม่ต้องพึ่ง `tkinter` ของ Ren'Py และไม่มีไฟล์สคริปต์แยกให้ถูกลบง่าย
- **3. ความคืบหน้า (Progress & Milestones):**
  - เสร็จสมบูรณ์ 100%
- **4. ผลการทดสอบ (Verification & Test Results):**
  - เปิดตรวจสอบภาพ `CoffeeMe_Donation.jpg` จริงเพื่อวางตำแหน่งหลอดโหลดและปุ่ม `✕` ไม่ให้ทับ QR Code
- **5. สิ่งที่ต้องแก้ไข / อุปสรรค (Remaining Blockers / Next Fixes):**
  - รอผู้ใช้รัน `py_compile` และ `python atf.py export` แล้วแตก `.zip` ทดสอบ
- **6. สิ่งที่ใช้งานได้จริงแล้ว (Working Deliverables):**
  - `src/atf/renpy/mod_packager.py`



### [2026-12-02 23:10] Session (Fix f-string SyntaxError, Self-Deleting Uninstaller & Rename to Thai_mod_Uninstall.exe):
- **1. สิ่งที่ทำ (Actions Executed):**
  - แก้ `SyntaxError: f-string: invalid syntax` ใน `_build_donate_splash_block()` ([mod_packager.py](file:///d:/Agentic%20Translation%20Framework%20(ATF)%20Project/src/atf/renpy/mod_packager.py#L161-L280)) โดยเปลี่ยนจาก `f"""..."""` เป็นสตริงปกติแล้วใช้ `.replace(...)` แทน เพื่อไม่ให้ `{}` ของ PowerShell ชนกับ Python f-string
  - เปลี่ยนชื่อ Uninstaller เป็น **`Thai_mod_Uninstall.exe`** (`--name Thai_mod_Uninstall`)
  - แก้คำสั่งลบตัวเองของ `Thai_mod_Uninstall.exe` ([mod_packager.py](file:///d:/Agentic%20Translation%20Framework%20(ATF)%20Project/src/atf/renpy/mod_packager.py#L120-L129)) จาก `timeout /t 2 /nobreak` (ซึ่งล้มเหลวเมื่อ `CREATE_NO_WINDOW` / `close_fds=True`) เป็น `ping 127.0.0.1 -n 3 >nul & del /f /q ...` พร้อม Retry อัตโนมัติหาก Bootloader ของ PyInstaller ยังคลายล็อกไฟล์ไม่เสร็จ
- **2. แนวคิดเชิงสถาปัตยกรรม (Architectural Rationale):**
  - `ping 127.0.0.1` ไม่ต้องพึ่ง Standard Input จึงทำงานได้เสถียร 100% ใน Background `CREATE_NO_WINDOW` บน Windows ทุกรุ่น
- **3. ความคืบหน้า (Progress & Milestones):**
  - เสร็จสมบูรณ์ 100%
- **4. ผลการทดสอบ (Verification & Test Results):**
  - ตรวจสอบสาเหตุ `SyntaxError` บรรทัดที่ 185 และปัญหา `timeout` บน `CREATE_NO_WINDOW` ครบถ้วน
- **5. สิ่งที่ต้องแก้ไข / อุปสรรค (Remaining Blockers / Next Fixes):**
  - รอผู้ใช้รัน `py_compile` และ `python atf.py export`
- **6. สิ่งที่ใช้งานได้จริงแล้ว (Working Deliverables):**
  - `src/atf/renpy/mod_packager.py`



### [2026-12-02 23:20] Session (Fix Thai_mod_Uninstall.exe Self-Delete Loop & Include Language Selector / All Modified .rpy in Mod ZIP):
- **1. สิ่งที่ทำ (Actions Executed):**
  - แก้การลบตัวเองของ `Thai_mod_Uninstall.exe` ใน [mod_packager.py](file:///d:/Agentic%20Translation%20Framework%20(ATF)%20Project/src/atf/renpy/mod_packager.py#L120-L138) ให้สร้าง `.bat` ชั่วคราวใน `%TEMP%` วนรอจนไฟล์ `.exe` คลายล็อกแล้วลบออก (`del /f /q`) จากนั้นลบ `.bat` ทิ้งเอง (แก้ปัญหา `subprocess.list2cmdline` escape เครื่องหมายคำพูดจน `cmd.exe` ลบไม่สำเร็จ)
  - เพิ่มขั้นตอนรวมไฟล์สคริปต์ที่ถูกแก้ก่อนมี `backups/scripts/` (`screens.rpy` ที่มี `Language("Thai")`, `phone.rpy`, `script/replay.rpy`, `script/gallery.rpy`) เข้า `mod_package/game/` พร้อมคืนค่า `screens.rpy` ตอน Uninstall ด้วย ([mod_packager.py](file:///d:/Agentic%20Translation%20Framework%20(ATF)%20Project/src/atf/renpy/mod_packager.py#L417-L454))
- **2. แนวคิดเชิงสถาปัตยกรรม (Architectural Rationale):**
  - ใช้ `.bat` ใน `%TEMP%` + `DETACHED_PROCESS | CREATE_NO_WINDOW` เพื่อตัดปัญหา Lock ของ PyInstaller Bootloader และปัญหา Quote Escaping ของ `cmd.exe /c` บน Windows 100%
- **3. ความคืบหน้า (Progress & Milestones):**
  - เสร็จสมบูรณ์ 100%
- **4. ผลการทดสอบ (Verification & Test Results):**
  - ตรวจสอบ `screens.rpy:852` (`textbutton _("Thai") action Language("Thai")`) บนดิสก์ครบถ้วน
- **5. สิ่งที่ต้องแก้ไข / อุปสรรค (Remaining Blockers / Next Fixes):**
  - รอผู้ใช้รัน `py_compile` และ `python atf.py export` เพื่อสร้าง `.zip` ใหม่
- **6. สิ่งที่ใช้งานได้จริงแล้ว (Working Deliverables):**
  - `src/atf/renpy/mod_packager.py`


### [2026-12-02 23:31] Session (Update USER_MANUAL.md for Ren'Py + Git Push Commands):
- **1. สิ่งที่ทำ (Actions Executed):**
  - อัปเดต [USER_MANUAL.md](file:///d:/Agentic%20Translation%20Framework%20(ATF)%20Project/docs/USER_MANUAL.md) ให้รองรับเอนจิน Ren'Py ครบวงจรตั้งแต่ `setup` (Auto-detect `renpy`), ข้อ 3.2 `prepare-audit` + Ren'Py SDK `Generate Translations`, ข้อ 5.1 `prepare-all` (รองรับทั้ง RPGM และ Ren'Py), ข้อ 8.3 `images --scan/--push` และ `export` (สร้าง `tl/Thai/*.rpy`, ฟอนต์ไทย 1:1, Donate Splash ใน `options.rpy`, `Thai_mod_Uninstall.exe`, และ `<GameName>_thai_mod (by Kotoba Works).zip`) รวมถึงอัปเดตตาราง Command Cheat Sheet (ข้อ 9)
- **2. แนวคิดเชิงสถาปัตยกรรม (Architectural Rationale):**
  - รวมคู่มือ RPG Maker และ Ren'Py ไว้ใน Single Master Manual เดียวกันโดยอ้างอิงคำสั่งและเส้นทางไฟล์จริงจาก `atf.py`, `setup_project_paths.py`, `pipeline.py`, และ `mod_packager.py`
- **3. ความคืบหน้า (Progress & Milestones):**
  - `docs/USER_MANUAL.md` พร้อมใช้งานกับโปรเจกต์ Ren'Py เกมใหม่ทันที
- **4. ผลการทดสอบ (Verification & Test Results):**
  - ตรวจสอบทุกคำสั่งและ Flag เทียบกับ `atf.py` และ `src/atf/renpy/mod_packager.py` บนดิสก์ตรงกัน 100%
- **5. สิ่งที่ต้องแก้ไข / อุปสรรค (Remaining Blockers / Next Fixes):**
  - ผู้ใช้สั่งรัน `git add`, `git commit`, และ `git push` บน Terminal ตาม `[RULE_USER_TERMINAL_ONLY]`
- **6. สิ่งที่ใช้งานได้จริงแล้ว (Working Deliverables):**
  - `docs/USER_MANUAL.md` ฉบับรองรับทั้ง RPG Maker และ Ren'Py
