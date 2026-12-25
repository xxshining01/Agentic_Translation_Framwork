# ADR-036: Ren'Py True Universal Multilingual Data-Flow, Taint-Guided Harvester, Runtime i18n & `FontGroup` Architecture

- **Status:** Accepted (v2.2 — True Universal, Full Say-Attribute Grammar & Font-Metrics Layout Certified)
- **Date:** 2026-12-05
- **Scope:** `src/atf/renpy/tl_parser.py`, `src/atf/renpy/display_auditor.py`, `src/atf/renpy/prep_engine.py`, `src/atf/renpy/pipeline.py`, `src/atf/renpy/mod_packager.py`, `src/atf/renpy/localize_ui_buttons.py`

---

## 1. Context & Root Cause Analysis (RCA)

จากการวิเคราะห์ขีดจำกัดข้ามเกม (Cross-Game Generalization Audit) พบว่าการพึ่งพา `Generate Translations` ของ Ren'Py SDK หรือการเขียน Regex เฉพาะรูปแบบโค้ดของเกมใดเกมหนึ่ง จะล้มเหลวเมื่อพบสถาปัตยกรรมสคริปต์ที่ต่างออกไปใน 6 มิติ:

1. **Multilingual Source Script Blindness:** ตัวกรองที่เช็กเฉพาะ `[A-Za-z]` และตัวพิมพ์ใหญ่ `[A-Z]` จะใช้งานไม่ได้กับเกม Ren'Py ต้นฉบับภาษาญี่ปุ่น/จีน/เกาหลี/รัสเซีย
2. **Multi-Line & Keyword Argument Calls:** คำสั่ง `use <screen>(...)`, `show/call screen`, และฟังก์ชัน/คลาสที่เขียนแยกหลายบรรทัดหรือส่งค่าแบบ `param="value"` จะหลุดจากการสแกนรายบรรทัด
3. **State Mutation Hazard:** การแก้ค่าตัวแปร Python ในหน่วยความจำโดยตรง (เช่น `store.player = renpy.translate_string(...)`) เสี่ยงทำเงื่อนไข `if store.player == "..."` ในเกมแนว RPG พัง
4. **Over-Harvesting vs Under-Harvesting in Python/External Modules:** การกวาดสตริงทุกตัวใน Tuple/List จะดึงรหัสสถานะภายในติดมาเป็นขยะ แต่ถ้าไม่สแกน `ast.Add` (`"..." + x`) หรือโมดูล `game/**/*.py` และไฟล์ข้อมูล `.json`/`.csv`/`.yaml` ก็จะตกหล่นข้อความจริงบนหน้าจอ
5. **Legacy Game-Specific Remnants:** โค้ดเก่าที่อ้างอิงชื่อไฟล์หรือฟังก์ชันเฉพาะเกม (`phone.rpy`, `ReplayItem`, `centeredbox`, `DEFAULT_BUTTON_LABELS`) ขัดต่อหลัก Universal Framework Paradigm
6. **Layout & Dual Tofu (`□□□`) Font Trap:** ตัวแปร `define gui.<custom_name>` ที่ไม่มีคำว่า `font` ในชื่อ, สัญลักษณ์ลูกศร (`←`, `▶`, `◇`, `◆`, `✕`) ที่ไม่มีในฟอนต์ไทย, ปุ่มขนาดตายตัว (`button_text`), `viewport` ที่ขาด `scrollbars`, และแถบเลื่อน `bar:` ที่ล็อก `xsize` กว้างตายตัวเผื่อคำย่อสั้นๆ จนดันคำแปลด้านขวาตกบรรทัด
7. **Ren'Py `Text.tokenize` vs `config.replace_text` Execution Order & `show text` Grammar Constraint:**
   - ในไปป์ไลน์เรนเดอร์ของ Ren'Py (`renpy/text/text.py`) เอนจินจะแยกโทเคนแท็ก `{...}` (`TEXT_TAG`) **เสร็จสิ้นก่อน** จึงค่อยเรียก `config.replace_text(token_text)` กับแต่ละโทเคนข้อความธรรมดา (`TEXT`) ดังนั้นการคืนค่า `{font=DejaVuSans.ttf}...{/font}` จากใน `config.replace_text` จะไม่ถูกตีความเป็นแท็ก แต่จะพิมพ์ตัวอักษร `{font=...}` โผล่ออกมาตรงๆ บนปุ่ม!
   - คำสั่งแสดงชื่อบท/เปลี่ยนฉาก `show text "{size=+44}- ACT 2 -{/size}..."` ไม่ถูกสกัดโดย `Generate Translations` ของ Ren'Py SDK และไวยากรณ์ `parse_image_specifier` ของ Ren'Py **ห้าม** เขียน `show text _("...")` (จะเกิด `ParseError` ทันที) แต่ตอนรันเกม `ParameterizedText` จะแทนค่า `[var]`, ปอกแท็ก `{size}`/`{color}` ออก แล้วส่งข้อความด้านในเข้า `config.replace_text` โดยอัตโนมัติ
