---
trigger: always_on
description: "Core Workspace Operational Rules, Document Adherence, Terminal Execution Protocols, and System Mission"
glob: "*"
---

# Workspace Operational Rules

## 1. Document Adherence (การยึดถือเอกสารเป็นสรณะ)
- **[RULE_DOC_ADHERENCE]**: ทุกครั้งที่มีการเขียนโค้ด ปรับปรุง หรือดำเนินการใดๆ ที่อ้างอิงถึงเอกสาร (Docs/ADR/SAD/SDD) จะต้องใช้เครื่องมือเปิดอ่านเอกสารนั้นก่อนเสมอ
- ต้องเขียนโค้ดให้ตรงตาม Structure/Schema ที่เอกสารระบุไว้โดยห้ามคิดเองหรืออนุมานเอาเองอย่างเด็ดขาด
- หากพบว่ามีจุดที่ไม่สอดคล้องกันระหว่าง Code กับเอกสาร ต้องแจ้งผู้ใช้ก่อนเสมอ

## 2. Mandatory Verification (ตรวจงานและพิสูจน์ผลลัพธ์เชิงเนื้อหาก่อนส่ง 100%)
- **[RULE_MANDATORY_VERIFICATION]**: การรันผ่าน (Exit Code 0 / ไม่ Crash) **ไม่ถือว่าผ่านการตรวจสอบ** — ก่อนแจ้งผลลัพธ์หรือแจ้งให้ผู้ใช้รันงานจริง ต้องพิสูจน์ **"ความถูกต้องของผลลัพธ์จริงตามลอร์และโครงสร้างเกม"** ครบทุกมิติที่เกี่ยวข้องกับงานที่แก้:
  1. **ไฟล์และ Schema จริงบน Disk:** ตรวจสอบชื่อไฟล์จริงและโครงสร้าง JSON/CSV จริง ห้ามเดาหรือสมมุติ
  2. **Triad Fidelity (Speaker / Listener / Third_Person):** พิสูจน์ว่า `Speaker` ตรงตามต้นฉบับเกมจริง, `Listener` อยู่ในกลุ่ม Candidate ของซีนนั้นจริงและสอดคล้องกับเป้าหมายของประโยค (ไม่ซ้ำ `Speaker`/`Third_Person` และไม่หลุดเป็นค่าเทียมอย่าง `Protagonist` หรือ `System` ในบทสนทนา)
  3. **Pronoun, Profile & Taxonomy Compliance:** พิสูจน์ว่าผลการใช้สรรพนาม (บุรุษที่ 1/2/3) และหางเสียงตรงตาม Character Profile, Pairwise Matrix และ `taxonomy.json` จริง
  4. **Glossary & Dic Adherence:** พิสูจน์ว่าชื่อเฉพาะและคำศัพท์ใน `tlas_glossary.json` และ `dic_glossary.json` ถูกใช้ตรงตามที่กำหนด
  5. **`_()` / `_atf_tr()` Injection Safety & Displayable Scope:** พิสูจน์ว่าการครอบข้อความลงไฟล์เกมไม่ทำให้ Syntax/AST พังจนเกมบั๊ก และทุกจุดที่ครอบเป็น Displayable Text จริง (หรือหากมีจุดที่ไม่ใช่ Displayable ระบบกรอง/ตั้ง `Displayable == 'No'` ข้ามการแปลได้ถูกต้อง)
  6. **Scene Segmentation Parity:** พิสูจน์ว่า `scene_packets.json` แบ่งก้อนซีนตรงตามโครงสร้างซีน/Beat/Event ของตัวเกมจริง ไม่รวมข้ามซีนและไม่ทำข้อความหาย

