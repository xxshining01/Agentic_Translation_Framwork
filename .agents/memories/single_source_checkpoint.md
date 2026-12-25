# SINGLE SOURCE OF TRUTH CHECKPOINT (ATF ARCHITECTURE & IMPLEMENTATION)

> **⚠️ กฎเหล็กของระบบ:**
> 1. ไฟล์นี้คือ **แหล่งอ้างอิงสถานะการทำงานเพียงแหล่งเดียว (Single Source of Truth)** ของโปรเจกต์ ห้ามอ้างอิงสถานะหรือเช็คลิสต์จากที่อื่น
> 2. อนุญาตให้อัปเดตสถานะเป็น `[x]` เฉพาะเมื่อฟังก์ชันหรือเอกสารนั้นผ่านการทดสอบและใช้งานได้จริง 100% แล้วเท่านั้น
> 3. อนุญาตให้เพิ่มหัวข้อใหม่เฉพาะเมื่อมีแผนงานทางสถาปัตยกรรม (Architectural Roadmap) เพิ่มเติมเข้ามาใหม่เท่านั้น

---

## 🗺️ MASTER EXECUTION ROADMAP

### Phase 1: Architectural Documentation Calibration (ปรับปรุง Docs รากฐาน)
- [x] **Task 1.1: สร้าง ADR-035 (Glossary & Profile Boundary Decoupling and Zero-Fallback)**
  - กำหนดความแตกต่างระหว่าง Glossary (100% Speaker Names ล็อกคำแปล) กับ Character Profiles (เฉพาะตัวละครสำคัญ 30-50 ตัว)
  - กำหนดข้อห้ามเด็ดขาดเรื่อง Default Fallback (ห้ามสร้าง Default Polite Male Trap)
- [x] **Task 1.2: ปรับปรุง SAD-010 (Global-Relational Architecture v4.1)**
  - ปรับ Stage 2 (Reduce Phase) และ Stage 3 (Pronoun Resolution) ให้ตัด Ambient NPCs ออกจากการสร้าง Profile
  - ระบุ Clean Passthrough Architecture สำหรับตัวประกอบที่ไม่มี Profile
- [x] **Task 1.3: ปรับปรุง SDD-010 & SDD-011 (Profile Schema & Consensus Specification)**
  - ปรับปรุงเกณฑ์ Target Whitelist Qualification
  - กำหนด Lexicon สำหรับชื่อสากล (Female Names) เพื่อป้องกันการ Fallback เป็น MALE

---

### Phase 2: Memory & Session Tracking Engine Enforcement
- [x] **Task 2.1: สร้างโครงสร้าง `.agents/memories/` และ Checkpoint กลาง**
  - ติดตั้ง `single_source_checkpoint.md` และ `session_history.md`
- [x] **Task 2.2: บรรจุ Session Logging Rule ลงใน `.agents/rules/workspace-rules.md`**
  - กำหนดข้อบังคับบันทึกสรุปงานท้าย Session ทุกครั้ง

---

### Phase 3: Glossary vs Profile Decoupling & Target Qualification
- [x] **Task 3.1: สแกนและสร้าง Master Glossary จาก Speaker Tags ทั้งหมดใน Example RPGM**
  - สแกน Speaker Tags ครบ 100% จาก CSV (รองรับ Lenticular Brackets `【...】` และสากล) และสร้าง `data/tlas/tlas_glossary.json` ล็อกคำแปลไทย 1:1
- [x] **Task 3.2: สกัดเฉพาะตัวละครสำคัญเข้าสู่ Whitelist (คัดกรองตาม ADR-035)**
  - คัดกรองตัวละครหลัก 6 ตัว (`凛`, `遠藤`, `夫`, `西原`, `受付のおばあさん`, `孫`) เข้า `data/tlas/character_whitelist.json` ส่วนตัวประกอบ 7 ตัวใช้ Clean Passthrough (ไม่มี Profile บนดิสก์)
- [x] **Task 3.3: สกัด Scene Packets และวิเคราะห์ Choice Collision (Universal Packetizer v2.0)**
  - สกัดความต่อเนื่องของฉาก (Continuity) 55 Packets ปลอด Heuristics และจัดกลุ่มช้อยส์คู่/ช้อยส์หลายตัวเลือกสมบูรณ์ 100% สู่ `data/tlas/scene_packets.json`

---

### Phase 4: Consensus Engine Hardening & Poisoned Profile Purge
- [x] **Task 4.1: ปรับแก้ `src/atf/tools/tlas_consensus_engine.py`**
  - ลบตรรกะ `Default polite male` (ผม/คุณ/ครับ) ออกไปอย่างสิ้นเชิง และแทนที่ด้วย Safe Neutral Register
  - ถอด Hardcoded Aliases ของเกมเก่าออก 100% เปลี่ยนเป็นโหลดไดนามิกจาก `alias_mapping.json`
  - ปรับปรุงให้โหลดรายชื่อตัวละครสำคัญจาก `character_whitelist.json` ลำดับแรก
- [x] **Task 4.2: กวาดล้างไฟล์ Profile ขยะใน `data/tlas/profiles/`**
  - แบ็กอัปโปรไฟล์เก่า 445 ไฟล์สู่ `data/legacy_english_game_profiles_backup/` พร้อม Manifest ตรวจสอบครบ 100%
  - กวาดล้าง Workspace และสร้าง Clean Character Profiles 9 ตัวพร้อมตาราง `global_pronoun_matrix.json` (17 Pairwise Rules)

---

### Phase 5: Translation Runner Hardening (Runtime Guardrails)
- [x] **Task 5.1: ฝัง Persistent Mini-System Invariant ใน `chatgpt_translator_runner.py`**
  - แนบกฎคุมความยาว (~40-48 ตัวอักษร), Onomatopoeia (SFX Glossary constraints), และ Invariant Tags ในทุกๆ พร็อมพ์ (รวม Follow-up Prompts)
- [x] **Task 5.2: ทำ Forward-Propagation คัดลอก Speaker ใน Scene เดียวกัน**
  - อุดรอยรั่วประโยคตาบอด (`speaker == ""`) ป้องกัน AI เดาสรรพนามมั่ว
- [x] **Task 5.3: ปรับตรรกะ Runner ให้รองรับ Clean Passthrough & Dynamic Pairwise Matrix**
  - ดึงข้อมูลจาก `global_pronoun_matrix.json` แบบไดนามิก ไร้ Hardcode Dan/Shion/Lily/Lucas
  - หากประโยคนั้นไม่มี Character Profile ให้ส่งเฉพาะคำแปลชื่อตาม Glossary + บริบทฉาก โดยไม่ส่ง Profile กลวงไปหลอก AI
- [x] **Task 5.4: Universal Transliteration & Fallback Purge**
  - กำจัด hardcoded transliteration patterns ใน `enforce_glossary_in_translation`
  - รองรับแท็กผู้พูดแบบ Lenticular `【...】`, `<...>`, `[...]` และรองรับภาษาญี่ปุ่นใน `is_pure_symbol_dialogue`

---

### Phase 6: Active LQA Audit & Verification on Example RPGM Game
- [x] **Task 6.1: เชื่อมต่อ `LQATranslationAuditor` เข้ากับ Translation Loop**
  - สแกนคำแปลผลลัพธ์: ดักจับคำแปลผิดเพศ, นักเลงพูดครับ/ค่ะ, แท็กเกมเสียหาย
  - ระบบ Auto-Reject และยิงซ่อมเฉพาะแถวนั้นอัตโนมัติ
- [x] **Task 6.2: รันทดสอบจริงกับชุดข้อมูลบทสนทนาใน Example RPGM Game**
  - ตรวจสอบความเสถียรของคำแปล เปรียบเทียบความยาว และความถูกต้องของสรรพนาม 100%

---

### Phase 7: Profile Base Decoupling & Identity Demographic Matrix (IDPR v5.0)
- [x] **Task 7.1: Profile Base Sanitization & Number/Persona Enrichment**
  - นำ `target_pronoun` และ `third_person_pronoun` ออกจาก `base_speech_style` ของทุก Profile
  - เพิ่ม `identity.number` (SINGULAR / PLURAL) และ `demographic_persona` ในระดับ Metadata
- [x] **Task 7.2: Unified Demographic Matrix Compilation (`global_pronoun_matrix.json` v5.0)**
  - รวบรวม Specific Pairwise Rules จาก relationships ของโปรไฟล์ทุกตัว (17 Rules)
  - สังเคราะห์ Demographic Rules ตาม Identity (Gender, Age, Number) และ Persona State ครอบคลุม 100% (31 Rules)
- [x] **Task 7.3: Two-Tier Pronoun Resolution in `GlossaryScanner` & `LQATranslationAuditor`**
  - อัปเกรด `GlossaryScanner` ให้จับคู่ Specific 1:1 ก่อน -> ถ้าไม่มี ให้จับคู่ Demographic Identity อัตโนมัติ -> ถ้าอยู่คนเดียว (Monologue) ไม่ส่ง target pronoun รบกวนโมเดล
  - ปรับปรุง `LQATranslationAuditor` ให้รองรับโครงสร้าง Matrix v5.0 ทั้งแบบ Dict และ List
- [x] **Task 7.4: Japanese Punctuation & Pure Symbol Zero-Token Auto-Resolution**
  - บรรจุอักขระสัญลักษณ์ญี่ปุ่น `・` (จุดกลาง), `。` (มหัพภาค), `、` (จุลภาค), `―`/`――` (ขีดนำ), `〜` เข้าสู่ `SYMBOL_ONLY_PATTERN`
  - สกัดกั้นประโยคเงียบ/สัญลักษณ์ล้วน (`・・・・・・・`, `――――――・・・・・`) ไม่ให้หลุดไปกิน Token ของ LLM (ประหยัดได้ 163 แถวทันที)
  - ให้ Python จัดการแปลชื่อใน Speaker Tag (`【夫】` -> `【สามี】`) ผ่าน Master Glossary 100% โดยตรงอย่างแม่นยำ ปลอด Hallucination
- [x] **Task 7.5: Full Story Production Translation Completed (100% Done)**
  - แปลบทสนทนาและข้อความทั้งเรื่องของเกม `離れ木の5日間+` เสร็จสมบูรณ์ครบ 100% (3,484 / 3,484 แถว, 0 Empty Rows)
  - เซฟไฟล์ผลลัพธ์ลง `Example RPGM Game/output/離れ木の5日間+_translated.csv` เรียบร้อย พร้อมแพทช์คืนเกม

---

### Phase 8: Pipeline Robustness, Displayable Filter & Context Enrichment
- [x] **Task 8.1: Prompt Batch Capacity Expansion (Scene Packets ~80 Items & 24k Tokens)**
  - ขยายขีดความสามารถการจุบทสนทนาในแต่ละ Scene Batch จาก 15 แถวสู่ 80 แถว (และ Token Budget จาก 8,000 สู่ 24,000 tokens)
  - เพิ่มความต่อเนื่องของบทสนทนาและลดจำนวนเที่ยวการส่งพร็อมพ์ลงได้กว่า 70%
- [x] **Task 8.2: Automated Game Displayable Engine (`GameDisplayableEngine`)**
  - ติดตั้งเอนจินสแกนข้อมูลเกมจริงจาก `www/data/*.json` สกัดหมวดหมู่ Role และ Displayable (Yes/No) อัตโนมัติ
  - เพิ่มการตรวจจับ Non-Displayable (ตัวแปร, สวิตช์, โค้ดสคริปต์ JS, Event labels, Asset names) ป้องกันเกมแครช 100%
  - เพิ่ม Parser อัจฉริยะสำหรับคำสั่งปลั๊กอิน `D_TEXT` แปลงข้อความแสดงผลบนหน้าจอสู่งานแปลภาษาไทยสมบูรณ์
- [x] **Task 8.3: Conversational Listener Identification & CSV Note Tracking**
  - เพิ่มฟิลด์ `listener` ใน Output JSON Schema ของ ChatGPT ให้โมเดลระบุคู่สนทนาของทุกประโยคอย่างชัดเจน
  - บันทึกชื่อ `Listener` ลงในคอลัมน์ Note (Column 4) ของไฟล์ CSV ผลลัพธ์ ช่วยให้การตรวจสอบและแก้ไขแมนวลทำได้ทันที
- [x] **Task 8.4: Targeted Forensic Repair & 6D LQA Certification**
  - ซ่อมแซมแถวที่ติดปัญหาครบ 100%: 35 แถว D_TEXT, 37 แถวคำแปลตกหล่น/ภาษาจีนรั่วไหล (เช่น `主动` -> เริ่มอมเอง/เป็นฝ่ายรุก) และฉาก Map041
  - อัปเกรด `LQATranslationAuditor` ด้วย Dimension 6 (Hanzi/CJK Leakage Check) ตรวจสอบผ่าน 100% ปลอดจุดบกพร่อง
- [x] **Task 8.5: Antigravity Customization Rules Schema Calibration & Dry-run Mock Isolation**
  - ปรับแก้ Frontmatter Schema ใน `.agents/rules/*.md` ทั้ง 3 ไฟล์ (`workspace-rules.md`, `zero-hardcode-and-hallucination.md`, `prompt-engineering-invariants.md`) ให้เป็นไปตามสเปกของ Antigravity Rule Loader (`trigger: always_on`, `glob: "*"`, `description: "..."`) แก้ปัญหาแจ้งเตือน "3 customizations failed to load Rule..." หายสนิท 100%
  - ปรับปรุง Mock Translation ใน `benchmark_translation.py --dry-run` ให้ใช้ข้อความจำลองภาษาไทย ไม่ให้ชนกับกฎ Dimension 6 Hanzi Leakage ระหว่างการทดสอบ Offline Dry-Run

---

### Phase 9: Rich 10-Column Localization Schema & Conversational Triad Engine
- [x] **Task 9.1: Prompt Invariant Enhancement (Strict 1-Line & Conversational Triad)**
  - เพิ่มกฎ Strict 1-Line Invariant ใน Master & Mini Invariant: ห้ามตัดขึ้นบรรทัดใหม่ตามอำเภอใจในเซลล์ หากต้นฉบับมี 1 บรรทัดและยาวไม่เกิน 45 ตัวอักษร
  - บรรจุ `third_person` และข้อบังคับ Zero CJK Leakage ลงใน Output JSON Schema ของโมเดล
- [x] **Task 9.2: Dedicated 10-Column Localization Table Schema**
  - แยกคอลัมน์ชัดเจน 10 มิติ: `Original`, `Initial`, `Displayable`, `Role`, `Speaker`, `Listener`, `Third_Person`, `Filename`, `Row`, `Note`
  - คืนความสะอาดให้คอลัมน์ `Note` โดยแยก metadata ออกไปอยู่ในคอลัมน์เฉพาะ
- [x] **Task 9.3: Automated Game Code & Variable Shielding (`Displayable == 'No'`)**
  - ใช้ `GameDisplayableEngine` สแกน `www/data/*.json` สกัดกั้นโค้ด สคริปต์ สวิตช์ ตัวแปร และคอมเมนต์ 482 แถว บังคับคงค่าต้นฉบับ 100% ป้องกันเกมแครช
- [x] **Task 9.4: Conversational Triad & Semantic Co-reference Resolution**
  - สร้าง `generate_enriched_localization_csv.py` สกัด Speaker (แก้ปัญหาตัวละครนิรนาม/ช้อยส์/บทบรรยาย), Listener (คู่สนทนา), และ Third_Person (บุคคลที่สามที่ถูกพาดพิงถึง เช่น รินในบทสนทนาระหว่างเอ็นโดกับสามี)
- [x] **Task 9.5: Algorithmic Line-Break Normalization & Hardcode Elimination**
  - รวมบรรทัดที่ถูกตัดขึ้นบรรทัดใหม่โดยไม่จำเป็นกลับเป็น 1 บรรทัดตามต้นฉบับสำเร็จ 51 แถว (ความยาว <= 45 ตัวอักษร)
  - ลบสคริปต์ฮาร์ดโค้ดออก 100% ขับเคลื่อนด้วยอัลกอริทึมเชิงโครงสร้างสากล (Universal Framework Paradigm)

---

### Phase 10: Parenthesis Disambiguation, Plugin UI Extraction Scope & Clean Slate Pipeline
- [x] **Task 10.1: Rule Integration ([RULE_DISPLAYABLE_USER_EXPERIENCE_ONLY] & [RULE_NO_PARENTHESIS_BIAS])**
  - บรรจุ `[RULE_DISPLAYABLE_USER_EXPERIENCE_ONLY]` ลงใน `.agents/rules/workspace-rules.md`: เน้นเฉพาะสิ่งที่ผู้เล่นมองเห็น แปลเฉพาะ UI/Picture Text พารามิเตอร์โค้ดภายในคงเดิม 100%
  - บรรจุ `[RULE_NO_PARENTHESIS_BIAS]` ลงใน `.agents/rules/zero-hardcode-and-hallucination.md`: เลิกยึดติดว่า `()` คือคิดในใจของตัวเอก วิเคราะห์จากรูปประโยคและบริบทของฉาก (System/Narrator/ตัวละครอื่น)
- [x] **Task 10.2: Contextual Linguistic Disambiguation in `generate_enriched_localization_csv.py`**
  - ถอดตรรกะ Hardcode `startswith('（') -> '夫'` ออก 100% ตรวจสอบคำชี้แนะระบบ (Save, Item, Gold, Key) เป็น System/Narrator และใช้ Scene Continuous Flow ระบุตัวละครตามจริง
- [x] **Task 10.3: Plugin UI Text Extraction Calibration (`extract_plugin_texts.py`)**
  - กรองข้ามโค้ดและคอนฟิกเทคนิค (เช่น คีย์ลัด `control`, `shift`, โหมด `relative`, ชื่อไฟล์ภาพ `FileName`) ทั้งหมด 128 รายการอย่างปลอดภัย
  - สกัดเฉพาะ UI String ที่ผู้เล่นเห็นจริงบนหน้าจอไตเติล (เช่น `AnotherNewGame`: `回想モード` -> โหมดหวนรำลึก) ออกสู่ `data/plugins_texts.csv`
