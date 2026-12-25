# Agentic Translation Framework (ATF)
> **Enterprise-Grade Universal Game Localization & Agentic Pipeline**  
> *ระบบโครงร่างการแปลเกมและอัปเดตแพตช์อัตโนมัติสากล รองรับ RPG Maker MV/MZ, Ren'Py, Visual Novel, Unity และ Game Engines ทุกแพลตฟอร์ม*

---

## 📖 เกี่ยวกับโปรเจกต์ (Project Overview)

**Agentic Translation Framework (ATF)** เป็นระบบสถาปัตยกรรมการแปลเกมภาษาต่างประเทศ (เช่น ญี่ปุ่น, อังกฤษ) สู่ภาษาไทยอย่างสมบูรณ์แบบระดับวรรณกรรม (Literary Quality) โดยไม่ได้เน้นการแปลแบบตรงตัว (Word-by-word) แต่ใช้เทคโนโลยี **Agentic AI Workflow** ร่วมกับโมเดลจิตวิทยาและความสัมพันธ์ตัวละคร 4 มิติ (**TLAS: Target Language Adaptation System**)

ATF ถูกออกแบบภายใต้หลักการ **"Universal Framework Paradigm"** — ไม่ได้จำกัดการใช้งานอยู่กับเกมใดเกมหนึ่ง แต่สามารถนำไปใช้งาน (Plug-and-Play) กับโปรเจกต์เกมและแพตช์เกมเวอร์ชันใหม่ได้อย่างไร้รอยต่อ

```mermaid
graph LR
    Game["Game Data (RPG Maker / RenPy / CSV)"] --> Pre["Extract & Masking"]
    Pre --> TLAS["4D Relationship Matrix & Profiling"]
    TLAS --> Bridge["ChatGPT Web Bridge (Anti-Bot & Checkpoint)"]
    Bridge --> LQA["4D LQA & Smart Line Splitter"]
    LQA --> Inject["AST Injection & Game Deployment"]
```

---

## 🌟 จุดเด่นและคุณสมบัติหลัก (Key Features)

1. **4D TLAS Relationship Matrix & Character Profiling:**
   - วิเคราะห์สรรพนาม (คำเรียกตัวเอง, คำเรียกคู่สนทนา), ระดับความเป็นทางการ, หางเสียง (คะ/ค่ะ/ครับ), อารมณ์, และสถานะอำนาจทางสังคมแบบไดนามิกตามแต่ละคู่สนทนาและไทม์ไลน์เนื้อเรื่อง
2. **ChatGPT Web Bridge Technology:**
   - เชื่อมต่อโปรแกรมเข้ากับหน้าเว็บ ChatGPT (`chatgpt.com`) โดยตรงผ่าน Tampermonkey Userscript ทำให้สามารถใช้งานโมเดลชั้นนำ (o3, GPT-4o, GPT-5) ได้อย่างเต็มประสิทธิภาพโดย**ไม่มีค่าใช้จ่าย API Token** และไม่มีปัญหา API Timeout
3. **Zero-Loss Control Code Masking:**
   - แปลงรหัสควบคุมภายในเกม เช่น `\C[2]`, `\V[1]`, `\N[1]`, `\!`, `\.` ให้อยู่ในรูป Semantic XML Tags ป้องกันไม่ให้ AI แปลง ทำลาย หรือทำรหัสควบคุมสีและเสียงของเกมเพี้ยน
4. **Smart Thai Line Splitting (ป้องกันข้อความล้นกล่อง):**
   - ใช้อัลกอริทึมตัดแบ่งบรรทัดภาษาไทยอัจฉริยะ (อ้างอิงพจนานุกรมและกฎไวยากรณ์) ให้ตรงกับจำนวนบรรทัดของต้นฉบับ (Strict Line-Count Parity) ป้องกันตัวหนังสือตกขอบในเกม
5. **Differential CSV Alignment & 100% Legacy Preservation:**
   - สำหรับงานอัปเดตแพตช์เกมใหม่ ระบบจะตรวจจับเฉพาะบรรทัดใหม่ที่เพิ่มเข้ามา (Delta Rows) และปกป้องบทแปลเดิมไว้ 100% โดยไม่ส่งไปแปลซ้ำ
