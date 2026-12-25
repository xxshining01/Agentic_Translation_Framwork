# ATF Enterprise User Manual & End-to-End Pipeline Execution Guide
**Agentic Translation Framework (ATF) — มาตรฐานสากลสำหรับการแปลและการอัปเดตแพตช์เกมทุกเอนจิน**

คู่มือฉบับนี้จัดทำขึ้นเพื่อให้ผู้พัฒนาและผู้ใช้งานระบบ สามารถสั่งรันคำสั่งใน Pipeline ตั้งแต่เริ่มต้นได้รับไฟล์เกมภาษาต้นฉบับ (RPG Maker MV/MZ, Ren'Py, Unity, Visual Novel) จนกระทั่งแปลภาษาไทยเสร็จสมบูรณ์ 100% และพร้อมนำไปเปิดเล่นจริงในเกม โดยปฏิบัติตามมาตรฐานสถาปัตยกรรมระดับองค์กร (ADR-015 ถึง ADR-024, SAD-010 ถึง SAD-014, SDD-010 ถึง SDD-017)

---

## 🗺️ สารบัญท่อส่งข้อมูลระบบ (Master Pipeline Overview Diagram)

```mermaid
graph TD
    P0["Phase 0: Project Workspace Setup & Manifest Initialization"] --> Branch{"ตรวจสอบประเภทของงาน<br/>(Discovery & Decision Gate)"}
    
    %% Case A: New Game
    Branch -->|"Case A: เกมใหม่แกะกล่อง<br/>(ไม่มีประวัติแปลเดิม)"| A1["Stage A1: Raw Dialogue & Plugin Text Extraction"]
    A1 --> A2["Stage A2: Entity Harvesting & Glossary Bootstrapping"]
    A2 --> A3["Stage A3: Game Scene Boundary Tracing (rpgm_scenes_v5.json)"]
    A3 --> A4["Stage A4: Full TLAS Analysis & Character Profiling"]
    A4 --> A5["Stage A5: Translation Execution (Plugins UI -> Dialogues)"]
    
    %% Case B: Patch Update
    Branch -->|"Case B: อัปเดตแพตช์เกมเดิม<br/>(มีไฟล์แปลเดิม + แพตช์ใหม่)"| B1["Stage B1: Differential CSV Alignment & Delta Identification"]
    B1 --> B2["Stage B2: Delta Glossary Calibration (Items & Corroborated Places)"]
    B2 --> B3["Stage B3: Scene Boundary Re-Tracing บนแผนที่เวอร์ชันใหม่"]
    B3 --> B4["Stage B4: Delta-Scene Filtering & Targeted Character Profiling"]
    B4 --> B5["Stage B5: Single-Source Empty-Row Translation (14k New Rows)"]
    
    %% Convergence to Verification & Release
    A5 --> C6["Phase 6: 4D LQA Quality & Integrity Audit"]
    B5 --> C6
    C6 --> C7["Phase 7: Smart Line Splitting & Box Overflow Formatting"]
    C7 --> C8["Phase 8: Atomic Checkpoint Synchronization"]
    C8 --> C9["Phase 9: Plugin AST Injection & Final Game Deployment"]
```

---

## 🏛️ หมวดที่ 1: กฎเหล็กประจำระบบ (Core System Invariants & Prohibitions)

1. **Target Workspace Isolation Invariant (ADR-024):**
   - ไฟล์ผลลัพธ์ทั้งหมดของแพตช์ใหม่ (CSVs, TLAS databases, extractions, profiles, checkpoints) **ต้องถูกบันทึกลงในโฟลเดอร์ปลายทางที่ผู้ใช้ระบุ (Target Workspace)** เสมอ ห้ามเขียนปะปนกับโฟลเดอร์เกมตัวอย่างหรือไฟล์ตั้งต้นเด็ดขาด
2. **Human Terminal Execution Rule:**
   - ห้าม Agent แอบรันคำสั่งประมวลผลงานจริงด้วยตนเองเด็ดขาด ต้องส่งคำสั่งให้ผู้ใช้สั่งรันเองบน Terminal ทั้งแบบ **PowerShell** และ **Command Prompt (CMD)**
3. **Mandatory Verification Gate (ตรวจงานจริง 100% ก่อนผ่านไปขั้นถัดไป):**
   - ก่อนจะข้ามไปยัง Stage ถัดไป ต้องรันสคริปต์ตรวจสอบความมีอยู่จริงของไฟล์ (Path Existence), ตรวจสอบความถูกต้องของ Schema/คอลัมน์, และตรวจนับจำนวนแถวข้อมูลจริง ห้ามสมมติหรืออนุมานเอาเองเด็ดขาด
4. **Zero-Skip & 100% Resilience Guarantee:**
   - ห้ามข้าม (Skip) ไฟล์หรือแถวข้อมูลที่มีปัญหาเด็ดขาด หากพบ Error (เช่น 400 Bad Request หรือ Token Overflow) ระบบต้องทำการ Auto-repair, หั่นแบ่งครึ่ง (Binary Fallback), หรือแก้ไขจนกว่าจะสำเร็จ ห้ามแกล้งทำเป็นเสร็จแล้วแอบข้าม
5. **Preservation of Existing Translations:**
   - ในการอัปเดตแพตช์ แถวข้อมูลที่มีบทแปลเดิมอยู่แล้ว **ต้องถูกรักษาไว้ 100% ห้ามส่งไปแปลซ้ำ** เพื่อป้องกันการเสีย Token และป้องกันไม่ให้สำนวนแปลเดิมผิดเพี้ยน

---

## 🧭 หมวดที่ 2: Phase 0 — Target Discovery, Ingestion & Branching Decision Gate

### 0.1 ขั้นตอนการ Browse และค้นหาไฟล์เกมต้นฉบับ (Game Discovery Protocol)
ก่อนเริ่มดำเนินการใดๆ ให้ตรวจสอบโครงสร้างของโฟลเดอร์เกมเป้าหมาย:
1. **ค้นหาเอนจินของเกม (Engine Detection):**
   - ตรวจหาโฟลเดอร์ข้อมูลเกม:
     - RPG Maker MV/MZ: `<GameRoot>\www\data\` หรือ `<GameRoot>\data\` (ต้องพบ `System.json`, `MapInfos.json`, `CommonEvents.json`)
     - RPG Maker Plugins: `<GameRoot>\www\js\plugins.js` หรือ `<GameRoot>\js\plugins.js`
     - Visual Novel / Ren'Py: `<GameRoot>\game\` (ต้องพบ `.rpy` หรือ `.rpa`)
     - Unity / TextMeshPro: `<GameRoot>\*_Data\`
2. **ค้นหาไฟล์ข้อมูลข้อความดิบ (Raw Game Texts):**
   - ตรวจหาไฟล์ Spreadsheet ข้อความที่ผู้พัฒนาส่งให้ หรือที่สกัดมาจากเกม เช่น `*.csv` ในโฟลเดอร์แพตช์
3. **ค้นหาประวัติการแปลเดิม (Legacy Translation Discovery):**
   - ตรวจหาไฟล์ในโปรเจกต์เดิม:
     - ไฟล์ CSV ที่แปลแล้วเดิม (เช่น `*translated*.csv`)
     - ไฟล์ Master Glossary เดิม (`data/tlas/tlas_glossary.json`)
     - โฟลเดอร์โปรไฟล์ตัวละครเดิม (`data/tlas/profiles/*.json`)
     - ไฟล์ Checkpoint เดิม (`data/tlas/*checkpoint.json`)

### 0.2 แผนผังเกณฑ์การตัดสินใจสลับโหมด (Branching Decision Tree)
- **เลือกเข้าสู่ CASE A (New Game Clean Slate) เมื่อ:** เป็นเกมใหม่แกะกล่องที่ไม่เคยมีประวัติการแปลในระบบ ATF มาก่อน ไม่มี Glossary เดิม และไม่มี Checkpoint เดิม
- **เลือกเข้าสู่ CASE B (Patch Version Update) เมื่อ:** มีเกมเวอร์ชันเก่าที่แปลค้างไว้หรือแปลเสร็จแล้ว และมีไฟล์เกมเวอร์ชันใหม่ (New Patch) ปล่อยออกมา

### 0.3 การลงทะเบียน Manifest (`data/project_manifest.json`)
ระบบต้องสร้างหรืออัปเดต Manifest เป็นเอกสารอ้างอิงกลาง (Single Source of Truth) ประจำโปรเจกต์:
```json
{
  "project_name": "Project Name",
  "game_directory": "E:\\Path\\To\\Game",
  "game_data_directory": "E:\\Path\\To\\Game\\www\\data",
  "game_plugins_js": "E:\\Path\\To\\Game\\www\\js\\plugins.js",
  "raw_pre_csv": "E:\\Path\\To\\Patch\\Raw_Dialogues.csv",
  "output_dir": "E:\\Path\\To\\Target_Output_Workspace",
  "output_processed_csv": "E:\\Path\\To\\Target\\processed_dialogues_v3.csv",
  "output_tlas_dir": "E:\\Path\\To\\Target\\tlas",
  "output_glossary_json": "E:\\Path\\To\\Target\\tlas\\tlas_glossary.json",
  "output_profiles_dir": "E:\\Path\\To\\Target\\tlas\\profiles",
  "output_scenes_json": "E:\\Path\\To\\Target\\tlas\\rpgm_scenes_v5.json",
  "output_checkpoint_json": "E:\\Path\\To\\Target\\tlas\\chatgpt_translation_checkpoint.json",
  "output_plugins_csv": "E:\\Path\\To\\Target\\plugins_texts.csv"
}
```

### 0.4 คำสั่งเปิด Bridge Server (รันแยกไว้ 1 Terminal ตลอดการทำงาน):
- **PowerShell / CMD:**
  ```powershell
  python atf.py bridge
  ```
- **สถานะที่พร้อมใช้งาน:** เปิดเบราว์เซอร์ไปที่ `https://chatgpt.com` ตรวจสอบผ่าน `curl http://127.0.0.1:8765/bridge/status` ต้องแสดง `"userscript_connected": true`

---

## 🟢 หมวดที่ 3: CASE A — New Game Clean Slate (เกมใหม่จากศูนย์)

> ปรับให้ตรงกับโค้ดปัจจุบันเมื่อ 2026-12-16 — คำสั่งทั้งหมดเรียกผ่าน `atf.py` (รายละเอียดแต่ละคำสั่ง: [USER_MANUAL.md](USER_MANUAL.md))

### Stage A1: Raw Text Extraction (นอก ATF)
- **RPG Maker:** ATF ไม่สกัดบทสนทนาจาก `www/data/*.json` เอง — ใช้ CSV 5 คอลัมน์ `Original, Initial, Filename, Row, Note` จาก Translator++ แล้วระบุเป็น `raw_pre_csv` ใน `setup`
- **UI ปลั๊กอิน (RPGM):**
  ```powershell
  python extract_game_plugins.py          # plugins.js + js/plugins/*.js -> plugins_texts.csv
  python atf.py plugins --extract         # หรือเฉพาะ plugins.js
  ```
- **Ren'Py:** `python atf.py snapshot` และ `python atf.py prepare-audit` ก่อนสั่ง SDK Generate Translations
- จากนั้น: `python atf.py setup`

### Stage A2–A4: เตรียมข้อมูลทั้งหมด
```powershell
python atf.py prepare-all
```
ลำดับภายใน: `prepare-scenes` (3a) → `prepare-glossary` (3b) → `prepare-whitelist` (3c) → `prepare-taxonomy` (3h, ต้องมาก่อนโปรไฟล์) → `prepare-triad` (3d-1) → `prepare-profiles` (3d-2) → `prepare-matrix` (3e) → `prepare-sfx-dic` (3f) → `prepare-table` (3g)
- คำสั่งเสริมที่ `prepare-all` ไม่ได้รัน: `translate-glossary`, `prepare-aliases` (ส่วน `enrich-profiles` ถูกต่อท้าย `prepare-profiles` อัตโนมัติ เว้นแต่ระบุ `--skip-bio`)
- **Triad + โปรไฟล์ (ADR-039):** `prepare-triad` เก็บข้อสังเกตตัวละคร (`cast`) มาในคำตอบเดียวกัน แล้ว `prepare-profiles` รวมผลโดยไม่เรียก AI อีก; ถ้าผล Triad ทำไว้ก่อนมีระบบนี้จะใช้ AI pass รายฉากแบบเดิม (`--ai-pass` บังคับได้)
- **ผลลัพธ์ (ใน `output_tlas_dir`):** `rpgm_scenes_v5.json` (ชื่อตาม `output_scenes_json`), `tlas_glossary.json`, `character_whitelist.json`, `profiles/*.json`, `global_pronoun_matrix.json`, `taxonomy.json` และตาราง 10 คอลัมน์ (`output_enriched_csv`)
- **Displayable / Role:** RPGM ใช้ตำแหน่งจริงใน `game_data_directory/*.json` (`src/atf/rpgm/data_layer.py` + `tlas/rpgm_display_rules.json`) เมื่อ (Filename, Row, Original) ตรงกับเกม; แถวที่จับคู่ไม่ได้จึงใช้ `core/game_displayable_engine.py` ที่เทียบด้วยตัวข้อความ

### Stage A5: Translation Execution
```powershell
python atf.py bridge                 # Terminal แยก
python atf.py translate --plugins    # UI ปลั๊กอิน
python atf.py translate              # บทสนทนาทั้งหมด (resume จาก checkpoint อัตโนมัติ)
```

---

## 🟡 หมวดที่ 4: CASE B — Patch Version Update (อัปเดตแพตช์เกมเดิม)

ATF ไม่มีขั้น Delta แยก (สคริปต์ `extract_glossary.py`, `harvest_places.py`, `import_glossary.py`, `trace_scenes.py`, `tlas_consensus_engine.py` ไม่มีในโค้ดปัจจุบัน) — ใช้คำสั่งเดิมบน CSV เวอร์ชันใหม่:

1. นำคำแปลเดิมใส่ช่อง `Initial` ของ CSV แพตช์ใหม่ (ใน Translator++) แล้ว `python atf.py setup` ชี้ไปที่ไฟล์ใหม่
2. `python atf.py prepare-scenes`, `prepare-glossary`, `translate-glossary`
3. `python atf.py prepare-whitelist`, `prepare-triad`, `prepare-profiles`, `prepare-matrix`
4. `python atf.py prepare-table`
5. `python atf.py translate --plugins` แล้ว `python atf.py translate --empty-only` (แปลเฉพาะแถวที่ `Initial` ว่าง)

---

## 🏁 หมวดที่ 5: Convergence Phases (การตรวจสอบคุณภาพและนำเข้าเกม)

### Phase 6: LQA Quality & Integrity Audit
```powershell
python atf.py verify
python atf.py translate --repair-pronouns   # แปลซ่อมแถวที่ตรวจพบปัญหา
```
ตรวจผ่าน `core/lqa_translation_auditor.py`: รหัสควบคุม, สรรพนามตาม Profile, คำศัพท์ตาม Glossary, ข้อความหลอน

### Phase 7–8: Line Splitting & Checkpoint Sync
ทำอัตโนมัติภายใน `atf.py translate` (Unmask → LQA → `SmartLineSplitter` → เขียน CSV + checkpoint) — ซ่อมย้อนหลัง:
```powershell
python src\atf\core\smart_line_splitter.py --file "<CSV>" --checkpoint "<checkpoint.json>" --dry-run
```

### Phase 9: Injection & Final Game Deployment
```powershell
python atf.py plugins --inject   # UI ปลั๊กอิน -> plugins.js (มี backup อัตโนมัติ)
python atf.py export             # RPGM: เขียนคำแปลกลับลง raw_pre_csv แล้ว Inject ผ่าน Translator++
python atf.py rpgm inject        # หรือ: เขียน www/data/*.json ที่แปลแล้วลง <output>\patch\www\data (ไม่ต้องใช้ Translator++)
python atf.py rpgm export-lang   # เกมที่มีระบบเปลี่ยนภาษาในตัว (MveeLang): th.json + ATF_ThaiSupport.js + plugins.js ใน <output>\patch\www
```
- **ติดตั้งแพตช์:** คัดลอก `<output>\patch\www` ทับ `www` ของเกม (สำรอง `www\js\plugins.js` เดิมก่อน) — ATF ไม่เขียนลงโฟลเดอร์เกมเอง
- **Playability Verification:** เปิดเกมจริง ตรวจหน้า Title, Options, Menu และบทสนทนาในฉากจริง

---
## 🖼️ หมวดที่ 6: การแปลภาพกราฟิกในเกม (Image Localization Manual: Photoshop Hybrid Workflow)

มาตรฐานการแปลภาพกราฟิกของ ATF (อ้างอิงตาม ADR-026 ถึง ADR-034) ใช้แนวคิด **Photoshop Hybrid Workflow** โดยแบ่งหน้าที่ระหว่าง **AI Automation** (ทำหน้าที่สแกน คัดกรอง แกะข้อความ ทำตาราง และเข้ารหัสเข้าเกม) ร่วมกับ **Human Artistry** (ผู้ใช้แต่งภาพ จัดวาง Typography และแสงเงาใน Adobe Photoshop อย่างอิสระ 100%)

### โครงสร้างโฟลเดอร์ทำงานของภาพ (Image Directory Layout)
```text
data/images/ (หรือ <output_dir>/images/)
├── raw/                  # โฟลเดอร์เก็บภาพต้นฉบับ .png ที่ผ่านการสแกนและมี Text
├── translated/           # โฟลเดอร์ที่ผู้ใช้นำภาพ .png ที่แต่งเสร็จจาก Photoshop มาวาง
├── unique_dialogues.csv  # ตารางรวมข้อความที่ไม่ซ้ำกัน สำหรับแปลครั้งเดียวและใช้ Copy-Paste
├── image_dialogues.csv   # ตารางแคตตาล็อกระบุภาพ พิกัด และข้อความทั้งหมด
└── ocr_corrections.json  # พจนานุกรมกฎคำแก้ผิดอัตโนมัติของ OCR
```

---

### ขั้นตอนการทำงาน 3 สเต็ปหลัก (The 3-Step Execution Workflow)

#### 🔹 สเต็ปที่ 1: สแกนและคัดกรองเฉพาะภาพที่มี Text (Image Scanning & Noise Purge)
ระบบจะทำการค้นหาและคัดกรองภาพทั้งเกม แยกภาพที่มีตัวหนังสือ (แชตมือถือ, หน้าจอสอนเล่น, UI, เมนู) ออกจากภาพที่เป็น CG ลายเส้น, สไปรต์ตัวละคร, และ Texture พื้นหลังโดยอัตโนมัติ ทำให้ผู้ใช้ไม่ต้องเสียเวลางมหาเองทีละภาพ

1. **ถอดรหัสภาพจากเกม (.rpgmvp -> .png):**
   - **PowerShell / CMD:**
     ```bash
     python src\atf\tools\image_chat_localizer.py decrypt --folder pictures
     ```
2. **สแกนและคัดแยกเฉพาะภาพที่มี Text:**
   - **PowerShell / CMD:**
     ```bash
     python src\atf\tools\image_chat_localizer.py scan --decrypt
     ```
3. **ตรวจสอบและลบภาพที่ไม่ต้องการแปล:**
   - ผู้ใช้สามารถเปิดโฟลเดอร์ `raw/` ดูพรีวิว หากมีภาพไหนที่ไม่ต้องการแปล สามารถกดลบไฟล์ `.png` นั้นทิ้งได้ทันที
   - จากนั้นสั่ง Sync เพื่ออัปเดตตารางให้ตรงกับไฟล์ที่เหลืออยู่บนดิสก์จริง:
     ```bash
     python src\atf\tools\image_chat_localizer.py sync
     ```

---

#### 🔹 สเต็ปที่ 2: แกะ Text, ทำตาราง Unique, และแปลข้อความ (OCR & Translation Bridge)
ระบบจะสกัดข้อความภาษาอังกฤษออกมาเป็น Spreadsheet เพื่อให้ผู้ใช้สามารถ Copy-Paste ไปแปลเป็นภาษาไทยได้อย่างสะดวกสบาย โดยไม่ต้องนั่งพิมพ์ข้อความจากภาพเองทีละตัว

1. **สกัดข้อความจากภาพทั้งหมดลงตาราง (Catalog):**
   - **PowerShell / CMD:**
     ```bash
     python src\atf\tools\image_chat_localizer.py catalog --rebuild
     ```
2. **ซ่อมแซมคำผิด Homoglyphs และจัดช่องว่างวรรคตอนอัตโนมัติ (Repair):**
   - **PowerShell / CMD:**
     ```bash
     python src\atf\tools\image_chat_localizer.py repair
     ```
3. **ยุบรวมข้อความซ้ำเป็น Unique Spreadsheet (Dedupe):**
   - คำสั่งนี้จะสกัดข้อความที่ไม่ซ้ำกันออกมาเป็น `unique_dialogues.csv`:
     ```bash
     python src\atf\tools\image_chat_localizer.py dedupe
     ```
4. **เปิดแปลและ Copy-Paste ข้อความ:**
   - เปิดไฟล์ `unique_dialogues.csv` ด้วย Excel หรือโปรแกรม Spreadsheet
   - ใส่คำแปลภาษาไทยลงในคอลัมน์ `Thai_Text` (แปลเพียง 1 ครั้งต่อ 1 ข้อความ แม้ข้อความนั้นจะปรากฏในภาพ 20 ภาพก็ตาม)
5. **กระจายคำแปลกลับสู่ทุกภาพที่ซ้ำกัน (Propagate):**
   - **PowerShell / CMD:**
     ```bash
     python src\atf\tools\image_chat_localizer.py propagate
     ```
6. **ตกแต่งภาพใน Adobe Photoshop (Human Artistry):**
   - เปิดไฟล์ภาพต้นฉบับจากโฟลเดอร์ `raw/` ใน Adobe Photoshop
   - Copy คำแปลภาษาไทยจาก `unique_dialogues.csv` หรือ `image_dialogues.csv` ไปวางลงใน Text Layer ของ Photoshop
   - ปรับแต่งฟอนต์, สี, ขนาด, และ Layer Styles (Drop Shadow, Stroke, Gradient) ได้อย่างอิสระ 100% ตามที่ต้องการ
   - บันทึกไฟล์ภาพภาษาไทยเป็นชื่อเดิมนามสกุล `.png` แล้วนำไปวางไว้ในโฟลเดอร์ `translated/`

---

#### 🔹 สเต็ปที่ 3: เข้ารหัสและอัดภาพภาษาไทยกลับเข้าสู่เกมจริง (In-Game Deployment)
เมื่อตกแต่งภาพเสร็จแล้ว คำสั่งนี้จะนำภาพ `.png` ทั้งหมดในโฟลเดอร์ `translated/` ไปเข้ารหัสกลับเป็นไฟล์ของเกม และส่งเข้าตัวเกมจริงทันที พร้อมระบบสำรองไฟล์เดิมอัตโนมัติ

- **คำสั่งเข้ารหัสและฉีดเข้าเกม (Encrypt & Inject):**
  - **PowerShell / CMD:**
    ```bash
    python src\atf\tools\image_chat_localizer.py encrypt --folder pictures
    ```
- **Playability Verification:** เปิดเกมจริงเพื่อตรวจสอบภาพที่แปลแล้วในฉากจริง

---

## 🚨 หมวดที่ 7: คู่มือการแก้ไขปัญหาและรับมือข้อผิดพลาด (Troubleshooting Playbook)

| อาการ / ปัญหา | สาเหตุรากเหง้า (Root Cause) | แนวทางแก้ไขตามมาตรฐาน (Standard Remedy) |
| :--- | :--- | :--- |
| **Token Overflow / Error 400** | ข้อมูลใน Scene หรือ Batch ยาวเกินลิมิต | ทำ Binary Fallback: หั่นแบ่งครึ่ง Batch อัตโนมัติและ Retry |
| **AI แปลงชื่อภาษาอังกฤษเป็นคำอ่านไทย** | หลุดกฎ No-Transliteration | ตรวจสอบคำสั่งใน System Prompt และใช้ Auto-Repair Engine ซ่อมแซมคำศัพท์ตาม Glossary ทันที |
| **Control Codes ในเกมเพี้ยน / ตัวหนังสือหลุดสี** | AI เผลอแปลหรือลบ In-line Code | ตรวจสอบผ่าน `MessageCodeMasker` ต้องแปลงเป็น Semantic XML Tags ก่อนส่ง AI เสมอ |
| **Web Bridge หลุดการเชื่อมต่อ** | เบราว์เซอร์ค้างหรือหน้าเว็บ ChatGPT ปิด | ตรวจสอบผ่าน `/bridge/status` หาก userscript หลุด ให้ระบบหยุดรอ (No Timeout) จนกว่าจะต่อติด |
| **ตรวจพบตัวละครใหม่กลางคัน** | ผู้พูดตกสำรวจจาก Glossary | หยุดการแปลชั่วคราว รัน `prepare-glossary` / `prepare-whitelist` / `prepare-profiles` / `prepare-matrix` แล้วจึงรันต่อ |
| **ภาพในเกมไม่แสดงเป็นภาษาไทยหลังฉีด** | ชื่อไฟล์ใน `translated/` สะกดไม่ตรงกับต้นฉบับ หรือ Encryption Key ผิด | ตรวจสอบชื่อไฟล์ `.png` ว่าตรงกับภาพต้นฉบับทุกตัวอักษร และตรวจว่า `System.json` มี Encryption Key ครบถ้วน |