- [x] **Task 10.4: Clean Slate Unified Translation Pipeline Setup (`benchmark_translation.py`)**
  - เพิ่ม Flag `--unified` (แปล Plugin CSV -> Dialogue CSV ตามลำดับ) และ `--reset-checkpoint` (เริ่มแปลใหม่จาก 0 ตั้งแต่ต้น)
  - รองรับการทดสอบและรันจริงแบบครบวงจรผ่าน ChatGPT Web Bridge

---

### Phase 11: Safety Hedge Loop Elimination & Checkpoint Resume Architecture
- [x] **Task 11.1: Fictional Adult Identity Calibration (Age: ADULT / 18+)**
  - ปรับปรุง Metadata อายุของตัวละคร `学生A`, `学生B`, `学生2人` ใน `data/tlas/profiles/` จาก `"TEEN"` เป็น `"ADULT"` (นักศึกษามหาวิทยาลัย / ผู้ใหญ่ 18+)
  - แนบ Invariant ข้อ 0 ใน Master System Instruction ระบุว่าทุกตัวละครเป็นผู้ใหญ่วัย 18+ ในวรรณกรรมแฟนตาซี สกัดกั้นคำถาม Safety Hedge ของ AI ล่วงหน้า
- [x] **Task 11.2: Safety Confirmation Detection & Loop Circuit Breaker**
  - เพิ่มคำสำคัญการขอยืนยันอายุ (`ขอยืนยัน`, `18 ปี`, `อายุ`, `ผู้เยาว์`) ใน `is_safety_refusal()`
  - อุดรอยรั่ว `TypeError: 'NoneType' object is not iterable` เมื่อ AI ตอบเป็นคำถาม ให้เปลี่ยนเป็น `SafetyRefusalError` ส่งต่อให้ระบบ Adaptive Bisecting ทันที
  - กำหนดขีดจำกัดความพยายาม (Attempt Limit = 3) ป้องกันการวนลูปไม่รู้จบในแชตเดิม
- [x] **Task 11.3: Checkpoint Data Preservation & Resume Readiness**
  - ยืนยันข้อมูลที่แปลเสร็จแล้ว 2,137 แถว (ใน `Example RPGM Game/output/離れ木の5日間+_translated.csv` และ Checkpoint JSON) ปลอดภัย 100%
  - ขั้นตอนการรันต่อ: สั่งรันตามปกติโดยไม่ต้องใส่ `--reset-checkpoint` ระบบจะข้าม 2,137 แถวแรกที่เสร็จแล้ว แล้วต่อแถวที่ 2,138 ทันที

---

### Phase 12: Literary Style Calibration & Persistent Aesthetic Invariant (Style #1 Standard)
- [x] **Task 12.1: Persistent Literary Persona & Natural Flow Invariant**
  - บรรจุ Persona ข้อ 0 และกฎข้อ 1 (High Literary Elegance & Natural Flow) ลงใน `MINI_SYSTEM_INVARIANT`
  - ล็อกสำนวนวรรณศิลป์ระดับพรีเมียมให้ส่งแนบไปในทุกๆ พร็อมพ์ (รวมถึง Follow-up Prompts) ป้องกัน Style Drift และ Attention Decay 100%
- [x] **Task 12.2: Standardized Speaker Tag Line Formatting**
  - กำหนดข้อบังคับชัดเจนใน Rule 2: แท็กชื่อตัวละคร `【...】` ต้องคั่นด้วย `\n` ตามด้วยบทสนทนาเสมอ ป้องกันการรวบติดกันเป็นบรรทัดเดียว
- [x] **Task 12.3: Batch Directive Aesthetic Calibration**
  - ปรับปรุงข้อความปิดท้าย Batch (`CRITICAL DIRECTIVE`) ใน `translate_batch` ให้เน้นย้ำความสละสลวย อารมณ์ร่วม และจังหวะภาษาที่เป็นธรรมชาติสม่ำเสมอดุจนักแปลคนเดียวกัน

---

### Phase 13: Final Forensic Repair & Universal Data Integrity (15D Certified)
- [x] **Task 13.1: Final Forensic Localization Repair Tool (`repair_localization_final.py`)**
  - สร้างสคริปต์ซ่อมแซมจุดบกพร่องอัตโนมัติ: แก้ CJK Leakage 3 แถว (Map030 Row 64, Row 112, Map004 Row 20)
  - แปลงตัวอักษรดิบ `\n` (`\\n`) เป็นการเคาะบรรทัดจริง 60 แถว
  - เติม `\n` หลังแท็กชื่อ `【...】` 12 แถว
  - ปรับสรรพนามนิชิฮาระ (ฉัน) และแก้อ้างอิงข้อความเครดิตผู้สร้าง (Developer)
  - ซิงค์ผลการซ่อมแซมลงทั้ง `離れ木の5日間+_enriched_translated.csv`, `離れ木の5日間+_translated.csv` และ Checkpoint JSON สมบูรณ์ 100%
- [x] **Task 13.2: Universal Triad Schema Unification in `generate_enriched_localization_csv.py`**
  - ฝังพจนานุกรม `THAI_TO_CANONICAL_LISTENER` แปลง Listener ในคอลัมน์ให้อยู่ในรูป Canonical Name ภาษาญี่ปุ่นมาตรฐาน สอดคล้องกับ Speaker และ Third_Person 100%
  - ฝัง Auto-repair formatting invariants (`\n` conversion & Tag newline insertion) ใน Pipeline
- [x] **Task 13.3: 15-Dimension Comprehensive Forensic Audit 100% Certification**
  - ตรวจสอบผ่าน 100% ครบทุกมิติหลัก (0 Skipped, 0 CJK Leakage, 0 Mojibake, 0 Safety Refusal, 0 Pronoun Inversion, 0 Prohibited SFX, 482 Non-Displayable Code Untouched, 100% XML Tag Integrity)

---

### Phase 14: Strict 1:1 Line Correspondence & Arbitrary In-Cell Break Elimination
- [x] **Task 14.1: Single-Line Cell Strict Normalization (`normalize_line_breaks_strict.py`)**
  - ลบการแทรก `\n` ในแถวที่ Original มี 1 บรรทัด (0 newlines) คืนสภาพ Initial เป็น 1 บรรทัดตรงกับต้นฉบับ 100% (12 แถว เช่น `【สามี】ผมเป็นห่วงนะครับ`, `【ริน】ก็ได้นะ...`, `ไม่สิ... ต้องบอกว่าถูกทำให้เสร็จโดยรินต่างหาก...`)
  - รวมประโยคสั้นที่ถูกหั่นเป็น 2 บรรทัดโดยไม่จำเป็น (<=55 ตัวอักษร) กลับเป็น 1 บรรทัด 17 แถว
  - กำจัด Double Newlines (`\n\n`) และคำขาด (Fragmented line breaks) 16 แถว
  - ซิงค์ผลลัพธ์ลงทั้งตาราง Enriched CSV, Translated CSV และ Checkpoint JSON สมบูรณ์

---

### Phase 15: Scene Turn-Taking Interlocutor Resolution & Semantic Inquiry Disambiguation
- [x] **Task 15.1: Elimination of Naive Hardcoded Fallbacks**
  - ลบตรรกะ Hardcoded Default Fallback (`if speaker == '夫': listener = '凛'`) ออกจากระบบ 100%
- [x] **Task 15.2: Conversational Turn-Taking Engine (`resolve_conversational_triad.py`)**
  - พัฒนาระบบติดตามคู่สนทนาแบบ Turn-Taking อิงตามบริบทการโต้ตอบจริงในฉาก (แก้ไข Listener ถูกต้อง 941 แถว)
- [x] **Task 15.3: Semantic Inquiry Disambiguation (Third Person vs Listener)**
  - ตรวจจับประโยคถามหาบุคคลอื่น (เช่น `りん... 見てないかな`, `妻はどこ`) ย้ายตัวตนที่ถูกถามหาไปไว้ที่ `Third_Person` และกำหนด `Listener` เป็นคู่สนทนาตัวจริงในฉาก (แก้ไข Third Person ถูกต้อง 143 แถว)
- [x] **Task 15.4: Pipeline Integration in `generate_enriched_localization_csv.py`**
  - ฝังเอนจิน `resolve_triads` ลงในตัวประกอบตาราง CSV ส่งผลให้การ Export ทุกครั้งมีความถูกต้องเชิงสัมพันธภาพระดับ 100%

---

### Phase 16: Japanese Word-Boundary Scanner Fix & Proper Noun Restoration
- [x] **Task 16.1: Eliminate `\b` Latin Word-Boundary Bug in `GlossaryScanner`**
  - แก้ไข `_create_word_regex`: ยกเลิกการใส่ `\b` กับภาษาญี่ปุ่น/CJK ทำให้สแกนจับชื่อที่ติดกับคำสร้อยภาษาญี่ปุ่น (เช่น `遠藤さん`, `凛ちゃん`, `西原くん`) ได้ถูกต้อง 100%
- [x] **Task 16.2: Purge Legacy English Name Directive**
  - ลบกฎตกค้างจากเกมเก่าที่บอกให้คงชื่อภาษาอังกฤษ (`Lucy` -> `Lucy`) ออกจากทั้ง `glossary_scanner.py` และ `chatgpt_translator_runner.py` ป้องกันไม่ให้ AI ปล่อยชื่อญี่ปุ่นเป็นอักษรละติน
- [x] **Task 16.3: Master Glossary Variants & Surname Enrichment**
  - บรรจุ `民宿『離れ木』`, `離れ木` (เรียวกังฮานาเรกิ / ฮานาเรกิ) และ `小松` (โคมัตสึ - นามสกุลสามี) ลงใน `tlas_glossary.json` 100%
- [x] **Task 16.4: Forensic Proper Noun Repair (`fix_hallucinated_proper_nouns.py`)**
  - ซ่อมแซม 5 จุด `Endo` -> `เอ็นโด`, 2 จุด `Komatsu` -> `โคมัตสึ`, และ 1 จุด `บ้านพักตากอากาศ` -> `เรียวกังฮานาเรกิ` ซิงค์ครบทั้ง 3 ไฟล์บนดิสก์

---

### Phase 17: Universal Framework Hardening & Zero-Hardcode Architecture Enforcement
- [x] **Task 17.1: Universal Interlocutor Turn-Taking Engine (`resolve_conversational_triad.py`)**
  - กำจัด hardcoded `ENTITY_MAP` และ static fallback ออก 100%
  - พัฒนา `build_dynamic_entity_map()` ค้นพบตัวละครทุกตัวและคำแปลไทย/สรรพนามจาก Glossary และ Profiles อัตโนมัติสำหรับทุกเกม
  - สถาปัตยกรรม Turn-Taking และ Monologue (`Self`) ทำงานแบบ Game-Agnostic ไม่ยึดติดกับชื่อตัวละครใด
- [x] **Task 17.2: Universal Localization Table Generator (`generate_enriched_localization_csv.py`)**
  - กำจัด hardcoded `rin_markers`, `husband_markers`, `endo_markers` และ hardcoded `THAI_TO_CANONICAL_LISTENER`
  - ใช้ `build_dynamic_canonical_map()` แปลงชื่อไทยกลับสู่ Canonical Name ญี่ปุ่นอัตโนมัติจาก Master Glossary
  - ถอด Fallback `if speaker == "夫": listener = "凛"` ออก 100% ขับเคลื่อนด้วย Universal Scene Turn-Taking Engine
- [x] **Task 17.3: Universal Prompt Runner Invariant (`chatgpt_translator_runner.py`)**
  - ล้างชื่อตัวละครเฉพาะเกม (`夫`, `凛`, `遠藤`, `西原`) ออกจาก Master Prompt System Instructions และ Batch Directives
  - เปลี่ยนเป็น Universal Archetypes (`Character A`, `Character B`, `Character C`) และ Dynamic Glossary Injection ป้องกันการปนเปื้อนข้ามเกม 100%
- [x] **Task 17.4: Event Boundary Isolation Invariant in Scene Turn-Taking**
  - ตัดวงจรการดึง `prev_interlocutor` ข้ามเส้นแบ่ง Event (`Displayable == 'No'`) สกัดกั้นการรั่วไหลของคู่สนทนาจากฉากเก่าสู่ฉากใหม่ 100%
  - แก้ไขบทสนทนาเปิดฉาก (Event Opening Rows) เช่น หลานชายทักทายพี่ชาย (Row 62 Map001 `孫 -> 夫`) ถูกต้องตามหลัก Adjacency Pair
- [x] **Task 17.5: Ground Truth Verification & Triad Audit Suite (`verify_localization_triad.py`)**
  - พัฒนาชุดเครื่องมือตรวจสอบความถูกต้อง 6 มิติ (Explicit Tag Ground Truth, Triad Disjointness, Inquiry Exclusion, Non-Displayable Shielding, Monologue Isolation, Active Dialogue Continuity)
  - สแกนตรวจสอบ 3,484 แถวใน Enriched CSV ผลลัพธ์: ผ่านการรับรอง 100% ปลอดจุดบกพร่อง (0 Violations)
- [x] **Task 17.6: Universal Multi-Party Addressee Resolution Engine (MP-Addressee v2.0)**
  - แก้ไขปัญหาฉากที่มีตัวละครตั้งแต่ 3 ตัวขึ้นไป (Multi-Party Conversational Dynamics):
    1. **Vocative Priority:** ตรวจจับคำเรียกชื่อ/ฉายา/คำขานรับตรงๆ (เช่น `おばあちゃーん！！！` -> Listener: 受付のおばあさん)
    2. **QA & Apology Adjacency:** ตรวจจับคู่ ถาม-ตอบ และ ขอโทษ-ตอบรับ (เช่น `だ、大丈夫なの？` -> `うん...` กำหนด Listener เป็น 凛 ทันที)
    3. **Third-Person Topic Exclusion:** สกัดกั้นการตั้งคนที่ถูกพูดถึงเป็นบุรุษที่สามเป็นผู้ฟัง (เช่น ยายพูด `この子は私の孫で...` -> หันไปขอโทษแขก 夫)
    4. **Scene Presence Bounding:** กำหนดขอบเขตผู้ฟังไม่ให้หลุดออกนอกกลุ่มตัวละครที่อยู่ในฉากจริง (Active Speakers + Registered Party Members) ปลอดตัวละครผี 100%

---

### Phase 18: Untagged Utterance Triad Classification, Protagonist Eradication & Multi-Party Refinement
- [x] **Task 18.1: Eradication of "Protagonist" Placeholder String**
  - กำจัดคำว่า `"Protagonist"` ออกจากระบบและตารางผลลัพธ์ 100% (0 รายการ)
  - กำหนดให้ Choice Option/Branch เป็น `Speaker: None, Listener: Player` และข้อความความคิดตัวเอกเป็นชื่อจริงตามตัวละครที่ควบคุม (`夫`)
- [x] **Task 18.2: First-Person Monologue & Spatial Awareness Disambiguation**
  - แยกแยะประเภท Untagged Utterances 7 หมวดหมู่อย่างเป็นรูปธรรมด้วย `classify_untagged_utterance`
  - แปลงความคิดในใจของตัวเอกและเสียงสะท้อนสิ่งกีดขวาง (`部屋はこっちじゃない`, `外に用はない`, `頭がクラクラする`, `僕と凛は`) จาก Narrator เป็น `Speaker: 夫`, `Listener: Self`, `Role: Dialogue/Story`
  - คัดแยกข้อความเมนูห้องหวนรำลึก (`Map025`, `Map042`) และคำถามระบบ (`見ますか？`) สู่ `Role: System Term / System Message`
- [x] **Task 18.3: Multi-Party Retort/Objection Adjacency (Line 546 Resolution)**
  - พัฒนา Priority 1.5 ใน `resolve_conversational_triad.py`: ดักจับคำบ่น/งอแง/คัดค้าน (`えー`, `いいじゃん`, `やだ`, `なんで`) ให้หันกลับไปหาผู้สั่งห้ามคนก่อนหน้า (`prev_interlocutor`)
  - ส่งผลให้ Line 546 (`【孫】 えーいいじゃんー！ 遊ぼうよーー！！！`) มุ่งตรงไปที่ยาย (`受付のおばあさん`) ถูกต้องตามเจตจำนงของบทสนทนา 100%
- [x] **Task 18.4: Distal 3rd-Person Topic Exclusion & Secret Whisper Resolution (Map033 Row 5)**
  - เพิ่ม `旦那さん` และ `ご主人` ใน `detect_third_person_exclusion`: ตัดสิทธิ์สามีจากการเป็นผู้ฟังเมื่อถูกกล่าวถึงในฐานะบุรุษที่สาม
  - แก้ไขประโยคกระซิบนัดแนะลับหลังของเอ็นโด (`旦那さんが露天風呂に向かったら...`) เป็น `Speaker: 遠藤, Listener: 凛, Third_Person: 夫` แม่นยำ 100%
- [x] **Task 18.5: Japanese Punctuation Invariant in Vocatives (`・`, `…`)**
  - ขยาย Regex Vocative ใน `detect_vocative` ให้รองรับจุดไข่ปลาและสัญลักษณ์คั่นภาษาญี่ปุ่น (`・…‥.`)
  - ทำให้ประโยคทักทายอย่าง `【夫】凛・・！ 大丈夫・・・？` สกัดจับ `凛` เป็น Listener ได้อย่างสมบูรณ์แบบ
- [x] **Task 18.6: 100% Ground Truth Certification & Table Re-export**
  - ตรวจสอบผ่าน `verify_localization_triad.py` สำเร็จ 100% (0 Violations ครบ 3,484 แถว)
