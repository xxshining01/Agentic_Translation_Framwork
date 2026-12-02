# คู่มือการใช้งานระบบ Agentic Translation Framework (ATF User Manual)
> **Enterprise-Grade Universal Game Localization & Agentic Pipeline v2.0**  
> คู่มือปฏิบัติการฉบับรวมศูนย์ (Single Master Manual): รวบรวมขั้นตอนการทำงานครบวงจรตั้งแต่การสร้าง Workspace, เชื่อมต่อ ChatGPT Bridge, สกัดและวิเคราะห์บริบทเกม, สั่งรันการแปล, จนถึงการตรวจสอบ LQA และแพตช์คืนเกม

---

## 📑 สารบัญ (Table of Contents)
- [1. สิ่งที่ต้องเตรียมพร้อม (Prerequisites)](#1-สิ่งที่ต้องเตรียมพร้อม-prerequisites)
- [2. ผังขั้นตอนการทำงานครบวงจร (Complete Pipeline Workflow)](#2-ผังขั้นตอนการทำงานครบวงจร-complete-pipeline-workflow)
- [3. ขั้นตอนที่ 1: ตั้งค่าพื้นที่ทำงานและโปรเจกต์ (Workspace & Manifest Setup)](#3-ขั้นตอนที่-1-ตั้งค่าพื้นที่ทำงานและโปรเจกต์-workspace--manifest-setup)
  - [3.0 สำหรับ RPG Maker: สกัดข้อความ UI จากปลั๊กอิน (`extract_game_plugins.py`)](#30-สำหรับ-rpg-maker-สกัดข้อความ-ui-จากปลั๊กอิน-extract_game_pluginspy)
  - [3.1 การจับคู่ตำแหน่งไฟล์และสร้าง Project Manifest (`atf.py setup`)](#31-การจับคู่ตำแหน่งไฟล์และสร้าง-project-manifest-atfpy-setup)
  - [3.2 สำหรับ Ren'Py: ตรวจสอบและครอบ `_("...")` + Generate Translations (`prepare-audit`)](#32-สำหรับ-renpy-ตรวจสอบและครอบ-_-และ-generate-translations-prepare-audit)
- [4. ขั้นตอนที่ 2: เชื่อมต่อ ChatGPT Web Bridge (Web Bridge Setup)](#4-ขั้นตอนที่-2-เชื่อมต่อ-chatgpt-web-bridge-web-bridge-setup)
- [5. ขั้นตอนที่ 3: เตรียมข้อมูลบทสนทนาและบริบทเกม (Preparation Pipeline & Table Maintenance)](#5-ขั้นตอนที่-3-เตรียมข้อมูลบทสนทนาและบริบทเกม-preparation-pipeline--table-maintenance)
  - [5.1 รันเตรียมข้อมูลแบบอัตโนมัติครบ 8 ขั้นตอน (One-Command Automation - แนะนำ)](#51-รันเตรียมข้อมูลแบบอัตโนมัติครบ-8-ขั้นตอน-one-command-automation---แนะนำ)
  - [5.2 รันแยกทีละขั้นตอน (Step-by-Step Manual Execution)](#52-รันแยกทีละขั้นตอน-step-by-step-manual-execution)
  - [5.3 การล้างและบำรุงรักษาตารางแปล (`clean-table`)](#53-การล้างและบำรุงรักษาตารางแปล-clean-table)
- [6. ขั้นตอนที่ 4: สั่งรันการแปลเกม (Translation Runner)](#6-ขั้นตอนที่-4-สั่งรันการแปลเกม-translation-runner)
- [7. ขั้นตอนที่ 5: ตรวจสอบคุณภาพและความสมบูรณ์ 8 มิติ (8D LQA Audit & Verification)](#7-ขั้นตอนที่-5-ตรวจสอบคุณภาพและความสมบูรณ์-8-มิติ-8d-lqa-audit--verification)
- [8. ขั้นตอนที่ 6: ส่งออกแพตช์และแพ็กเกจม็อดคืนเกม (Game Patch & Mod Deployment)](#8-ขั้นตอนที่-6-ส่งออกแพตช์และแพ็กเกจม็อดคืนเกม-game-patch--mod-deployment)
- [9. ตารางสรุปคำสั่งด่วน (Command Cheat Sheet)](#9-ตารางสรุปคำสั่งด่วน-command-cheat-sheet)

---

## 1. สิ่งที่ต้องเตรียมพร้อม (Prerequisites)

1. **Python 3.10 ขึ้นไป**
   - ตรวจสอบด้วยคำสั่ง: `python --version`
2. **ติดตั้งไลบรารีที่จำเป็น (Dependencies):**
   - **PowerShell / CMD:**
     ```bash
     pip install -r requirements.txt
     ```
   - *(สำหรับ Ren'Py Mod Packager)* หากต้องการให้ `export` คอมไพล์ `Thai_mod_Uninstall.exe` อัตโนมัติ ให้ติดตั้ง PyInstaller ด้วย: `pip install pyinstaller`
3. **เว็บเบราว์เซอร์** (Chrome, Edge หรือ Brave)
4. **ส่วนขยาย Tampermonkey** (ติดตั้งจาก [tampermonkey.net](https://www.tampermonkey.net/))
5. **บัญชี OpenAI ChatGPT** (เข้าสู่ระบบที่ [chatgpt.com](https://chatgpt.com))
6. **สำหรับโปรเจกต์ Ren'Py เพิ่มเติม:**
   - **Ren'Py SDK** (สำหรับสั่ง `Generate Translations` สร้างโฟลเดอร์ `game/tl/Thai/`)
   - *(ทางเลือก)* ไฟล์ภาพหน้าปก Donate ชื่อ `CoffeeMe_Donation.jpg` วางไว้ที่ Root Directory ของ ATF สำหรับฝังหน้าต่าง Splash ก่อนเข้าเกมในขั้นตอน `export`

---

## 2. ผังขั้นตอนการทำงานครบวงจร (Complete Pipeline Workflow)

```mermaid
flowchart TD
    Setup["1. Setup Workspace<br/>(python atf.py setup)<br/>Auto-detect RPG Maker / Ren'Py"] --> PreRenpy{"เป็นเกม Ren'Py?"}
    PreRenpy -- ใช่ --> Audit["1b. Ren'Py Pre-SDK Audit<br/>(python atf.py prepare-audit)<br/>+ Ren'Py SDK Generate Translations"]
    PreRenpy -- ไม่ใช่ --> Bridge["2. ChatGPT Web Bridge<br/>(python atf.py bridge)"]
    Audit --> Bridge
    Bridge --> Prep["3. Automated Preparation<br/>(python atf.py prepare-all)"]
    subgraph Prep_Detail["รายละเอียดการเตรียมข้อมูล"]
        P1["Scan Speakers / Scenes"] --> P2["Master Glossary & Whitelist"]
        P2 --> P3["Triad & Scene Packets"]
        P3 --> P4["Profiles & Demographic Matrix"]
        P4 --> P5["10-Column Localization Table<br/>(Triad & Game Shielding)"]
    end
    Prep --> Trans["4. Translation Execution<br/>(python atf.py translate)"]
    Trans --> AuditLQA["5. 8D LQA & Ground Truth Audit<br/>(python atf.py verify)"]
    AuditLQA --> Patch["6. Patch / Mod Deployment<br/>(python atf.py export)<br/>RPGM: CSV + plugins.js | Ren'Py: tl/*.rpy + Mod ZIP"]
```

---

## 3. ขั้นตอนที่ 1: ตั้งค่าพื้นที่ทำงานและโปรเจกต์ (Workspace & Manifest Setup)

### 3.0 สำหรับ RPG Maker: สกัดข้อความ UI จากปลั๊กอิน (`extract_game_plugins.py`)
> 💡 **สำหรับโปรเจกต์ RPG Maker ใหม่ที่ยังไม่มีไฟล์ `plugins_texts.csv`:** *(โปรเจกต์ Ren'Py ข้ามขั้นตอนนี้ไปทำข้อ 3.1 ได้เลย)*  
> คุณสามารถใช้เครื่องมือสกัดอิสระ (Standalone Extractor) เพื่อดึงข้อความเมนู UI จากทุกไฟล์ใน `/js` (`plugins.js` และ `plugins/*.js`) ออกมาเป็นไฟล์ตารางก่อนเริ่มโปรเจกต์:

- **PowerShell / CMD:**
  ```bash
  python extract_game_plugins.py
  ```
- **ขั้นตอนการทำงานของโปรแกรม:**
  1. โปรแกรมจะถามหาโฟลเดอร์เกมต้นทาง: ให้ระบุพาธหรือลากโฟลเดอร์เกมมาวางในเทอร์มินัล
  2. ระบบจะตรวจหาโฟลเดอร์ `/js` อัตโนมัติ และสแกนสกัดข้อความภาษาธรรมชาติและคำสั่ง UI ออกจากปลั๊กอินทุกตัว
  3. เมื่อสกัดเสร็จแล้ว ระบบจะถามหาตำแหน่งสำหรับวางไฟล์ `plugins_texts.csv` (กด Enter เพื่อบันทึกที่ `data/plugins_texts.csv`)

---

### 3.1 การจับคู่ตำแหน่งไฟล์และสร้าง Project Manifest (`atf.py setup`)

เครื่องมือตั้งค่าจะตรวจจับเอนจิน (`rpgm` หรือ `renpy`) และค้นหาตำแหน่งไฟล์ของเกมอัตโนมัติ:
- **กรณี RPG Maker (`engine: "rpgm"`):**
  - โฟลเดอร์เกมเป้าหมาย, โฟลเดอร์ `www/data` หรือ `data`, สคริปต์ `plugins.js`, ไฟล์ตารางข้อความต้นฉบับ (`raw_pre_csv`), ไฟล์ `plugins_texts.csv`, และโฟลเดอร์ผลลัพธ์ (`output_dir`)
- **กรณี Ren'Py (`engine: "renpy"`):**
  - โฟลเดอร์เกมหลัก และระบบจะตรวจหาโฟลเดอร์ `game/` (`renpy_game_dir`) และ `game/tl/Thai/` (`renpy_tl_dir`) อัตโนมัติ โดย**ไม่จำเป็นต้องมี `raw_pre_csv`**
  - โฟลเดอร์ผลลัพธ์ (`output_dir`)

### คำสั่งรันตั้งค่า Workspace:
- **PowerShell:**
  ```powershell
  python atf.py setup
  ```
- **CMD:**
  ```cmd
  python atf.py setup
  ```
*ผลลัพธ์:* ระบบจะบันทึกการตั้งค่าทั้งหมดลงใน `data/project_manifest.json` ซึ่งทุกโมดูลในระบบจะใช้เป็นค่าอ้างอิงอัตโนมัติ

---

### 3.2 สำหรับ Ren'Py: ตรวจสอบและครอบ `_("...")` + Generate Translations (`prepare-audit`)
> 💡 **เฉพาะเอนจิน Ren'Py:** ก่อนรัน `prepare-all` แนะนำให้เตรียมสคริปต์ `.rpy` ของเกมให้พร้อมแปล 100% ตามลำดับนี้:
1. *(แนะนำ)* เพิ่มปุ่มเลือกภาษาไทยใน `game/screens.rpy` (เช่น `textbutton _("Thai") action Language("Thai")`) เพื่อให้ผู้เล่นสลับภาษาในหน้า Preferences ได้
2. รันสคริปต์ตรวจสอบและครอบ `_("...")` ให้ข้อความ UI/Screen ที่ตกหล่นในไฟล์ `.rpy`:
   - **ตรวจดูรายงานอย่างเดียว (ยังไม่แก้ไฟล์):** `python atf.py prepare-audit --audit-only`
   - **ตรวจและครอบ `_("...")` พร้อมสำรองไฟล์ต้นฉบับอัตโนมัติ:** `python atf.py prepare-audit`
   *(ไฟล์ต้นฉบับก่อนแก้จะถูกสำรองไว้ที่ `<output_dir>/backups/scripts/` เพื่อใช้รวมและคืนค่าใน Mod Package)*
3. เปิด **Ren'Py SDK** เลือกโปรเจกต์เกม แล้วกด **Generate Translations** โดยตั้งชื่อภาษาเป็น `Thai` เพื่อให้ได้ไฟล์ `game/tl/Thai/*.rpy` ครบทั้งเกม
4. หากเพิ่งสร้าง `game/tl/Thai/` ใหม่หลังจากรัน `setup` ไปแล้ว ให้ตรวจสอบใน `data/project_manifest.json` ว่า `renpy_tl_dir` ชี้ไปยัง `.../game/tl/Thai` ถูกต้องแล้ว (หรือรัน `python atf.py setup` ซ้ำอีกครั้ง)

---

## 4. ขั้นตอนที่ 2: เชื่อมต่อ ChatGPT Web Bridge (Web Bridge Setup)

> 💡 **หมายเหตุสำคัญทางสถาปัตยกรรม:**  
> คำสั่ง `atf.py bridge` เป็น **บริการทางเทคนิคอิสระ (Standalone Infrastructure Service)** ไม่ได้เป็นกระบวนการบังคับในท่อ คุณสามารถเปิดเซิร์ฟเวอร์ Bridge เมื่อใดก็ได้ตามที่ต้องการใช้งาน AI (เช่น ตอนให้ ChatGPT วิเคราะห์บุคลิกตัวละครในขั้นตอน `prepare-profiles` หรือตอนรันการแปลใน `translate`)

เทคโนโลยี **ChatGPT Web Bridge** ช่วยให้เชื่อมต่อโปรแกรมเข้ากับหน้าเว็บ `chatgpt.com` โดยตรงผ่าน Tampermonkey Userscript ทำให้ใช้งานโมเดลเรือธง (GPT-4o, o3, GPT-5) ได้ต่อเนื่องโดย **ไม่มีค่าใช้จ่าย API Token** และไม่มี Timeout

### วิธีการเปิดใช้งาน:
1. **ติดตั้ง Userscript ใน Tampermonkey:**
   - คัดลอกโค้ดทั้งหมดจากไฟล์: [atf_chatgpt_userscript.user.js](file:///d:/Agentic%20Translation%20Framework%20(ATF)%20Project/src/atf/tools/atf_chatgpt_userscript.user.js)
   - ไปที่ Tampermonkey Dashboard -> สร้าง New Script -> วางโค้ดและกดบันทึก (Save)
2. **เปิดหน้าเว็บ ChatGPT:**
   - เปิดเบราว์เซอร์ไปที่ `https://chatgpt.com` และล็อกอินบัญชีของคุณค้างไว้
   - สังเกตแถบสถานะ Userscript ที่มุมจอ จะต้องขึ้นพร้อมเชื่อมต่อ
3. **เปิดเซิร์ฟเวอร์ Bridge Server (เปิดหน้าต่าง Terminal แยกค้างไว้ 1 หน้าต่าง):**
   - **PowerShell / CMD:**
     ```bash
     python atf.py bridge
     ```
   *หน้าต่างนี้จะรันรอรับ-ส่งข้อความระหว่าง Python และ Web Browser ตลอดการทำงาน*

---

## 5. ขั้นตอนที่ 3: เตรียมข้อมูลบทสนทนาและบริบทเกม (Preparation Pipeline & Table Maintenance)

การเตรียมข้อมูลของระบบถูกออกแบบให้เป็น **การวิเคราะห์บริบทเกมอัตโนมัติแท้จริง (True Universal Game Analyzer)** โดยแบ่งออกเป็น 8 ขั้นตอนย่อยอย่างเป็นระบบ ปราศจาก Hardcode ข้อมูลเกมเก่า 100%:

### 5.1 รันเตรียมข้อมูลแบบอัตโนมัติครบ 8 ขั้นตอน (One-Command Automation - แนะนำ)
คำสั่งเดียวจะรันต่อเนื่องครบทั้ง 8 ขั้นตอนหลัก (3a ถึง 3h) โดย**รองรับทั้งเอนจิน RPG Maker และ Ren'Py อัตโนมัติ**ตามค่า `engine` ใน `project_manifest.json`:
- **PowerShell / CMD:**
  ```bash
  python atf.py prepare-all
  ```
*(หากเปิด `atf.py bridge` ไว้ ระบบจะเรียกใช้ ChatGPT วิเคราะห์โปรไฟล์ตัวละครเชิงลึกให้อัตโนมัติ หาก Bridge ออฟไลน์ ระบบจะสร้าง Baseline Profile ที่เป็นกลางไว้ให้)*

---

### 5.2 รันแยกทีละขั้นตอน (Step-by-Step Manual Execution)
หากต้องการรันเพื่อตรวจสอบผลลัพธ์ทีละส่วน สามารถรันคำสั่งย่อยตามสเต็ป 3a ถึง 3h ได้ดังนี้:

#### [3a] สกัดฉากและ Event Continuity (`prepare-scenes`)
สกัดโครงสร้างฉาก ลำดับ Event Flow และจับคู่ช้อยส์ตัวเลือก เพื่อจัดกลุ่ม Dialogue ให้ไม่ขาดตอน:
- **คำสั่ง:** `python atf.py prepare-scenes`
- **ผลลัพธ์:** `<output_dir>/tlas/scene_packets.json`

#### [3b] สกัด Master Glossary จากตัวเกมจริง (`prepare-glossary`)
สกัดชื่อตัวละคร, ไอเทม, สถานที่, สกิล และคำสั่ง UI จากฐานข้อมูลเกมจริง (`Actors.json`, `Items.json`, `Skills.json`, etc.) และดึงคำแปลจาก Baseline ที่ผู้ใช้กำหนดใน `setup` (ถ้ามี):
- **คำสั่ง:** `python atf.py prepare-glossary`
- **ผลลัพธ์:** `<output_dir>/tlas/tlas_glossary.json`

#### [3b.2 - AI] แปลคำศัพท์และชื่อเฉพาะใน Master Glossary ด้วย ChatGPT (`translate-glossary`)
ส่งชื่อตัวละคร สถานที่ และคำสั่งระบบใน `tlas_glossary.json` ไปให้ ChatGPT ช่วยแปลและทับศัพท์เป็นภาษาไทยระดับวรรณกรรม พร้อมบันทึกล็อกคำแปลไทย 1:1 กลับลงใน Glossary ทันที (ผู้ใช้สามารถเปิดตรวจแก้ชื่อที่ต้องการล็อกได้ก่อนเริ่มวิเคราะห์ตัวละคร):
- **คำสั่ง:** `python atf.py translate-glossary`
- **ผลลัพธ์:** อัปเดตฟิลด์ `"th"` ใน `<output_dir>/tlas/tlas_glossary.json` ครบถ้วน 100%

#### [3c] คัดกรอง Character Whitelist (`prepare-whitelist`)
วิเคราะห์ความถี่และบทบาทของตัวละคร เพื่อคัดแยกว่า "ใครควรถูกนำไปสร้าง Character Profile" (Core/Secondary) และใครเป็น "Ambient NPC" (Clean Passthrough ตาม ADR-035):
- **คำสั่ง:** `python atf.py prepare-whitelist`
- **ผลลัพธ์:** `<output_dir>/tlas/character_whitelist.json`

#### [3d-1] วิเคราะห์ Conversational Triad ตามฉากด้วย AI (`prepare-triad`)
วิเคราะห์คู่สนทนาและทิศทางการพูด (Speaker $\rightarrow$ Listener, Third_Person, Role) ทีละฉากด้วย AI ภายใต้กฎเหล็ก:
- **Strict Scene Isolation (ซีนใครซีนมัน):** กักบริเวณผู้ฟังให้อยู่เฉพาะตัวละครที่ปรากฏตัวในฉากนั้นจริง ป้องกันตัวละครจากฉากอื่นรั่วไหล 100%
- **Contiguous Multi-Batch Context Memory:** กรณีฉากยาวเกินขนาดแบตช์ ระบบจะส่งประโยคก่อนหน้าของ *ฉากเดียวกัน* เข้าไปเป็นบริบทต่อเนื่อง
- **คำสั่ง:** `python atf.py prepare-triad` (หรือทางลัด `python atf.py triad`)
- **ผลลัพธ์:** `<output_dir>/tlas/triad_resolution_map.json` และ checkpoint ใน `<output_dir>/tlas/checkpoints/`

#### [3d-2] สังเคราะห์ Character Profiles ด้วย ChatGPT (`prepare-profiles`)
รวบรวมคลังบทสนทนา 3 มิติ (Spoken, Addressed, Mentioned) ของแต่ละตัวละครจาก Triad Map ส่งไปให้ ChatGPT วิเคราะห์อัตลักษณ์ เพศ วัย บุคลิกภาพ และความสัมพันธ์แบบ Character-Centric ทีละตัวละคร แม่นยำ 100% ไร้ Unknown ไร้ Hardcode:
- **คำสั่ง:** `python atf.py prepare-profiles`
- **ผลลัพธ์:** `<output_dir>/tlas/profiles/<Character_Name>.json` และ checkpoint ใน `<output_dir>/tlas/checkpoints/`

#### [3e] สร้างตารางสรรพนามคู่สนทนาและ Demographic Matrix (`prepare-matrix`)
นำข้อมูล Profile ที่วิเคราะห์ได้มาประมวลผลเป็น Specific Pairwise Rules (Speaker $\rightarrow$ Listener) และสร้าง Demographic Identity Rules:
- **คำสั่ง:** `python atf.py prepare-matrix`
- **ผลลัพธ์:** `<output_dir>/tlas/global_pronoun_matrix.json`

#### [3f] สกัด Onomatopoeia และ Custom Dictionary (`prepare-sfx-dic`)
สแกนข้อความบทสนทนาจริงเพื่อจับคู่เสียงเอฟเฟกต์ตามบริบทฉาก (`sfx_glossary.json`) และสกัดคำเฉพาะ/แสลงที่ปรากฏซ้ำ (`dic_glossary.json`):
- **คำสั่ง:** `python atf.py prepare-sfx-dic`
- **ผลลัพธ์:** `<output_dir>/tlas/sfx_glossary.json` และ `<output_dir>/tlas/dic_glossary.json`

#### [3g] สร้างตารางแปล 10 มิติ (`prepare-table`)
ประกอบตารางมาตรฐาน 10 คอลัมน์ (`Original, Initial, Displayable, Role, Speaker, Listener, Third_Person, Filename, Row, Note`) พร้อมระบบ **Game Shielding** สกัดกั้นโค้ดและสวิตช์ระบบ (`Displayable: No`):
- **คำสั่ง:** `python atf.py prepare-table`
- **ผลลัพธ์:** `<output_dir>/<Game>_enriched.csv`

#### [3h] สร้าง Taxonomy ประจำเกม (`prepare-taxonomy`)
สร้างไฟล์ `taxonomy.json` สำหรับเกมใหม่โดยเฉพาะ จากแม่แบบสากล `templates/taxonomy.template.json` เพื่อให้พร้อมสำหรับระบุแท็กบริบทเฉพาะเกม:
- **คำสั่ง:** `python atf.py prepare-taxonomy`
- **ผลลัพธ์:** `<output_dir>/tlas/taxonomy.json`

---

### 5.3 การล้างและบำรุงรักษาตารางแปล (`clean-table`)
เมื่อต้องการทำความสะอาดตารางแปลที่อาจมีคำแปลเสียหาย/ปนภาษาญี่ปุ่น หรือต้องการล้างผลแปลทั้งหมดเพื่อเริ่มต้นแปลใหม่จาก 0:

1. **ล้างเฉพาะแถวคำแปลที่ผิดพลาด / ซ่อมแซมแท็ก (`clean-table`):**
   - ลบแท็กชื่อซ้ำซ้อน, ถอด Speaker Tag ที่หลุดเข้าไปในบรรทัดคำบรรยาย, แปลงเครื่องหมายหยุด/จุดไข่ปลา, และล้างเฉพาะแถวที่ปนภาษาญี่ปุ่นออกให้เป็นค่าว่าง (คงแถวภาษาไทยที่ถูกต้องและแถว `Displayable: No` ไว้ 100%)
   - **PowerShell / CMD:**
     ```bash
     python atf.py clean-table
     ```
2. **ล้างผลแปลทั้งหมดเพื่อเริ่มแปลใหม่ตั้งแต่ต้น (`clean-table --reset-all`):**
   - ล้างคอลัมน์ `Initial` เป็นค่าว่างเฉพาะแถวที่ `Displayable == 'Yes'` ทั้งในไฟล์บทสนทนา (`_enriched.csv`) และไฟล์ปลั๊กอิน (`plugins_texts.csv`) พร้อมรีเซ็ต `chatgpt_translation_checkpoint.json` (คงค่า `Initial = Original` สำหรับแถว `Displayable == 'No'` ไว้ 100%)
   - **PowerShell / CMD:**
     ```bash
     python atf.py clean-table --reset-all
     ```

---

## 6. ขั้นตอนที่ 4: สั่งรันการแปลเกม (Translation Runner)

ระบบแปลมาพร้อมกับ:
- **Persistent Mini-System Invariant:** ป้องกันคำสั่งล่องหนและ Style Drift
- **Zero-Token FastPath:** แปลแท็กชื่อและเครื่องหมายวรรคตอนญี่ปุ่น (`【夫】`, `・・・・`) ด้วย Python ตรง 100% ประหยัด Token
- **State Checkpointing:** บันทึกความคืบหน้าทุก Batch สามารถกดหยุดและรันต่อได้ทันที (Zero Skip Guarantee)

### 6.1 ทดสอบจำลองการแปลออฟไลน์ (Dry-Run):
ทดสอบการจัดกลุ่ม Batch, การดึงสรรพนาม, และจำลอง LQA โดยไม่ต้องต่อเน็ต:
- **PowerShell / CMD:**
  ```bash
  python atf.py translate --dry-run
  ```

### 6.2 สั่งรันแปลแบบระบุจำนวน Batch (เช่น ทดสอบ 5 แบตช์):
- **PowerShell / CMD:**
  ```bash
  python atf.py translate --batches 5
  ```

### 6.3 สั่งรันแปลจริงต่อเนื่องทั้งเรื่อง (Production Translation):
ระบบจะข้ามแถวที่แปลเสร็จแล้วอัตโนมัติ และรันต่อจนจบเรื่อง (แปลทั้ง Plugins UI และ Dialogue CSV):
- **PowerShell / CMD:**
  ```bash
  python atf.py translate
  ```
*(หรือใช้คำสั่งลัด `python translate.py`)*

### 6.4 สั่งรันแปลเฉพาะแถวที่ยังว่างอยู่ (`--empty-only`):
สแกนไฟล์ `_enriched.csv` โดยตรงเพื่อแปลเฉพาะแถวที่ `Initial` ยังว่าง (หรือยังปนภาษาญี่ปุ่น) และ `Displayable == 'Yes'` เหมาะสำหรับเก็บตกแถวที่ตกหล่นโดยไม่ต้องเริ่มใหม่ทั้งหมด:
- **PowerShell / CMD:**
  ```bash
  python atf.py translate --empty-only
  ```

### ตัวเลือกเสริม (Optional Flags):
- `--dry-run`: จำลองการแปลออฟไลน์โดยไม่เรียก Bridge จริง
- `--batches N`: ระบุจำนวน Batch สูงสุดที่ต้องการรันในรอบนี้ (`0` = รันจนจบ)
- `--unified`: แปลข้อความ UI เมนูจาก `plugins_texts.csv` ก่อน แล้วตามด้วยบทสนทนาของเกม
- `--empty-only`: สแกน `_enriched.csv` และแปลเฉพาะแถวที่ยังว่างและ `Displayable == 'Yes'`
- `--plugins`: แปลเฉพาะข้อความ UI ปลั๊กอินใน `plugins_texts.csv`
- `--reset-checkpoint`: ล้างความจำ Checkpoint และเริ่มแปลใหม่ตั้งแต่แถวแรก
- `--tokens N`: กำหนดงบประมาณ Token ต่อ Batch (ค่าเริ่มต้น `8000`)
- `--max-items N`: กำหนดจำนวนประโยคสูงสุดต่อ Batch (ค่าเริ่มต้น `15`)
- `--pace-min S` / `--pace-max S`: กำหนดระยะเวลาหน่วงสุ่มระหว่าง Batch เป็นวินาที (ค่าเริ่มต้น `8.0` - `15.0`)

---

## 7. ขั้นตอนที่ 5: ตรวจสอบคุณภาพและความสมบูรณ์ 8 มิติ (8D LQA Audit & Verification)

ตรวจสอบผลลัพธ์การแปลอย่างเข้มงวด 8 มิติตามหลักสากล:
1. **Explicit Tag Ground Truth:** ความถูกต้องของแท็กชื่อและบทสนทนา
2. **Triad Disjointness:** ห้ามระบุบุคคลเดียวกันเป็นทั้งผู้ฟังและบุคคลที่สามพร้อมกัน
3. **Inquiry Exclusion:** บุคคลที่ถูกถามหาต้องไม่ถูกระบุเป็นคู่สนทนา
4. **Non-Displayable Shielding:** โค้ด สวิตช์ ตัวแปรเกม ต้องคงสภาพต้นฉบับ 100%
5. **Monologue Isolation:** บทพูดคนเดียว/คิดในใจ ต้องระบุ Listener เป็น Self
6. **Active Dialogue Continuity:** บทสนทนาต้องมีความต่อเนื่อง
7. **Register & Persona Invariant:** ลีลาภาษาตรงตามบทบาท ปลอดอคติความสุภาพ (Anti-Polite Bias)
8. **Content Loss & Dropped Dialogue Shielding:** ป้องกันเนื้อหาบทสนทนาสูญหาย

### คำสั่งรันการตรวจสอบ 8 มิติ:
- **PowerShell:**
  ```powershell
  python atf.py verify
  ```
- **CMD:**
  ```cmd
  python atf.py verify
  ```
*ผลลัพธ์มาตรฐานระดับ Production: `0 Violations Certified (100% Pass)`*

---

## 8. ขั้นตอนที่ 6: ส่งออกแพตช์และแพ็กเกจม็อดคืนเกม (Game Patch & Mod Deployment)

### 8.1 สำหรับ RPG Maker: สกัดและฉีดคำแปล UI เมนูของปลั๊กอิน (`plugins.js`):
- **สกัด UI Strings จากปลั๊กอิน:**
  ```bash
  python atf.py plugins --extract
  ```
- **ฉีดคำแปลภาษาไทยกลับเข้าสู่ `www/js/plugins.js` ของเกม:**
  ```bash
  python atf.py plugins --inject
  ```
  *(ระบบจะสร้างไฟล์แบ็กอัป `plugins.js.backup_plugin_<timestamp>.js` ป้องกันความเสียหายอัตโนมัติ)*

### 8.2 สำหรับ RPG Maker: ส่งออกไฟล์ตารางแปลสำหรับแพตช์เกม (Final CSV Export):
ส่งออกไฟล์ CSV พร้อมนำไป Import ผ่าน Translator++ หรือ Tool ฉีดแพตช์ของ Game Engine:
- **PowerShell:**
  ```powershell
  python atf.py export
  ```
- **CMD:**
  ```cmd
  python atf.py export
  ```

### 8.3 สำหรับ Ren'Py: แปลภาพข้อความ (`images`) และสร้างแพ็กเกจ Mod (`.rpy` + Mod ZIP):
1. **แปลภาพที่มีตัวอักษรในเกมด้วย Photoshop (ทางเลือก):**
   - สแกนหาภาพที่มีข้อความด้วย OCR และคัดลอกไปยัง `<output_dir>/images_for_photoshop/`:
     ```bash
     python atf.py images --scan
     ```
   - เมื่อแก้ไขภาพเสร็จแล้ว ส่งภาพกลับเข้า `game/tl/<lang>/` (สลับภาพตามภาษาอัตโนมัติ):
     ```bash
     python atf.py images --push
     ```
2. **ส่งออกคำแปล `.rpy` และสร้างแพ็กเกจ Mod พร้อมตัวถอนการติดตั้ง (`export`):**
   - **PowerShell:**
     ```powershell
     python atf.py export
     ```
   - **CMD:**
     ```cmd
     python atf.py export
     ```
   - **ผลลัพธ์การทำงานอัตโนมัติสำหรับ Ren'Py:**
     1. สำรองโฟลเดอร์ `tl` ต้นฉบับไว้ที่ `<output_dir>/backups/tl_<timestamp>`
     2. ซ่อมแซมชื่อเฉพาะจาก `tlas_glossary.json` และฉีดคำแปลจาก `_repaired.csv` (หรือ `_enriched.csv`) กลับเข้า `game/tl/Thai/*.rpy`
     3. ติดตั้งฟอนต์ภาษาไทย (`LeelawUI.ttf`, `leelawdb.ttf`) และสร้าง `atf_thai_font.rpy` สำหรับสลับฟอนต์ 1:1
     4. ฝังสคริปต์หน้าต่าง Donate Splash (จาก `CoffeeMe_Donation.jpg` ใน Root Directory) ลงใน `options.rpy`
     5. รวบรวมไฟล์ Mod ทั้งหมด (รวมถึงไฟล์ที่แก้ไขอย่าง `screens.rpy`, `phone.rpy`, `script/replay.rpy`, `script/gallery.rpy` และไฟล์ใน `backups/scripts/`), คอมไพล์ **`Thai_mod_Uninstall.exe`** (ลบ Mod ทั้งหมด, คืนค่าไฟล์ต้นฉบับ และลบตัวเองทิ้งทันทีเมื่อเสร็จสิ้น), และแพ็กเป็น **`<output_dir>/<GameName>_thai_mod (by Kotoba Works).zip`** พร้อมนำไป Extract ทับโฟลเดอร์เกมต้นฉบับได้ทันที

---

## 9. ตารางสรุปคำสั่งด่วน (Command Cheat Sheet)

| ขั้นตอน | งานที่ทำ | คำสั่งหลัก (และ Aliases) |
| :---: | :--- | :--- |
| **0.1** | *[RPGM]* สกัดข้อความ UI จากปลั๊กอินเกมใหม่ | `python extract_game_plugins.py` |
| **0.2** | เปิดสะพานเชื่อมต่อ ChatGPT (พอร์ต 8765) | `python atf.py bridge` |
| **1** | ตั้งค่า Workspace & Manifest (Auto-detect RPGM/Ren'Py) | `python atf.py setup` |
| **1.1** | *[Ren'Py]* ตรวจและครอบ `_("...")` ก่อน SDK Generate Translations | `python atf.py prepare-audit` *(หรือ `--audit-only`)* |
| **2** | **เตรียมข้อมูลทั้ง 8 ขั้นตอนในคำสั่งเดียว** | `python atf.py prepare-all` |
| 2.1 | [3a] สกัด Scene Packets & Event Flow | `python atf.py prepare-scenes` *(Alias: `packets`)* |
| 2.2 | [3b] สกัด Entity Master Glossary | `python atf.py prepare-glossary` *(Alias: `glossary`)* |
| 2.3 | [3b.2] แปลชื่อ/คำศัพท์ใน Glossary ด้วย AI | `python atf.py translate-glossary` *(Alias: `glossary-ai`)* |
| 2.4 | [3b+] สแกนหาชื่อเล่น/ชื่อเต็ม/คำสะกดต่างของตัวละคร | `python atf.py prepare-aliases` *(Alias: `aliases`)* |
| 2.5 | [3c] คัดกรอง Character Whitelist | `python atf.py prepare-whitelist` *(Alias: `scan`)* |
| 2.6 | [3d-1] วิเคราะห์ Conversational Triad ด้วย AI | `python atf.py prepare-triad` *(Alias: `triad`)* |
| 2.7 | [3d-2] สังเคราะห์ Character Profiles ด้วย AI | `python atf.py prepare-profiles` |
| 2.8 | [3d-3] สรุปคำอธิบายตัวละคร/ความสัมพันธ์ภาษาไทย | `python atf.py enrich-profiles` |
| 2.9 | [3e] สร้างตารางสรรพนามคู่สนทนา & Matrix | `python atf.py prepare-matrix` *(Alias: `matrix`)* |
| 2.10 | [3f] สกัด SFX & Custom Dictionary Glossary | `python atf.py prepare-sfx-dic` |
| 2.11 | [3g] สร้างตารางแปล 10 มิติ (`_enriched.csv`) | `python atf.py prepare-table` *(Alias: `build-table`)* |
| 2.12 | [3h] สร้าง `taxonomy.json` ประจำเกม | `python atf.py prepare-taxonomy` |
| **3.1** | ทำความสะอาด/ซ่อมแซมแถวคำแปลที่ผิดพลาด | `python atf.py clean-table` |
| **3.2** | ล้างผลแปลทั้งหมดเพื่อเริ่มแปลใหม่จาก 0 | `python atf.py clean-table --reset-all` |
| **4.1** | ทดสอบแปลออฟไลน์ (Dry Run) | `python atf.py translate --dry-run` |
| **4.2** | ทดสอบแปลแบบจำกัดจำนวน Batch | `python atf.py translate --batches 5` |
| **4.3** | **สั่งรันแปลจริงต่อเนื่องจนจบ (Unified)** | `python atf.py translate` *(หรือ `python atf.py translate --unified`)* |
| **4.4** | แปลเก็บตกเฉพาะแถวที่ยังว่างอยู่ | `python atf.py translate --empty-only` |
| **4.5** | แปลเฉพาะ Plugins UI | `python atf.py translate --plugins` |
| **4.6** | ล้าง Checkpoint แล้วเริ่มแปลใหม่ | `python atf.py translate --reset-checkpoint` |
| **5** | ตรวจสอบคุณภาพ LQA 8 มิติ | `python atf.py verify` |
| **6.1** | *[RPGM]* สกัดข้อความ UI จาก `plugins.js` สู่ CSV | `python atf.py plugins --extract` |
| **6.2** | *[RPGM]* ฉีดคำแปล UI คืน `plugins.js` ของเกม | `python atf.py plugins --inject` |
| **6.3** | *[Ren'Py]* สแกน/ส่งภาพที่มีตัวอักษรสำหรับ Photoshop | `python atf.py images --scan` / `python atf.py images --push` |
| **7** | ส่งออกผลลัพธ์ (`RPGM`: CSV / `Ren'Py`: `.rpy` + Mod ZIP) | `python atf.py export` |
| **8** | เฝ้าดูสถานะงานแปล/ระบบอัตโนมัติ | `python atf.py watchdog` |
