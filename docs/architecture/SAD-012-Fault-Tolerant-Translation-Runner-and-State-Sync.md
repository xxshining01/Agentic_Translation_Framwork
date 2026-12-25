# Software Architecture Document (SAD)

> **สถานะการใช้งานจริง (ตรวจ 2026-12-16):** `tools/chatgpt_translator_runner.py` (`atf.py translate`, `--empty-only`); `translation_runner.py` / `sync_checkpoint_to_csv.py` / `diagnose_untranslated_discrepancy.py` ไม่มีแล้ว — ดู [Doc–Code Drift Register](../ARCHITECTURE_INDEX.md)

**หมายเลขเอกสาร:** SAD-012  
**ชื่อระบบ:** Fault-Tolerant Translation Runner and State Synchronization Architecture  
**สถานะ:** Approved Architecture  
**วันที่:** 2026-09-23  
**เอกสารอ้างอิง:** ADR-017, SDD-014, SAD-011, ADR-016  

---

## 1. บทนำและวิสัยทัศน์ของระบบ (System Overview & Architectural Vision)

ในการแปลเกมสเกลขนาดใหญ่ (Large-Scale Game Localization) ที่มีข้อมูลหลายหมื่นบรรทัดและต้องใช้เวลาประมวลผลต่อเนื่องข้ามคืน ความเสี่ยงสูงสุดไม่ได้อยู่ที่ "คุณภาพการแปล" เพียงอย่างเดียว แต่อยู่ที่ **"ความล้มเหลวของการจัดการสภาวะการทำงาน (State Inconsistency & Data Loss)"**

สถาปัตยกรรม **Fault-Tolerant Translation Runner and State Synchronization** ทำหน้าที่เป็น **Stage 6: State Persistence & Safe Synchronization Layer** ซึ่งเป็นปราการด่านสุดท้ายของไปป์ไลน์ ATF มีพันธกิจหลักในการรับประกันความปลอดภัยของข้อมูล 100% (Zero Data Loss), การจัดคิวแปลที่บริสุทธิ์ (Pure Untranslated Queue), การรันต่อได้ทันทีเมื่อระบบสะดุด (Instant Resumption), และการซิงค์ข้อมูลสอดคล้องกันแบบสองทิศทาง (Bi-directional Parity)

### เสาหลักทางสถาปัตยกรรม (Core Architectural Pillars)
1. **Unified Multi-Section Synchronization:** รวบรวมและประสานคำแปลจากทุก Section ใน Checkpoint ให้เป็นหนึ่งเดียว ป้องกันปัญหาคำแปลตกค้างจากการเปลี่ยนชื่อไฟล์ CSV ปลายทาง
2. **Atomic OS-Level Persistence:** รับประกันว่าไฟล์ Checkpoint JSON และ Target CSV จะไม่มีวันเสียหายจากการถูกตัดโปรเซสกลางคัน โดยใช้ Atomic Temporary Write (`.tmp` $\to$ `os.replace`)
3. **Pure Queue Purity & Zero Waste:** คัดกรองเฉพาะบทสนทนาและข้อความที่มนุษย์มองเห็นจริง (`Displayable=Yes`) เท่านั้นที่ส่งเข้าคิวแปล ป้องกันการเสีย Token และเวลาไปกับสัญลักษณ์ว่างเปล่าหรือรหัสควบคุมเกม
4. **Cadence-Based Checkpointing:** บันทึกสถานะการแปลลงฮาร์ดดิสก์อย่างสม่ำเสมอทุกๆ $N$ แถว รองรับการ Resume งานได้ทันทีภายใน 1 วินาที
5. **No API Timeout & No Skip Guarantee:** ปฏิบัติตามกฎเหล็กของระบบ โดยไม่กำหนด Timeout ในการเรียก LLM API (`timeout=None`) และห้ามข้ามแถวที่เกิดข้อผิดพลาดโดยเด็ดขาด พร้อมระบบ Auto-Repair และ Adaptive Fallback

---

### 1.1 ตำแหน่งของระบบในภาพรวมไปป์ไลน์ของ ATF (Placement in ATF Global Pipeline)