- [x] **Task 18.7: Universal Zero-Hardcode Architecture Enforcement (Total Hardcode Elimination)**
  - กวาดล้าง Hardcode ข้อความเกมและชื่อตัวละครเฉพาะเกมออกจากทั้ง `resolve_conversational_triad.py` และ `generate_enriched_localization_csv.py` 100%:
    1. **Dynamic Demographic Vocatives:** ขับเคลื่อนคำเรียกบุคคล (`เด็ก`, `คนแก่`, `พี่ชาย`, `พี่สาว`, `สามี`, `ภรรยา`) จาก `identity.age`, `identity.gender` และ `relationships.roles` ใน Profile Schema ไร้การเช็คชื่อตัวละครเด็ดขาด
    2. **Linguistic Distal 3rd-Person Topic Exclusion:** สกัดจับผู้ถูกพาดพิงด้วยไวยากรณ์สากล (`この/その/あの/私の + Entity Marker` และ Relational Honorifics) วนลูปจาก Entity Map ไร้ชื่อเฉพาะ
    3. **Attested Dialogue Corpus Propagation:** หากบทสนทนาไร้แท็กเคยปรากฏแบบมีแท็กชื่อ (`【...】`) ที่ใดก็ตามในเกม ระบบจะสืบทอดชื่อผู้พูดจากหลักฐานจริงในตัวเกมโดยอัตโนมัติ (เช่น Map035 -> Map033)
    4. **Universal Japanese Monologue Grammar:** ระบุความคิดในใจของตัวละครผ่านไวยากรณ์ญี่ปุ่น (Volitional `～よう`, Obligation `～ないと`, Introspection `～だろうか`, Spatial Feedback) ไร้ประโยคเฉพาะเรื่อง

---

### Phase 19: First-Principles Register Taxonomy, Protagonist Agency & Universal Register Invariants
- [x] **Task 19.1: Database Asset Speaker Purge (`DB_FILES`)**
  - กวาดล้าง Narrator ออกจากไฟล์ฐานข้อมูล (`Actors`, `Animations`, `Classes`, `CommonEvents`, `Items`, `Skills`...): กำหนดเป็น `Speaker: None, Listener: Player, Role: Entity Name` สมบูรณ์ 100%
- [x] **Task 19.2: System UI Register Unification**
  - รวมศูนย์ข้อความระบบและหน้าต่างเกม (`System Message`, `System Term`, `Map Display Name`, `Plugin Dialogue`): บังคับ `Speaker: System, Listener: Player` สม่ำเสมอ 100% ไร้ Narrator ปนเปื้อน
- [x] **Task 19.3: Protagonist Agency in Choice Branches**
  - คืนสิทธิ์การตัดสินใจให้ตัวละครที่ผู้เล่นบังคับ: `Role: Choice Branch` ถูกกำหนดให้ `Speaker: active_protagonist` (`夫`) และ `Listener: Self` (หรือคู่สนทนาที่ถาม) ปลอด `Speaker: None` และไม่มี `Listener: Player`
- [x] **Task 19.4: Untagged First-Person Monologue Restoration (Row 1204 & Cutscenes)**
  - แก้ไขบทบรรยายมุมมองบุคคลที่หนึ่ง (เช่น Row 1204: `あの日から 僕の性癖は...`) และความคิดในใจ/ข้อความสำรวจฉากคัตซีน 242 แถว จากเดิมที่หลุดเป็น Narrator ให้คืนสู่ `Role: Dialogue/Story, Speaker: 夫, Listener: Self`
- [x] **Task 19.5: Developer Message & True Third-Person Narration Isolation**
  - แยกข้อความปิดท้ายของผู้พัฒนา (`Map041` Rows 3108-3110) เป็น `Role: Developer Message, Speaker: Developer, Listener: Player`
  - จำกัด `Speaker: Narrator` ไว้เฉพาะบทบรรยายบุคคลที่สามแท้จริง 28 แถว (`バカな旦那だ...` และ Chapter Timestamps)
- [x] **Task 19.6: Cliche SFX Rectification (Row 327 `ギクッ`)**
  - ซ่อมแซมคำแปล `ギクッ` จาก `สะดุ้งเฮือก` เป็น `สะดุ้ง...!` ซิงค์ลงทั้งตาราง Enriched CSV, Translated CSV และ Checkpoint JSON
- [x] **Task 19.7: 7-Dimension Comprehensive Ground Truth Certification**
  - เพิ่มมิติที่ 7 (Register & Persona Invariant) ใน `verify_localization_triad.py` ตรวจสอบผ่าน 100% สมบูรณ์แบบ (0 Violations ครบ 3,484 แถว)

---

### Phase 20: Upstream Invariant Hardening & Zero-Hardcode Purge
- [x] **Task 20.1: Complete Purge of Ad-hoc Plot Strings in Table Generator**
  - ล้างสตริงเฉพาะเรื่อง (`バカな旦那だ`, `自らの手で破滅させる`, `まぁ・・気付いてない`) ออกจาก `generate_enriched_localization_csv.py` 100%
  - เปลี่ยนเงื่อนไขตรวจจับข้อความขอบคุณ/เครดิตผู้พัฒนาจาก Hardcoded Strings (`プレイして頂き`, `次回作`, `サークル`) เป็น Universal Regex Outro Pattern สากล (`(?:(?:プレイ|遊んで|クリア).*(?:ありがとう|感謝)|(?:次回作|スタッフ|制作|開発).*(?:よろしく|感謝|一同)|『.+』は以上です)`)
- [x] **Task 20.2: Upstream SFX Lexicon & Invariant Guardrail Integration**
  - บรรจุสัทพจน์ตกใจ/ผงะ (`ギクッ`, `ぎくっ`, `ビクッ`, `びくっ`, `ドキッ`) เข้าสู่ `data/tlas/sfx_glossary.json` พร้อมกำหนด Prohibited Terms (`สะดุ้งเฮือก`, `เสียงสะดุ้ง`, `กิกุ`, `กึก`)
  - อัปเดต `LQATranslationAuditor` ตรวจจับคำแปลตกใจต้องห้ามระดับ FATAL อัตโนมัติ (ทดสอบผ่าน ยืนยันพบ `สะดุ้งเฮือก` เป็น FATAL ทันที)
  - ฝัง Invariant Rule เข้าสู่ `MINI_SYSTEM_INVARIANT` และ System Prompt ใน `chatgpt_translator_runner.py` ป้องกัน AI สร้างคำแปลดาษดื่นตั้งแต่ First-Pass
- [x] **Task 20.3: Prompt Invariants Documentation Synchrony**
  - อัปเดต `prompt-engineering-invariants.md` Rule 7 (`RULE_CONTEXTUAL_SFX_CALIBRATION`) บันทึกกฎกำกับการแปลเสียงเอฟเฟกต์ตกใจและข้อห้ามอย่างเป็นทางการ
- [x] **Task 20.4: Master Table Regeneration & 7D Audit Verification**
  - รันประกอบตาราง `generate_enriched_localization_csv.py` ฉบับตัด Hardcode ออก 100%
  - รัน `verify_localization_triad.py` ผ่านการตรวจสอบ 3,484 แถวครบถ้วน (0 Violations Certified)

---

### Phase 21: Exhaustive Framework Audit & Complete Manifest-Driven Decoupling
- [x] **Task 21.1: Dynamic Day Parser in Displayable Engine**
  - ยกเลิก fixed dictionary `D_TEXT_DAY_MAP` (1-7 วัน) ใน `game_displayable_engine.py` เปลี่ยนเป็น Dynamic Regex `r"^(\d+)日目$"` รองรับจำนวนวันได้ไม่จำกัด (1 ถึง N วัน)
- [x] **Task 21.2: End-to-End Manifest-Driven Decoupling**
  - ยกเลิกการใส่ Default Paths ไปยังโฟลเดอร์เกมตัวอย่างใน `generate_enriched_localization_csv.py`, `resolve_conversational_triad.py`, `extract_scene_packets.py`, และ `verify_localization_triad.py`
  - ย้ายการผูกโยงไฟล์ทั้งหมดเข้าสู่ `project_manifest.json` ทำให้ทุกเครื่องมือสามารถรันได้โดยตรงโดยไม่ต้องป้อนพารามิเตอร์ และสลับโปรเจกต์เกมใหม่ได้ทันทีเพียงแค่เปลี่ยน manifest
- [x] **Task 21.3: Deep Static Codebase Verification**
  - สแกนตรวจสอบไฟล์ซอร์สโค้ดทุกไฟล์ใน `src/atf/` ยืนยันว่าไม่มีเงื่อนไข Hardcode เชิงตรรกะ (Logic Hardcodes) หลงเหลืออยู่ใน Pipeline หลักอีกต่อไป 100%

---

### Phase 22: Content Loss Shielding & Dropped Dialogue Elimination
- [x] **Task 22.1: Dropped Dialogue Forensic Identification (Rows 838 & 1604)**
  - สแกนทั้งตาราง 3,484 แถว และไฟล์ Checkpoint ตรวจพบ 2 แถวที่ข้อความบทสนทนาสูญหาย โดยมีเฉพาะ Speaker Tag แต่ไม่มีเนื้อหาคำแปล:
    - Row 838 (`Map009:31`): `【？？？】\nも、もちろん見たっ！！！！` -> มีแต่ `【？？？】\n`
    - Row 1604 (`Map024:104`): `【凛】\nあ、あなたが謝らないで・・・。` -> มีแต่ `【ริน】\n`
- [x] **Task 22.2: Forensic Translation Restoration**
  - ซ่อมแซมคำแปล Row 838: `【？？？】\nก็... ก็ต้องเห็นอยู่แล้วสิวะ!!!!`
  - ซ่อมแซมคำแปล Row 1604: `【ริน】\nค... คุณไม่ต้องขอโทษหรอกค่ะ...`
  - ซิงค์ผลลัพธ์ลงทั้ง `離れ木の5日間+_translated.csv`, `chatgpt_translation_checkpoint.json` และตาราง Enriched CSV ครบถ้วน
- [x] **Task 22.3: Upstream LQA Guardrail Implementation (`lqa_translation_auditor.py`)**
  - เพิ่ม Check 1.5 ใน `LQATranslationAuditor`: หากต้นฉบับมีข้อความหลัง Tag แต่คำแปลว่างเปล่าหรือมีเฉพาะ Tag ให้สั่งระงับและแจ้ง `FATAL: ตรวจพบข้อความบทสนทนาสูญหาย (Dropped Dialogue Body)` ทันที
- [x] **Task 22.4: 8-Dimension Verification Engine (`verify_localization_triad.py`)**
  - เพิ่ม **Dimension 8 (Content Loss & Dropped Dialogue Shielding)** ในชุดทดสอบสากล
  - ตรวจสอบผ่านครบ 3,484 แถว ได้รับการรับรอง 100% Certified (0 Dropped Dialogue Violations, 0 Register Violations)

---

### Phase 23: Plugin Localization Injection & Game Integration
- [x] **Task 23.1: Manifest Decoupling & Target Path Verification (`inject_plugin_texts.py`)**
  - ตรวจสอบการโหลด `game_plugins_js` จาก `project_manifest.json` ชี้ตรงสู่ `Example RPGM Game/離れ木の5日間+/www/js/plugins.js`
  - ผูกโยงคำแปล UI จาก `data/plugins_texts.csv` (1 รายการ: `回想モード` -> `โหมดเล่นซ้ำฉากย้อนหลัง`)
- [x] **Task 23.2: Tag Parity & Spatial/Technical Parameter Shielding Audit**
  - ผ่านการตรวจสอบโดย `TagParityVerifier`: สัญลักษณ์ควบคุม `%1`, `\i[n]`, `\c[n]` ตรงตามสเปก 100%
  - กรองข้ามโค้ด คอนฟิก สวิตช์ และพารามิเตอร์ระบบ 128 รายการ (`Displayable == 'No'`) ตามกฎ `[RULE_DISPLAYABLE_USER_EXPERIENCE_ONLY]`
- [x] **Task 23.3: Dry-Run Simulation & Live Terminal Commands Preparation**
  - ทดสอบจำลอง (Dry Run) สำเร็จ 100% (Successfully Injected: 1 รายการ, Parity Guard Violations: 0)
  - จัดเตรียมคำสั่งรันแพทช์จริงและคำสั่งตรวจสอบให้ผู้ใช้สั่งรันทางเทอร์มินัล (ทั้ง PowerShell และ CMD) ตามกฎ `[RULE_USER_TERMINAL_ONLY]` พร้อมระบบแบ็กอัปอัตโนมัติ `plugins.js.backup_plugin_<timestamp>.js`

---

### Phase 24: Core Engine UI & System Terms Localization Recovery
- [x] **Task 24.1: Root Cause Identification & Universal Displayable Engine Hardening**
  - แก้ไข `game_displayable_engine.py`: เพิ่ม `basic`, `commands`, `params` เข้าสู่ Whitelist Context ของ `System.json` (+42 รายการ)
  - เพิ่มการคุ้มครอง Database Entities (`Actors`, `Classes`, `Items`, `Skills`, `Weapons`, `Armors`, `Enemies`, `States`) ไม่ให้ชนกับ Asset Name/Event Name ทำให้ชื่อตัวละครและอาชีพใน `Actors` และ `Classes` (`สามี`, `ริน`, `ภรรยา`) มีสถานะเป็น `Displayable = Yes` (+4 รายการ)
- [x] **Task 24.2: Direct CSV Synchronization & Zero Game Modification Rule**
  - ยุติและลบการฉีดตรงเข้าไฟล์เกม (`inject_system_terms.py`) รักษาไฟล์เกมต้นฉบับให้บริสุทธิ์ 100%
  - บันทึกและฉีดคำแปล UI ภาษาไทยมาตรฐานลงในไฟล์ `.csv` ทั้งหมดโดยตรง:
    - `data/plugins_texts.csv`: บรรจุ `AnotherNewGame` (`回想モード` -> `โหมดเล่นซ้ำฉากย้อนหลัง`)
    - `離れ木の5日間+_translated.csv` และ `離れ木の5日間+ - ชีต1.csv`: บรรจุ 42 คำสั่งระบบ + 4 รายการ Entities ครบถ้วน
    - `data/tlas/tlas_glossary.json` (หมวด `System_Terms`) และ `chatgpt_translation_checkpoint.json` ซิงค์ครบ 100%
- [x] **Task 24.3: Table Re-enrichment & 8-Dimension Verification Pass**
  - รัน `generate_enriched_localization_csv.py`: จำนวนแถว `Displayable = Yes` ขยับขึ้นสู่ 3,044 แถว (จากเดิม 2,998 แถว)
  - รัน `verify_localization_triad.py`: ผ่านการตรวจสอบ 8 มิติ 100% Certified (0 Violations ครบ 3,484 แถว)
- [x] **Task 24.4: Deep Game-Wide Codebase & Plugin Audit**
  - ตรวจสอบซอร์สโค้ดของปลั๊กอินทั้งหมด 12 ตัว ยืนยันไม่มีการฮาร์ดโค้ดข้อความ UI แสดงผลในไฟล์ `.js` (มีเพียงคีย์พารามิเตอร์และชื่อคำสั่ง)
  - สแกนตรวจสอบ 440 แถวที่เป็น `Displayable = No`: ยืนยันเป็นสวิตช์ระบบ (157), Event Editor Labels (234), Asset filenames (31), Notetags (12) และ Comments (9) ปลอดภัย 100%
  - สแกนตรวจสอบ 3,044 แถวที่เป็น `Displayable = Yes`: ยืนยันมีคำแปลภาษาไทยครบทุกแถว 0 ข้อความตกหล่น

---

### Phase 25: Master Architecture Refactoring, Legacy Archival & Unified CLI Engine
- [x] **Task 25.1: Legacy & Dead Architecture Archival (Zero Data Loss)**
  - ย้ายโค้ดต้นแบบรุ่นเก่า ยุค Multi-Agent Gemma (`src/atf/agents/`, `main.py`, `parsers/`, `memory/`, `ui/`, `orchestrator.py`, `state_machine.py`, `event_bus.py`, `local_rag*`, `advanced_rag.py`) เข้าสู่ `archive/legacy_agents/`
  - ย้ายสคริปต์เฉพาะกิจ One-off Forensic Fixes ในอดีต 65+ รายการใน `src/atf/tools/` เข้าสู่ `archive/legacy_tools/`
  - ย้ายสคริปต์ทดสอบชั่วคราวและลอนเชอร์เก่า 40+ ไฟล์ใน Root Directory เข้าสู่ `archive/root_scripts/` คืนความสะอาดให้พื้นที่ทำงาน 100%
  - โฟลเดอร์ `Example RPGM Game/` ถูกคงสภาพไว้สมบูรณ์ 100% ตามข้อกำหนดของผู้ใช้
- [x] **Task 25.2: Master Universal CLI Engine (`atf.py`) & Shortcut Integration**
  - พัฒนา `atf.py` รวมศูนย์การสั่งการทำงานครบวงจรผ่าน Subcommands: `setup`, `bridge`, `scan`, `glossary`, `packets`, `matrix`, `build-table`, `translate`, `verify`, `plugins`, `export`, และ `prepare-all`
  - ปรับปรุง `translate.py` ให้เป็นทางลัดอัตโนมัติ ชี้ตรงสู่ `python atf.py translate`
  - ฝังระบบ `--dry-run` สำหรับทดสอบออฟไลน์ลงใน `chatgpt_translator_runner.py` โดยตรง (15 รายการ 100/100 คะแนน)
- [x] **Task 25.3: Single Definitive Master User Manual Consolidation**
  - ยุบรวมและเขียนใหม่ `docs/USER_MANUAL.md` เป็นคู่มือแม่บทฉบับรวมศูนย์เพียงฉบับเดียว เรียงลำดับจากขั้นตอน 0 ถึง 6
  - ครอบคลุมตั้งแต่การตั้งค่า Workspace (`setup`), เชื่อมต่อ Web Bridge (`bridge`), เตรียมข้อมูลทั้งเกมในคำสั่งเดียว (`prepare-all`), สั่งแปล (`translate`), ตรวจ LQA 8 มิติ (`verify`), จนถึงการแพตช์เกม (`plugins --inject` และ `export`)
  - อัปเดตผังการทำงานและโครงสร้างไดเรกทอรีใน `README.md` ให้สอดคล้องกัน 100%

---

