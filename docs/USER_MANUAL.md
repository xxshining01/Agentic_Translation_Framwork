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
  - [5.1 รันเตรียมข้อมูลแบบอัตโนมัติครบ 9 ขั้นตอน (One-Command Automation - แนะนำ)](#51-รันเตรียมข้อมูลแบบอัตโนมัติครบ-9-ขั้นตอน-one-command-automation---แนะนำ)
  - [5.2 รันแยกทีละขั้นตอน (Step-by-Step Manual Execution)](#52-รันแยกทีละขั้นตอน-step-by-step-manual-execution)
  - [5.3 การล้างและบำรุงรักษาตารางแปล (`clean-table`)](#53-การล้างและบำรุงรักษาตารางแปล-clean-table)
- [6. ขั้นตอนที่ 4: สั่งรันการแปลเกม (Translation Runner)](#6-ขั้นตอนที่-4-สั่งรันการแปลเกม-translation-runner)
  - [6.7 Watchdog: ทำต่อเองเมื่อหลุด / ปิดเครื่องเมื่อจบงาน](#67-watchdog-ทำต่อเองเมื่อหลุด--ปิดเครื่องเมื่อจบงาน)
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

## 1.5 ใช้งานผ่านหน้าต่างโปรแกรม (ไม่ต้องพิมพ์คำสั่ง)

ดับเบิลคลิก **`ATF.bat`** ในโฟลเดอร์ ATF (หรือ `python atf.py ui`)

1. กด **+ เพิ่มเกมใหม่** เลือกโฟลเดอร์ที่มี `.exe` ของเกม ระบบถอดบทเกม RPG Maker ให้เอง ไม่ต้องมี Translator++ (Ren'Py: ถ้ายังไม่มี `game/tl/Thai/` ปุ่ม **เตรียมข้อมูล** สั่ง SDK Generate Translations ให้เอง — หา `renpy.exe` จากโฟลเดอร์แม่ของเกม ไม่เจอจะให้เลือกโฟลเดอร์ SDK) — เกมที่เป็นแพตช์ใหม่ของเกมที่เคยแปล ระบบจะถามว่าจะใช้คำแปล/ตัวละคร/อภิธานศัพท์จากงานเวอร์ชันก่อนต่อไหม
2. กด **เชื่อมต่อ ChatGPT** เปิด chatgpt.com ใน Chrome ที่มี Userscript ของ ATF รอจุดเป็นสีเขียว
3. กดปุ่มหลัก (ตัวหนา) ตามลำดับการ์ด 1 → 2 → 3 → 5 (การ์ด 4 ภาพ ข้ามได้)
4. ในการ์ด 5 เลือก "เกมที่แตกใหม่ ยังไม่เคยเปิด" แล้วกด **สร้าง .zip**

กด **หยุด** ได้ทุกเมื่อ กดปุ่มเดิมเพื่อทำต่อ ผลงานอยู่ที่ `ATF_Output/<ชื่อเกม>` ข้างโฟลเดอร์เกม

**ปล่อยงานยาวไว้ (ข้ามคืน):** ข้างปุ่ม **หยุด** มีช่องติ๊ก 2 ช่อง ใช้กับงานถัดไปที่กด (ติ๊กแยกหรือพร้อมกันได้; ไม่จำค่า ต้องติ๊กใหม่ทุกครั้งที่เปิดหน้าต่าง) — รายละเอียดดู [6.7 Watchdog](#67-watchdog-ทำต่อเองเมื่อหลุด--ปิดเครื่องเมื่อจบงาน)
- **ทำต่อเองถ้าค้าง/หลุด** — งานหลุดเพราะ ChatGPT/Bridge มีปัญหา ระบบรันคำสั่งเดิมต่อจาก checkpoint ให้เอง
- **ปิดเครื่องเมื่อจบงาน** — งานจบ (เสร็จ หรือหยุดเพราะผิดพลาด) เครื่องปิดเองใน 60 วินาที (ถามยืนยันก่อนเริ่ม; ยกเลิกด้วย `shutdown /a`)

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

### 3.0b สำหรับ RPG Maker: ถอด `www/data/*.json` เองแทน Translator++ (`atf.py rpgm`, ADR-038)

ใช้เมื่อ Translator++ อ่าน JSON ของเกมไม่ได้ หรือต้องการ Displayable/Role ตามตำแหน่งจริงในเกม (แทนการเทียบตัวข้อความ)

```powershell
python atf.py rpgm extract                 # -> <output_dir>\rpgm_raw.csv (5 คอลัมน์แบบ Translator++) แล้วตั้งเป็น raw_pre_csv
python atf.py rpgm inject                  # คำแปลใน output_enriched_csv -> <output_dir>\patch\www\data\*.json
python atf.py rpgm export-lang             # สำหรับเกมที่มีระบบเปลี่ยนภาษาในตัว -> <output_dir>\patch\www\data\lang\th.json
python atf.py rpgm export-lang --with-credits  # เหมือนบน + แสดงภาพเครดิต/Donate ตอนเปิดเกมทุกภาษา (ใช้เมื่อพร้อมเผยแพร่)
```

- ตัวเลือก: `--data-dir` (ค่าเริ่มต้น `game_data_directory`), `--csv` (ค่าเริ่มต้น `output_enriched_csv`, ใส่ได้หลายไฟล์), `--out`
- กฎเฉพาะเกม (ช่อง JSON พิเศษที่ปลั๊กอินวาดขึ้นจอ, plugin command ที่แสดงข้อความ, การตั้งค่าตารางภาษา) อยู่ใน `<output_tlas_dir>\rpgm_display_rules.json` หรือ path ในคีย์ manifest `rpgm_display_rules` — ดูแบบฟอร์มที่ `templates/rpgm_display_rules.template.json`
- `prepare-table` ใช้ Displayable/Role ตามตำแหน่งให้อัตโนมัติเมื่อ (Filename, Row, Original) ตรงกับเกม
- `images --scan` ถอดตัวอักษรเอฟเฟกต์ที่ฝังใน `data/**/*.json` (เช่น โมเดลอนิเมชัน) ไปที่ `images_for_photoshop/embedded/` ด้วย แก้แล้วใช้ `images --push` + `rpgm export-lang` เหมือนภาพปกติ (ห้ามลบ `index.json` และห้ามเปลี่ยนชื่อไฟล์)
- เปิดเกมครั้งแรกหลังลงแพตช์จะเป็นภาษาไทยเสมอ (แม้มี config เดิม) จากนั้นใช้ภาษาที่ผู้เล่นเลือก
- `export-lang` เขียนให้ครบชุดใน `<output_dir>\patch\www\` คือ `data\lang\th.json` + `js\plugins\ATF_ThaiSupport.js` + `js\plugins.js` (ของเกมเดิม + เพิ่ม ATF_ThaiSupport ต่อท้าย) **ไม่แก้ไฟล์ของเกม** — คัดลอก `patch\www` ทับ `www` ของเกมเพื่อติดตั้ง
  - `ATF_ThaiSupport.js`: วาดสระบน/ล่างและวรรณยุกต์ติดกับพยัญชนะ (RPG Maker วาดทีละตัวอักษรจึงลอย) + เพิ่มภาษาไทยในเมนูภาษาของเกมที่มีระบบ `MveeLang` + ลงทะเบียนฟอนต์ `fonts/ATFThai.ttf` ถ้ามี (ไม่มีก็ใช้ฟอนต์ระบบตาม `lang_table.font`)
  - ตั้งชื่อภาษาในเมนูที่ `lang_table.label`, ชื่อ/ไฟล์ฟอนต์ที่ `lang_table.font_face` / `font_file` ใน `rpgm_display_rules.json`
- `inject` ไม่เขียนแถว Displayable=No, หยุดโดยไม่เขียนอะไรเลยถ้า Original แถวใดไม่ตรงกับเกม และห้ามเขียนทับโฟลเดอร์ต้นฉบับ; `extract` ไม่เขียนทับ CSV ที่มีอยู่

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
*(💡 **Multi-Project Isolation:** หากต้องการแยกโปรเจกต์หลายเกมพร้อมกัน สามารถระบุ `--manifest <path>` กับคำสั่งใดก็ได้ เช่น `python atf.py --manifest data/manifests/game2.json translate`)*

---

### 3.2 สำหรับ Ren'Py: บันทึก Snapshot, ครอบ `_("...")` + Cross-Language Carryover + Generate Translations
> 💡 **เฉพาะเอนจิน Ren'Py:** ก่อนรัน `prepare-all` แนะนำให้เตรียมสคริปต์ `.rpy` ของเกมให้พร้อมแปล 100% ตามลำดับนี้:
0. *(ทางเลือก - กรณีเกมยังไม่ถอดสคริปต์ด้วย UnRen)* บันทึกโครงสร้างไฟล์เกมและ `.rpyc` ต้นฉบับไว้ล่วงหน้า เพื่อให้ Uninstaller คืนค่าได้สะอาด 100%:
   - `python atf.py snapshot` *(หรือระบุ `--orig-dir "<พาธโฟลเดอร์เกมต้นฉบับ>"`)*
1. รันสคริปต์ตรวจสอบ, ครอบ `_("...")` ให้ข้อความ UI/Screen ที่ตกหล่น (รวมถึงนิพจน์เงื่อนไข `if/else` และ `%`-format), ครอบ `_atf_tr(...)` + สร้าง `game/atf_i18n_helper.rpy` สำหรับเกมแนว **Data-Driven / Phone-Sim (`init python:` Dict/List)**, แทรกเมนูเปลี่ยนภาษา (`Language(...)` รองรับทั้ง `screen preferences()`, `use <subscreen>`, `define <LIST>` และ Custom Settings อย่าง `screen app_settings()` / `settings()`), และนำเข้าข้อความ `strings:` จาก `tl/` ภาษาอื่น (Cross-Language Carryover) ในคำสั่งเดียว:
   - **ตรวจดูรายงานอย่างเดียว (ยังไม่แก้ไฟล์):** `python atf.py prepare-audit --audit-only`
   - **ครอบ `_("...")` + `_atf_tr(...)` + แทรกปุ่มเปลี่ยนภาษา + Carryover พร้อมสำรองไฟล์ต้นฉบับอัตโนมัติ:** `python atf.py prepare-audit`
   *(ไฟล์ต้นฉบับก่อนแก้จะถูกสำรองไว้ที่ `<output_dir>/backups/scripts/` เพื่อใช้รวมและคืนค่าใน Mod Package; หากไม่ต้องการแทรกปุ่มเปลี่ยนภาษา ให้เพิ่มแฟล็ก `--no-lang-menu`)*
2. เปิด **Ren'Py SDK** เลือกโปรเจกต์เกม แล้วกด **Generate Translations** โดยตั้งชื่อภาษาเป็น `Thai` เพื่อให้ได้ไฟล์ `game/tl/Thai/*.rpy` ครบทั้งเกม
3. หากเพิ่งสร้าง `game/tl/Thai/` ใหม่หลังจากรัน `setup` ไปแล้ว ให้รัน `python atf.py setup` เพื่ออัปเดต `renpy_tl_dir` ใน `data/project_manifest.json` ให้ชี้ไปยัง `.../game/tl/Thai` ก่อนเริ่ม Stage 3a (`prepare-scenes`)
4. *(เกมแนว Data-Driven / Phone-Sim)* เมื่อรัน `python atf.py prepare-scenes` ระบบจะสกัดข้อความบทสนทนา/ช้อยส์/โพสต์/คอมเมนต์จาก `init python:` Dict/List เข้า `game/tl/Thai/atf_py_data.rpy` ให้อัตโนมัติ (Idempotent ไม่ทับคำแปลเดิม และไม่ซ้ำกับ `common.rpy`) โดยไม่ต้องรัน `prepare-audit` ซ้ำรอบสอง
5. *(กรณีเกมมี `tl/<other_lang>/` เช่น `nucleo.rpy`)* แนะนำให้รัน `python atf.py prepare-audit` ซ้ำหลัง Generate Translations เพื่อให้ระบบคัดลอกข้อความที่ SDK สกัดไม่ถึงเข้า `tl/Thai/atf_carried_*.rpy` ให้อัตโนมัติ (Idempotent ไม่ซ้ำซ้อน)

---

## 4. ขั้นตอนที่ 2: เชื่อมต่อ ChatGPT Web Bridge (Web Bridge Setup)

> **Log ของทุกคำสั่ง:** ทุกคำสั่งของ `atf.py` (ยกเว้น `setup`) บันทึกข้อความที่แสดงบนจอ รวมสคริปต์ย่อย ลง `<output>/tlas/logs/run_<คำสั่ง>_<วันเวลา>.log` อัตโนมัติ ใช้ตรวจย้อนหลังได้โดยไม่ต้อง Export จาก Terminal
>
> **หน้าต่าง ChatGPT ต้องแสดงบนจอ:** ถ้าย่อหรือถูกบังทั้งหมด Chrome จะปลุก userscript แค่นาทีละครั้ง ทำให้เกิด `ChatGPT stopped generating without readable response text (90s timeout)` และส่ง batch ซ้ำ (วันที่ 2026-12-16 เกิด 87 จาก 230 ครั้ง) แก้ถาวรได้ที่ `chrome://flags`: ปิด `Throttle Javascript timers in background` และ `Calculate window occlusion on Windows`

> 💡 **หมายเหตุสำคัญทางสถาปัตยกรรม:**  
> คำสั่ง `atf.py bridge` เป็น **บริการทางเทคนิคอิสระ (Standalone Infrastructure Service)** ไม่ได้เป็นกระบวนการบังคับในท่อ คุณสามารถเปิดเซิร์ฟเวอร์ Bridge เมื่อใดก็ได้ตามที่ต้องการใช้งาน AI (เช่น ตอนให้ ChatGPT วิเคราะห์บุคลิกตัวละครในขั้นตอน `prepare-profiles` หรือตอนรันการแปลใน `translate`)

เทคโนโลยี **ChatGPT Web Bridge** ช่วยให้เชื่อมต่อโปรแกรมเข้ากับหน้าเว็บ `chatgpt.com` โดยตรงผ่าน Tampermonkey Userscript ทำให้ใช้งานโมเดลเรือธง (GPT-4o, o3, GPT-5) ได้ต่อเนื่องโดย **ไม่มีค่าใช้จ่าย API Token** และไม่มี Timeout

### วิธีการเปิดใช้งาน:
1. **ติดตั้ง Userscript ใน Tampermonkey:**
   - คัดลอกโค้ดทั้งหมดจากไฟล์: [atf_chatgpt_userscript.user.js](file:///d:/Agentic%20Translation%20Framework%20(ATF)%20Project/src/atf/tools/atf_chatgpt_userscript.user.js)
   - ไปที่ Tampermonkey Dashboard -> สร้าง New Script -> วางโค้ดและกดบันทึก (Save)
   - เมื่อไฟล์นี้อัปเดต (ดูบรรทัด `@version`) ให้เปิดสคริปต์เดิมใน Tampermonkey แล้ววางโค้ดใหม่ทับทั้งหมดและบันทึก จากนั้นรีเฟรชหน้า ChatGPT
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

การเตรียมข้อมูลของระบบถูกออกแบบให้เป็น **การวิเคราะห์บริบทเกมอัตโนมัติแท้จริง (True Universal Game Analyzer)** โดยแบ่งออกเป็น 9 ขั้นตอนย่อยอย่างเป็นระบบ ปราศจาก Hardcode ข้อมูลเกมเก่า 100%:

### 5.1 รันเตรียมข้อมูลแบบอัตโนมัติครบ 9 ขั้นตอน (One-Command Automation - แนะนำ)
คำสั่งเดียวจะรันต่อเนื่องครบทั้ง 9 ขั้นตอนหลัก (3a–3g รวม 3h ก่อนโปรไฟล์) โดย**รองรับทั้งเอนจิน RPG Maker และ Ren'Py อัตโนมัติ**ตามค่า `engine` ใน `project_manifest.json`:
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
- **คำสั่ง:** `python atf.py prepare-glossary` *(สำหรับ Ren'Py รองรับ `--fresh` เพื่อสร้างใหม่สะอาด 100%, `--places-items` เพื่อสกัดสถานที่/ไอเทมเพิ่ม, และ `--offline`)*
- **ผลลัพธ์:** `<output_dir>/tlas/tlas_glossary.json`

#### [3b.2 - AI] แปลคำศัพท์และชื่อเฉพาะใน Master Glossary ด้วย ChatGPT (`translate-glossary`)
ส่งชื่อตัวละคร สถานที่ และคำสั่งระบบใน `tlas_glossary.json` ไปให้ ChatGPT ช่วยแปลและทับศัพท์เป็นภาษาไทยระดับวรรณกรรม พร้อมบันทึกล็อกคำแปลไทย 1:1 กลับลงใน Glossary ทันที (ผู้ใช้สามารถเปิดตรวจแก้ชื่อที่ต้องการล็อกได้ก่อนเริ่มวิเคราะห์ตัวละคร):
- **คำสั่ง:** `python atf.py translate-glossary`
- **ผลลัพธ์:** อัปเดตฟิลด์ `"th"` ใน `<output_dir>/tlas/tlas_glossary.json` ครบถ้วน 100%

#### [3b+] ค้นหาชื่อเล่น ชื่อเต็ม และตัวสะกดต่างของตัวละคร (`prepare-aliases`)
สแกนบทสนทนาทั้งเกมเพื่อรวบรวมชื่อเล่น ชื่อเต็ม ชื่อลากเสียง และคำสะกดต่างของตัวละครแต่ละตัวอัตโนมัติ:
- **คำสั่ง:** `python atf.py prepare-aliases` *(หรือทางลัด `python atf.py aliases`)*
- **ผลลัพธ์:** `<output_dir>/tlas/alias_mapping.json`

#### [3c] คัดกรอง Character Whitelist (`prepare-whitelist`)
วิเคราะห์ความถี่และบทบาทของตัวละคร เพื่อคัดแยกว่า "ใครควรถูกนำไปสร้าง Character Profile" (Core/Secondary) และใครเป็น "Ambient NPC" (Clean Passthrough ตาม ADR-035):
- **คำสั่ง:** `python atf.py prepare-whitelist`
- **ผลลัพธ์:** `<output_dir>/tlas/character_whitelist.json`

#### [3d-1] วิเคราะห์ Conversational Triad ตามฉากด้วย AI (`prepare-triad`)
วิเคราะห์คู่สนทนาและทิศทางการพูด (Speaker $\rightarrow$ Listener, Third_Person, Role) ทีละฉากด้วย AI ภายใต้กฎเหล็ก:
- **Strict Scene Isolation (ซีนใครซีนมัน):** กักบริเวณผู้ฟังให้อยู่เฉพาะตัวละครที่ปรากฏตัวในฉากนั้นจริง ป้องกันตัวละครจากฉากอื่นรั่วไหล 100%
- **Contiguous Multi-Batch Context Memory:** กรณีฉากยาวเกินขนาดแบตช์ ระบบจะส่งประโยคก่อนหน้าของ *ฉากเดียวกัน* เข้าไปเป็นบริบทต่อเนื่อง
- **คำสั่ง:** `python atf.py prepare-triad` (หรือทางลัด `python atf.py triad`; หากต้องการวิเคราะห์ใหม่ทั้งหมดต้องระบุ `--fresh --approve-fresh <REASON>`)
- **แยกฉากชัดเจน (Triad v5):** batch หนึ่งรวมได้หลายฉาก แต่ละฉากมีป้าย `S1, S2…` และ AI ต้องวิเคราะห์แยกกัน ห้ามโยงผู้พูด/ผู้ฟัง/เหตุการณ์ข้ามฉาก; บทสรุปเขียนแยกรายฉาก (`scene_summaries` = `{packet_id: สรุป}`) ไม่ใช่สรุปรวมทั้ง batch
- **NPC ที่อยู่ใกล้กัน (`Nearby`):** สำหรับอีเวนต์ที่ NPC ตัวเดียวพูด (เช่นคนในบาร์) ระบบดูพิกัดอีเวนต์บนแมพ (RPGM `x,y` จาก `prepare-scenes`) แล้วแนบชื่อ NPC ที่ห่างไม่เกิน 2 ช่อง เพื่อให้ AI รู้ว่าประโยคนั้นพูดกับคนข้างๆ ไม่ใช่กับตัวเอก — ต้องรัน `prepare-scenes` ใหม่หนึ่งครั้งเพื่อเก็บพิกัด
- **เก็บข้อสังเกตตัวละครไปพร้อมกัน (`cast`):** คำตอบเดียวกันมีเพศ/วัย/บุคลิก และแท็กความสัมพันธ์รายทิศทาง (politeness/closeness/power/attitude + บริบท + คำเรียกขาน) ของตัวละครที่พูดใน batch — บันทึกใน `tlas/logs/triad_resolution.jsonl` แล้ว `prepare-profiles` ใช้ต่อได้เลยโดยไม่เรียก AI อีก
- **รันต่อโดยไม่ใส่ `--fresh`:** ทำต่อจาก checkpoint และวิเคราะห์ใหม่เฉพาะ batch ที่ยังไม่เสร็จ, ข้อมูลฉากเปลี่ยน หรือเสร็จแล้วแต่บทสรุปฉากใน `triad_resolution.jsonl` ไม่ครบ (คำตอบซ่อม Auto-Repair ก็เก็บบทสรุปและ `cast` แล้ว)
- **ซ่อมเฉพาะฉากที่ผู้พูดถูกปิดชื่อ:** `python atf.py prepare-triad --recheck-masked` วิเคราะห์ใหม่เฉพาะ batch ที่มีชื่อแบบ `???` / `？？？` / `Unknown` แถวอื่นคงเดิม (ตัวเอกที่ AI ตอบเป็น `Protagonist` ถูกแปลงเป็นชื่อ active party leader อัตโนมัติ)
- **ตรวจความนิ่ง (ไม่บังคับ, เสียค่า AI):** `python atf.py prepare-triad --stability 3 --repeats 3` ถาม 3 batch ตัวอย่างซ้ำ 3 รอบ (New Chat ทุกรอบ) แล้วรายงานสัดส่วนที่ผู้พูด/ผู้ฟังและแท็กความสัมพันธ์ตรงกัน (ตรงเป๊ะ / ห่างไม่เกิน 1 ขั้น) ที่ `tlas/logs/triad_stability_report.json` — ไม่แตะผล Triad จริง
- **ผลลัพธ์:** `<output_dir>/tlas/triad_resolution_map.json` และ checkpoint ใน `<output_dir>/tlas/checkpoints/`

#### [3d-2] สังเคราะห์ Character Profiles ด้วย ChatGPT (`prepare-profiles`)
ส่งบทสนทนาทีละฉาก (พร้อม Triad) ให้ AI ระบุเพศ วัย บุคลิก และ**แท็กความสัมพันธ์ที่สังเกตได้**ของแต่ละคู่ในฉากนั้น ได้แก่ politeness / closeness / power / attitude + บริบท (`CTX_*`) + คำเรียกขานต้นฉบับ (เกณฑ์ของแท็กมาจาก `taxonomy.json["pronoun_space"]`) — ADR-039:
- ระบบเก็บทุกข้อสังเกตรายฉาก แล้วรวมด้วยค่ามัธยฐานแยกตามบริบท + บีบด้วยสัญญาณที่นับได้จากบทพูดจริง (`evidence_cues`) จากนั้นเลือกสรรพนามจากพื้นที่ของแต่ละคำ ได้ **คำหลัก + ตัวเลือก** (`self_options` / `target_options` / `third_person_options`) และ `evidence_modes` ให้ตรวจย้อนได้ว่ามาจากหลักฐานใด
- ข้อมูลเดิมให้ผลเดิมเสมอ; `--resynthesize-only` สังเคราะห์ใหม่จาก checkpoint โดยไม่เรียก AI (checkpoint v7.1 รุ่นเก่าแปลงผ่าน `legacy_tag_vectors`; ได้ผลหยาบกว่าเพราะไม่มีบริบทรายฉาก)
- สังเคราะห์ใหม่แล้ว `character_description` / `relationship_description` จาก `enrich-profiles` ยังอยู่
- **ไม่เรียก AI ซ้ำเมื่อ Triad เก็บข้อสังเกตไว้แล้ว:** ถ้าทุก batch ใน `triad_resolution.jsonl` มี `cast` ระบบรวมผลจากนั้นทันที (0 call) ถ้ามี batch ที่ทำไว้ก่อนมีระบบนี้ จะใช้ AI pass รายฉากแบบเดิม (บังคับ AI pass ได้ด้วย `--ai-pass`)
- **คำสั่ง:** `python atf.py prepare-profiles` *(รองรับ `--dry-run`, `--max-lines N`, `--fresh`, `--ai-pass`, `--resynthesize-only`, `--skip-bio`)*
- **ผลลัพธ์:** `<output_dir>/tlas/profiles/<Character_Name>.json` และ checkpoint ใน `<output_dir>/tlas/checkpoints/`

#### [3d-3] สรุปคำอธิบายตัวละคร/ความสัมพันธ์ภาษาไทย + ตรวจเทียบ Keys (`enrich-profiles`)
สรุปคำอธิบายตัวละครและความสัมพันธ์เป็นภาษาไทยอ่านง่าย พร้อมตรวจเทียบ Consistency ระหว่าง Description กับ Keys ในไฟล์โปรไฟล์:
- **คำสั่ง:** `python atf.py enrich-profiles` *(รองรับ `--dry-run`, `--audit-only`, `--fresh`, `--char NAME`)*
- **ผลลัพธ์:** อัปเดตคำอธิบายใน `<output_dir>/tlas/profiles/*.json` และรายงานตรวจสอบ

#### [3e] สร้างตารางสรรพนามคู่สนทนาและ Demographic Matrix (`prepare-matrix`)
นำข้อมูล Profile ที่วิเคราะห์ได้มาประมวลผลเป็น Specific Pairwise Rules (Speaker $\rightarrow$ Listener) และสร้าง Demographic Identity Rules:
- **คำสั่ง:** `python atf.py prepare-matrix`
- **ผลลัพธ์:** `<output_dir>/tlas/global_pronoun_matrix.json`

#### [3f] สกัด Onomatopoeia และ Custom Dictionary (`prepare-sfx-dic`)
สแกนข้อความบทสนทนาจริงเพื่อจับคู่เสียงเอฟเฟกต์ตามบริบทฉาก (`sfx_glossary.json`) และสกัดคำเฉพาะ/แสลงที่ปรากฏซ้ำ (`dic_glossary.json`):
- **คำสั่ง:** `python atf.py prepare-sfx-dic`
- **ผลลัพธ์:** `<output_dir>/tlas/sfx_glossary.json` และ `<output_dir>/tlas/dic_glossary.json`
- **เกณฑ์เลือกคำของ dic (v7.2):** คำที่ถูกส่งให้ AI พิจารณาคือคำที่กระจายหลายฉาก (คำเดี่ยว ≥3 ฉาก, คำนามประสม ≥2 ฉาก — ภาษาญี่ปุ่นตัดคำด้วย sudachipy) พร้อมประโยคตัวอย่างจากฉากต่างกันสูงสุด 3 ประโยค AI รับเฉพาะคำที่มีเหตุผลข้อใดข้อหนึ่ง: `POLYSEMY` (หลายความหมาย ต้องมี ≥2 บริบท), `CONTEXT` (ความหมายเดียวแต่คำไทยเปลี่ยนตามสถานการณ์ ต้องมี ≥2 บริบท), `STORY_TERM` (ศัพท์/ความหมายเฉพาะของเรื่อง), `CONSISTENCY` (สำนวนที่ใช้ซ้ำหลายฉากและแปลได้หลายแบบ), `REGISTER` (ศัพท์ผู้ใหญ่/สแลง/คำหยาบที่ AI มักแปลเลี่ยง) คำทั่วไปที่แปลตรงตัวได้แบบเดียวถูกตัดทิ้ง คำที่ไม่ผ่านเกณฑ์จะแสดงในบรรทัด `🧹 [Dic Filter]`
- **ก่อนรัน (RPGM):** รัน `python atf.py plugins --extract` ก่อน เพื่อให้ข้อความ UI ในปลั๊กอิน (`output_plugins_csv`) เข้าคลังคำด้วย; แถวที่เกมไม่แสดงบนจอ (ชื่อ BGM/ภาพ/อีเวนต์, note) ถูกตัดออกตามตำแหน่งจริงใน `www/data` แม้ CSV จะไม่มีคอลัมน์ Displayable
- **รูปคำที่ใช้จริง:** คำกริยา/คุณศัพท์ถูกเก็บเป็นรูปพจนานุกรม (舐める) พร้อม `variants` ที่ปรากฏจริง (舐め) เพื่อให้ขั้นแปลจับคำได้; รายการที่ติด `manual: true` ไม่ถูกทับจาก checkpoint
- **ไม่ซ้ำ/ไม่ขัดกับ glossary:** คำที่มีใน `tlas_glossary.json` (ทุกหมวด) ไม่ถูกใส่ใน dic; คำประสมที่มีคำซึ่งรู้คำแปลแล้วอยู่ข้างใน จะถูกส่งให้ AI พร้อม `known_parts` และคำที่ซ้อนกันอยู่ batch เดียวกัน; คำที่คำแปลยังไม่สอดคล้องถูกรายงานท้าย `sfx_dic_new_for_review.md`
- **Template:** คำจาก `templates/dic_glossary.template.json` ใช้เมื่อพบจริงแบบไม่ชนข้างในคำอื่น (ใช้ตัวจับคำเดียวกับตอนแปล เช่น クリ ไม่นับใน クリア) และ `--promote-to-template` รับเฉพาะคำที่ AI ระบุ `scope: universal`

#### [3g] สร้างตารางแปล 10 มิติ (`prepare-table`)
- **รันซ้ำได้โดยไม่เสียงานแปล:** ถ้ามีตารางเดิมอยู่ ระบบคงคำแปลเดิมของแถวที่ไฟล์+แถว+ต้นฉบับตรงกัน และผู้พูด/ผู้ฟังจาก Triad ไม่เปลี่ยน; แถวที่ Triad ใหม่เปลี่ยนคู่สนทนาจะว่างไว้ให้ `translate` แปลใหม่ — ใช้ `--fresh --approve-fresh "<เหตุผล>"` เมื่อต้องการเริ่มตารางใหม่ทั้งหมด
ประกอบตารางมาตรฐาน 10 คอลัมน์ (`Original, Initial, Displayable, Role, Speaker, Listener, Third_Person, Filename, Row, Note`) พร้อมระบบ **Game Shielding** สกัดกั้นโค้ดและสวิตช์ระบบ (`Displayable: No`) และ **4-Tier Context Translation Memory** (กู้คืนคำแปลเดิมเฉพาะแถวที่ `Speaker`, `Listener`, `Third_Person` ตรงกับเดิม 100% และล้างว่างอัตโนมัติเฉพาะแถวที่บริบทเปลี่ยนเพื่อรอแปลซ่อม):
- **คำสั่ง:** `python atf.py prepare-table` *(หากต้องการรีเซ็ตแคช Triad ต้องระบุ `--fresh --approve-fresh <REASON>`)*
- **ผลลัพธ์:** `<output_dir>/processed_dialogues_v3.csv` (หรือ `<output_dir>/<Game>_enriched.csv`)

#### [3h] สร้าง Taxonomy ประจำเกม (`prepare-taxonomy`) — **รันก่อน `prepare-profiles`**
สร้างไฟล์ `taxonomy.json` ของเกมจากแม่แบบสากล `templates/taxonomy.template.json` (ถ้ามีไฟล์อยู่แล้วจะเติมเฉพาะส่วนใหม่ของแม่แบบ ไม่ทับค่าที่แก้ไว้) — `prepare-profiles` / `prepare-matrix` / ขั้นแปลอ่านไฟล์นี้ (ถ้าไม่มีจะใช้แม่แบบกลางและแจ้งเตือน):
- **`setting`:** `modern` (ค่าเริ่มต้น) / `historical` / `fantasy` — เปิดคำยุคเก่า (ข้า/เจ้า/เอ็ง/นายท่าน/ฝ่าบาท) เฉพาะเกมที่ไม่ใช่ยุคปัจจุบัน
- **`pronoun_space`:** มิติ + เกณฑ์แท็ก, พื้นที่ของสรรพนามแต่ละคำ (`regions`, `gate`, `prefer`), `evidence_cues` รายภาษา, `option_ratio` / `max_options` — ปรับจูนที่นี่แล้วรัน `prepare-profiles --resynthesize-only` + `prepare-matrix` (ไม่เรียก AI)
- **`ending_registers`:** รายการคำลงท้ายสุภาพที่ขั้นแปลใช้ล็อกระดับ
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
- **สรรพนาม 1 คำต่อคู่ต่อฉาก:** ระบบเลือกคำจากชุดตัวเลือกให้ก่อนส่ง AI ตามป้ายบริบทฉากจาก Triad (บริบทนั้นต้องเคยพบอย่างน้อย `min_mode_count` ครั้ง ไม่งั้นใช้คำหลัก) เปลี่ยนกลางฉากเฉพาะเมื่อต้นฉบับเปลี่ยนระดับภาษาเอง (`register_switch_cues` ใน taxonomy) ความคิดในใจใช้คำแทนตัวหลักของตัวละคร (ADR-039)
- **ระดับภาษาวรรณกรรม (taxonomy v4.1):** กู/มึง ได้เฉพาะหยาบขั้นสุด (politeness และ attitude ใกล้ -2 ทั้งคู่) หยาบทั่วไปใช้ ฉัน/แก; มัน ใช้กับสัตว์/สิ่งของ (กับคนเป็นแค่ตัวเลือกเมื่อดูถูกขั้นสุด); อ้างถึงแบบดูแคลนใช้ หมอนั่น/ยัยนั่น; ตัวเอง เฉพาะคู่ที่ใกล้ชิดและพูดไม่หยาบ
- **รวมฉากเต็ม batch แต่แยกฉากชัด:** บทสนทนาจัดเป็นฉากทั้งฉาก (ตามตำแหน่งแถวใน `prepare-scenes`) แล้วรวมหลายฉากใน batch เดียวแบบ first-fit (ฉากเล็กเติมช่องว่างของ batch ก่อนหน้า) จนใกล้เพดาน token (นับด้วย tiktoken; เพดานเริ่มต้น 18,000 token เพราะ ChatGPT Web ปฏิเสธข้อความแรกของแชต (คำสั่งระบบ + batch) ที่ราว 20,000 token — บทสนทนาได้ราว 50–100 บรรทัดต่อ batch) ฉากถูกแบ่งเฉพาะเมื่อใหญ่กว่า batch เดียว และถ้าต้องแบ่งครึ่งเพราะเกินเพดาน จะตัดที่รอยต่อระหว่างฉาก — ฉากที่เล็กกว่างบไม่ถูกตัดกลาง; ทุกบรรทัดมีป้าย `scene: S1/S2…` และบทสรุปแยกตามป้าย AI ถูกสั่งห้ามโยงอารมณ์/เหตุการณ์/สรรพนามข้ามป้าย
- **ฉากยาวที่ถูกแบ่งข้าม batch:** ส่วน `SCENE CONTINUITY` บอกว่า batch นี้คือบรรทัดที่เท่าไรของฉาก (เช่น 61–120 จาก 160) + `EARLIER` 10 บรรทัดล่าสุดที่แปลแล้ว (ต้นฉบับ → คำแปล ให้ต่อจากจุดที่ค้าง สรรพนาม/อารมณ์เดิม) + `LATER` 5 บรรทัดถัดไปของ batch หน้า (ต้นฉบับ ห้ามปิดฉากเอง) — ส่วนภาพรวมทั้งฉากอยู่ใน SCENE SUMMARY; ใช้ได้ทั้งตอนแบ่งในรอบเดียวกันและรันต่อในวันหลัง
- **บริบทฉากจากงานเตรียมข้อมูล:** แต่ละ batch ได้บทสรุปรายฉาก จาก `tlas/logs/triad_resolution.jsonl` (ผล `prepare-triad`) และคำอธิบายตัวละครย่อจาก `character_description` ในโปรไฟล์ (ผล `enrich-profiles`) ของตัวละครที่อยู่ใน batch — ไม่เรียก AI เพิ่ม; ถ้ายังไม่ได้รันสองขั้นนี้ ส่วนนี้จะว่างเฉยๆ
- **`pronoun_rule` ของแต่ละบรรทัด:** `ตัว=`/`เรียก=` คือคำที่ล็อกแล้ว (มี `/` เฉพาะเมื่อผู้ฟังหลายคนใช้คำต่างกัน) ละสรรพนามได้ตามธรรมชาติภาษาไทย; `ท้าย=` ล็อกเฉพาะ "ใช้หางเสียงสุภาพหรือไม่" คำลงท้ายเชิงอารมณ์ (นะ/สิ/เถอะ/ล่ะ) ให้ผู้แปลเลือก; LQA จับคำที่ไม่ตรงล็อกแล้วส่งซ่อม
- **คำตอบของ AI มีแค่ `id` + `th`:** ผู้พูด/ผู้ฟัง/บุคคลที่สามใช้ค่าจาก Triad ตามที่ส่งเข้าไป ถ้า AI เห็นว่าต้นฉบับขัดกับ Triad จะส่ง `triad_note` กลับมา และระบบบันทึกเป็นบรรทัด `🔎 [Triad Note]` ใน log ให้คนตรวจ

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
สแกนไฟล์ CSV โดยตรงเพื่อแปลเฉพาะแถวที่ `Initial` ยังว่าง (หรือยังปนภาษาญี่ปุ่น) และ `Displayable == 'Yes'` เหมาะสำหรับเก็บตกแถวที่ตกหล่นหรือแถวที่ถูก TM ล้างว่างเมื่อ `Speaker`/`Triad` เปลี่ยน:
- **PowerShell / CMD:**
  ```bash
  python atf.py translate --empty-only
  ```

### 6.5 สแกนและแปลซ่อมเฉพาะแถวที่ผิดสรรพนาม/หางเสียงตาม Pairwise Matrix (`--repair-pronouns`):
ใช้ `LQATranslationAuditor` (รองรับการตัดคำไทย `pythainlp`, ตรวจ 2 ทิศทาง `ผม` ↔ `ฉัน`, `คุณ`, หางเสียงสุภาพ, และแชตกลุ่ม) สแกนทั้ง CSV เพื่อล้างเฉพาะแถวที่ผิดสรรพนามแล้วส่งแปลซ่อมทันที (สำรองไฟล์ `.pre_pronoun_repair.bak` อัตโนมัติ):
- **PowerShell / CMD:**
  ```bash
  python atf.py translate --repair-pronouns
  ```

> ⚠️ แถวที่แก้ด้วยมือแล้วใช้คำไม่ตรงล็อกจะถูกแปลใหม่ด้วย สำรอง CSV เองก่อน และดูรายการแถวด้วย `pronoun-report` ก่อนสั่งซ่อม

### 6.6 นับการสลับสรรพนาม (`pronoun-report`):
อ่านอย่างเดียว ไม่เรียก AI ไม่แก้ไฟล์ ใช้เทียบก่อนกับหลังแปล (`--file` เลือก CSV อื่นได้):
```bash
python atf.py prepare-profiles --resynthesize-only --skip-bio
python atf.py prepare-matrix
python atf.py pronoun-report
```

### 6.7 Watchdog: ทำต่อเองเมื่อหลุด / ปิดเครื่องเมื่อจบงาน

Watchdog เป็นคน **เปิดคำสั่งเอง** แล้วเฝ้าจนจบ จึงรู้เสมอว่ากำลังรันคำสั่งอะไรของโปรเจกต์ไหน มีสองหน้าที่ที่ **เลือกแยกกันได้**:

| สวิตช์ | ทำอะไร |
|---|---|
| `--resume` (ปุ่ม: ทำต่อเองถ้าค้าง/หลุด) | หลุดเพราะ API/Bridge Error → รันคำสั่งเดิมซ้ำใน 5 วินาที (ทำต่อจาก checkpoint ไม่เริ่มใหม่) ล้มติดกันโดยไม่ได้งานเพิ่มครบ `--max-retries` ครั้ง (ค่าเริ่มต้น 3) → หยุดและเขียน Incident Report; รอบที่บันทึกงานได้ รีเซ็ตตัวนับ — ถ้าเป็นข้อผิดพลาดของระบบ (โค้ด/ไฟล์) จะไม่รันซ้ำ หยุดและเขียนรายงานทันที |
| `--shutdown` (ปุ่ม: ปิดเครื่องเมื่อจบงาน) | เมื่องานจบไม่ว่าเสร็จหรือหยุดเพราะผิดพลาด → `shutdown /s /f /t 60` (ตั้งเวลาด้วย `--grace N`; ยกเลิกด้วย `shutdown /a`) ไม่เลือก = เครื่องเปิดอยู่ต่อ |

- ใช้จากหน้าต่าง ATF.bat: ติ๊กช่องแล้วกดปุ่มงานตามปกติ (เช่น **แปล**) ไม่ต้องพิมพ์ path — ใช้โปรเจกต์ที่เลือกอยู่ให้เอง ปุ่ม **หยุด** หยุดทั้งงานและ Watchdog ทันที และจะ **ไม่** ปิดเครื่อง
- ใช้จาก Terminal: ต้องบอกโปรเจกต์ด้วย `ATF_MANIFEST_PATH` เสมอ (ไม่บอก = ใช้ `data/project_manifest.json` ซึ่งอาจเป็นเกมอื่น) แล้วตรวจบรรทัด `📝 log ของคำสั่งนี้:` ว่าอยู่ใต้โฟลเดอร์เกมที่ถูก
  ```powershell
  $env:ATF_MANIFEST_PATH="D:\...\data\manifests\<ชื่อเกม>.json"
  python atf.py watchdog --run translate --resume --shutdown
  ```
- **หลายขั้นต่อกัน:** ใส่ `--run` ซ้ำได้ เช่น `--run translate --run verify` — ขั้นถัดไปเริ่มเมื่อขั้นก่อน **เสร็จสมบูรณ์** เท่านั้น (ขั้นก่อนหยุดเพราะผิดพลาด = ไม่ทำต่อ) ปุ่ม **เตรียมข้อมูล** ที่มีหลายคำสั่งใช้กลไกนี้อยู่แล้ว
- `--dry-run`: ทดสอบทั้งระบบโดยจำลองการปิดเครื่อง (ไม่ปิดจริง)
- Log: `tlas\logs\watchdog.log` (การตัดสินใจทุกครั้ง) และ Incident Report เมื่อหยุดเพราะผิดพลาด
- แบบเดิม (เฝ้างานที่รันอยู่แล้วตามชื่อ): `python atf.py watchdog --match translate` — ทุกทางจบจะปิดเครื่อง และต้องตั้ง `ATF_MANIFEST_PATH` ให้ตรงเกม; แนะนำใช้ `--run` แทน

### ตัวเลือกเสริม (Optional Flags):
- `--dry-run`: จำลองการแปลออฟไลน์โดยไม่เรียก Bridge จริง
- `--batches N`: ระบุจำนวน Batch สูงสุดที่ต้องการรันในรอบนี้ (`0` = รันจนจบ)
- `--unified`: แปลข้อความ UI เมนูจาก `plugins_texts.csv` ก่อน แล้วตามด้วยบทสนทนาของเกม
- `--empty-only`: สแกน CSV และแปลเฉพาะแถวที่ยังว่างและ `Displayable == 'Yes'`
- `--repair-pronouns`: สแกนและแปลซ่อมเฉพาะแถวที่ผิดสรรพนาม/หางเสียงตาม Pairwise Matrix
- `--plugins`: แปลเฉพาะข้อความ UI ปลั๊กอินใน `plugins_texts.csv`
- `--reset-checkpoint --approve-fresh <REASON>`: ล้างความจำ Checkpoint และเริ่มแปลใหม่ตั้งแต่แถวแรก *(ต้องระบุ `--approve-fresh` เพื่อผ่าน Destructive-Reset Guard)*
- `--skip-lqa`: ข้ามการตรวจสอบ LQA อัตโนมัติระหว่างรันแปล
- `--tokens N`: กำหนดงบประมาณ Token ต่อ Batch (ค่าเริ่มต้น `8000`)
- `--max-items N`: กำหนดจำนวนประโยคสูงสุดต่อ Batch (ค่าเริ่มต้น `200`)
- **โค้ดเกม/ปลั๊กอินไม่หาย:** โค้ดที่ต่อท้ายป้ายชื่อ เช่น `\N<ชื่อ>\F1[face]\AA[1]` ถูกเก็บไว้กับป้ายชื่อและไม่ส่งให้ AI (ประหยัด token ด้วย) ส่วนโค้ดกลางประโยค เช่น `\HC[ff5a5a]คำ\HC[-]` ถูกส่งเป็น `⟦ATF_KEEP_n⟧` ถ้า AI ทำหาย ระบบส่งซ่อมเฉพาะแถวนั้น ซ่อมไม่ได้จะเว้นว่างไว้ ไม่บันทึกแถวที่โค้ดขาด
- **ChatGPT ปฏิเสธเนื้อหา:** ระบบแบ่ง batch ครึ่งๆ เพื่อแยกบรรทัดที่เป็นปัญหา จนเหลือชุดละไม่เกิน 10 บรรทัด ถ้ายังถูกปฏิเสธ จะเว้นแถวเหล่านั้นว่างไว้ แล้วบันทึกลง `tlas\logs\refused_rows.jsonl` (เลขแถว CSV, ฉาก, ผู้พูด, ต้นฉบับ) และแปลต่อ ครั้งต่อไปจะข้ามแถวเหล่านี้ ให้แปลเองด้วยมือหรือเครื่องมืออื่น ถ้าต้องการให้ ATF ลองส่งใหม่ ให้ลบไฟล์นั้น
- `--max-prompt-tokens N`: เพดาน token ต่อข้อความที่ส่ง (ค่าเริ่มต้น `18000`; ทุก batch พิมพ์ `📏 Prompt size` ลง log) นับ prompt จริงด้วย tiktoken (`o200k_base`) ก่อนส่ง เกินเพดานจะแบ่งครึ่งทันทีโดยไม่ส่ง; ถ้า ChatGPT ตอบ "ข้อความยาวเกินไป" ตอนส่งต่อท้ายแชตเดิม ระบบเปิดแชตใหม่แล้วส่ง batch เดิมซ้ำหนึ่งครั้ง (แชตเต็ม) ถ้าเป็นแชตใหม่อยู่แล้วจะแบ่งครึ่งทันที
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
9. **Ren'Py Literal/Placeholder Parity & Spreadsheet Error Guard:** ตรวจสอบความครบถ้วนของตัวแปร `[var]` / แท็ก `{tag}` 1:1 และดักจับ Error สูตรตาราง (`#NAME?`, `#VALUE!`)

### 7.1 คำสั่งรันการตรวจสอบตารางแปล (Verify):
- **PowerShell:**
  ```powershell
  python atf.py verify
  ```
- **CMD:**
  ```cmd
  python atf.py verify
  ```
*ผลลัพธ์มาตรฐานระดับ Production: `0 Violations Certified (100% Pass)`*

### 7.2 ตรวจสอบการ Hardcode ในซอร์สโค้ดระบบ (`scripts/check_zero_hardcode.py`):
ระบบมี **Zero-Hardcode Gate** ทำงาน 2 ชั้น:
1. **อัตโนมัติ (Antigravity `PreToolUse` Hook ใน `.agents/hooks.json`):** ตรวจและบล็อก (`deny`) ทันทีก่อนแก้ไขไฟล์ใน `src/atf/` หากตรวจพบชื่อตัวละคร (EN/TH), ชื่อเกม, ชื่อฟังก์ชัน `def ...`, ตัวแปร `ALL_CAPS`, ชื่อ `screen` เฉพาะเกม, หรือพาธไฟล์เฉพาะเครื่อง
2. **สั่งตรวจด้วยตนเอง (CLI Static Auditor):** ใช้สแกน `src/atf/` เทียบกับลายนิ้วมือของเกมปัจจุบันใน `project_manifest.json` ได้ทุกเมื่อ:
   - **ตรวจเฉพาะไฟล์ใน `src/atf/` ที่เพิ่งแก้ไข (`--diff`):**
     - **PowerShell:** `python scripts/check_zero_hardcode.py --diff`
     - **CMD:** `python scripts/check_zero_hardcode.py --diff`
   - **ตรวจไฟล์ระบุชื่อ (`--file`):**
     - **PowerShell / CMD:** `python scripts/check_zero_hardcode.py --file src/atf/renpy/pipeline.py`
   - **สแกนทั้ง `src/atf/` ทุกไฟล์:**
     - **PowerShell / CMD:** `python scripts/check_zero_hardcode.py`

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

### 8.2b สำหรับ RPG Maker: สร้างแพตช์ `.zip` พร้อมตัวถอน (`rpgm package`)
```bash
python atf.py rpgm package --orig-dir "<เกมที่แตกใหม่ ยังไม่เคยเปิด>"
```
- เพิ่ม `--with-credits` ตอนเผยแพร่ ผลลัพธ์: `<output_dir>/<ชื่อเกม>_thai_mod (by Kotoba Works).zip`
- **ติดตั้ง:** แตก `.zip` ทับโฟลเดอร์ที่มี `Game.exe`
- **ถอน:** เปิด `Thai_mod_Uninstall.exe` ในโฟลเดอร์เกม
  - **ใช่** = คืนเกมเหมือนเพิ่งแตกไฟล์ ลบแพตช์ เซฟ ค่าตั้งเกม และโปรไฟล์ NW.js (⚠️ เซฟกู้คืนไม่ได้)
  - **ไม่ใช่** = ลบเฉพาะแพตช์ เก็บเซฟ
- ไม่ใส่ `--orig-dir` ก็ได้ แต่ตัวถอนจะไม่รู้จักไฟล์อื่นที่เกมสร้างตอนเล่น (เช่น `debug.log`) ใส่ครั้งเดียว ครั้งต่อไประบบจำให้
- ถ้าเกมลงแพตช์ไปแล้วและไม่มีต้นฉบับสำรอง ระบบจะหยุดและขอ `--orig-dir`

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
   - **ตัวเลือกเสริม:**
     - `--with-credits` *(หรือ `--credits`)*: ฝังเครดิตและภาพปก Donate Splash ลงในแพ็กเกจ Mod (ใช้เมื่อพร้อมเผยแพร่)
     - `--orig-dir "<path>"`: ระบุพาธโฟลเดอร์เกมต้นฉบับก่อนถอดสคริปต์ด้วย UnRen เพื่อสร้าง Snapshot คืนค่าใน Uninstaller
   - **ผลลัพธ์การทำงานอัตโนมัติสำหรับ Ren'Py:**
     1. สำรองโฟลเดอร์ `tl` ต้นฉบับไว้ที่ `<output_dir>/backups/tl_<timestamp>`
     2. ซ่อมแซมชื่อเฉพาะจาก `tlas_glossary.json` (รวมถึงซ่อมสระไทยตกพยัญชนะ `'อ'` อัตโนมัติแบบไดนามิกจาก Glossary) และฉีดคำแปลจาก `_repaired.csv` (หรือ `processed_dialogues_v3.csv`) กลับเข้า `game/tl/Thai/*.rpy` (รวมถึง `atf_py_data.rpy`)
     3. ติดตั้งฟอนต์ภาษาไทย (`LeelawUI.ttf`, `leelawdb.ttf`) และสร้าง `atf_thai_font.rpy` สำหรับสลับฟอนต์ 1:1
     4. ฝังสคริปต์หน้าต่าง Donate Splash (จาก `CoffeeMe_Donation.jpg` ใน Root Directory) ลงใน `options.rpy`
     5. รวบรวมไฟล์ Mod ทั้งหมด (รวมถึงไฟล์ที่แก้ไขใน `backups/scripts/` และ `game/atf_i18n_helper.rpy` สำหรับเกมแนว Data-Driven), คอมไพล์ **`Thai_mod_Uninstall.exe`** (ลบ Mod ทั้งหมด, คืนค่าไฟล์ต้นฉบับ และลบตัวเองทิ้งทันทีเมื่อเสร็จสิ้น), และแพ็กเป็น **`<output_dir>/<GameName>_thai_mod (by Kotoba Works).zip`** พร้อมนำไป Extract ทับโฟลเดอร์เกมต้นฉบับได้ทันที

---

## 9. ตารางสรุปคำสั่งด่วน (Command Cheat Sheet)

| ขั้นตอน | งานที่ทำ | คำสั่งหลัก (และ Aliases) |
| :---: | :--- | :--- |
| **0.1** | *[RPGM]* สกัดข้อความ UI จากปลั๊กอินเกมใหม่ | `python extract_game_plugins.py` |
| **0.2** | เปิดสะพานเชื่อมต่อ ChatGPT (พอร์ต 8765) | `python atf.py bridge` |
| **1** | ตั้งค่า Workspace & Manifest (Auto-detect RPGM/Ren'Py) | `python atf.py setup` *(ระบุโปรเจกต์แยกด้วย `--manifest <path>`)* |
| **1.1** | *[Ren'Py]* บันทึก Snapshot เกมต้นฉบับก่อนถอดสคริปต์ (Pre-Unren) | `python atf.py snapshot` *(หรือ `--orig-dir <path>`)* |
| **1.2** | *[Ren'Py]* ตรวจ/ครอบ `_("...")` + ปุ่มเปลี่ยนภาษา + Cross-Lang Carryover | `python atf.py prepare-audit` *(หรือ `--audit-only` / `--no-lang-menu`)* |
| **2** | **เตรียมข้อมูลทั้ง 9 ขั้นตอนในคำสั่งเดียว** | `python atf.py prepare-all` |
| 2.1 | [3a] สกัด Scene Packets & Event Flow | `python atf.py prepare-scenes` *(Alias: `packets`)* |
| 2.2 | [3b] สกัด Entity Master Glossary | `python atf.py prepare-glossary` *(Alias: `glossary`, รองรับ `--fresh`, `--places-items`, `--offline`)* |
| 2.3 | [3b.2] แปลชื่อ/คำศัพท์ใน Glossary ด้วย AI | `python atf.py translate-glossary` *(Alias: `glossary-ai`)* |
| 2.4 | [3b+] สแกนหาชื่อเล่น/ชื่อเต็ม/คำสะกดต่างของตัวละคร | `python atf.py prepare-aliases` *(Alias: `aliases`)* |
| 2.5 | [3c] คัดกรอง Character Whitelist | `python atf.py prepare-whitelist` *(Alias: `scan`)* |
| 2.6 | [3d-1] วิเคราะห์ Conversational Triad ด้วย AI | `python atf.py prepare-triad` *(Alias: `triad`)* |
| 2.6b | [3h] สร้าง/อัปเกรด `taxonomy.json` ประจำเกม (ก่อน 2.7) | `python atf.py prepare-taxonomy` |
| 2.7 | [3d-2] สังเคราะห์ Character Profiles ด้วย AI | `python atf.py prepare-profiles` *(รองรับ `--dry-run`, `--max-lines N`, `--fresh`)* |
| 2.8 | [3d-3] สรุปคำอธิบายตัวละคร/ความสัมพันธ์ภาษาไทย | `python atf.py enrich-profiles` *(รองรับ `--dry-run`, `--audit-only`, `--fresh`, `--char NAME`)* |
| 2.9 | [3e] สร้างตารางสรรพนามคู่สนทนา & Matrix | `python atf.py prepare-matrix` *(Alias: `matrix`)* |
| 2.10 | [3f] สกัด SFX & Custom Dictionary Glossary | `python atf.py prepare-sfx-dic` |
| 2.11 | [3g] สร้างตารางแปล 10 มิติ (`_enriched.csv`) | `python atf.py prepare-table` *(Alias: `build-table`, รองรับ `--fresh`)* |
| **3.1** | ทำความสะอาด/ซ่อมแซมแถวคำแปลที่ผิดพลาด | `python atf.py clean-table` |
| **3.2** | ล้างผลแปลทั้งหมดเพื่อเริ่มแปลใหม่จาก 0 | `python atf.py clean-table --reset-all` |
| **4.1** | ทดสอบแปลออฟไลน์ (Dry Run) | `python atf.py translate --dry-run` |
| **4.2** | ทดสอบแปลแบบจำกัดจำนวน Batch | `python atf.py translate --batches 5` |
| **4.3** | **สั่งรันแปลจริงต่อเนื่องจนจบ (Unified)** | `python atf.py translate` *(หรือ `--unified`, `--skip-lqa`)* |
| **4.4** | แปลเก็บตกเฉพาะแถวที่ยังว่างอยู่ | `python atf.py translate --empty-only` |
| **4.4b** | สแกนและแปลซ่อมเฉพาะแถวที่ผิดสรรพนาม/หางเสียง | `python atf.py translate --repair-pronouns` |
| **4.4c** | นับการสลับสรรพนาม (อ่านอย่างเดียว) | `python atf.py pronoun-report` |
| **4.5** | แปลเฉพาะ Plugins UI | `python atf.py translate --plugins` |
| **4.6** | ล้าง Checkpoint แล้วเริ่มแปลใหม่ *(ต้องยืนยัน)* | `python atf.py translate --reset-checkpoint --approve-fresh <REASON>` |
| **5** | ตรวจสอบคุณภาพตารางแปล LQA (9 มิติ) | `python atf.py verify` |
| **5.2** | ตรวจสอบการ Hardcode ในซอร์สโค้ด `src/atf/` | `python scripts/check_zero_hardcode.py` *(รองรับ `--diff`, `--file <path>`)* |
| **6.1** | *[RPGM]* สกัดข้อความ UI จาก `plugins.js` สู่ CSV | `python atf.py plugins --extract` |
| **6.2** | *[RPGM]* ฉีดคำแปล UI คืน `plugins.js` ของเกม | `python atf.py plugins --inject` |
| **6.3** | *[Ren'Py]* สแกน/ส่งภาพที่มีตัวอักษรสำหรับ Photoshop | `python atf.py images --scan` / `python atf.py images --push` |
| **7** | ส่งออกผลลัพธ์ (`RPGM`: CSV / `Ren'Py`: `.rpy` + Mod ZIP) | `python atf.py export` *(Ren'Py รองรับ `--with-credits`, `--orig-dir <path>`)* |
| **7b** | *[RPGM]* สร้างแพตช์ `.zip` พร้อมตัวถอน | `python atf.py rpgm package` *(รองรับ `--with-credits`, `--orig-dir <path>`)* |
| **8** | รันงานพร้อม Watchdog: ทำต่อเองเมื่อหลุด / ปิดเครื่องเมื่อจบ (เลือกแยกได้) | `python atf.py watchdog --run translate [--resume] [--shutdown]` *(ตั้ง `ATF_MANIFEST_PATH` ก่อน; `--run` ซ้ำได้ = หลายขั้นต่อกัน)* |