8. **Ren'Py Say Statement with Image Attributes (`tl_parser.py` Blind Spot):**
   - ไวยากรณ์มาตรฐานของ Ren'Py (`renpy/parser.py: parse_say`) อนุญาตให้ระบุ Image Attributes หลังชื่อผู้พูดได้ เช่น `ay laugh "..."`, `t @ tired "..."`, `e happy -sad @ blush "..."` ซึ่ง Ren'Py SDK สกัดเข้า `tl/<lang>/*.rpy` ครบถ้วน แต่ `DIALOGUE_LINE_RE` เดิมจับได้เฉพาะ 1 โทเคน (`who "what"`) ส่งผลให้ประโยคบทสนทนาที่มีสีหน้า/ท่าทางประกอบหลายพันบรรทัดตกหล่นไม่ถูกดึงเข้า `.csv` และไม่ถูกแปล
9. **Magic-Number Layout Heuristic Anti-Pattern:**
   - การใช้ค่าคงที่ตายตัว (เช่น `orig_w >= 650` ลด `* 0.76` หรือหักขอบ `32px`) ไม่ใช่ระบบ Universal เพราะใช้งานไม่ได้กับเกมที่ความละเอียดต่างกัน (`720p`/`1080p`/`4K`) หรือความยาวคำแปลต่างกัน ต้องคำนวณจากเรขาคณิตจริงของ Screen และ Font Metrics ของคำแปลจริงเท่านั้น

---

## 2. True Universal Architectural Solution (Zero Hardcode)

1. **Multilingual Natural Script Engine (`display_auditor.py`, `prep_engine.py`, `pipeline.py`):**
   - รองรับทุกภาษาต้นฉบับ (Latin, Latin-Extended, Cyrillic, Japanese Hiragana/Katakana/Kanji, Chinese Hanzi, Korean Hangul) โดยไม่ต้องพึ่งตัวพิมพ์ใหญ่สำหรับภาษาตระกูล CJK/Hangul
2. **Multi-Line Positional + Keyword Data-Flow Tracer (`display_auditor.py`):**
   - สแกนทั้งไฟล์ `.rpy` และโมดูล `game/**/*.py` เพื่อสร้างตาราง Sink ทั้งแบบตำแหน่ง (`pos`) และชื่อพารามิเตอร์ (`kw`) พร้อมส่งต่อแบบ Transitive ข้าม `use <sub_screen>(...)` และครอบ `_("...")` ข้ามบรรทัดได้สมบูรณ์
3. **Zero State Mutation + Render-Time Variable Resolution (`display_auditor.py` + `atf_runtime_i18n.rpy`):**
   - ห้ามแก้ไขค่าตัวแปร State Logic ในหน่วยความจำ Python โดยเด็ดขาด; ครอบเฉพาะ `default _("...")` ของบล็อก Screen `input:` (พร้อมขยาย `allow` อักษรไทย) และแปลค่าตัวแปรชื่อผู้เล่น/ตัวละครในจังหวะ Render ผ่าน `config.replace_text` โดยดึงชื่อเริ่มต้นจาก `RenpyCharacterResolver` + `tlas_glossary.json` แบบไดนามิก 100%
4. **UI Taint-Graph Guided AST & Multi-Format Data Harvester (`pipeline.py`):**
   - สร้างกราฟการไหลของข้อมูล (`_build_ui_taint_set`) จาก Screen definitions และ UI calls ข้าม `.rpy` และ `.py` เพื่อดึงสตริงและแม่แบบไดนามิก (`f"..."`, `%`, `.format()`, และ `+` concatenation) **เฉพาะฟังก์ชันและตัวแปรที่มีเส้นทางไหลออกสู่หน้าจอจริงเท่านั้น**
   - สแกนไฟล์ข้อมูลภายนอกทั้ง `.json`, `.csv`, และ `.yaml`/`.yml` ใน `game/` ตามคีย์ข้อความแสดงผลมาตรฐาน
5. **Complete Purge of Legacy Hardcodes (`pipeline.py`, `mod_packager.py`, `localize_ui_buttons.py`):**
   - ถอดโค้ดเฉพาะเกมเก่าออกทั้งหมด 100% และให้ `mod_packager.py` สแกนหาไฟล์ที่มี `Language("<lang>")` ร่วมกับ `backups/scripts/` แบบ Universal