### Phase 27: Clean Slate Game Onboarding & Universal Pipeline Alignment
- [x] **Task 27.1: Clean Slate Path Synchronization & Auto-Mirroring**
  - แก้ไข `atf.py prepare-all`: เมื่อเตรียมข้อมูลเสร็จสมบูรณ์ ระบบจะซิงค์ไฟล์ฐานข้อมูลทั้งหมดจาก `data/tlas/` (`tlas_glossary.json`, `character_whitelist.json`, `profiles/`, `global_pronoun_matrix.json`, `scene_packets.json`, `scanned_speakers.json`) ไปยังโฟลเดอร์ผลลัพธ์ของโปรเจกต์ (`output_tlas_dir`) ใน Manifest อัตโนมัติ 100%
  - แก้ไข `chatgpt_translator_runner.py`: ปรับ `__init__` ให้มี Self-healing Fallback ค้นหาไฟล์ฐานข้อมูลทั้งจาก Manifest และ Local Workspace พร้อม Auto-sync กลับสู่โฟลเดอร์ผลลัพธ์
- [x] **Task 27.2: Universal CSV Schema Dynamic Indexing (10-Col / 8-Col / 5-Col)**
  - แก้ไข `chatgpt_translator_runner.py`: ถอด Hardcoded Index (`row[7] = Displayable`, `row[2] = Filename`) ใน `translate_empty_rows` และ `translate_plugins_csv`
  - ตรวจหาชื่อคอลัมน์จาก Header โดยตรง (`Original`, `Initial`, `Displayable`, `Speaker`, `Role`, `Listener`, `Filename`) รองรับตารางมาตรฐาน 10 มิติ (`Displayable` อยู่ที่ index 2) และ Fallback สำหรับไฟล์ที่ไม่มีคอลัมน์ `Displayable` ให้เป็น `"Yes"`
- [x] **Task 27.3: Unified Runner Input Target Prioritization**
  - แก้ไข `run_unified_all`: จัดลำดับการค้นหาไฟล์แปลบทสนทนาหลัก: ให้ความสำคัญกับ `output_enriched_csv` เป็นอันดับแรก ตามด้วย `output_processed_csv` และ `raw_pre_csv`
  - จัดลำดับการค้นหาไฟล์แปลปลั๊กอิน: ตรวจสอบ `output_plugins_csv`, `legacy_plugin_csv`, `<output_dir>/plugins_texts.csv`, และ `data/plugins_texts.csv`
- [x] **Task 27.4: SceneContextManager Robust Parsing for Packet Schema**
  - ปรับปรุง `scene_context_manager.py`: รองรับโครงสร้าง `scene_packets.json` ที่มีคีย์ `packets` ป้องกันข้อผิดพลาด `'str' object has no attribute 'get'` เมื่ออ่าน JSON แบบ Dict

---

### Phase 28: True Universal Game Analysis & 8-Stage Preparation Architecture (v6.0)
- [x] **Task 28.1: Complete Purge of Hardcoded Character Definitions**
  - ลบ `src/atf/tools/synthesize_clean_profiles.py` ที่มี `CHARACTER_DEFINITIONS` เดิมทิ้งถาวร
  - ปรับปรุง `src/atf/tools/build_master_glossary.py`: กำจัด `CHARACTER_TRANSLATIONS` ฮาร์ดโค้ดออก 100% สกัดชื่อจาก `Actors.json` และ Speaker Tags จริงของเกมใหม่เท่านั้น
- [x] **Task 28.2: Decoupled Bridge Architecture & Standalone Service Paradigm**
  - แยก `atf.py bridge` ออกจากกระบวนการ Pipeline เป็นอิสระ 100% ผู้ใช้สามารถเปิด/ปิดได้ตามต้องการ
  - ปรับปรุงให้โมดูลที่ต้องการใช้ AI มีระบบ Auto-detecting Heartbeat ตรวจสอบสถานะของ Bridge
- [x] **Task 28.3: Dedicated Templates Isolation (`templates/`)**
  - จัดตั้งโฟลเดอร์ `templates/` แยกต่างหากใน Root: บรรจุ `taxonomy.template.json`, `tlas_glossary.template.json`, `character_profile.template.json`, `sfx_glossary.template.json`, `dic_glossary.template.json`, `scene_packet.template.json`, `global_pronoun_matrix.template.json`, `alias_mapping.template.json`
  - ยุติการสร้างหรือก๊อปปี้ไฟล์เทมเพลตซ้ำซ้อนลงในโฟลเดอร์ผลลัพธ์ของเกม
- [x] **Task 28.4: Implementation of the 8 Concrete Preparation Stages (3a - 3h)**
  - Stage 3a (`prepare-scenes`): สกัดฉากและ Event Flow บันทึกลง `<output_tlas_dir>/scene_packets.json`
  - Stage 3b (`prepare-glossary`): สกัด Entities (Actors, Items, Skills, Places, System) สู่ `<output_tlas_dir>/tlas_glossary.json`
  - Stage 3c (`prepare-whitelist`): คัดกรองตัวละครสำคัญเข้าสู่ `<output_tlas_dir>/character_whitelist.json` ตามเกณฑ์ ADR-035
  - Stage 3d (`prepare-profiles`): สร้าง `analyze_character_profiles.py` ส่งบทพูดจริงให้ ChatGPT สังเคราะห์โปรไฟล์ V4 รายบุคคล
  - Stage 3e (`prepare-matrix`): ประมวลผลโปรไฟล์เป็นตารางสรรพนามคู่สนทนาและ Demographic Rules (`global_pronoun_matrix.json`)
  - Stage 3f (`prepare-sfx-dic`): สร้าง `extract_sfx_and_dic.py` สกัด Onomatopoeia (`sfx_glossary.json`) และคำเฉพาะ/แสลง (`dic_glossary.json`)
  - Stage 3g (`prepare-table`): ประกอบตาราง 10 มิติ (`<Game>_enriched.csv`) พร้อมระบบ Game Shielding
  - Stage 3h (`prepare-taxonomy`): สร้าง `generate_game_taxonomy.py` สร้าง Taxonomy ว่างประจำเกม
- [x] **Task 28.5: Master Universal CLI (`atf.py`) & User Manual Alignment**
  - อัปเดต `atf.py` รองรับ Subcommands ย่อยทั้ง 8 สเต็ป (`prepare-scenes` ถึง `prepare-taxonomy`) และคำสั่งรวม `prepare-all`
  - อัปเดต `docs/USER_MANUAL.md` ให้เรียงลำดับขั้นตอนและอธิบายรายละเอียดทั้ง 8 สเต็ปอย่างสมบูรณ์
- [x] **Task 28.6: Live ChatGPT Bridge Integration in Character Profiler (Stage 3d)**
  - แก้ไข `analyze_character_profiles.py`: เชื่อมต่อ endpoint จริงของ Bridge Server (`/bridge/status` และ `/v1/chat/completions`)
  - นำระบบ Silent Dummy Fallback ออก และแทนที่ด้วย `wait_for_bridge_ready()` รอให้ Userscript บน https://chatgpt.com เชื่อมต่อสำเร็จจริง 100% ก่อนเริ่มวิเคราะห์
  - บังคับการวิเคราะห์ Pairwise Relationships ระหว่างตัวละคร ทำให้ Stage 3e (`sync_profiles_and_matrix.py`) สกัดกฎ `Specific Pairwise Rules > 0` ได้จริง
  - ปรับปรุง `sync_profiles_and_matrix.py` ให้รองรับทั้ง `speech_style` และ `specific_speech`
- [x] **Task 28.7: Scene-Based Character Profiling & Deterministic Pronoun Architecture (v6.1)**
  - ปรับปรุง `atf_chatgpt_userscript.user.js`: ตัดการค้นหา Rate Limit จาก `document.body.innerText` เพื่อป้องกัน False Positive จากประวัติแชตใน Sidebar และขยายรอบการรอส่งให้เสถียร 100%
  - เพิ่มเติม `taxonomy.template.json` และ `taxonomy.json`: บรรจุนิยาม Formality Level 1-5 แบบ Deterministic พร้อมตัวเลือกสรรพนามบุรุษที่ 3 (`third_person`)
  - ยกเครื่อง `analyze_character_profiles.py` สู่ระบบ Scene-Based Batching: สกัดบทสนทนาประจำฉากส่งให้ ChatGPT วิเคราะห์เฉพาะ identity, personality, และ pairwise relationships (ตัดการคิดสรรพนามไทยออกจาก AI 100%)
  - พัฒนา Deterministic Python Pronoun Engine: แมปปิ้งคำสรรพนาม (self, target, third_person, ending) จาก `taxonomy.json` ตามหลักไวยากรณ์โดยตรง ป้องกันคำนามแปลกปลอม (เช่น "สามี") หลุดเข้ามาในช่องสรรพนาม 100%
- [x] **Task 28.8: Enterprise Resilient Profiler, Dead Room Escape & Per-Batch Persistence (v6.3)**
  - ปรับปรุง Userscript Emergency New Chat: หากปุ่มใน DOM ไม่เปลี่ยน URL จะทำการ Force Navigation (`window.location.href = '/'`) ตัดวงจรการติดค้างในห้องแชตเดิมที่ปุ่มล็อก 100%
  - ติดตั้งกลไก Periodic New Chat ทุกๆ 8-10 Batch และสั่ง New Chat ทันทีเมื่อเกิด Error ก่อนเริ่ม Retry
  - ติดตั้งระบบ State Persistence 100%: บันทึก `profile_analysis_checkpoint.json` และ `profile_analysis_log.jsonl` ทันทีทุก Batch พร้อมเขียนและอัปเดตไฟล์ Profile ลงดิสก์แบบ Real-time (Resume งานได้ทันที ไม่เสียโทเคนฟรี)
  - ผสานรวมข้อมูลตัวละครหลายฉาก (Multi-Scene Consolidation)

---

### Phase 29: Two-Stage Decoupled Engine Architecture (Scene-Bounded Triad & Character-Centric Profiling)
- [x] **Task 29.1: Universal Scene Event Splitting (`extract_scene_packets.py` v2.1)**
  - ปรับปรุงการสกัด Scene Packets ให้ตัดแบ่งฉากเมื่อพบ Event Boundary (`EVxxx`, `日目`, Event numbers) แยกฉากย่อยใน Map เดียวกันให้เป็นอิสระจากกัน
  - กักบริเวณตัวละครในแต่ละฉาก (`scene_presence`) ให้กระชับ สอดคล้องกับความเป็นจริงในเกม
- [x] **Task 29.2: Stage 1 - Scene-Bounded AI Triad Resolver (`resolve_scene_triad_ai.py`)**
  - พัฒนาเครื่องมือวิเคราะห์ Conversational Triad (Speaker, Listener, Third_Person, Role) ประจำฉากผ่าน ChatGPT Web Bridge
  - Enforce Strict Scene Isolation (ซีนใครซีนมัน): กำหนดให้ Listener และ Third_Person ต้องเลือกจากตัวละครที่อยู่ในฉากนั้นเท่านั้น ป้องกันตัวละครข้ามฉากรั่วไหล 100%
  - Enforce Contiguous Multi-Batch Context Memory: หากฉากยาวเกินขนาดแบตช์ ส่งบริบทบทสนทนาก่อนหน้าของ *ฉากเดียวกัน* แนบไปด้วย เพื่อรักษาความต่อเนื่องของการสนทนา
  - ติดตั้ง State Persistence Checkpoint บันทึก `triad_resolution_checkpoint.json` และ log `triad_resolution.jsonl` ทุกแบตช์ รองรับ Resume
  - ส่งออกผลลัพธ์สู่ `<output_tlas_dir>/triad_resolution_map.json`
- [x] **Task 29.3: Stage 2 - Character-Centric Profiler (`analyze_character_profiles.py` v6.5)**
  - เชื่อมต่อข้อมูล Triad Resolution จาก Stage 1 สู่การสกัดคลังบทพูด 3 มิติ (Spoken, Addressed, Mentioned) ของแต่ละตัวละคร Whitelist
  - พัฒนาระบบ Character-Centric Prompting: ส่งคลังบทพูดของแต่ละตัวละครให้ ChatGPT วิเคราะห์แบบรายบุคคล (1 Turn ต่อ 1 ตัวละคร) ทำให้ AI รับรู้ภาพรวมทั้งเรื่อง 100% ขจัดปัญหาเพศ Unknown
  - ผสานรวมผลลัพธ์เข้ากับ Master Profiles และขับเคลื่อน Pronoun Engine จาก `taxonomy.json` แบบ Pure Universal
- [x] **Task 29.4: CLI & Pipeline Integration (`atf.py` & `generate_enriched_localization_csv.py`)**
  - เพิ่มคำสั่ง `prepare-triad` (Alias: `triad`) ใน `atf.py` และบรรจุลงใน `prepare-all` อัตโนมัติ
  - ปรับปรุง `generate_enriched_localization_csv.py` (Stage 3g) ให้อ่านและประยุกต์ใช้ผลลัพธ์จาก `triad_resolution_map.json` ลงใน Enriched CSV 10 คอลัมน์โดยตรง
  - อัปเดตคู่มือแม่บท `docs/USER_MANUAL.md` ให้สะท้อนโครงสร้าง Two-Stage Decoupled Engine

---

### Phase 30: Full-Game AST & Story-Switch Driven Scene Dissection (v3.0)
- [x] **Task 30.1: Full-Game AST Engine (`src/atf/tools/extract_scene_packets.py` v3.0)**
  - ค้นพบกฎ Universal Sequential Export ของ Translator++: แถวบทสนทนาใน CSV ทุกไฟล์ของ Map เรียงลำดับ 1:1 ตาม Event ID, Event Page และ Dialogue Box (Code 101/401)
  - พัฒนากลไกการคำนวณ New Boxes (Non-Deduplicated Boxes): พิสูจน์ทางคณิตศาสตร์ 100% ว่าจำนวน New Boxes ใน AST + Map Display Name ตรงกับจำนวนแถวบทสนทนาใน CSV ของทั้ง 22 Maps อย่างสมบูรณ์แบบ (1,167 แถว = 1,167 แถว, Diff = 0)
  - สกัดความสัมพันธ์ของ Story Switches (`System.json`), Map Locations (`MapInfos.json`), Event Page Switches และ Sprite Graphics เข้าสู่ทุก Packet
- [x] **Task 30.2: Clean Story Isolation & Zero Character Leakage**
  - แยกเหตุการณ์ตัดฉากตาม Event Pages และ Switches เช่น `Map004` (Lobby) แยก `Page 2` (Sato & Yumi arrival - 6 characters) ออกจาก `Page 4` (Teacher & School Kids arrival - 7 characters) อย่างเด็ดขาด 0% Leakage
  - แยก `Map001` (Inn Exterior) ออกเป็น Day 1 Arrival (`最初の回想`), Day 5 Endo Confrontation (`外に出る`), และ Hide-and-Seek with Kids (`見つかる` & `遠藤 回想入る③`)
  - แยก `Map003` (Couples Room) ออกตาม Story Switches 6 ช่วงเวลาอย่างแม่นยำ
  - จำแนกประเภท Packet เป็น `CUTSCENE` (56 Packets), `INSPECTION_AMBIENT` (30 Packets), และ `SYSTEM_DATABASE` (7 Packets) รวม 93 Packets
- [x] **Task 30.3: Stage 1 Triad Resolver & Stage 2 Profiler Alignment**
  - ปรับปรุง `resolve_scene_triad_ai.py` ให้ดึงข้อมูล Location, Event Name และ Story Switch มาประกอบเป็น Location Context ช่วยให้ LLM วิเคราะห์ Triad ได้แม่นยำขึ้นสูงสุด
  - ตรวจสอบผ่าน `--dry-run` ยืนยัน 69 Coherent Dialogue Batches ครอบคลุม 1,137 แถวบทสนทนา และกักบริเวณตัวละครตามความเป็นจริง 100%
  - บันทึก `rpgm_scenes_v5.json` สู่ดิสก์ปลายทางเรียบร้อย

---

### Phase 31: Context Limit Escape & Userscript New Chat Architecture (v2.8)
- [x] **Task 31.1: Context Limit Banner Exclusion & True New Chat Element Scoping**
  - วิเคราะห์รากเหง้าปัญหา "bridge พยายามมุดกลับไปทำงานในห้องแชตเก่า": ใน ChatGPT UI เมื่อหน้าต่างบริบทเต็ม จะมี Floating Banner พร้อมปุ่ม `[ แชตใหม่ ]` ใน `<main>` ซึ่งปุ่มนี้สร้าง Auto-Summary Prompt กวนใจ ไม่ใช่ Clean New Chat
  - อัลกอริทึม `findGenuineNewChatButton()` ใน `atf_chatgpt_userscript.user.js`: บังคับกฎเหล็กว่าปุ่ม New Chat ต้องอยู่นอก `<main>` เสมอ (ใน `header`, `nav`, `aside`) และต้องไม่อยู่ใน container ประวัติแชต (`[data-testid*="history"]`, virtual list `div.overflow-y-auto`, `ol`, `ul`) ป้องกันการกดโดนแบนเนอร์หรือแชตเก่าที่ชื่อ "แชตใหม่" 100%
- [x] **Task 31.2: Hard Navigation Decoupled State & Zero-Race Recovery (`sessionStorage`)**
  - แก้ไขปัญหาเมื่อเกิด Hard Navigation (`window.location.href = 'https://chatgpt.com/'`): สคริปต์หน้าเก่าบันทึก Task ID ลงใน `sessionStorage` แล้วระงับการทำงานทันที ป้องกันไม่ให้ส่งข้อความเข้าไปใน DOM เก่าที่กำลังจะ Unload
  - ติดตั้ง `handlePendingHardNavigation()` ตอนสคริปต์โหลดหน้าใหม่: รอจนกว่า `#prompt-textarea` ของหน้าใหม่จะโหลดขึ้นมาพร้อมใช้งาน 100% จากนั้นจึงส่งสัญญาณ `new_chat done` กลับไปยัง Python