```
[SAD-005: Raw Game Data Layer] 
       │ (สกัดบทสนทนา & จัดโครงสร้าง CSV)
       ▼
[SAD-010: Global-Relational Macro Engine (Stage 1-3)] 
       │ (Macro Consensus & Deterministic Pronouns)
       ▼
[SAD-010: Stage 4 Translation Runtime] 
       │ (LLM Translation Engine ส่งมอบ Raw Thai Output)
       ▼
[SAD-011: Stage 5 Typography & Line-Break Parity Engine] 
       │ (SmartLineSplitter จัดระเบียบบรรทัดตรงต้นฉบับ 100%)
       ▼
[SAD-012: Stage 6 Persistence & State Synchronization] <--- (ตำแหน่งของเอกสารฉบับนี้)
       │ (Pure Queue Filtering -> Cadence Checkpointing -> Atomic Multi-Section Sync)
       ▼
[Final Playable Localized Game & Resilient Checkpoint Data]
```

---

## 2. โครงสร้างความสัมพันธ์ระหว่างโมดูล (Component Architecture)

```mermaid
graph TB
    subgraph CLI_Interface["CLI & Runner Layer"]
        SYNC_CLI["sync_checkpoint_to_csv.py<br>(Two-Way State Synchronizer)"]
        DIAG_CLI["diagnose_untranslated_discrepancy.py<br>(Queue & Checkpoint Inspector)"]
        RUNNER["translation_runner.py<br>(Batch Pipeline Runner)"]
    end

    subgraph Core_Engine["Fault-Tolerant Core Engine (Stage 6)"]
        QF["PureQueueFilter<br>(Untranslated Queue Filter Engine)"]
        CC["CheckpointConsolidator<br>(Multi-Section Aggregator)"]
        ATM["AtomicPersistenceManager<br>(Atomic File Replacer & Flusher)"]
        RCM["ResumeCrashManager<br>(Cadence State Controller)"]
    end

    subgraph Upstream_Engine["Typography Alignment (Stage 5)"]
        SLS["SmartLineSplitter<br>(Strict Line Parity Engine)"]
    end

    subgraph Storage_Layer["Physical Storage & OS Layer"]
        CSV_FILE["Target CSV Files<br>(Example RPGM Game/*.csv)"]
        CP_JSON["Checkpoint JSON<br>(chatgpt_translation_checkpoint.json)"]
        BAK_DIR["Timestamped Backups<br>(*.backup_sync_YYYYMMDD_HHMMSS)"]
        TMP_FS["Atomic Temp Files<br>(*.tmp)"]
    end

    SYNC_CLI --> CC
    SYNC_CLI --> SLS
    SYNC_CLI --> ATM
    DIAG_CLI --> QF
    DIAG_CLI --> CC
    RUNNER --> QF
    RUNNER --> RCM
    RUNNER --> ATM

    CC --> CP_JSON
    ATM --> TMP_FS
    TMP_FS --> CSV_FILE
    TMP_FS --> CP_JSON
    ATM --> BAK_DIR
```

---

## 3. ผังลำดับการทำงาน (Interaction Sequence Diagram)