6. **Atomic State Checkpointing & Zero-Skip Guarantee:**
   - ระบบบันทึกความคืบหน้าลงดิสก์ทุก Batch งาน พร้อมระบบกู้คืนอัตโนมัติ (Resume) เมื่อเกิดข้อผิดพลาด ป้องกันข้อมูลสูญหาย 100%
7. **Photoshop Hybrid Image Localization & OCR Bridge (ADR-034):**
   - สแกนคัดแยกเฉพาะภาพที่มี Text จากภาพนับพันภาพในเกมอัตโนมัติ ตัด CG/Sprite ออก 100%
   - สกัดข้อความภาษาอังกฤษด้วย Deep Learning OCR ยุบรวมข้อความซ้ำเป็น Unique Spreadsheet ให้แปลเพียง 1 ครั้งต่อ 1 ข้อความ
   - รองรับการทำงานร่วมกับ Adobe Photoshop สำหรับผู้ใช้ที่ต้องการจัดวาง Typography และแต่งภาพด้วยตนเอง
   - ระบบ Re-encryption อัตโนมัติ แปลงภาพ `.png` ภาษาไทยกลับเป็นไฟล์เกม (`.rpgmvp`) ฉีดเข้าเกมจริงทันที

---

## 📁 โครงสร้างโปรเจกต์ (Directory Structure)

```text
Agentic Translation Framework (ATF)/
├── .agents/                 # AI Agent Skills, Rules & Project Memories
├── data/
│   ├── project_manifest.json# Manifest ที่ใช้งานอยู่ (สร้างโดย `atf.py setup`; ใช้ไฟล์อื่นได้ด้วย `--manifest`)
│   └── tlas/                # ฐานข้อมูล TLAS ค่าเริ่มต้น (โปรเจกต์จริงเขียนลง output_dir ตาม manifest — ADR-024)
├── docs/                    # ADR / SAD / SDD / USER_MANUAL.md
├── prompts/                 # แม่แบบ Prompt
├── templates/               # แม่แบบ taxonomy / sfx / dic glossary
├── src/atf/
│   ├── core/                # DisplayableEngine, ControlCodeMasker, SmartLineSplitter, LQA Auditor, GlossaryScanner, SceneContextManager
│   ├── renpy/               # ไปป์ไลน์เฉพาะ Ren'Py (prepare/export/mod packager/display auditor/image localizer)
│   └── tools/               # สคริปต์แต่ละ Stage ที่ atf.py เรียกใช้ (Bridge, Runner, Triad, Profiles, Glossary, Plugins, Images)
├── scripts/                 # check_zero_hardcode.py, audit_full_proof.py
├── qa/                      # QA harness และรายงาน baseline
├── tests/                   # ชุดทดสอบ
├── atf.py                   # Master Unified CLI
├── extract_game_plugins.py  # [RPGM] สกัดข้อความ UI จาก plugins.js + js/plugins/*.js ก่อน setup
├── renpy_prep.py            # [Ren'Py] เครื่องมือเตรียมเกมก่อน setup
└── translate.py             # ทางลัด = `python atf.py translate`
```

---

## ⚙️ สิ่งที่ต้องเตรียมพร้อม (Prerequisites)