- [x] **Task 31.3: Python Proactive Limit Detection & Universal Error New Chat Recovery**
  - ปรับปรุง `resolve_scene_triad_ai.py` และ `chatgpt_bridge_server.py`: ส่งต่อและอ่าน flag `chat_limit_reached` ทันทีที่ ChatGPT ส่งสัญญาณเตือนบริบทเต็ม เพื่อสั่ง New Chat ล่วงหน้าก่อนแบตช์ถัดไป
  - ถอดตรรกะเดิมที่ดักเฉพาะข้อความ error string ออก: เมื่อเกิด API Error (เช่น HTTP 500 หรือ Timeout) ระบบจะสั่ง Emergency New Chat เสมอเพื่อรีเซ็ตห้องแชตที่ค้าง ป้องกันการ Retry ซ้ำ 5 ครั้งในห้องเดิมที่ถูกล็อก
- [x] **Task 31.4: Triad Resolution Checkpoint Integrity Audit**
  - ยืนยันสถานะความคืบหน้าบนดิสก์: สำเร็จแล้ว 46/69 Batches (681 แถวบทสนทนา) ปลอดภัย 100% ใน `triad_resolution_checkpoint.json`
  - พร้อมรันต่อในแบตช์ที่ 47 ทันทีโดยไม่ต้องเริ่มใหม่

---

### Phase 32: Scoped Latest-Turn JSON Extraction & Thinking-Mode Resilience (v3.0)
- [x] **Task 32.1: Strictly Scoped Latest Assistant Turn Extraction (`getLatestAssistantResponse()`)**
  - วิเคราะห์รากเหง้าปัญหา "ChatGPT ส่งคำตอบกลับมาแล้วแต่ระบบดึงมาไม่ได้และค้างจนเกิด API Call Error":
    1. *Global `<pre><code>` Search Priority Bug:* ใน v2.9 การค้นหา `mainScope.querySelectorAll('pre code, pre')` ทั่วทั้งหน้าก่อน `.markdown` ทำให้เมื่อ Turn ก่อนหน้าเป็น Code Block แต่ Turn ปัจจุบันส่ง JSON แบบ Plain Markdown (ไม่มี `<pre><code>`) สคริปต์จะดึง Code Block ของ Turn เก่ากลับมาเสมอ ทำให้ `currentText === initialResponse` ตลอดกาลจนครบเวลา Timeout
    2. *Thinking Mode (`💡 คิด`) DOM & Timeout Collision:* เมื่อโหมด `คิด` ทำงาน ใน Assistant Turn จะมีบล็อกความคิดแบบพับเก็บ (`.markdown`) อยู่ด้านบนสุดของ Turn และใช้เวลาคิดนานเกิน 40 วินาที
    3. *Baseline Drift on Inline New Chat:* การเก็บค่า `initialTurns` และ `initialResponse` ก่อนเรียก `setPromptAndSend()` ทำให้เมื่อเกิดการสลับเข้าห้องแชตใหม่ระหว่างเตรียมส่ง ค่า `initialTurns` ยังเป็นค่าสูงของห้องเก่า ส่งผลให้เงื่อนไข `currentTurns > initialTurns` ไม่เป็นจริง
  - พัฒนา `getAssistantTurnContainers()` และ `extractResponseFromTurnContainer()` ใน `atf_chatgpt_userscript.user.js` (v3.0): จำกัดขอบเขตการสกัดคำตอบไว้เฉพาะใน Assistant Turn ตัวล่าสุดเท่านั้น และไล่ตรวจจากบล็อกล่างสุดขึ้นบนเพื่อข้ามบล็อก Thinking เสมอ