```mermaid
sequenceDiagram
    autonumber
    actor Runner as User / Batch Runner
    participant CLI as sync_checkpoint_to_csv.py
    participant CC as CheckpointConsolidator
    participant QF as PureQueueFilter
    participant SLS as SmartLineSplitter (Stage 5)
    participant ATM as AtomicPersistenceManager
    participant FS as File System (OS Level)

    Runner->>CLI: Execute Sync & Alignment Command
    CLI->>CC: consolidate_all_sections(checkpoint_path)
    CC->>FS: Load chatgpt_translation_checkpoint.json
    FS-->>CC: Raw Checkpoint Dict
    CC-->>CLI: Unified Translation Map (20,641+ unique rows)

    CLI->>FS: Read Target CSV Rows
    loop For each CSV Row
        CLI->>QF: evaluate_row(row, unified_map)
        alt Case 1: Initial empty & Found in Unified Map
            QF-->>CLI: Fill Candidate
            CLI->>SLS: split_thai_to_match_original(orig, trans)
            SLS-->>CLI: Strict Parity Formatted Text
            CLI->>CLI: Update In-Memory Buffer
            CLI->>CC: Register update to all section keys
        else Case 2: Already translated but mismatched lines
            QF-->>CLI: Line Mismatch Candidate
            CLI->>SLS: split_thai_to_match_original(orig, current_init)
            SLS-->>CLI: Strict Parity Formatted Text
            CLI->>CLI: Update In-Memory Buffer
            CLI->>CC: Register update to all section keys
        else Case 3: Untranslated & Pure Dialogue Candidate
            QF-->>CLI: Add to Active Queue (Waiting for Translation)
        end
    end

    CLI->>ATM: commit_atomic_persistence(target_csv, checkpoint_json)
    ATM->>FS: Create Timestamped CSV Backup (.backup_sync_*.csv)
    ATM->>FS: Create Timestamped Checkpoint Backup (.backup_sync_*.json)
    ATM->>FS: Write target_csv.tmp & checkpoint.json.tmp
    ATM->>FS: os.fsync() + os.replace() to target paths
    ATM-->>CLI: Persistence Success (Zero Data Loss Verified)
    CLI-->>Runner: Formatted Summary Report (Rows Filled, Repaired, Queued)
```

---

## 4. รายละเอียดขั้นตอนการทำงานของสถาปัตยกรรม (Pipeline Breakdown)

### Stage 6.1: Multi-Section Consolidation
สกัดและยุบรวมก้อนข้อมูลคำแปลจาก `checkpoint_data["csv_translations"]`:
1. ตรวจสอบคีย์ทุกคีย์ใน `csv_translations` (เช่น `"SSPV034v1.35 - Trans - Processed_v3.csv"`, `"SSPV034v1.35 - Trans - Processed_v3_translated.csv"`, และชื่อไฟล์ปัจจุบัน)
2. รวมคำแปลเข้าสู่ `unified_translations: Dict[str, str]` โดยอิงดัชนีหมายเลขแถว (`row_index`)
3. เมื่อตรวจพบว่าแถวใดได้รับการอัปเดตหรือจัดบรรทัดใหม่ ให้สะท้อนค่าที่ซ่อมแซมแล้วกลับสู่ **ทุก Section** ใน Checkpoint ทันที

### Stage 6.2: Pure Untranslated Queue Filtering
ระบบจำแนกประเภทแถวใน CSV ก่อนส่งเข้าคิวแปล:
1. **Eligibility Filter:**
   - ตรวจสอบ `Displayable == "Yes"`
   - ตรวจสอบ `Role \in {"Dialogue/Story", "System/Menu", "Skill/Item"}`
2. **Content Sanitization:**
   - ปฏิเสธแถวที่มีเฉพาะสัญลักษณ์ เช่น `re.match(r"^[\s\-_.\*]+$", orig)`
   - ปฏิเสธแถวที่มีเฉพาะ Game Control Codes เช่น `\^`, `\!`
   - แถวที่ไม่ผ่านเกณฑ์ด้านภาษา ให้คัดลอกค่าจาก `Original` ไปยัง `Initial` โดยอัตโนมัติ (Auto-Bypass)
3. **Queue Prioritization:**
   - จัดลำดับแถวบทสนทนาที่มี Speaker และข้อความต่อเนื่องเข้าสู่คิวแปลตามลำดับของเรื่องราว

### Stage 6.3: Cadence-Based Checkpointing & Resume Strategy
1. **Cadence Trigger:**
   - บันทึก Checkpoint ลงดิสก์ทุกครั้งที่แปลเสร็จ $N$ แถว (ค่ามาตรฐาน $N = 10$) หรือทุกๆ 60 วินาที
2. **Instant Resume:**
   - เมื่อเริ่มต้นกระบวนการแปล ระบบจะโหลด `checkpoint_data` ขึ้นมาตรวจสอบทันที หากแถวใดมีผลลัพธ์ใน Checkpoint แล้ว ระบบจะดึงคำแปลมาใส่และข้ามการเรียก API ทันที การันตีการ Resume ภายในเวลาน้อยกว่า 1 วินาที