## 3. Terminal Execution Protocol (ระเบียบการสั่งรันคำสั่งบนเทอร์มินัล)
- **[RULE_USER_TERMINAL_ONLY]**: แยกชัดเจนระหว่าง **"การรันงานจริง (Production Run)"** กับ **"การรันทดสอบจำลองเชิงผลลัพธ์ (Read-Only / Sandboxed Outcome Verification)"**:
  1. **Production / Live Runs (ผู้ใช้สั่งรันเองเท่านั้น):** ห้าม Agent แอบรันคำสั่งผลิตงานจริงที่แก้ไขไฟล์ตัวเกม ไฟล์ผลลัพธ์จริง (`processed_dialogues_v3.csv`, `tl/`, `tlas/`) หรือยิงงานแปลจริงผ่าน ChatGPT Bridge ด้วยตนเอง ต้องจัดเตรียมคำสั่งทั้งแบบ **PowerShell** และ **CMD (Command Prompt)** ที่ Copy-Paste ใช้งานได้ทันทีส่งให้ผู้ใช้รันเองเสมอ
  2. **Read-Only & Sandboxed Outcome Verification (บังคับให้ Agent รันพิสูจน์ผลลัพธ์จริงก่อนส่งงาน):** อนุญาตและ **บังคับ** ให้ Agent รันสคริปต์ตรวจแบบ Read-Only (`py_compile`, `check_zero_hardcode.py`, `audit_full_proof.py`, `verify`, Unit Tests) และ **จำลองรันบนสำเนาชั่วคราว (Temp Sandbox Copy + Mock Bridge)** เพื่อตรวจยืนยันถึง **"ผลลัพธ์จริงหลังทำงาน"** (Triad, สรรพนามตาม Profile/Taxonomy, Glossary/Dic, `_()` Safety/Displayable, และการแบ่งซีน) โดย **ห้ามแตะต้องหรือเขียนทับไฟล์จริงของโปรเจกต์/ตัวเกม** แล้วรายงานหลักฐานผลลัพธ์จริงก่อนส่งคำสั่งให้ผู้ใช้รันเสมอ

## 4. Fundamental System Principles (หลักการพื้นฐานของระบบ)
1. **State Persistence (Checkpointing):** งานประเภท Long-running Task หรืองานประมวลผลข้อมูลแบบ Batch จะต้องมีระบบ Checkpoint (บันทึกความคืบหน้าลงฮาร์ดดิสก์เป็นระยะ) เสมอ! ห้ามเก็บข้อมูลที่ประมวลผลเป็นชั่วโมงๆ ไว้ใน RAM อย่างเดียวเด็ดขาด เพื่อป้องกันความเสียหายเมื่อระบบขัดข้องและให้สามารถรันต่อ (Resume) จากจุดเดิมได้ทันที
2. **Adaptive Resilience (Auto Repair & Fallback):** โค้ดที่เรียกใช้งาน LLM API ทั้งหมด จะต้องมีระบบ Adaptive Reduce/Fallback โดยจะต้องสามารถคาดคะเนข้อจำกัด (เช่น Token Limits) ผ่านการคำนวณจำนวนตัวอักษรเพื่อหั่นล่วงหน้า (Pre-filter)
3. **No API Timeout Limits:** ห้ามกำหนดเวลา Timeout ในการทำ API Call (เช่น ต้องใช้ `timeout=None` เสมอ) เพื่อป้องกันปัญหาระบบตัดการทำงานเองเมื่อ AI ต้องใช้เวลาประมวลผลข้อมูลหรือสร้างคำตอบที่มีขนาดยาวมากๆ
4. **No Skip / 100% Success Guarantee:** งานประมวลผลข้อมูลทุกชนิด "ห้าม Skip (ข้าม)" เด็ดขาด! หากมีไฟล์ไหนประมวลผลไม่ได้ (เช่น 400 Bad Request, API หลุด, หรือข้อมูลมีปัญหา) ระบบจะต้องทำการ Auto-repair (ซ่อมแซมและปรับขนาดข้อมูลใหม่) และ Retry จนกว่าจะสำเร็จ หากแก้ไม่ได้จริงๆ ต้องหยุดทำงาน (Crash/Abort) ห้ามแกล้งทำเป็นว่าทำงานเสร็จแล้วแอบข้ามไฟล์นั้นไปเด็ดขาด!

## 5. Core System Mission (วิสัยทัศน์และเป้าหมายหลักของระบบ)
- **Universal Framework Paradigm (ไม่ใช่แค่เกมเดียว แต่ต้องรองรับทุกเกมในอนาคต 100%):**
  เป้าหมายสูงสุดของ Agentic Translation Framework (ATF) ไม่ใช่การแก้ปัญหาเฉพาะหน้าหรือการ Hardcode เพื่อให้แปลเกมตัวอย่างผ่าน แต่คือการสร้าง **"ระบบโครงร่างการแปลเกมอัตโนมัติสากล (Universal Game Localization Framework)"** ที่มีความยืดหยุ่น แข็งแกร่ง และสามารถนำไปเสียบใช้งาน (Plug-and-Play) กับเกมภาษา (RPG Maker / Visual Novel / Godot / Unity / Unreal) อื่นๆ ทั้งหมดหลังจากนี้ได้อย่างไร้รอยต่อ