6. **FontGroup + Balanced Button Layout + Data-Driven Geometry & Font-Metrics Solver (`pipeline.py`, `display_auditor.py`):**
   - ผสานฟอนต์ไทย + `DejaVuSans.ttf` ผ่าน `FontGroup` บนทุกตัวแปร `gui.*` ที่ชี้ไปยังฟอนต์ (รองรับสัญลักษณ์ `▶`, `←`, `•`, `◇` ในระดับ Glyph โดย **ห้าม** พ่นแท็ก `{font=...}` ใน `config.replace_text` เด็ดขาด)
   - ตั้ง `style.button_text.layout = "subtitle"` ลดปัญหาข้อความล้นปุ่มแนวนอน
   - **Viewport Clearance (Zero Magic Numbers):** อ่านค่า `define gui.scrollbar_size` จากสคริปต์เกมจริง (`_discover_gui_int`) เพื่อคำนวณพื้นที่เหลือ `viewport_xsize - scrollbar_size` (`# [atf_vp_fit]`) หากไม่พบค่าจะไม่เดา
   - **Elastic-Widget Fitter (`fit_flanked_elastic_widgets`, รันตอน Export):** วัดความกว้างพิกเซลจริงของคำแปลใน `hbox:` ด้วย `PIL.ImageFont` บนฟอนต์จริงใน `tl/<lang>/fonts/` แล้วคำนวณ `available_width(ancestor xsize - padding) - Σ width(translated_texts) - spacing*(N-1)` แบบ Idempotent (`# [atf_fit orig=N]`) หากพอดีแล้วจะไม่แตะหรือคืนค่า `orig` อัตโนมัติ
7. **Tag-Stripped `show text` / AST Segment Harvester & Case-Insensitive Template Compiler (`pipeline.py`):**
   - สกัดข้อความภายในคำสั่ง `show text "..."` และ `Text("...")` รวมถึงสตริงที่มีแท็ก `{size}`/`{color}`/`{emoji}` โดยแยกออกเป็นโทเคนข้อความสะอาด (`_strip_renpy_fmt_tags_into_segments`) เข้าสู่ `atf_extra_strings.rpy` -> `.csv` พร้อมตัด Python Docstrings (`ast.Expr(ast.Constant(str))`) ออก 100%
   - คอมไพล์กฎแม่แบบไดนามิก (`{0}`, `[var]`) จาก `RenpyTlParser.parse_tl_file(fp, rel_tl)` แบบ `_atf_re.IGNORECASE` พร้อมตาราง `_atf_plain_tag_map` และการแปลแยกบรรทัดอัตโนมัติใน `atf_runtime_i18n.rpy`
8. **Full Ren'Py Say-Attribute Parser & Injector (`tl_parser.py`):**
   - อัปเกรด `DIALOGUE_LINE_RE` และ `COMMENTED_ORIG_RE` ให้รองรับ `[who] [image_attribute ...] [@ temp_attribute ...] "what" [trailing]` พร้อม Negative Lookahead กันคำสั่งที่ไม่ใช่ Say (`voice`, `play`, `show`, ...) และคง `spk_attrs` ไว้ 100% ตอน `inject_tl_csv` เพื่อรักษาสีหน้า/ท่าทางของตัวละครทุกบรรทัด
9. **Universal Masked-Speaker (`???` / `Unknown`) Structural Clue Extraction (`character_resolver.py`, `pipeline.py`, `resolve_scene_triad_ai.py`):**
   - เมื่อตัวละครในสคริปต์ใช้ชื่อพรางตัว (`Character("???")` หรือชื่อซ้ำกันหลายตัวแปร) `RenpyCharacterResolver.get_speaker_clues()` จะสกัด `var_name`, `image`, `voice_tag`, และ `candidate_speakers` (จาก `image_to_named_chars`) แนบเข้า `scene_packets.json`
   - `resolve_scene_triad_ai.py` ส่งเบาะแส `(var=..., image=..., voice=...)` ให้ AI พร้อมอนุญาตให้ระบุตัวตนจริงของ `???` แม้ชื่อนั้นจะไม่ได้อยู่ใน `tlas_glossary.json` และเพิ่มชื่อที่ถอดรหัสได้เข้า `dynamic_presence` อัตโนมัติ
10. **Universal Ren'Py Input Default Name Discovery & Non-Mutating Runtime Localization (`pipeline.py`, D-002):**
   - `discover_renpy_input_default_names()` สแกนหาค่าเริ่มต้นของ `renpy.input(...)` ทั้งแบบ String Literal (`default="Name"`) และแบบค่าคงที่จากโมดูล `.py`/`.rpy` (`default=MOD.CONST` ผ่าน AST `_scan_static_python_string_constants` + `RenpyCharacterResolver.string_vars`) แบบ Read-Only โดยไม่เขียนทับสคริปต์เกมต้นฉบับด้วย `_(MOD.CONST)` ที่ไม่ทำงานตอนรันเกม
   - `run_renpy_prepare_glossary()` นำชื่อ Default ที่ค้นพบเข้า `tlas_glossary.json["Characters"]` (`reason: "Ren'Py Input Default Name"`) โดยอัตโนมัติ
   - `ensure_renpy_runtime_i18n()` สร้างทั้ง `_atf_dyn_var_map` (แปลชื่อ Default ตอน Render เฉพาะเมื่อ `_preferences.language == lang_name` โดยไม่แตะชื่อที่ผู้เล่นพิมพ์เอง) และ `_atf_wrapped_renpy_input` (แสดงค่า Default ที่แปลแล้วในช่องกรอกเฉพาะโหมดภาษาเป้าหมาย แต่คืนค่าต้นฉบับให้เกมเก็บลง state เมื่อผู้เล่นกดยอมรับค่า Default เดิม เพื่อให้สลับกลับภาษาอังกฤษได้ถูกต้อง 100%)