### Stage 6.4: Two-Stage Atomic Persistence Protocol
เพื่อป้องกันปัญหาไฟดับหรือโปรเซสถูกตัดกลางคัน:
```
[In-Memory Buffer]
       │
       ▼ (1. Write complete bytes)
[Target.tmp] ──(2. os.fsync)──► [Disk Platter]
       │
       ▼ (3. os.replace - OS Atomic Invariant)
[Target File] (Replaced instantaneously without corrupt state)
```

---

## 5. การวิเคราะห์ความซับซ้อนและประสิทธิภาพ (Complexity & Performance)

1. **Time Complexity:**
   - การรวบรวม Section ใน Checkpoint: $O(S \cdot M)$ โดยที่ $S$ คือจำนวน Section (~3 Section) และ $M$ คือจำนวนคำแปล (~20,000 แถว) $\to \approx 60,000$ operations ($< 0.05$ วินาที)
   - การคัดกรอง Pure Queue Filter: $O(N)$ โดยที่ $N$ คือจำนวนแถวใน CSV (~82,538 แถว) $\to \approx 0.15$ วินาที
   - การเขียน Checkpoint JSON แบบ Atomic: $O(S \cdot M)$ ใช้เวลาประมาณ $0.2 - 0.4$ วินาที
   - **เวลารวมทั้งหมดในการทำ Full Sync & Filter:** ไม่เกิน 2.5 วินาที สำหรับทั้งโปรเจกต์
2. **Space Complexity:**
   - หน่วยความจำสำหรับ Checkpoint Map: ~35 MB
   - หน่วยความจำสำหรับ CSV Buffer: ~50 MB
   - หน่วยความจำรวมขณะทำงาน: ไม่เกิน 120 MB (ปลอดภัยบนระบบทุกระดับ)

---

## 6. เมทริกซ์การจัดการข้อผิดพลาดและความเสี่ยง (Failure Modes & Recovery Matrix)

| Failure Scenario | Root Cause | Impact | Architectural Mitigation Strategy |
|---|---|---|---|
| **Process Killed Mid-Write** | โปรเซสถูกปิดกะทันหันขณะกำลังเขียน Checkpoint JSON | ไฟล์ JSON เสียหาย (Corrupted JSON) ข้อมูลการแปลสูญหาย | **Atomic Swap:** เขียนลง `.tmp` และทำการ `os.fsync()` ก่อนใช้ `os.replace()` ซึ่งรับประกันระดับ OS ว่าไฟล์ปลายทางจะไม่มีวันเสียหาย |
| **Section Name Mismatch** | มีการเปลี่ยนชื่อไฟล์ CSV ปลายทางในแต่ละรอบการทำงาน | ระบบมองเห็นว่ายังไม่ได้แปล เกิดการส่งแปลซ้ำซ้อน | **Multi-Section Consolidation:** สแกนและรวมคำแปลจากทุก Section Key ใน Checkpoint เสมอ |
| **API 400 Bad Request / Payload Error** | ข้อความใน Batch มี Control Code แปลกปลอมหรือยาวเกิน Token Limit | โมเดลปฏิเสธการประมวลผล | **Adaptive Reduce & Retry:** หั่นครึ่ง Batch ทันที (Split Batch), กรอง Control Codes และ Retry ซ้ำจนกว่าจะสำเร็จ (No Skip Rule) |
| **Network Disconnection** | เครือข่ายหลุดระหว่างส่งแปล | โปรเซสหยุดชะงัก | **Cadence Checkpoint + Infinite Retry:** มีสถานะล่าสุดบันทึกอยู่ใน Checkpoint ไม่เกิน 10 แถวที่ผ่านมา สามารถต่อเน็ตและสั่ง Resume ได้ทันที |
| **Console Encoding Crash** | เทอร์มินัลรันด้วยโค้ดเพจที่ไม่รองรับ UTF-8 (เช่น CP874) | สคริปต์แครชด้วย `UnicodeEncodeError` | **Standard Stream Re-wrapping:** หุ้ม `sys.stdout` และ `sys.stderr` ด้วย UTF-8 Wrapper ตั้งแต่ส่วนหัวของสคริปต์ |

---