- **Root Cause & Solution Documentation Requirement (บันทึกบทเรียนสู่งานสถาปัตยกรรมเสมอ):**
  ทุกครั้งที่มีการค้นพบปัญหา บั๊ก หรือขอบเขตความล้มเหลวใหม่ๆ (เช่น ปัญหา In-line Control Codes, ปัญหา Form Feed `\x0c`, ปัญหา Nested Plugin JSON, หรือปัญหา System Prompt Decay) ระบบจะต้องทำการวิเคราะห์สาเหตุรากเหง้า (RCA), บันทึกพฤติกรรมความล้มเหลวเดิม, และออกแบบขั้นตอนวิธีแก้ไขเชิงสถาปัตยกรรม บรรจุลงในเอกสาร ADR, SAD, และ SDD เสมอ เพื่อให้ตัว Framework เติบโตอย่างมีมาตรฐาน มีเอกสารอ้างอิงชัดเจน และป้องกันไม่ให้เกิดปัญหาเดิมซ้ำในเกมอื่นๆ อีกต่อไป

## 6. Session Memory & Single Source Checkpoint Adherence (ระเบียบความจำและการบันทึก Session)
- **[RULE_SINGLE_SOURCE_CHECKPOINT]**: ให้ยึดถือไฟล์ `file:///d:/Agentic%20Translation%20Framework%20(ATF)%20Project/.agents/memories/single_source_checkpoint.md` เป็น **"แหล่งอ้างอิงสถานะการทำงานเพียงแหล่งเดียว (Single Source of Truth)"** ของระบบ ห้ามอ้างอิงสถานะงานหรือความคืบหน้าจากแหล่งอื่นโดยเด็ดขาด:
  - อัปเดตการติ๊ก `[x]` เฉพาะเมื่องานหรือฟังก์ชันนั้นผ่านการ Verify และใช้งานได้จริง 100% แล้วเท่านั้น
  - อนุญาตให้เพิ่มหัวข้อเช็คลิสต์ใหม่ได้เฉพาะตอนที่มีแผนงานหรือสถาปัตยกรรมใหม่เพิ่มเข้ามาเท่านั้น
- **[RULE_SESSION_MEMORY_LOGGING]**: ทุกครั้งที่เสร็จสิ้นการทำงานในแต่ละ Session ก่อนจะจบการสนทนา จะต้องทำการบันทึกสรุปผลลงใน `file:///d:/Agentic%20Translation%20Framework%20(ATF)%20Project/.agents/memories/session_history.md` ให้ครบถ้วนทั้ง 6 มิติเสมอ:
  1. **สิ่งที่ทำ (Actions Executed):** โค้ดหรือเอกสารที่สร้าง/แก้ไข
  2. **แนวคิดเชิงสถาปัตยกรรม (Architectural Rationale):** เหตุผลและหลักการเบื้องหลัง
  3. **ความคืบหน้า (Progress & Milestones):** อ้างอิงเทียบกับ `single_source_checkpoint.md`
  4. **ผลการทดสอบ (Verification & Test Results):** ผลการรันตรวจสอบและไฟล์จริงบนดิสก์
  5. **สิ่งที่ต้องแก้ไข / อุปสรรค (Remaining Blockers / Next Fixes):** ประเด็นที่ต้องทำต่อ
  6. **สิ่งที่ใช้งานได้จริงแล้ว (Working Deliverables):** รายการผลงานที่เสร็จสมบูรณ์ 100%