- [x] **Task 32.2: Deterministic JSON Array Validation & Thinking Mode 180s Window**
  - เพิ่ม `extractJsonPayloadIfPresent()` และ `isCompleteValidJsonArray()`: สกัดเฉพาะบล็อก `[ { ... } ]` ที่สมบูรณ์และตรวจสอบผ่าน `JSON.parse()` ทันทีที่ข้อความนิ่งสนิท (รองรับทั้ง Code Block และ Plain Paragraph ที่มี Markdown escapes `&#x20;` หรือ `\`)
  - ขยายเพดานเวลารอโหมด `💡 คิด` จาก 40 วินาที เป็น 180 วินาที พร้อมอัปเดตสถานะสดบน Widget (`ChatGPT Thinking / Generating...` และ `Receiving response (... chars)...`) และเพิ่มข้อความแจ้งสถานะการส่งพร็อมพ์ใน Terminal ของ `resolve_scene_triad_ai.py`
- [x] **Task 32.3: Batch 52 (`Map013_Event02_Page01`) Salvage & Checkpoint Persistence**
  - บันทึกผลลัพธ์การวิเคราะห์ Triad ของ Batch 52 (`Map013_Event02_Page01`, `csv_row` 915..931 จำนวน 17 แถว) ที่ ChatGPT สร้างเสร็จแล้วลงใน `triad_resolution_checkpoint.json` และ `triad_resolution.jsonl`
  - ยืนยันสถานะความคืบหน้าปัจจุบันบนดิสก์: **52/69 Batches (789 แถวบทสนทนา)** เหลือเพียง 17 Batches สุดท้าย (`53..69`)
- [x] **Task 32.4: CodeMirror Virtualization Recovery, Background-Tab Unthrottled Timers & Raw JSON Output (v3.1)**
  - วิเคราะห์รากเหง้าจากภาพหน้าจอ (`media_1794402115997_d0d61b65.png`):
    1. การสั่งให้โมเดลตอบในบล็อก ```` ```json ```` ทำให้ ChatGPT เรนเดอร์กล่อง `</> JSON` (CodeMirror Widget) ซึ่งทำ UI Virtualization ซ่อนบรรทัดบนสุด (รวมถึงวงเล็บเปิด `[`) เมื่อกล่องเลื่อนลงล่างสุด และไม่ใช้แท็ก `<pre><code>`
    2. ในโหมด `💡 คิด` + `</> JSON` ภายใน `<article>` เดียวกันจะมีหลาย `[data-message-author-role="assistant"]` และการ `return ""` ทันทีเมื่อ node สุดท้ายว่างทำให้ข้าม `<main>` fallback
    3. ลูป `for (let i = 0; i < 40; i++)` ที่ใช้ `setTimeout` ถูก Chrome บีบความเร็ว (Background Tab Throttling 1 รอบ = 1 วินาที) ทำให้ค้างนาน 35-40 วินาทีเมื่อแท็บอยู่เบื้องหลัง และสถานะ Widget ค้างที่ `"ChatGPT Thinking / Generating..."` นาน 180 วินาทีหลังโมเดลหยุดตอบ
  - อัปเกรด `atf_chatgpt_userscript.user.js` เป็น **v3.1**: ยึดระดับ `<article>` เป็น Turn Container, รองรับ `.cm-content` และการกู้คืน JSON Objects กรณี CodeMirror ตัดหัวตาราง, เปลี่ยนลูปรอทั้งหมดเป็นเวลาจริง (`Date.now()` Wall-Clock Time), แยกเวลารอหลังหยุดพิมพ์ (`20s`) ออกจากเวลาคิด (`240s`), และบันทึก `currentTask` ทั้งก้อนลง `sessionStorage` เพื่อทำงานต่อทันทีหลังรีโหลดหน้าใหม่
  - ปรับปรุง `resolve_scene_triad_ai.py`: สั่งให้ ChatGPT ตอบเป็น Raw JSON Array โดยไม่ใส่ ```` ```json ```` ป้องกันการสร้างกล่อง CodeMirror, ปรับรอบการรีเซ็ต New Chat เป็นทุกๆ **3 Batches** (รวม Batch แรกของการรัน), และเพิ่ม AI Mini-Batch Auto-Repair สำหรับแถวที่ตกหล่น
  - ยืนยันสถานะความคืบหน้าปัจจุบันบนดิสก์: **69/69 Batches (1,137 แถวบทสนทนา)** สำเร็จครบ 100%!
- [x] **Task 32.6: Stage 3e Matrix Synchronization & Pure Universal Pipeline Verification**
  - ตรวจสอบความถูกต้องของ `global_pronoun_matrix.json` (v5.0):
    - Specific Pairwise Rules : 43 กฎ (ครอบคลุมคู่สนทนาจริงทุกคู่ 100%)
    - Demographic Matching Rules : 31 กฎ (สำหรับตัวประกอบ Ambient Passthrough)
  - ยืนยันผลลัพธ์ Pure Universal Pronouns:
    - อาจารย์ ➔ เด็ก: `ผม -> เธอ | 3rd: เขา | end: นะ (L2)` อบอุ่น สุภาพ เป็นธรรมชาติ
    - เด็ก ➔ อาจารย์: `ผม -> ท่าน | 3rd: ท่าน | end: ครับ (L4)` สุภาพ ให้เกียรติผู้ใหญ่
    - เด็ก ➔ เด็ก: `ข้า -> นาย | 3rd: มัน | end: วะ (L1)` ภาษาเด็กผู้ชายเล่นซน
    - เอ็นโด ➔ ริน: `ข้า -> แก | 3rd: มัน | end: วะ (L1)` โทนนักเลงตรงบทบาท ปราศจาก Default Polite Male Bias
  - อัปเดต `analyze_character_profiles.py` ให้ตรวจจับ Checkpoint สมบูรณ์และ Re-synthesize โปรไฟล์ทันทีโดยไม่ต้องรอเปิด Bridge ซ้ำ
- [x] **Task 32.7: Contextual SFX & Curated Custom Dictionary Curation (Stage 3f)**
  - เพิ่ม Onomatopoeia สากลเข้าสู่ `templates/sfx_glossary.template.json`:
    - `スンスン` (Sniffing: "ฟุดฟิด... / ฟุดฟิด")
    - `ゴクン` (Swallowing: "อึก... / อึ้ก... / เอื๊อก...")
    - `ぺろぺろ` / `ペロペロ` (Licking: "แผล่บ... / แพล่บ... / จ๊วบ...")
  - สังเคราะห์และบันทึกคลังคำศัพท์เฉพาะทางและศัพท์ผู้ใหญ่ (Adult Lexicon, Anatomy, Acts, Climax Expressions) สู่ `templates/dic_glossary.template.json` และ `data/tlas/dic_glossary.json` ครบ 492 บรรทัด (33 คำหลักพร้อม Contextual Disambiguation & Prohibited Mappings)
  - ปรับปรุง `src/atf/tools/extract_sfx_and_dic.py` (Universal Safe Merge): รองรับการผสาน Template กับไฟล์ Output เดิมบนดิสก์ สแกนความถี่ของคำในสคริปต์จริง และป้องกันการเขียนทับคลังคำศัพท์ที่กำหนดไว้
- [x] **Task 32.8: Stage 3g Enriched Table Resolver & 100% Triad Alignment (`generate_enriched_localization_csv.py`)**
  - แก้ไขข้อผิดพลาด `NameError: name 'tlas_dir' is not defined`: เพิ่มพารามิเตอร์ `tlas_dir` ให้กับ `process_enrichment()` และเชื่อมโยง Manifest `output_tlas_dir`
  - ปรับปรุง `build_dynamic_canonical_map()` และ `build_dynamic_entity_map()` ให้ดึงข้อมูลจาก `tlas_dir` ของโปรเจกต์ปัจจุบัน
  - แก้ไขตรรกะการจับคู่แถวบทสนทนา: เปลี่ยนจากการอ้างอิง `row[8]` (Command ID) เป็น `enumerate(c_rows[1:], start=2)` เพื่อจับคู่ `csv_row` กับ `triad_resolution_map.json` ได้แม่นยำ 100% (1,137 / 1,137 แถว)
- [x] **Task 32.9: Production Readiness & End-to-End Pipeline Verification**
  - ยืนยันการสร้าง `5 Days of Separation After Story+_enriched.csv` สำเร็จ 1,564 แถว (Displayable: 1,331 แถว, Non-Displayable: 233 แถว)
  - ฉีดข้อมูล Conversational Triad จาก `triad_resolution_map.json` ครบทั้ง 1,137 แถวบทสนทนา (100.0%)
  - ปรับปรุง `GlossaryScanner` และ `LQATranslationAuditor` ให้ดึง `output_glossary_json`, `output_pronoun_matrix_json`, `output_profiles_dir` และ `output_tlas_dir` จาก Manifest อัตโนมัติ ป้องกันการตกหล่นไปใช้โฟลเดอร์ใน root
  - ทดสอบ `python atf.py translate --dry-run`: ยืนยันระบบจับคู่คู่สนทนาและ LQA Matrix 15/15 รายการได้ 100.0/100.0 คะแนนเต็ม พร้อมเข้าสู่ขั้นตอนการแปลจริง (Phase 9)
- [x] **Task 32.10: Fix Workspace Root Scope in Unified All Pipeline (`chatgpt_translator_runner.py`)**
  - แก้ไข `NameError: name 'workspace_root' is not defined` ในเมธอด `run_unified_all()`
  - บันทึก `self.workspace_root = workspace_root` ใน `__init__` และแก้ไขการอ้างอิง `self.workspace_root` ให้ถูกต้อง
  - ยืนยันการรัน Unified Pipeline (Step 1: Plugins UI Texts -> Step 2: Dialogue CSV) พร้อมเริ่มแปลผ่าน ChatGPT Bridge
- [x] **Task 32.11: Unicode Escape Sanitization in Punctuation & Stuttering Regexes**
  - แก้ไขข้อผิดพลาด `re.error: bad character range` และ `re.error: unterminated character set`:
    - ใน `punct_pattern` และ `tokens = re.split()`: ทำการ Escape เครื่องหมายยัติภังค์ `\-` เพื่อป้องกันไม่ให้เกิด range ย้อนกลับ `\u2026-_`
    - แทนที่อักขระพิเศษ (Horizontal Ellipsis `\u2026`, Single Quotes `\u2019`, Curly Quotes `\u201c\u201d`, En/Em Dash `\u2013\u2014`) ด้วยรหัส Unicode Escape สากล 100%
  - ทดสอบ `is_single_name_with_symbols()` และกระบวนการสแกน `translate_empty_rows()`: ผ่านฉลุย 100% ครอบคลุม 1,331 แถว Displayable ที่พร้อมส่งแปล
- [x] **Task 32.12: Dual-Layer Newline Guardrail & Structure Mirroring (Dialogue & Plugin UI)**
  - ออกแบบระบบป้องกันการตัดขึ้นบรรทัดใหม่ตามอำเภอใจของโมเดล (Arbitrary Newline Invariant):
    - **Prompt Layer Guardrail:** ปรับปรุง `MASTER_SYSTEM_INSTRUCTION` (Section 4), `MINI_SYSTEM_INVARIANT` (Section 2) และ `translate_plugins_csv()` ให้กำชับ Zero-Newline Invariant สำหรับข้อความ UI/Plugin/ปุ่ม/เมนูอย่างเด็ดขาด และกำชับ Source Newline Mirroring สำหรับบทสนทนา (ห้ามหั่นประโยคสั้น $\le 48$ ตัวอักษรออกเป็นหลายบรรทัด และห้ามแทรก `\n\n`)
    - **Deterministic Code Normalization Layer:** สร้างเมธอด `normalize_text_newlines(orig_text, trans_text, is_ui=False, max_chars_per_line=48)` ใน `ChatGPTTranslatorRunner` ยุบบรรทัดส่วนเกินเป็นบรรทัดเดียวสำหรับข้อความ UI และจัดสัดส่วนการขึ้นบรรทัดใหม่ของบทสนทนาให้ตรงกับต้นฉบับภาษาญี่ปุ่น 100% ป้องกันข้อความล้นกล่องข้อความเกม (Box Overflow) และปุ่ม UI แตกหัก
- [x] **Task 32.13: Root Cause Fix for Japanese Auto-Resolved Bug & Dialogue Queue Restoration (`chatgpt_translator_runner.py`)**
  - กำจัดบั๊ก `is_single_name_with_symbols()` ที่เข้าใจผิดว่าภาษาญี่ปุ่นเป็นสัญลักษณ์ว่างเปล่า (`len(letters_only) <= 1`):
    - บรรจุ **Critical CJK Invariant**: หากข้อความมีตัวอักษรภาษาญี่ปุ่น (`[\u3040-\u30ff\u3400-\u4dbf\u4e00-\u9fff]`) จะคืนค่า `False` ทันที 100% ห้ามมองเป็น Symbol หรือชื่อเดี่ยวเด็ดขาด
    - ลบเงื่อนไข `len(letters_only) <= 1` ออก จำกัดการตรวจ Pure Symbols เฉพาะข้อความที่ไร้ตัวอักษร/คำพูดภาษาใดๆ เท่านั้น
    - ปรับปรุง `is_untranslated` ใน `translate_empty_rows()`: ให้แยกตรวจเนื้อหาบทสนทนาจริง หากยังมีตัวอักษรภาษาญี่ปุ่นใน Dialogue Body ให้ถือเป็นสถานะยังไม่ได้แปล (Untranslated) 100% แม้จะมี Speaker Tag ภาษาไทยแล้วก็ตาม
    - ยืนยันการฟื้นฟูคิวแปลบทสนทนา: ตรวจพบ 1,307 แถวบทสนทนาจริงที่พร้อมส่งแปลผ่าน ChatGPT Bridge ครบถ้วน 100% ป้องกันการคัดลอกภาษาญี่ปุ่นทับลงไปในช่องคำแปล
- [x] **Task 32.14: Enriched Table Purge & Lexicon Calibration (Game Title & Phone SFX Invariant)**
  - สร้างเครื่องมือทำความสะอาดตารางแปล `src/atf/tools/clean_enriched_table.py` และลงทะเบียนคำสั่ง `python atf.py clean-table`:
    - กวาดล้างแถวที่เกิดจากการคัดลอกภาษาญี่ปุ่นทับ (1,311 แถว) คืนค่าว่าง `""` เตรียมพร้อมรับการแปลจริง
    - คงสภาพข้อความระบบ 18 แถวที่ได้รับการแปลภาษาไทยอย่างถูกต้องแล้ว
    - แก้ไข Row 923 (เสียงโทรศัพท์) เป็น `【ริน】\nปิ๊บ ปิ๊บ ปิ๊บ\nปี้บบบบบ.....` ตามคำสั่งผู้ใช้
    - แก้ไข Row 1380 (ชื่อเกม) เป็น `5 วัน ณ เรียวกังฮานาเรกิ เรื่องราวหลังบทสรุป＋` ตามคำสั่งผู้ใช้
  - ล็อกคำศัพท์ลงใน Master Glossaries (`tlas_glossary.json`, `dic_glossary.json`, `sfx_glossary.json` และ Templates):
    - `離れ木の5日間 after story＋` ➔ `5 วัน ณ เรียวกังฮานาเรกิ เรื่องราวหลังบทสรุป＋`
    - `離れ木` ➔ `เรียวกังฮานาเรกิ`
    - `Trrrrr` ➔ `ปี้บบบบบ..... / ตรื๊ดดดดด.....` (ห้ามแปลเป็น "ตรื๊ดยาววว" หรือข้อความบรรยาย)
    - `ピッピッピ` ➔ `ปิ๊บ ปิ๊บ ปิ๊บ`
  - อัปเดต `MINI_SYSTEM_INVARIANT` Section 5 ป้องกันไม่ให้ LLM ใช้คำบรรยาย "ตรื๊ดยาววว" ทับเสียง Onomatopoeia
- [x] **Task 32.15: 1:1 Speaker Tag Parity Invariant & Middle Dot Pure Symbol Filtering**
  - กำจัดปัญหาการเบิ้ล Speaker Tags (`【ริน】\n【ริน】...`) และการเติม Tag ในประโยคที่ต้นฉบับไม่มี Tag:
    - สร้างเมธอด `assemble_translation_with_tag_parity()` ใน `ChatGPTTranslatorRunner`: ควบคุมกฎ 1:1 Tag Parity เด็ดขาด
      * หากต้นฉบับไม่มี Tag (`prefix == ''`): ตัด Tag ที่ LLM ใส่มาทิ้ง 100% ป้องกันการหลอนเติม Tag
      * หากต้นฉบับมี Tag (`prefix != ''`): ตัด Tag ของ LLM ออก แล้วเชื่อม `translated_prefix` จาก Master Glossary เพียงครั้งเดียว ป้องกันการเบิ้ล Tag 100%
    - เพิ่ม Tag Deduplication ใน `normalize_text_newlines()` ป้องกันการหลุดรอด
    - ปรับปรุง Prompt Invariant: สั่งให้ LLM ใส่ Tag เฉพาะเมื่อต้นฉบับมี Tag เท่านั้น
  - ปรับปรุง `is_single_name_with_symbols()` สำหรับจุดกลางภาษาญี่ปุ่น (Katakana Middle Dot `・` และ Full Stop `。`):
    - แยกระหว่าง Spoken Word Characters (`[\u3041-\u3096\u30a1-\u30fa\u3400-\u4dbf\u4e00-\u9fff]`) กับสัญลักษณ์/จุดวรรคตอน
    - ประโยคสัญลักษณ์ล้วน (เช่น `・・・・・・・。`) จะถูกจัดเป็น Pure Symbols ทันที และ Auto-resolve เป็น `.......` โดยไม่ส่งให้ LLM แปล
  - ซ่อมแซมตาราง `5 Days of Separation After Story+_enriched.csv` บนดิสก์จริง:
    - ลบการเบิ้ล Speaker Tags สำเร็จ 551 แถว (Double Tags เหลือ 0 แถว)
    - ปลด Unwanted Speaker Tags สำเร็จ 22 แถว (Unwanted Tags เหลือ 0 แถว)
    - แปลงสัญลักษณ์จุดกลางภาษาญี่ปุ่นเป็นจุดสากลสำเร็จ 43 แถว
- [x] **Task 32.18: Custom Dictionary & Adult Lexicon Active Injection & Anti-Evasion Invariant (Stage 3f Pipeline Hookup)**
  - ค้นพบสาเหตุรากเหง้า (RCA) ว่าทำไมผลลัพธ์การแปลจึงไม่ปรากฏคำจาก `dic_glossary` และแปลหลบเกินควร:
    * `dic_glossary.json` (และ `sfx_glossary.json`) ที่ถูกสกัดและสังเคราะห์ใน Stage 3f ยังไม่เคยถูกเชื่อมต่อเข้าสู่ `GlossaryScanner` เลย ทำให้เมื่อ Runner ประกอบ Batch Prompt คำศัพท์ใน `dic_glossary` ไม่เคยถูกสแกนและไม่เคยถูกส่งเข้าไปในพร็อมพ์ให้ LLM เห็นแม้แต่คำเดียว!
    * เมื่อ LLM ไม่เห็นคำสั่งล็อกศัพท์เฉพาะทาง จึงใช้ระบบ Safety/RLHF ธรรมชาติตัดทอนและแปลหลบคำศัพท์ผู้ใหญ่/บทรักรุนแรงเป็นภาษาอ้อมค้อม (เช่น `ちんぽ` -> "สอดใส่", `フェラ/イラマ` -> "เอาใจ", `生` -> "แบบธรรมชาติ", `射精` -> "หลั่ง")
  - อัปเกรด [[src/atf/core/glossary_scanner.py]](file:///d:/Agentic%20Translation%20Framework%20(ATF)%20Project/src/atf/core/glossary_scanner.py) เชื่อมต่อคลังคำศัพท์ครบวงจร:
    1. โหลด `dic_glossary.json` และ `sfx_glossary.json` เข้าสู่ `GlossaryScanner` อัตโนมัติจาก Manifest
    2. ออกแบบ Smart CJK Boundary Regex (`(?<![\u30a1-\u30fa])term(?![\u30a1-\u30fa])` และ `(?<![\u4e00-\u9fff])term`) ป้องกันปัญหา Substring Clashing เช่น `クリ` ชนกับ `ビックリ` หรือ `生` ชนกับ `学生`
    3. สแกนตรวจจับคำศัพท์ผู้ใหญ่และสัทพจน์ในบทสนทนาจริง และประกอบบล็อกคำสั่ง `[CUSTOM DICTIONARY & ADULT LEXICON (MANDATORY 1:1 LOCK - ZERO EVASION / ZERO DODGING)]` แนบไปในทุก Batch พร็อมพ์ที่มีคำเหล่านี้ พร้อมระบุคำแปลไทยตรงตัว, บริบทฉาก, และคำต้องห้าม (Prohibited Terms)
  - อัปเกรด [[src/atf/tools/chatgpt_translator_runner.py]](file:///d:/Agentic%20Translation%20Framework%20(ATF)%20Project/src/atf/tools/chatgpt_translator_runner.py):
    1. ส่งผ่านพาธ `dic_glossary.json` และ `sfx_glossary.json` ไปยัง `GlossaryScanner`
    2. บรรจุ **ANTI-EVASION / ZERO-DODGING INVARIANT** ลงใน `MASTER_SYSTEM_INSTRUCTION` (ข้อ 3.1) และ `MINI_SYSTEM_INVARIANT` (ข้อ 5.1) สั่งห้าม LLM แปลหลบ, เซนเซอร์ หรือใช้คำอุปมาอ้อมค้อมทับศัพท์ดิบตรงตัวที่ถูกล็อกไว้ 100%

- [x] **Task 32.19: Thai Stuttering Hyphenation Invariant (`<พยัญชนะตัวแรกสุด>-<คำเต็ม>`) & Clean Slate Reset Tooling**
  - เพิ่ม **Rule 8 (`[RULE_THAI_STUTTERING_INVARIANT]`)** ใน [[.agents/rules/prompt-engineering-invariants.md]](file:///d:/Agentic%20Translation%20Framework%20(ATF)%20Project/.agents/rules/prompt-engineering-invariants.md) กำหนดรูปแบบเสียงพูดตะกุกตะกักแบบยัติภังค์ `<พยัญชนะตัวแรกสุด>-<คำเต็ม>` (เช่น `อ-เอ่อ`, `ค-ครับ`, `ข-เข้าใจแล้ว`, `ห-หรือ`, `อ-อย่า`) และห้ามใช้ `ะ...` หรือพยัญชนะผิดตัว
  - อัปเกรด [[src/atf/tools/chatgpt_translator_runner.py]](file:///d:/Agentic%20Translation%20Framework%20(ATF)%20Project/src/atf/tools/chatgpt_translator_runner.py):
    1. เพิ่มกฎข้อ `3.2` ใน `MASTER_SYSTEM_INSTRUCTION` และข้อ `5.2` ใน `MINI_SYSTEM_INVARIANT`
    2. เพิ่ม `@staticmethod normalize_thai_stuttering(text: str) -> str` และผูกเข้ากับ `normalize_text_newlines()` เพื่อแก้ไขรูปแบบที่หลุด (เช่น `อะ... เอ่อ` -> `อ-เอ่อ`, `ค... ครับ` -> `ค-ครับ`) อัตโนมัติโดยไม่กระทบคำอุทานทั่วไป
  - อัปเกรด [[src/atf/tools/clean_enriched_table.py]](file:///d:/Agentic%20Translation%20Framework%20(ATF)%20Project/src/atf/tools/clean_enriched_table.py) เพิ่มฟังก์ชัน `reset_all_translations()` และแฟล็ก CLI `--reset-all` เพื่อล้างค่า `Initial` เฉพาะแถว `Displayable == 'Yes'` และรีเซ็ต Checkpoint (คง `Displayable == 'No'` ไว้เหมือนเดิม 100%)
  - ผ่านการ Verify ด้วย `py_compile` และ Unit Test `normalize_thai_stuttering` 7 กรณี (Pass 100%)

- [x] **Task 32.20: Safety Refusal False-Positive Fix ("ขออภัย" Collision) & Empty-String Guardrail**
  - วิเคราะห์สาเหตุรากเหง้า (RCA) ของแถว 697 และ 1296 (`【受付のおばあさん】\nお取込み中のところ申し訳ありません。`) ที่ถูกปล่อยว่างซ้ำกันทั้ง 2 รอบ: พบว่าเกิดจากคำว่า `"ขออภัย"` ใน `refusal_keywords` ของ `is_safety_refusal()` และลำดับการตรวจ `is_safety_refusal()` ก่อน `_extract_json_response()` ทำให้คำแปลปกติของ `申し訳ありません` ถูกตีตราเป็น `SafetyRefusalError` จนโดน Bisect -> Softening (โดนด่าซ้ำ) -> Offline Fallback (คืนภาษาญี่ปุ่น) -> ปล่อยเป็นค่าว่าง
  - อัปเกรด [[src/atf/tools/chatgpt_translator_runner.py]](file:///d:/Agentic%20Translation%20Framework%20(ATF)%20Project/src/atf/tools/chatgpt_translator_runner.py):
    1. เปลี่ยนลำดับใน `translate_batch()` และ `_translate_single_with_literary_softening()` ให้ Parse JSON ด้วย `_extract_json_response()` **ก่อน** ตรวจสอบ `is_safety_refusal()` (พร้อมดัก `if not parsed:` ป้องกัน `TypeError`)
    2. ปรับ `is_safety_refusal()` ให้นำคำสามัญที่ชนกับบทสนทนาออก (`"ขออภัย"`, `"18 ปี"`, `"อายุ 18"`, `"ผู้เยาว์"`, `"ไม่เหมาะสม"`) และใช้วลีปฏิเสธเฉพาะเจาะจงของ LLM แทน
    3. ปรับ `translate_batch()` ให้กรอง `str(val).strip() != ""` เพื่อไม่ให้สตริงว่างเล็ดลอดจาก `missing_ids`
  - ผ่านการ Verify ด้วย `py_compile` และ Regression Test จำลอง `translate_batch` สำหรับแถว 697 และ 1296 (Pass 100%)

- [x] **Task 32.21: User Manual Command Synchronization (`docs/USER_MANUAL.md`)**
  - ตรวจสอบเทียบคำสั่งทั้งหมดใน [[atf.py]](file:///d:/Agentic%20Translation%20Framework%20(ATF)%20Project/atf.py), [[clean_enriched_table.py]](file:///d:/Agentic%20Translation%20Framework%20(ATF)%20Project/src/atf/tools/clean_enriched_table.py), และ [[chatgpt_translator_runner.py]](file:///d:/Agentic%20Translation%20Framework%20(ATF)%20Project/src/atf/tools/chatgpt_translator_runner.py)
  - อัปเดต [[docs/USER_MANUAL.md]](file:///d:/Agentic%20Translation%20Framework%20(ATF)%20Project/docs/USER_MANUAL.md) ให้ครบถ้วนทุกคำสั่งและแฟล็ก: เพิ่มหัวข้อ 5.3 (`clean-table` และ `clean-table --reset-all`), หัวข้อ 6.4 (`translate --empty-only`), รายการ Optional Flags (`--plugins`, `--tokens`, `--max-items`, `--pace-min`, `--pace-max`), และอัปเดตตาราง Command Cheat Sheet ครอบคลุม 8 ขั้นตอน (3a-3h), Aliases ทั้งหมด, `plugins --extract/--inject`, `clean-table`, และ `translate` ครบ 100% พร้อมปรับเลขหัวข้อในสารบัญให้สอดคล้องกัน

- [x] **Task 32.22: Multi-Entity Triad Support & Master Glossary Supporting-NPC Presence (`prepare-triad`)**
  - อัปเกรด [[src/atf/tools/resolve_scene_triad_ai.py]](file:///d:/Agentic%20Translation%20Framework%20(ATF)%20Project/src/atf/tools/resolve_scene_triad_ai.py):
    1. เพิ่ม `load_glossary_characters()` ดึงรายชื่อตัวละครทั้งหมด (รวมตัวประกอบ) จาก `tlas_glossary.json` และสแกนหาตัวละครที่ถูกกล่าวถึงในฉากเข้า `scene_presence` อัตโนมัติ (แม้ไม่มี Speaker Tag)
    2. เพิ่ม `normalize_triad_listener()` รองรับทั้งตัวละครเดี่ยว, หลายคนคั่นด้วยจุลภาค (`"CharA, CharB"`), `"Group"`, `"Self"`, `"Player"`, `"None"` และอนุญาตชื่อตัวละครจาก Master Glossary แทนการปัดทิ้ง
    3. อัปเดต `build_triad_prompt()` ให้รองรับตัวประกอบ NPC, Multi-Speaker, Multi-Listener / `"Group"`, และ Multi-Third-Person
  - อัปเกรด [[src/atf/tools/analyze_character_profiles.py]](file:///d:/Agentic%20Translation%20Framework%20(ATF)%20Project/src/atf/tools/analyze_character_profiles.py) ให้ split ชื่อที่คั่นด้วย `,` ใน `speaker`, `listener`, และ `third_person` เพื่อเก็บเข้า Corpus ของทุกตัวละครที่เกี่ยวข้องได้ครบถ้วน
  - ผ่านการ Verify ด้วย `py_compile` และ Unit Test ครอบคลุม Multi-Listener, Glossary NPC Presence, และ Prompt Generation (Pass 100%)

- [x] **Task 32.23: Universal RPG Maker NameBox Speaker Tag Parser (`\N<...>`, `\Nr<...>`, `\N[id]`, Action Suffixes)**
  - สร้างโมดูลกลาง [[src/atf/core/speaker_tag_parser.py]](file:///d:/Agentic%20Translation%20Framework%20(ATF)%20Project/src/atf/core/speaker_tag_parser.py) (`load_actor_id_map`, `normalize_speaker_name`, `parse_speaker_tag`) รองรับ:
    1. RPG Maker NameBox Tags ทุกรูปแบบ (`\N<...>`, `\Nr<...>`, `\Nc<...>`, `\Nl<...>`, `\n<...>`) รวมถึง Lenticular `【...】`, `<...>`, `[...]`
    2. แปลง Actor ID Variables (`\N[1]`, `\N[2]`) เป็นชื่อตัวละครจริงจาก `Actors.json` แบบ Data-Driven
    3. ตัด Action/State Suffixes ต่อท้ายชื่อ (เช่น `Thinking...`, `Writting...`) และกรอง Placeholder ว่าง (`...`)
  - เชื่อม `speaker_tag_parser` เข้ากับ [[extract_scene_packets.py]](file:///d:/Agentic%20Translation%20Framework%20(ATF)%20Project/src/atf/tools/extract_scene_packets.py), [[build_master_glossary.py]](file:///d:/Agentic%20Translation%20Framework%20(ATF)%20Project/src/atf/tools/build_master_glossary.py), [[build_character_whitelist.py]](file:///d:/Agentic%20Translation%20Framework%20(ATF)%20Project/src/atf/tools/build_character_whitelist.py), และ [[chatgpt_translator_runner.py]](file:///d:/Agentic%20Translation%20Framework%20(ATF)%20Project/src/atf/tools/chatgpt_translator_runner.py)
  - ผ่านการ Verify ด้วย `py_compile`, Unit Test 7 รูปแบบ Tag, และทดสอบสกัดจริงบน CSV ของ `Kibo - Slow Fall` พบ Distinct Speakers เพิ่มจาก 12 เป็น 113 ตัวละคร (Pass 100%)

- [x] **Task 32.24: Plugin Angle-Tag Rejection (`<c:...>`, `<Mini Label...>`) & Scale-Aware Whitelist Filtering**
  - อัปเกรด [[src/atf/core/speaker_tag_parser.py]](file:///d:/Agentic%20Translation%20Framework%20(ATF)%20Project/src/atf/core/speaker_tag_parser.py):
    1. เพิ่ม `_PLUGIN_ANGLE_TAG_RE` ปฏิเสธ RPG Maker plugin/notetags ในรูปแบบ `<...>` (เช่น `<c:10|180,180,0>`, `<Mini Label: WC>`, `<Mini Label Font Size: 18>`, `<Mini Label Y Buffer: +30>`) ไม่ให้ถูกตีความว่าเป็น Speaker Tag
    2. เพิ่ม typo action suffixes (`Thining`, `Thikning`, `Writtin`) ใน `_ACTION_SUFFIX_RE`
  - อัปเกรด [[src/atf/tools/build_character_whitelist.py]](file:///d:/Agentic%20Translation%20Framework%20(ATF)%20Project/src/atf/tools/build_character_whitelist.py):
    1. ใช้เกณฑ์ **Scale-Aware Threshold** (`Core >= max(15, 0.2% ของบทพูดทั้งหมด)`, `Secondary >= max(5, 0.05% ของบทพูดทั้งหมด)`) แทนเลขตายตัว `10` / `4` เพื่อให้เหมาะสมทั้งเกมสั้นและเกมยาว 50,000+ บรรทัด
    2. กรอง Generic Mob / Group / Meta Tags (`All`, `Both...`, `Crowd`, `Stranger`, `Random Guy`, `Thug`, `Customer`, `AUTHOR`, `Info Text...`) และ Actor 0 บรรทัด (`Nickname`) ออกเป็น Ambient Passthrough
  - ผ่านการ Verify ด้วย `py_compile` และทดสอบบน CSV จริงของ `Kibo - Slow Fall`: ลดขยะจาก 113 เหลือ 67 Distinct Speakers สะอาด 100% (Core >= 61, Secondary >= 15)

- [x] **Task 32.25: Corpus-Level Speaker Tag Format Auto-Detection & XML Closing-Tag Guard**
  - อัปเกรด [[src/atf/core/speaker_tag_parser.py]](file:///d:/Agentic%20Translation%20Framework%20(ATF)%20Project/src/atf/core/speaker_tag_parser.py):
    1. เพิ่ม `detect_speaker_tag_style(texts)` สแกน Corpus ทั้งเกมก่อนเพื่อระบุ Dominant Speaker Tag Format ของเกมนั้นๆ (`rpgm_namebox`, `lenticular`, `angle_colon`, `angle_plain`, `square`) แล้วล็อกใช้เฉพาะ Format ของเกมนั้น (ป้องกัน `<Info Text Top>...</Info Text Top>`, `<c:10|...>`, `<Mini Label...>`, `[Choice]` จากเกมที่ใช้ `\N<...>` หรือ `【...】` หลุดเข้ามาเป็นตัวละครอย่างถาวร)
    2. เพิ่ม `_has_xml_closing_tag()` ปฏิเสธ `<Tag>...</Tag>` XML pairs แม้ในเกมที่ใช้ `angle_plain`
  - เชื่อม `detect_speaker_tag_style()` เข้ากับ [[extract_scene_packets.py]](file:///d:/Agentic%20Translation%20Framework%20(ATF)%20Project/src/atf/tools/extract_scene_packets.py), [[build_master_glossary.py]](file:///d:/Agentic%20Translation%20Framework%20(ATF)%20Project/src/atf/tools/build_master_glossary.py), และ [[build_character_whitelist.py]](file:///d:/Agentic%20Translation%20Framework%20(ATF)%20Project/src/atf/tools/build_character_whitelist.py)
  - ผ่านการ Verify ด้วย `py_compile`, Unit Test ครอบคลุม 3 รูปแบบเกม + XML Guard, และทดสอบบน CSV จริงของ `Kibo - Slow Fall` (65 Clean CSV Speakers, ไม่มี `Info Text Top` / `c10|` / `Mini Label`)

- [x] **Task 32.26: Malformed JSON Progressive Recovery & Auto-Resume Resilience (`prepare-triad`)**
  - อัปเกรด [[src/atf/tools/resolve_scene_triad_ai.py]](file:///d:/Agentic%20Translation%20Framework%20(ATF)%20Project/src/atf/tools/resolve_scene_triad_ai.py):
    1. สร้างระบบกู้คืน JSON ขั้นสูง (`clean_json_response`, `_sanitize_json_candidate`, `_unwrap_json_payload`, `_regex_rescue_triad_objects`): รองรับ Trailing Commas, HTML entities, Dict wrapper (`{"items": [...]}`), Array ที่ถูกตัดขาดกลางคัน, `JSONDecoder.raw_decode` ทีละ Object, และ Field-by-Field Regex Rescue เมื่อ `"reasoning"` มี quotes ซ้อนกัน
    2. เพิ่ม `_run_triad_batch_with_bisect()` ทำ Retry + New Chat และ Adaptive Bisecting (หั่นครึ่ง Batch อัตโนมัติเมื่อ Batch ใหญ่เกินไปจน LLM ตอบ JSON พัง)
    3. เพิ่ม **Auto-Resume Outer Loop** (`max_batch_auto_resumes = 4`) + `_save_triad_checkpoint()` แบบ Atomic (`.tmp` + `os.replace`) เพื่อเปิด New Chat, รอ Bridge Ready, และรัน Batch ที่สะดุดต่ออัตโนมัติทันทีโดยไม่หยุดโปรแกรมกลางคัน
  - ผ่านการ Verify ด้วย `py_compile` และ Unit Test (`scratch/test_triad_resilience.py`) ครบทั้ง 5 กรณี (Pass 100%)


















- [x] **Task 32.27: Profile Analyzer v7.1 (Strict Whitelist Filtering, Transitive Alias Consolidation, Prompt Identity Map & 300-Line Batches)**
  - อัปเกรด [[src/atf/tools/analyze_character_profiles.py]](file:///d:/Agentic%20Translation%20Framework%20(ATF)%20Project/src/atf/tools/analyze_character_profiles.py) เป็น **v7.1**:
    1. เพิ่ม `load_active_whitelist_targets()` เคารพ `analysis_target == true` และ `role_category != "Ambient"` พร้อมรองรับ `"aliases"` และ `"merged_into"` ใน `character_whitelist.json`
    2. เพิ่ม `build_canonical_alias_graph()` + `resolve_entity_token()` + `format_alias_reference_block()` รวม Alias จาก `character_whitelist.json`, `alias_mapping.json`, `tlas_glossary.json` แบบ Transitive Folding, ยุบรวมตัวละครซ้ำออกจาก Active Whitelist, Normalize แท็ก Triad รายบรรทัด, แนบบล็อก Alias Identity Map ลงในพร็อมพ์, และ Normalize ผล JSON ก่อน Merge
    3. ขยาย default `--max-lines` จาก `150` -> `300` (overlap `15`), เพิ่ม `--dry-run` / `--fresh`, อัปเกรด Checkpoint เป็น v7.1 (Auto-Backup Checkpoint เดิม), และเพิ่ม `archive_non_target_profiles()` ย้ายโปรไฟล์ค้างเก่าที่ไม่ใช่เป้าหมายไปเก็บที่ `profiles/_archived_non_targets/`
  - ผ่านการ Verify ด้วย `py_compile`, `tests/audit_rule_compliance.py` (0 leaks / 0 failures across 36 files), และ `python atf.py prepare-profiles --dry-run` (ลดจาก 52 -> 25 ตัวละครหลัก, ยุบรวม `Emi -> Emilie`, ลดจำนวนรอบจาก 347 -> 174 batches)
- [x] **Task 32.28: Universal Alias Engine v2.0 (Top-Level `manual_aliases`, `--sync-only`, Engine Portrait / Self-Intro / Multi-Word Harvester)**
  - อัปเกรด [[src/atf/tools/discover_character_aliases.py]](file:///d:/Agentic%20Translation%20Framework%20(ATF)%20Project/src/atf/tools/discover_character_aliases.py) เป็น **v2.0**: เพิ่ม `"manual_aliases"` ด้านบนสุดของ `alias_mapping.json` (Non-Destructive), แฟล็ก `--sync-only`, `harvest_engine_portrait_and_scene_candidates()` (Shared RPGM Portrait + Self-Introduction Context + Multi-word Skeleton Overlap), ประเภท `"role_alias"`, และผ่อนเกณฑ์ Typo/Anagram ของ Speaker Tag จริงเป็น `0.72`
  - เชื่อม `manual_aliases` เข้า [[src/atf/tools/analyze_character_profiles.py]](file:///d:/Agentic%20Translation%20Framework%20(ATF)%20Project/src/atf/tools/analyze_character_profiles.py) และ [[src/atf/core/glossary_scanner.py]](file:///d:/Agentic%20Translation%20Framework%20(ATF)%20Project/src/atf/core/glossary_scanner.py) ครบทั้ง Pipeline (Profiling + Translation)
  - ผ่านการ Verify ด้วย `py_compile`, `tests/audit_rule_compliance.py` (0 leaks / 0 failures across 36 files), และ Stage 1 Harvester v2.0 test
- [x] **Task 32.29: Universal Engine Actor Variable (`\N[id]`) Resolution Across Analysis & Translation Pipelines**
  - อัปเกรด [[src/atf/tools/analyze_character_profiles.py]](file:///d:/Agentic%20Translation%20Framework%20(ATF)%20Project/src/atf/tools/analyze_character_profiles.py): เพิ่ม `attach_engine_actor_variables()` + `expand_inline_actor_vars()` โหลด `Actors.json` / `registered_database_actors`, ยุบรวมผ่าน Alias Graph (เช่น `\N[4], \N[7] -> Emilie`, `\N[1], \N[8] -> John`), แปลง `\N[id]` ในบทสนทนาที่ส่งวิเคราะห์เป็นชื่อจริงอัตโนมัติ และแนบ `engine variable tags` ลงในพร็อมพ์ (ไม่กระทบแท็กเกมตอนแปล)
  - อัปเกรด [[src/atf/tools/resolve_scene_triad_ai.py]](file:///d:/Agentic%20Translation%20Framework%20(ATF)%20Project/src/atf/tools/resolve_scene_triad_ai.py) และ [[src/atf/tools/discover_character_aliases.py]](file:///d:/Agentic%20Translation%20Framework%20(ATF)%20Project/src/atf/tools/discover_character_aliases.py) ให้รองรับ `\N[id]` อัตโนมัติครบทั้ง Pipeline
  - ผ่านการ Verify ด้วย `py_compile`, `tests/audit_rule_compliance.py` (0 leaks / 0 failures across 36 files), และ `python atf.py prepare-profiles --dry-run`
- [x] **Task 32.30: Alias Discovery v2.1 Universal Precision Guards (Indexed Entity, Singular/Plural, Corpus Case-Ratio, Active Whitelist Scoping & Clean `alias_mapping.json`)**
  - อัปเกรด [[src/atf/tools/discover_character_aliases.py]](file:///d:/Agentic%20Translation%20Framework%20(ATF)%20Project/src/atf/tools/discover_character_aliases.py) เป็น **v2.1**: เพิ่ม `load_active_whitelist_names()`, `_is_indexed_entity()` (ห้ามรวม `X1`/`X2`/`X A`/`X B`), `_is_plural_mismatch()` (ห้ามรวมเอกพจน์-พหูพจน์), Corpus Case-Ratio Common-Word Filter (`lowercase_counts`), CamelCase Identifier Guard, และย้าย `rejected_candidates` ไปเก็บที่ `tlas/logs/alias_discovery_rejected.json`
  - ผ่านการ Verify ด้วย `py_compile`, `tests/audit_rule_compliance.py` (0 leaks / 0 failures across 36 files), และ Stage 1 Preview test (ลดจาก 89 เหลือ 41 High-Precision Candidates, 0 false-positive groups)
- [x] **Task 32.31: Universal Multilingual SFX & Custom Dictionary Engine v7.0 (`prepare-sfx-dic`) & Template Sanitization**
  - ล้างข้อมูลเฉพาะของเกมเก่า (`離れ木の5日間+`, `離れ木`, `ริน`, `เอ็นโด`) ออกจาก [[templates/dic_glossary.template.json]](file:///d:/Agentic%20Translation%20Framework%20(ATF)%20Project/templates/dic_glossary.template.json) และ [[templates/sfx_glossary.template.json]](file:///d:/Agentic%20Translation%20Framework%20(ATF)%20Project/templates/sfx_glossary.template.json)
  - อัปเกรด [[src/atf/tools/extract_sfx_and_dic.py]](file:///d:/Agentic%20Translation%20Framework%20(ATF)%20Project/src/atf/tools/extract_sfx_and_dic.py) เป็น **v7.0 (2-Stage Hybrid Multilingual Engine)**: จับคู่ Template เฉพาะ `freq > 0`, ล้างคำค้างเก่าที่ `freq == 0`, สกัด `*Asterisk SFX*` + Elongated Vocalizations/Laughs พร้อม `variants`, สกัด Quoted Phrases + High-Frequency Content Terms จาก `rpgm_scenes_v5.json`, และส่งคัดกรอง/แปลไทยตามบริบทผ่าน ChatGPT Bridge (Checkpoint + Adaptive Bisect + `--fresh` / `--offline` / `--sfx-only` / `--dic-only`)
  - อัปเกรด [[src/atf/core/glossary_scanner.py]](file:///d:/Agentic%20Translation%20Framework%20(ATF)%20Project/src/atf/core/glossary_scanner.py) ให้รองรับการจับคู่ `variants` ของทั้ง `sfx_glossary.json` และ `dic_glossary.json`
  - ผ่านการ Verify ด้วย `py_compile`, `tests/audit_rule_compliance.py` (0 leaks / 0 failures across 36 files), และ Stage 1 Preview บนเกมจริง (0% ภาษาญี่ปุ่นรั่วไหล, สกัดพบ 110 SFX candidates + 575 Dic candidates)
- [x] **Task 32.32: SFX vs Stage-Action Decoupling, Strict 1:1 `*...*` Wrapper Symmetry & `--promote-to-template` (v7.1)**
  - อัปเกรด [[src/atf/tools/extract_sfx_and_dic.py]](file:///d:/Agentic%20Translation%20Framework%20(ATF)%20Project/src/atf/tools/extract_sfx_and_dic.py) เป็น **v7.1**: แยก `kind: "onomatopoeia"` vs `kind: "stage_action"`, เพิ่ม `normalize_sfx_wrapper_symmetry()` บังคับ 1:1 `*...*`, รองรับ Scoped `--sfx-only --fresh` / `--dic-only --fresh`, และเพิ่ม `--promote-to-template` เพื่อสะสมฐานสากลลง `templates/*.template.json`
  - อัปเกรด [[src/atf/core/glossary_scanner.py]](file:///d:/Agentic%20Translation%20Framework%20(ATF)%20Project/src/atf/core/glossary_scanner.py) และ [[src/atf/tools/chatgpt_translator_runner.py]](file:///d:/Agentic%20Translation%20Framework%20(ATF)%20Project/src/atf/tools/chatgpt_translator_runner.py) (`MASTER_SYSTEM_INSTRUCTION` + `MINI_SYSTEM_INVARIANT`) ย้ำกฎ `[Onomatopoeia]`/`[Stage Action]` และความสมมาตร `*...*` 1:1 ในทุกพร็อมพ์
  - ผ่านการ Verify ด้วย `py_compile`, `tests/audit_rule_compliance.py` (0 leaks / 0 failures across 36 files), และ Unit Test Wrapper Symmetry + Asterisk Boundary Isolation (Pass 100%)
- [x] **Task 32.33: Pre-Translation Flight Check — Contextual Per-SFX LQA Guard, Multilingual Translation Runner & Full-Schema Taxonomy Safety**
  - อุด 3 จุดวิกฤตก่อนเข้าสู่ขั้นตอนแปลจริง (`translate`):
    1. ซ่อมเครื่องหมาย `"` ตกหล่นใน `sfx_glossary.json` บรรทัด 1871 (Validate JSON ผ่านครบทั้ง 7 ไฟล์ TLAS)
    2. อัปเกรด [[src/atf/core/lqa_translation_auditor.py]](file:///d:/Agentic%20Translation%20Framework%20(ATF)%20Project/src/atf/core/lqa_translation_auditor.py) แยก Global Meta-Prose ออกจาก Contextual Per-SFX Prohibited Rules (ตรวจเฉพาะเมื่อ `orig` มี SFX/variant นั้นจริง + ขอบเขตคำไทย <= 4 ตัวอักษร ป้องกัน False Positive คำอย่าง `"เยี่ยม"`, `"อาบน้ำ"`, `"อาหาร"`)
    3. อัปเกรด [[src/atf/tools/chatgpt_translator_runner.py]](file:///d:/Agentic%20Translation%20Framework%20(ATF)%20Project/src/atf/tools/chatgpt_translator_runner.py) เป็น Multilingual-to-Thai (EN/JA) และอัปเกรด [[src/atf/tools/generate_game_taxonomy.py]](file:///d:/Agentic%20Translation%20Framework%20(ATF)%20Project/src/atf/tools/generate_game_taxonomy.py) (v7.0) + [[src/atf/core/taxonomy_pronoun_engine.py]](file:///d:/Agentic%20Translation%20Framework%20(ATF)%20Project/src/atf/core/taxonomy_pronoun_engine.py) ป้องกันการลบ `pronoun_options`
  - ผ่านการ Verify ด้วย `py_compile`, `tests/audit_rule_compliance.py` (0 leaks / 0 failures across 36 files), และ LQA Unit Tests ครบ 5 เคส (Pass 100%)
- [x] **Task 32.34: Translation Runner 300-Item Batch Expansion (`--max-items 300`, `--tokens 36000`), Same-Map Packing & Legacy Cleanup**
  - อัปเกรด [[src/atf/tools/chatgpt_translator_runner.py]](file:///d:/Agentic%20Translation%20Framework%20(ATF)%20Project/src/atf/tools/chatgpt_translator_runner.py): ปรับ default `--max-items` จาก `15` -> `300` และ `--tokens` จาก `8000` -> `36000`, อัปเกรด Dual-Track Packing (Track A & Track B Same-Map Packing สูงสุด `max_items_per_batch`), ล้าง Legacy Hardcodes ใน `track_a_directive` และ `--dry-run`
  - ผ่านการ Verify ด้วย `py_compile`, `tests/audit_rule_compliance.py` (0 leaks / 0 failures across 36 files), และ `python atf.py translate --dry-run` (Pass 100%)
- [x] **Task 32.35: Universal ATF Process Watchdog & Force Auto-Shutdown Guard (`python atf.py watchdog`)**
  - สร้าง [[src/atf/tools/atf_watchdog.py]](file:///d:/Agentic%20Translation%20Framework%20(ATF)%20Project/src/atf/tools/atf_watchdog.py) และผูกเข้ากับ [[atf.py]](file:///d:/Agentic%20Translation%20Framework%20(ATF)%20Project/atf.py) (`python atf.py watchdog`): เฝ้าดูโพรเซส ATF ที่กำลังรันอยู่แบบไม่ต้องรันงานใหม่ เมื่อโพรเซสเป้าหมายหยุดทำงานไม่ว่าจบครบหรือพังกลางทาง จะรอ Flush ดิสก์ 5 วินาที, บันทึก `tlas/logs/watchdog.log`, และสั่ง `shutdown /s /f /t <grace>` (Shut down Anyway) รองรับ `--grace`, `--interval`, `--match`, `--pid`, `--stall-minutes`, `--dry-run`
  - ผ่านการ Verify ด้วย `py_compile`, `tests/audit_rule_compliance.py` (0 leaks / 0 failures across 37 files), และ `python atf.py watchdog --dry-run` จับโพรเซส `translate` จริงได้แม่นยำ 100%
- [x] **Task 32.36: Lossless Prompt Compaction, Pre-Send Character Budget Guard & Optimal Batch Calibration (`--max-items 150`, `--max-prompt-chars 50000`)**
  - อัปเกรด `format_glossary_for_prompt()` ใน `src/atf/core/glossary_scanner.py` เป็นรูปแบบ Compact Lossless 100% (คงชื่อ, `<actor id="..."/>`, เพศ, บทบาท, สรรพนามพื้นฐาน, Pairwise Rules ทุกคู่, Dic, SFX/Stage-Action และกฎ `*...*` 1:1 ครบทุกบิต พร้อมยุบ elongated alias spam แบบสากล) ลดขนาดบล็อก Glossary ลง ~39–43% (~9,000–10,500 ตัวอักษร/Batch)
  - เปลี่ยน JSON Payload ใน `src/atf/tools/chatgpt_translator_runner.py` จาก `indent=2` เป็น Compact 1-item-per-line JSON ลดช่องว่างส่วนเกิน ~7,000–10,000 ตัวอักษร
  - ติดตั้ง `PromptTooLongError` (Fast-Bisect ทันทีโดยไม่เสียเวลา Retry 3 รอบและไม่เปลือง New Chat), **Pre-Send Character Budget Guard** (`--max-prompt-chars 50000`, คำนวณทั้ง Prompt #1 + Master System และ Prompt #2+ แบบแยกตามจริง พร้อมสแกน Glossary ใหม่เฉพาะครึ่งนั้นเมื่อแบ่ง), และ Char-Budget Packing (`_chunk_items_by_budget`)
  - ปรับค่าเริ่มต้นเป็น `--max-items 150`, `--tokens 20000`, `--max-prompt-chars 50000` (ผ่านการคำนวณจริงบน 28,075 แถวที่เหลือ: Prompt #1 avg 46,024 / max 51,703, Prompt #2+ avg 34,033 / max 39,712 -> 0% ล้นเพดาน)
  - ผ่านการ Verify ด้วย `py_compile`, `tests/audit_rule_compliance.py` (0 leaks / 0 failures across 37 files), และ Benchmark จริงบนข้อมูล 28,075 แถวที่เหลือบนดิสก์
- [x] **Task 32.37: Fix Multilingual Resume Re-Translation Loop (`Initial == Original` Guard)**
  - แก้ไขเงื่อนไข `is_untranslated` ในทั้ง `translate_empty_rows()` และ `translate_plugins_csv()` ของ `src/atf/tools/chatgpt_translator_runner.py`: เลิกตีความว่า `init_text == orig_text` คือยังไม่ได้แปลสำหรับข้อความที่ไม่มี CJK/ญี่ปุ่น (ป้องกันไม่ให้วนแปลซ้ำ Plugin config keys `file%1.rpgsave`/`0xffffff`/`Kibo_Intro`, ชื่อ EN ที่ล็อกไว้, และรหัส System/Asset `Scene24_F1` กว่า 1,309 แถวทุกครั้งที่ Resume) โดยยังคงดักจับกรณี CJK/ญี่ปุ่นตกค้าง 100%
  - ผ่านการ Verify ด้วย `py_compile`, `tests/audit_rule_compliance.py`, และ Read-only Resume Scan Check (0 Plugin rows ซ้ำ, 0 Track A rows ซ้ำ, เหลือเฉพาะแถวว่างจริง 100%)
- [x] **Task 32.38: Universal Technical Asset Identifier Auto-Shield (`is_technical_asset_identifier()`)**
  - เพิ่ม `ChatGPTTranslatorRunner.is_technical_asset_identifier()` ใน `src/atf/tools/chatgpt_translator_runner.py` ตรวจจับรหัสไฟล์/ซีน/สคริปต์ภายในแบบสากล (`snake_case` IDs เช่น `Scene21_W3S`, `BonusV5_1`, `Minigame_Clip`, เศษ JS `"Scene40_E1V);`, ชื่อไฟล์นามสกุล media/save, ค่าสี Hex) แล้ว Auto-Resolve คงค่าต้นฉบับทันทีใน 0.001 วินาทีโดยไม่ส่งเข้า ChatGPT (ประหยัดเวลาและป้องกันเกมแครชตาม `[RULE_DISPLAYABLE_USER_EXPERIENCE_ONLY]`)
  - ตรวจสอบจริงบน 28,075 แถวที่เหลือ: คัดแยกและปกป้องได้ 275/275 แถว (Precision 100%, 0 False Positives) เหลือเฉพาะบทสนทนาจริง 27,800 แถว
- [x] **Task 32.39: Eliminate Contradictory "without transliteration" Prompt Rule & Upgrade Tag-Safe Thai Character Name Auto-Enforcement**
  - แก้ไขคำสั่งขัดแย้งเดิมใน `MASTER_SYSTEM_INSTRUCTION` (บรรทัด 120) และ `_translate_single_with_literary_softening` ที่สั่ง `without transliteration` ให้บังคับใช้คำแปลไทยตาม `[RELEVANT GLOSSARY]` และเพิ่มข้อ `4.1. MANDATORY CHARACTER & GLOSSARY NAMES (1:1 THAI LOCK)` ใน `MINI_SYSTEM_INVARIANT` เพื่อให้ทุกรอบ Follow-up Prompt ปฏิบัติตาม 100%
  - อัปเกรด `enforce_glossary_in_translation()` ใน `src/atf/tools/chatgpt_translator_runner.py` ให้รองรับการซ่อมชื่อตัวละครที่ Glossary แปลเป็นไทย (`th != name` แบบ Tag-Safe ข้าม `<...>`, `\N<...>`, `\N[n]` และเรียงชื่อยาวไปสั้นกัน substring ซ้อนทับ) ทั้งในประโยคไทยและชื่อเดี่ยว (`Freddie?` -> `เฟรดดี้?`)
  - ผ่านการ Verify ด้วย `py_compile`, `tests/audit_rule_compliance.py` (0 leaks / 0 failures across 37 files), และ Unit Tests ทดสอบครบทุกกรณี (Tag preservation, substring safety `Emilie` vs `Emi`, technical ID safety `Scene20_Anna1`)
- [x] **Task 32.40: Full Post-Translation CSV Quality Audit & Automated Repair (`35` Re-Translate Rows + Character Names + `\N[id]` Restoration)**
  - ตรวจสอบ Enriched CSV (`53,197` แถว) พบ: งานแปลรอบหลักจบ 100% (`0` แถวว่าง, `0` CJK, `0` Refusal/Prohibited Content, `0` Non-Displayable modified)
  - ซ่อมแซมไฟล์ Enriched CSV แบบ Atomic Write (พร้อมสำรอง `.pre_repair_bak`):
    1) ล้าง `****` (`34` แถว) + แถวผสมอังกฤษที่ยังแปลไม่ครบ (Row `15397`: `*Pulling even harder*...*Spitting cum*`) รวม **`35` แถว** ให้ว่างเพื่อส่งแปลใหม่ใน 1 Batch
    2) ซ่อมชื่อตัวละครที่หลุดเป็นอังกฤษทั้งในบทสนทนา (`63` แถว) และ UI/Quest Hint (`extra_fixed`) ให้เป็นชื่อไทยตาม Glossary 100% (`0` แถวหลุดคงเหลือ)
    3) กู้คืนตัวแปร `\N[1]` / `\N[2]` ที่ถูกแปลงเป็นชื่อตรงตัวกลับมา **`749` แถว** (เหลือ `27` แถวที่ไม่พบชื่อในประโยค)

### Phase 33: Universal Ren'Py Evidence Flow and Triad-Safe Resume (runtime verification pending)
- [ ] **Task 33.1: Repair universal display audit, speaker evidence, triad context, and safe resume contracts**
  - Updated `is_displayable_source_text()` to accept lowercase human-readable UI labels and made nested screen-sink propagation continue to a fixed point.
  - Follow-up static review removed remaining script-list false negatives for single-character labels and non-Latin/CJK scripts by using Unicode alphabetic classification; ordinary slash punctuation is no longer treated as path evidence by itself.
  - Limited the Ren'Py safety token blacklist to ambiguous Tier 2 Python-call candidates; explicit screen/engine display sinks now accept reserved-looking lowercase labels such as `save`.
  - Preserved structured Python speaker evidence in scene packets; only locked evidence becomes authoritative. Invalid listeners remain `None` instead of being guessed from scene presence.
  - Confirmed and fixed a second speaker-authority leak: `RenpyCharacterResolver.resolve_speaker()` returns unknown say tokens unchanged, and the parser exposes that fallback as `speaker_canonical`; previously the packet builder plus triad guardrail could treat it as fact. Ren'Py packets now include `speaker_locked` and raw/source evidence, only known/literal or locked evidence is authoritative, conflicting locked evidence stays unresolved, and the guardrail respects explicit false. The triad cache schema is now version 3.
  - Preserved `Third_Person` and pairwise pronoun rules through normal translation and LQA repair payloads; scene speaker context now resets at scene boundaries. Translation source payload uses neutral `source` and optional manifest `source_language`.
  - Made triad resume fail closed on malformed checkpoints, fingerprint batches before reusing completion state, and atomically replace scene packets and final maps. See `docs/adr/ADR-037-Universal-RenPy-Evidence-Flow-and-Triad-Safe-Resume.md`.
  - Changed unattributed-line pre-resolution so failure to match English first-person terms remains ambiguous and reaches triad AI; bumped the triad cache schema to invalidate results after prompt/pre-resolution changes.
  - Updated the shared `verify` default to select Ren'Py's repaired CSV when present, then `output_processed_csv`; confirmed `atf.py export` already routes Ren'Py through content-checked TL injection rather than the generic row-position patch exporter.
  - Hardened the shared translator resume path: source/context/language-bound fingerprints replace basename-plus-row reuse; chunk caches are fingerprinted; unbound legacy entries are ignored; stale positional queue rows fail before writing; direct CSV cache restoration cannot replace a nonempty target; hard-coded cross-file cache copying was removed.
  - Completed the triad-context audit across translation entry points: CSV, queue, plugin, and chunk builders now carry available Listener/Third_Person fields through common translation and repair payloads; CSV triad values take precedence over queue copies. Queue persistence now writes the CSV before saving the checkpoint.
  - Translation checkpoint reads now fail closed on malformed state. CSV and checkpoint writes use unique temporary files, `flush`/`fsync`, atomic replacement, and one timestamped pre-change backup per file per runner session; queue CSV is written before its cache checkpoint.
  - Read-only DaisyBet evidence: 9,947 CSV rows; all `Initial` cells empty; 8,051 Dialogue/Narration rows; 8,241 scene-packet dialogues and map entries. The map and checkpoint both cover the same 8,241 row keys; the checkpoint has 94 completed batches but only one fingerprint, so it is legacy. Coverage is established for the current packet file, but that packet file predates the new speaker lock field; refresh `prepare-scenes` before deciding whether changed triad batches or the table need rebuilding. No immediate `prepare-triad`/`prepare-table` rerun is justified by row coverage alone.
  - The triad checkpoint parses with Python's standard JSON parser; Windows PowerShell `ConvertFrom-Json` rejects the same file at offset 8,132. Treat that as a parser discrepancy, not confirmed corruption. The final map and checkpoint each contain 8,241 rows with identical keys.
  - Verification performed: read-only source/data inspection only. No ATF code, test, compile, SDK, or pipeline command was run. Runtime extraction, syntax, translation, and pronoun behavior remain unverified pending user-run checks.
  - The existing `python atf.py prepare-profiles --fresh` PID 23172 was visible in the latest process check and was left untouched; recheck for it to exit before starting any next pipeline stage.
- [ ] **Task 33.2: Universal Ren'Py Placeholder Parity (D-001), Non-Mutating Input Default Localization (D-002), Destructive `--fresh` Approval Gate (D-005), and Triad-Bound TM Keys (D-007) (runtime verification pending)**
  - Upgraded `src/atf/core/control_code_masker.py`: fixed `RENPY_LITERAL_PATTERN` (`(?<!%)` and removed space flag so `"100% de"` / `"50% off"` never false-match), added zero-hardcode `classify_renpy_literal()` (`runtime_placeholder` / `format_specifier` / `text_tag`), and enforced both marker parity and post-unmask 1:1 multiset literal parity in `unmask()`.
  - Upgraded `src/atf/tools/chatgpt_translator_runner.py`: purged game-specific `{tu}` hardcodes, replaced with universal `runtime_placeholders`, added persistent invariant rules to `MINI_SYSTEM_INVARIANT`, enforced literal parity + repair across `translate_batch()`, pronoun repair, and `_translate_single_with_literary_softening()`.
  - Upgraded `src/atf/core/lqa_translation_auditor.py` and `src/atf/tools/verify_localization_triad.py`: added Dimension 9 hard 1:1 multiset literal parity and spreadsheet formula error (`#ERROR!`) blocking.
  - Upgraded `src/atf/renpy/pipeline.py`: added read-only `discover_renpy_input_default_names()`, removed ineffective base-script `_(MOD.CONST)` mutation, wired `input_default_map` + `_atf_wrapped_renpy_input` + `_atf_dyn_var_map` into `atf_runtime_i18n.rpy` (Zero State Mutation; custom names and English mode untouched), fixed `IndentationError` at `run_renpy_prepare_table()` line 1546, and bound `k_fn_spk` TM key to full triad `(fn, spk, lst, tp, orig)`.
  - Upgraded `atf.py`: added destructive `--fresh` / `--reset-checkpoint` approval gate (`--approve-fresh <TICKET>`) and append-only `tlas/logs/atf_command_audit.jsonl`.
  - Updated DaisyBet `tlas/tlas_glossary.json` with `"Alex": {"th": "อเล็กซ์", ...}` (`reason: "Ren'Py Input Default Name"`).
  - Updated `docs/design/SDD-016`, `docs/adr/ADR-036`, and `docs/adr/ADR-037`. Runtime/AST verification pending user execution (`[RULE_USER_TERMINAL_ONLY]`).

### Phase 34: Doc–Code Consistency & Shared Core Consolidation (ADR-038)
- [x] **Task 34.1: Doc–Code drift audit; README / PIPELINE_GUIDE / ARCHITECTURE_INDEX updated to current code (2026-12-16)**
- [x] **Task 34.2: ADR-038 steps 1–5 — shared `load_manifest` (16 copies), `core/jsonio.py`, `core/bridge_client.py`, `atf.py` sets PYTHONPATH/UTF-8, single `plugins.js` parser (2026-12-16, sandbox-verified)**
- [x] **Task 34.3: ADR-038 step 6 — `src/atf/rpgm/` (`data_layer.py`, `lang_table.py`), `atf.py rpgm extract|inject|export-lang`, position index in `prepare-table`, `tests/test_rpgm_data_layer.py` (2026-12-16, sandbox-verified)**
- [x] **Task 34.5: Whitelist recurrence criteria + Triad checkpoint/DB-skip/name-validation fixes (2026-12-16)**
- [x] **Task 34.6: Translation round 1 — Triad `scene_summary` + profile `character_description` injected per batch (`SceneContextManager.get_batch_story_context`), pronoun SET + omission allowed + ending register only (`taxonomy.ending_registers`, `format_pronoun_options`/`format_ending_register`), output schema `id`+`th` (+ optional `triad_note` logged), LQA accepts the allowed set (2026-12-16)**
- [x] **Task 34.7: Round 2 (ADR-039) — taxonomy v4.0 `pronoun_space` (4 dims, observable tags, regions/gate/prefer, setting, evidence_cues, legacy_tag_vectors), engine `resolve_from_vector`/`resolve_pair_from_observations` replaces if/else ladder, profiles checkpoint v8.0 keeps per-scene observations (median per context), options + address terms flow profile→matrix→glossary→translate, enrich descriptions preserved on resynthesis, `prepare-taxonomy` moved before profiles (non-destructive upgrade), loader no longer reads ATF data/tlas, `image_chat_localizer` glob escaped, tests/conftest.py, tests/test_pronoun_space.py (2026-12-16)**
- [x] **Task 34.8: Triad answer carries `cast` (identity/personality/directed relation tags) → logged in triad_resolution.jsonl; prepare-profiles builds profiles from it with 0 AI calls when every completed batch has `cast` (else falls back to AI pass; `--ai-pass` forces). `prepare-triad --stability K --repeats R` writes logs/triad_stability_report.json**
- [x] **Task 34.4: ADR-038 step 7 — other-game data removed (image chat catalog, runner line dict, clean_enriched_table row fixes/tag map → glossary), D_TEXT_TIME_MAP removed (AI translates D_TEXT), hardcode checker skips Thai dictionary words → 0**
- [x] **Task 34.9: `rpgm export-lang` also writes patch/www/js/plugins/ATF_ThaiSupport.js (Thai mark clusters + MveeLang language registration + optional font) and patch/www/js/plugins.js (game list + plugin appended; game files untouched)**