## 7. แผนภาพการเชื่อมโยงทางสถาปัตยกรรม (Architectural Traceability & Cross-References)

| Document ID | Title | Relationship to this Architecture |
|---|---|---|
| **[ADR-017](../adr/ADR-017-Atomic-Checkpoint-Persistence-and-Queue-Filtering.md)** | Atomic Checkpoint Persistence & Pure Queue Filtering | บันทึกการตัดสินใจทางสถาปัตยกรรม (ADR) ที่เป็นรากฐานของ SAD ฉบับนี้ |
| **[SDD-014](../design/SDD-014-Untranslated-Queue-Filter-and-Checkpoint-Sync-Specification.md)** | Untranslated Queue Filter and Checkpoint Sync Specification | รายละเอียดการออกแบบเชิงวิศวกรรม, โครงสร้างข้อมูล และอัลกอริทึมของโมดูลนี้ |
| **[SAD-011](SAD-011-Typography-Alignment-and-Line-Break-Parity.md)** | Typography Alignment and Line-Break Parity Architecture | โมดูล Stage 5 ต้นน้ำซึ่งส่งมอบบทสนทนาที่จัดระเบียบบรรทัดตรงกับต้นฉบับ 100% |
| **[ADR-016](../adr/ADR-016-Smart-Line-Splitting-and-Strict-Invariant-Restoration.md)** | Smart Line Splitting & Strict Invariant Restoration | กฎการตัดคำและ Invariant Postcondition ที่ Stage 6 ต้องเรียกใช้ขณะ Sync ข้อมูล |
| **[SAD-010](SAD-010-TLAS-Global-Relational-Architecture.md)** | TLAS Global-Relational Localization Architecture (v4.0) | สถาปัตยกรรมหลักชั้นบนที่ส่งมอบคำแปลเข้าสู่ Translation Runtime |
| **[ARCHITECTURE_INDEX](../ARCHITECTURE_INDEX.md)** | ATF Master Architectural Index | แผนที่แสดงผังรวมท่อส่งข้อมูล (Pipeline Map Layer 1-5) ทั้งหมดของ ATF |

---

## 8. Translation Resume Integrity Addendum (ADR-037)

The Stage 6 runner now enforces a source-bound resume contract. Basename and row number alone do not identify a translation: CSV entries are keyed by normalized full path and checked against a versioned hash of source/context columns and manifest languages; chunk entries are checked against the current source text, speaker, scene/file identity, and manifest languages. Legacy entries without matching fingerprints are preserved but ignored.

Before translating a positional queue item, the runner verifies that the queue's `original` equals the current CSV row and leaves any nonempty target cell intact. A mismatch is an explicit stale-queue error. Malformed checkpoints fail closed. CSV and checkpoint writes use timestamped session backups, unique temporary files, `flush`/`fsync`, and atomic replacement; the CSV is committed before the checkpoint.

See [ADR-037](../adr/ADR-037-Universal-RenPy-Evidence-Flow-and-Triad-Safe-Resume.md) for the implementation decision and limitations. Runtime verification remains pending.

The shared runner item builders for CSV, queue, plugin, chunk, and empty-row translation also preserve available `Speaker`, `Listener`, and `Third_Person` values through the common translation and repair contract. Chunk cache fingerprints cover the same triad fields and scene identity. When a CSV has triad columns, current row values take precedence over queue copies. Direct CSV cache restoration fills blank targets only and never replaces a nonempty target that differs from source. Queue batches commit the CSV before updating the checkpoint; no checkpoint-only progress is recorded ahead of the source table.

Ren'Py's character resolver may preserve an unrecognized say identifier as a raw string for diagnosis. Scene-packet generation must keep that value as a clue, not promote it to an authoritative speaker. It marks only explicit literal names, known Character/string variables, resolved cast names, and locked Python evidence as authoritative. Packets carry the raw identifier, source reference, and `speaker_locked` flag; explicit `false` prevents the post-triad guardrail from overriding the AI result. Conflicting locked evidence stays unresolved, and changes to this contract invalidate prior triad fingerprints. The current DaisyBet packet file predates this field and must be refreshed before deciding whether a triad/table resume is needed.