## 7. Displayable & Player Experience Invariant (แปลเฉพาะสิ่งที่ผู้เล่นมองเห็นเท่านั้น)
- **[RULE_DISPLAYABLE_USER_EXPERIENCE_ONLY]**:
  1. **Player Experience Focus:** วัตถุประสงค์ของการแปลเกมคือการถ่ายทอดเนื้อเรื่องและอารมณ์ให้ผู้เล่นเสพประสบการณ์เป็นภาษาไทย ไม่ใช่การแปลงซอร์สโค้ดของเกมเป็นภาษาไทย
  2. **Zero Modification of Game Internals:** ข้อมูลใดๆ ที่เป็นกลไกการควบคุมเกมเบื้องหลังที่ผู้เล่นมองไม่เห็น (`Displayable == 'No'`) เช่น โค้ดคำสั่ง (Script Code), ตัวแปร (Variables), สวิตช์ (Switches), ชื่อ Event ภายใน, พารามิเตอร์ระบบ หรือ Developer Comments ต้องคงสภาพต้นฉบับภาษาเดิม 100% ห้ามแปลเด็ดขาด เพื่อป้องกันปัญหาเกมแครช (Zero Game Crash)
  3. **Plugin Text Localization Scope:** สำหรับปลั๊กอิน (Plugin Texts / Parameters) ให้สกัดและแปลเฉพาะข้อความในส่วนติดต่อผู้ใช้ (UI Strings, Menu Text, Command Labels, Displayed Picture Text) ที่แสดงผลบนหน้าจอให้ผู้เล่นเห็นเท่านั้น พารามิเตอร์เชิงเทคนิค ตัวแปร และฟังก์ชันภายในปลั๊กอินห้ามแตะต้องเด็ดขาด

## 8. Mechanical Zero-Hardcode Gate & Mandatory Code-Change Audit Loop (การป้องกันและตรวจสอบ Hardcode ทุกครั้งที่แก้/เขียนโค้ด)
- **[RULE_ZERO_HARDCODE_GATE]**:
  1. **Pre-Edit Literal Origin Check:** ก่อนเรียก `edit_file` หรือ `write_file` ลงใน `src/atf/`, ทุก String Literal, Regex Pattern, ชื่อฟังก์ชัน, ชื่อตัวแปร, และชื่อ Screen ที่กำลังจะเขียนลงโค้ด ต้องมาจากมาตรฐานของ Python / Ren'Py / RPGM / ATF เท่านั้น — ห้ามหยิบชื่อที่มาจากไฟล์ของเกมเป้าหมาย (เช่น ชื่อตัวละคร EN/TH, ชื่อฟังก์ชันเฉพาะเกม, ชื่อตัวแปร `ALL_CAPS` เฉพาะเกม, ชื่อ Screen เฉพาะเกม, หรือพาธเครื่อง) ลงใน `src/atf/` โดยเด็ดขาด
  2. **Mandatory Hardcode Check & Fix-Until-Clean Loop:** ทุกครั้งที่มีการปรับปรุงโค้ดของระบบใหม่ หรือเขียนไฟล์โค้ดใหม่ขึ้นมา ไฟล์นั้นจะต้องถูกตรวจสอบ Hardcode (ผ่าน Antigravity `PreToolUse` Hook `.agents/hooks.json` และ/หรือสคริปต์ `scripts/check_zero_hardcode.py`):
     - หากตรวจพบการ Hardcode ให้ทำการปรับปรุงแก้ไขโดยทันที ห้ามหาทางเลี่ยงตัวตรวจ
     - ต้องตรวจสอบ Hardcode ซ้ำทุกครั้งหลังแก้ไข จนมั่นใจว่าไม่มี Hardcode ที่ตรวจสอบได้หลงเหลืออยู่เลย (0 Violations)
  3. **Concise Post-Edit Hardcode Audit Summary (รายงานโดยสรุปเฉพาะรอบที่แก้/สร้างโค้ด):**
     - ไม่ต้องแปะรายงาน Compliance Audit ซ้ำๆ ในคำตอบที่ไม่ได้แก้ไขโค้ด
     - **แต่ทุกครั้งที่มีการแก้ไขหรือสร้างไฟล์โค้ดใหม่** หลังปรับปรุงเสร็จพร้อมใช้งาน ต้องรายงานผลลัพธ์โดยสรุปให้ผู้ใช้ทราบครบ 4 ประเด็น:
       1. เกิดอะไรขึ้นบ้าง (ไฟล์ที่สร้าง/แก้ไข)
       2. ตรวจพบการ Hardcode หรือไม่ และพบตรงไหน (ไฟล์/บรรทัด/ค่าที่พบ)
       3. ดำเนินการแก้ไขอย่างไร และแก้ไปกี่ครั้ง
       4. ผลการตรวจสอบ Hardcode ซ้ำหลังแก้เป็นอย่างไร (ผ่าน 0 Violations หรือมีข้อสังเกตใด)