1. **Python 3.10 ขึ้นไป** ([ดาวน์โหลด Python](https://www.python.org/downloads/))
2. **เว็บเบราว์เซอร์** (Google Chrome, Microsoft Edge หรือ Brave)
3. **ส่วนขยายเบราว์เซอร์ Tampermonkey** ([ติดตั้ง Tampermonkey](https://www.tampermonkey.net/))
4. **บัญชี OpenAI ChatGPT** (เข้าสู่ระบบที่ [chatgpt.com](https://chatgpt.com))

---

## 🚀 วิธีการติดตั้ง (Installation Guide)

### ขั้นที่ 1: Clone Repository
เปิด Terminal (PowerShell หรือ CMD) แล้วรันคำสั่ง:
```bash
git clone https://github.com/xxshining01/Agentic_Translation_Framwork.git
cd Agentic_Translation_Framwork
```

### ขั้นที่ 2: สร้างและเปิดใช้งาน Virtual Environment (แนะนำ)
- **PowerShell:**
  ```powershell
  python -m venv venv
  .\venv\Scripts\Activate.ps1
  ```
- **Command Prompt (CMD):**
  ```cmd
  python -m venv venv
  venv\Scripts\activate.bat
  ```

### ขั้นที่ 3: ติดตั้ง Dependencies
```bash
pip install -r requirements.txt
```

### ขั้นที่ 4: ติดตั้ง Tampermonkey Userscript
1. เปิดเว็บเบราว์เซอร์ เข้าสู่ส่วนขยาย **Tampermonkey**
2. เลือก **Create a new script** (สร้างสคริปต์ใหม่)
3. คัดลอกโค้ดทั้งหมดจากไฟล์:
   ```text
   src/atf/tools/atf_chatgpt_userscript.user.js
   ```
4. วางลงในช่องแก้ไขของ Tampermonkey แล้วกด **Ctrl + S** เพื่อบันทึก
5. เปิดแท็บหน้าเว็บ `https://chatgpt.com` ค้างไว้ จะเห็นเมนูสถานะของ ATF แสดงขึ้นที่มุมจอ

---

## 🧭 คู่มือการใช้งานระบบ (User Manual & Execution Workflow)

> 💡 **คู่มือฉบับสมบูรณ์อย่างเป็นทางการ (Official Complete Manual):**  
> ตรวจสอบเอกสารฉบับเต็มที่แยกส่วนคำสั่งและการทำงานเชิงลึกอย่างละเอียดได้ที่ 👉 **[[คู่มือการใช้งานระบบ ATF (docs/USER_MANUAL.md)]](file:///d:/Agentic%20Translation%20Framework%20(ATF)%20Project/docs/USER_MANUAL.md)**
> - **หมวดที่ 1:** ส่วนการสั่งทำงานด่วน (Operational Cheatsheet: ตารางคำสั่งพร้อมรันทั้ง PowerShell และ CMD)
> - **หมวดที่ 2:** ส่วนอธิบายรายละเอียดเชิงลึก (System Mechanics & Architecture: ADR-035, SFX, 5D LQA)

---

### ⚡ สรุปลำดับการสั่งทำงานด่วน (Quick Start Pipeline)

```mermaid
flowchart LR
    S1["1. python atf.py setup<br>(ตั้งค่า Workspace)"] --> S2["2. python atf.py bridge<br>(เชื่อมต่อ ChatGPT)"]
    S2 --> S3["3. python atf.py prepare-all<br>(เตรียมข้อมูลครบวงจร)"]
    S3 --> S4["4. python atf.py translate<br>(สั่งรันการแปลต่อเนื่อง)"]
    S4 --> S5["5. python atf.py verify<br>(ตรวจ LQA 8 มิติ)"]
    S5 --> S6["6. python atf.py export<br>(ส่งออกแพตช์เกม)"]
    
    style S1 fill:#f6f8fa,stroke:#0969da
    style S2 fill:#f6f8fa,stroke:#0969da
    style S3 fill:#ddf4ff,stroke:#0969da,stroke-width:2px
    style S4 fill:#ddf4ff,stroke:#0969da,stroke-width:2px
    style S5 fill:#f6f8fa,stroke:#0969da
    style S6 fill:#f6f8fa,stroke:#0969da
```

#### ขั้นตอนที่ 1: ตั้งค่า Workspace และตำแหน่งไฟล์เกม:
```bash
python atf.py ui                    # หน้าต่างโปรแกรม (หรือดับเบิลคลิก ATF.bat) ไม่ต้องพิมพ์คำสั่ง
python atf.py setup
```

#### ขั้นตอนที่ 2: เปิดสะพานเชื่อมต่อ ChatGPT Web Bridge (เปิดหน้าต่าง Terminal แยก):
```bash
python atf.py bridge
```

#### ขั้นตอนที่ 3: สั่งเตรียมข้อมูลทั้งเกมครบวงจรในคำสั่งเดียว (สแกนชื่อ, ศัพท์, ฉาก, เมทริกซ์, สร้างตาราง 10 คอลัมน์):
```bash
python atf.py prepare-all
```

#### ขั้นตอนที่ 4: สั่งรันการแปลเกม:
- **โหมดจำลองออฟไลน์ (Dry-Run ทดสอบระบบ):**
  ```bash
  python atf.py translate --dry-run
  ```
- **โหมดรันแปลจริงต่อเนื่องทั้งเรื่อง:**
  ```bash
  python atf.py translate
  ```

#### ขั้นตอนที่ 5: ตรวจสอบความถูกต้องและคุณภาพ LQA 8 มิติ:
```bash
python atf.py verify
```

#### ขั้นตอนที่ 6: ฉีดคำแปล UI เมนู และส่งออกไฟล์แพตช์เกม:
```bash
# แปลข้อความ UI ของปลั๊กอิน (plugins_texts.csv) — ทำก่อนหรือหลังบทสนทนาก็ได้
python atf.py translate --plugins

# ฉีดคำแปลเมนูเข้า www/js/plugins.js
python atf.py plugins --inject

# RPG Maker: เขียนคำแปลกลับลง raw_pre_csv (5 คอลัมน์) เพื่อนำไป Inject ผ่าน Translator++
python atf.py export
```

> **RPG Maker:** ATF ไม่ได้อ่าน/เขียน `www/data/*.json` เอง — ต้นทางคือ CSV 5 คอลัมน์ (`raw_pre_csv`) จาก Translator++ และ `export` เขียนคำแปลกลับลงไฟล์เดียวกัน การสร้างไฟล์เกมขั้นสุดท้ายทำใน Translator++

---

### 🟡 CASE B: อัปเดตแพตช์เวอร์ชันใหม่ (Patch Version Update)

ATF ไม่มีคำสั่งเฉพาะสำหรับ Delta — ใช้ขั้นตอนปกติซ้ำบน CSV เวอร์ชันใหม่ (แถวที่แปลแล้วถูกเก็บไว้ แถวว่างคือคิวแปล):

```bash
python atf.py setup                 # ชี้ raw_pre_csv / game_data_directory ไปที่เวอร์ชันใหม่
python atf.py prepare-scenes        # สกัดฉากใหม่ (scene packets)
python atf.py prepare-glossary      # สกัดชื่อ/ไอเทม/สถานที่ใหม่จากตัวเกม
python atf.py translate-glossary    # แปลศัพท์ใหม่ใน Glossary
python atf.py prepare-whitelist     # คัดตัวละครใหม่
python atf.py prepare-triad         # วิเคราะห์ Speaker/Listener ของฉากใหม่
python atf.py prepare-profiles      # อัปเดตโปรไฟล์ตัวละคร
python atf.py prepare-matrix        # อัปเดตตารางสรรพนาม
python atf.py prepare-table         # ประกอบตาราง 10 คอลัมน์ใหม่
python atf.py translate --empty-only  # แปลเฉพาะแถวที่ยังว่าง
```

---

### 🏁 การตรวจสอบคุณภาพและนำเข้าเกม (Convergence Phases)

| งาน | คำสั่ง |
| :--- | :--- |
| ตรวจ LQA ทั้งตาราง | `python atf.py verify` |
| แปลซ่อมแถวที่สรรพนาม/Triad ผิด | `python atf.py translate --repair-pronouns` |
| ตัดบรรทัดภาษาไทย + คืนรหัสควบคุม | ทำอัตโนมัติใน `translate` (SmartLineSplitter + Unmasker); ซ่อมย้อนหลัง: `python src/atf/core/smart_line_splitter.py --file <csv> --checkpoint <checkpoint.json> --dry-run` |
| ฉีดคำแปล UI ปลั๊กอิน | `python atf.py plugins --inject` |
| ส่งออก CSV แพตช์ (RPGM) | `python atf.py export` แล้ว Inject ผ่าน Translator++ |

---

### 🖼️ การแปลภาพกราฟิกในเกม (Image Localization: Photoshop Hybrid Workflow)

- **Ren'Py:** `python atf.py images --scan` แล้ว `python atf.py images --push`
- **RPG Maker:** ใช้ `src/atf/tools/image_chat_localizer.py` (ADR-026 ถึง ADR-034)

```bash
python src/atf/tools/image_chat_localizer.py scan --decrypt          # คัดเฉพาะภาพที่มีตัวอักษร
python src/atf/tools/image_chat_localizer.py catalog --rebuild       # OCR ลงตาราง
python src/atf/tools/image_chat_localizer.py repair                  # ซ่อมคำผิดจาก OCR
python src/atf/tools/image_chat_localizer.py dedupe                  # ยุบข้อความซ้ำเป็น unique_dialogues.csv
python src/atf/tools/image_chat_localizer.py propagate               # กระจายคำแปลกลับทุกภาพ
python src/atf/tools/image_chat_localizer.py render                  # (ทางเลือก) วาดข้อความไทยลงภาพอัตโนมัติ
python src/atf/tools/image_chat_localizer.py encrypt --folder pictures  # .png -> .rpgmvp เข้าเกม
```
คำสั่งย่อยอื่น: `decrypt`, `clean`, `sync` (ดู `--help`)

---

## 📋 สรุปคำสั่งที่ใช้งานบ่อย (Cheat Sheet)

ตารางคำสั่งครบทุกตัว (PowerShell และ CMD) อยู่ที่ [USER_MANUAL.md หมวด 9](docs/USER_MANUAL.md)

| การทำงาน | คำสั่ง |
| :--- | :--- |
| ตั้งค่า Manifest | `python atf.py setup` |
| เปิด Bridge Server | `python atf.py bridge` |
| สกัด UI ปลั๊กอิน (RPGM) | `python extract_game_plugins.py` หรือ `python atf.py plugins --extract` |
| เตรียมข้อมูลครบทุก Stage | `python atf.py prepare-all` |
| เริ่มแปล (ทั้งหมด / เฉพาะแถวว่าง / UI ปลั๊กอิน) | `python atf.py translate` / `--empty-only` / `--plugins` |
| ตรวจ LQA | `python atf.py verify` |
| ฉีดคำแปลเข้า plugins.js | `python atf.py plugins --inject` |
| ส่งออกแพตช์ | `python atf.py export` |
| เฝ้าโพรเซสที่กำลังรัน | `python atf.py watchdog` |
| ใช้ Manifest อื่น | `python atf.py --manifest <path> <command>` |

---

## 🛠️ การแก้ไขปัญหาที่พบบ่อย (Troubleshooting)

- **Userscript ไม่เชื่อมต่อกับ Bridge Server:**
  - ตรวจสอบว่าได้รัน `python atf.py bridge` อยู่หรือไม่
  - เปิดเบราว์เซอร์ไปที่ `http://127.0.0.1:8765/bridge/status` ต้องแสดงผล JSON สถานะปกติ
  - ตรวจสอบว่าเปิดแท็บ `https://chatgpt.com` อยู่และส่วนขยาย Tampermonkey เปิดทำงาน
- **Control Codes ในเกมหลุดสีหรือเสียหาย / ข้อความไทยล้นกล่อง:**
  - `translate` ใช้ `MessageCodeMasker` และ `SmartLineSplitter` ให้อัตโนมัติ; ซ่อมไฟล์ที่แปลแล้วด้วย `python src/atf/core/smart_line_splitter.py --file <csv> --dry-run` ก่อน แล้วรันจริงเมื่อผลถูกต้อง

---

## 📚 เอกสารสถาปัตยกรรม (Architecture References)

- [Architecture Index (ดัชนีสถาปัตยกรรม)](docs/ARCHITECTURE_INDEX.md)
- [ADR-024: Target Workspace Isolation](docs/adr/ADR-024-Target-Workspace-Isolation-and-Patch-Asset-Separation.md)
- [ADR-023: Dialogue-Corroborated Place Entity Extraction](docs/adr/ADR-023-Dialogue-Corroborated-Place-Entity-Extraction.md)
- [SAD-013: RPG Maker MV Plugin Localization Pipeline](docs/architecture/SAD-013-RPG-Maker-MV-Plugin-Localization-Pipeline.md)
- [SDD-014: Untranslated Queue Filter & Checkpoint Sync](docs/design/SDD-014-Untranslated-Queue-Filter-and-Checkpoint-Sync-Specification.md)

---

## 📄 License
This project is licensed under the MIT License - see the LICENSE file for details.
