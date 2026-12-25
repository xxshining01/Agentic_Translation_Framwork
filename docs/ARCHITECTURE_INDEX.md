# ATF Enterprise Architectural Master Index & Traceability Map
**Agentic Translation Framework (ATF) — Documentation Roadmap**

เอกสารฉบับนี้ทำหน้าที่เป็น **Master Index (สารบัญกลางและแผนที่นำทางสถาปัตยกรรม)** เพื่อเชื่อมโยงเอกสารการตัดสินใจทางสถาปัตยกรรม (ADR), เอกสารสถาปัตยกรรมระบบ (SAD), และเอกสารการออกแบบซอฟต์แวร์ (SDD) ทั้งหมดในโปรเจกต์เข้าด้วยกันเป็นโครงข่ายที่มีความสอดคล้องและตรวจสอบย้อนกลับได้ (Traceable Network) 100%

---

## 1. ผังรวมท่อส่งข้อมูลหลักของ ATF (ATF End-to-End Localization Pipeline)

```mermaid
flowchart TD
    subgraph Layer1["1. Raw Game Extraction & Data Modeling"]
        L1A["SAD-005: Raw Game Data Layer"] --> L1B["SAD-005: Control Code Masking & Parsing"]
        L1B --> L1C["SDD-004: Game Syntax & CSV Schema"]
    end

    subgraph Layer2["2. Macro Parameter Consensus (TLAS v4.0)"]
        L1C --> L2A["ADR-015: Elimination of Timeline Dependencies"]
        L2A --> L2B["SAD-010: Stage 1-3 Feature Extraction & Consensus"]
        L2B --> L2C["SDD-011: Python Statistical Consensus Engine"]
        L2C --> L2D["SDD-010 / SDD-012: Calibrated Character Profiles"]
    end

    subgraph Layer3["3. Translation Runtime, Code Masking & Smart Batching"]
        L2D --> L3A["ADR-010: Smart Batching Engine"]
        L3A --> L3B["ADR-019 / SAD-014: Stage 4.1 Control Code Masker"]
        L3B --> L3C["SDD-016: Semantic Tag Transformer"]
        L3C --> L3D["SAD-010: Stage 4 Translation Runtime"]
        L3D --> L3E["Raw Thai Translated Output (XML-Guarded)"]
    end

    subgraph Layer4["4. Typography & Line-Break Parity Restoration"]
        L3E --> L4A["ADR-019 / SAD-014: Stage 4.2 Tag Unmasker & Parity Assertion"]
        L4A --> L4B["ADR-016: Strict Invariant Restoration Architecture"]
        L4B --> L4C["SAD-011: Stage 5 Typography Alignment Engine"]
        L4C --> L4D["SDD-013: SmartLineSplitter Specification"]
        L4D --> L4E["100% Strict Line Parity Thai Dialogue"]
    end

    subgraph Layer5["5. State Persistence, Fault Tolerance & Plugin Localization"]
        L4E --> L5A["ADR-017 / SAD-012: Checkpoint Atomic Persistence"]
        L5A --> L5B["SDD-014: Untranslated Queue Filter Engine"]
        L5B --> L5C["ADR-018 / SAD-013: RPG Maker Plugin Extractor & Injector"]
        L5C --> L5D["Final Playable Localized Game Release"]
    end
```

---

## 2. ตารางรวมเอกสารทั้งหมดในระบบ (Complete Documentation Registry)

### 2.1 Architecture Decision Records (ADR) — บันทึกการตัดสินใจทางสถาปัตยกรรม
| ID | Title | Status | Scope / Core Impact |
|:---:|---|:---:|---|
| **ADR-000** | Initial Framework & Agent Architecture | Accepted | โครงสร้างพื้นฐาน Agentic Architecture แรกเริ่ม |
| **ADR-004** | Narrative Timeline & Map-Reduce Paradigm | Superseded | ระบบ Timeline ยุค v3.x (ถูกแทนที่ด้วย ADR-015) |
| **ADR-009** | TLAS Multi-Agent Orchestration | Accepted | สถาปัตยกรรมการประสานงานของ Multi-Agent |
| **ADR-010** | Smart Batching Engine | Accepted | การแบ่งก้อนข้อมูลบทสนทนาอย่างชาญฉลาดตามความจุ Token |
| **ADR-011** | Auto-Translation Memory | Accepted | ฐานข้อมูลหน่วยความจำการแปลระดับโปรเจกต์ |
| **ADR-012** | TLAS 3-Tier Fallback Engine | Accepted | ปรัชญาระบบลดหลั่น (Waterfall Evaluation) ป้องกันระบบหยุดชะงัก |
| **ADR-013** | 4D Relationship & Dynamic Overrides | Accepted | เมทริกซ์ความสัมพันธ์ 4 มิติและการ Override ตามอารมณ์ |
| **ADR-014** | Global Character Profile Consolidation | Accepted | การรวมศูนย์คุณลักษณะตัวละครข้ามทั้งโปรเจกต์ |
| **ADR-015** | Global-Relational Architecture Without Timeline | **Approved** | **TLAS v4.0:** ยกเลิก Timeline ใช้ Macro Consensus สรรพนาม 100% |
| **ADR-016** | Smart Line Splitting & Strict Invariant Restoration | **Approved** | **Typography Engine:** การันตีจำนวนบรรทัดตรงต้นฉบับ 100% ป้องกันคำประสม |
| **ADR-017** | Atomic Checkpoint Persistence & Pure Queue Filtering | **Approved** | **State Persistence:** ซิงค์ Checkpoint ข้าม Section สองทาง บันทึก Atomic ไร้ข้อมูลสูญหาย |
| **ADR-018** | RPG Maker Plugin Parameter Extraction & AST Injection | **Approved** | **Plugin Framework:** สกัดและฉีดคำแปล UI Text ใน `plugins.js` ปลอดภัย 100% |
| **ADR-019** | Control Code Masking & Bidirectional Parity Preservation | **Approved** | **Control Code Engine:** แปลงรหัสเกมเป็น Semantic XML ป้องกันแท็กหายและการแปลมั่ว |
| **ADR-020** | Tiered Self-Healing Protocol and Dynamic Glossary Propagation | **Approved** | **Self-Healing & Propagation:** กระบวนการฟื้นตัวแบบลดหลั่นและส่งต่อ Glossary อัตโนมัติ |
| **ADR-021** | Strict Pure Dialogue Thai Invariant | **Approved** | **Dialogue Purity:** ป้องกันข้อความบทแปลหลุด/ปนเปื้อนด้วยกฎ Invariant |
| **ADR-022** | Decoupled Legacy Curation & Rogue Translation Purge | **Approved** | **Curation Layer:** ล้างไพ่บทแปลหลอนในจังหวะเงียบและแท็กสลับขั้วจากอดีต |
| **ADR-023** | Dialogue-Corroborated Place Entity Extraction | **Approved** | **Glossary Precision:** สกัดชื่อสถานที่แท้จริงผ่านการเทียบเคียงบทสนทนา ขจัดขยะ Map Label ทางเทคนิค |
| **ADR-024** | Target Workspace Isolation & Patch Asset Separation | **Approved** | **Workspace Isolation:** รวมไฟล์ผลลัพธ์และฐานข้อมูลทั้งหมดไว้ในโฟลเดอร์ปลายทางที่ Browse ไว้ 100% |
| **[ADR-037](adr/ADR-037-Universal-RenPy-Evidence-Flow-and-Triad-Safe-Resume.md)** | Universal Ren'Py Evidence Flow & Triad-Safe Resume | Implemented; runtime pending | **Universal pipeline contracts:** displayable discovery, evidence strength, triad context, source-bound translation caches, fail-closed resume, and engine-aware verification |
| ADR-001 – ADR-008 (`.txt`) | Early Multi-Agent Architecture (Agentic, Workflow, Agent Matrix, Memory, Data Contract, Event Bus, Prompt Assembly, Validation Loop) | Proposed (Historical) | แนวคิดยุคแรก — ไม่มีโค้ดปัจจุบันรองรับ (event bus / agent classes ไม่มีใน `src/`) |
| **ADR-025** | Target Whitelist Invariant & Ambient Placeholder Exclusion | Approved | `build_character_whitelist.py` (`prepare-whitelist`) |
| **ADR-026** | Image Asset Decryption & High-Fidelity Typography Rendering | Accepted | `image_chat_localizer.py decrypt/render/encrypt`, `core/rpgm_image_crypto.py` |
| **ADR-029** | Deep Learning OCR & Robust Text Filtering | Accepted | `core/image_text_detector.py`, `image_chat_localizer.py scan/catalog` |
| **ADR-030** | Human-Vision Text-Bearing Classifier & Noise Purge | Accepted / Implemented | `image_chat_localizer.py scan/clean` |
| **ADR-031** | Spatial Paragraph Merging & Disk-Spreadsheet Sync | Accepted / Implemented | `image_chat_localizer.py catalog --rebuild` / `sync` |
| **ADR-032** | OCR Lexical Repair & Human-in-the-Loop Correction | Accepted / Implemented | `image_chat_localizer.py repair` |
| **ADR-033** | Adaptive Color Sampling & Auto-Fit Typography Rendering | Accepted / Implemented | `image_chat_localizer.py render` |
| **ADR-034** | Photoshop Hybrid Image Pipeline & OCR-Spreadsheet Bridge | Accepted / Implemented | `image_chat_localizer.py dedupe/propagate` |
| **ADR-035** | Decoupled Glossary-Profile Architecture & Zero-Fallback | Approved | `prepare-whitelist`, `prepare-profiles` |
| **ADR-036** | Ren'Py Universal Runtime i18n Data-Flow & FontGroup | Accepted | `src/atf/renpy/` |
| **[ADR-041](adr/ADR-041-RPGM-Localization-Quality-Loop.md)** | RPG Maker Localization Quality Loop | Accepted / Implemented | สกัด UI จากปลั๊กอิน JS เอง, ตัดคำไทยตอนเล่น (ZWSP + วัดกว้างหน้าต่าง), รูปภาพเฉพาะโหมดไทย, รวมคำแปลให้ตรง dic/glossary + ตรวจ DIC, ผูกชื่อแฝงญี่ปุ่น, กู้ฉากที่ ChatGPT เซ็นเซอร์, row-shift fallback |
| **[ADR-042](adr/ADR-042-RPGM-Mod-Zip-Uninstaller-and-Desktop-UI.md)** | RPGM Mod ZIP, Uninstaller and Desktop UI | Accepted / Implemented | `rpgm package` ได้ .zip + ตัวถอนที่คืนเกมเหมือนไม่เคยเปิด, หน้าต่างโปรแกรม `ATF.bat` |
| **[ADR-040](adr/ADR-040-Evidence-Grounded-Triad-and-Listener-Semantics.md)** | Evidence-Grounded Triad & Listener Semantics | Accepted (ส่วน C: Proposed) | Triad ตัดสินจากหลักฐานในเกม (โน้ตผู้พัฒนา, ภาพบนจอ, ธรรมเนียมการเขียน), 1 ฉากต่อครั้ง + evidence, นิยามผู้ฟัง (เสียงเปล่ง/อุทาน = None, หลายเป้าหมาย), `--eval-run` วัดกับเฉลย, ล็อกเป็นแค่ตาข่าย; แผน parts/quotes/group/channel |
| **[ADR-039](adr/ADR-039-Multi-Dimensional-Pronoun-Space-and-Translation-Context.md)** | Multi-Dimensional Pronoun Space & Translation Context | Accepted | สรรพนามจากเวกเตอร์ 4 มิติ (แท็กสังเกตได้ → ค่ามัธยฐานแยกบริบท → พื้นที่ของแต่ละคำใน `taxonomy.json["pronoun_space"]`), ชุดตัวเลือก + ระดับคำลงท้ายในขั้นแปล, บริบทฉากจาก Triad |
| **[ADR-038](adr/ADR-038-Shared-Core-Consolidation-and-RPGM-Native-Data-Layer.md)** | Shared Core Consolidation & RPG Maker Native Data Layer | Proposed | รวมโค้ดซ้ำ (manifest / bridge client / JSON I/O / plugins.js) และเพิ่ม `src/atf/rpgm/` อ่าน-เขียน `www/data/*.json` เอง |

---

### 2.2 System Architecture Documents (SAD) — พิมพ์เขียวสถาปัตยกรรมระบบ
| ID | Title | Status | Pipeline Layer / Role |
|:---:|---|:---:|---|
| **SAD-001** | ATF System Architecture Overview | Accepted | ภาพรวมระบบ ATF ยุคเริ่มต้น |
| **SAD-002** | TLAS Localization Architecture | Accepted | สถาปัตยกรรม TLAS Core System |
| **SAD-004** | Rule-Based Dialogue Localization Processing Pipeline | Accepted | ไปป์ไลน์การประมวลผลข้อความเกมและกฎภาษาศาสตร์ |
| **SAD-005** | TLAS Localization Engine 4D Pipeline | Accepted | รายละเอียดท่อส่งข้อมูล 4D Matrix และ Control Code Masking |
| **SAD-006** | Global Character Consolidation & Synthesis | Accepted | ระบบวิเคราะห์และรวบรวมโปรไฟล์ตัวละคร |
| **SAD-010** | TLAS Global-Relational Localization Architecture (v4.0) | **Approved** | สถาปัตยกรรมหลัก Stage 1–4 (Feature Extract $\to$ Consensus $\to$ Pronoun) |
| **SAD-011** | Typography Alignment and Line-Break Parity Architecture | **Approved** | **Stage 5 Engine:** การจัดวางตัวอักษร, Dynamic Windowing, Strict Parity |
| **SAD-012** | Fault-Tolerant Translation Runner & State Sync | **Approved** | **Stage 6 Engine:** Multi-Section Sync, Pure Queue Filter, Atomic Replacement |
| **SAD-013** | RPG Maker Plugin Localization Pipeline | **Approved** | **Stage 7 Engine:** Nested JSON Unpacker/Packer, Semantic Classifier, AST Guard |
| **SAD-014** | Control Code Masking and Sanitization Engine | **Approved** | **Stage 4.1 / 4.2 Engine:** Universal Code Normalizer, XML-like Guard, Tag Parity Assertion |
| SAD-001 – SAD-003 (ไม่มีชื่อต่อท้าย), SAD-002-TLAS-Architecture | Early Architecture / Smart Batching & Task Routing | Historical | อ้างโมดูล `orchestrator.py`, `event_bus.py`, `tlas_analyzer.py` ฯลฯ ที่ไม่มีในโค้ดปัจจุบัน |

---

### 2.3 Software Design Documents (SDD) — รายละเอียดการออกแบบเชิงวิศวกรรม
| ID | Title | Status | Technical Target / Module |
|:---:|---|:---:|---|
| **SDD-004** | TLAS Implementation Details | Accepted | ข้อกำหนดเชิงเทคนิค RPG Maker Syntax, Data Columns |
| **SDD-005** | TLAS Taxonomy v3.5 Specification | Accepted | โครงสร้าง Taxonomy และ Tag Definitions |
| **SDD-006** | Character & Metadata Schema | Accepted | โครงสร้าง JSON Schema ของโปรไฟล์และเมทาดาตา |
| **SDD-008** | Rule-Based Engine Specification | Accepted | อัลกอริทึมจัดการคำลงท้าย (ครับ/ค่ะ) และ Tokenizer |
| **SDD-010** | Global Character and Speech Schema | Accepted | โครงสร้างข้อมูลสรรพนามบุรุษที่ 1, 2, 3 รายคู่ความสัมพันธ์ |
| **SDD-011** | Python Consensus and Pronoun Engine | Accepted | ขั้นตอนวิธี Majority Vote, Trait Histogram และ Rule Engine |
| **SDD-012** | Data-Driven Taxonomy Calibration | Accepted | การ Calibrate พารามิเตอร์และ Threshold จากข้อมูลสถิติจริง |
| **SDD-013** | SmartLineSplitter & Typography Restoration Specification | **Approved** | ข้อกำหนดอัลกอริทึม `SmartLineSplitter`, ตาราง Scoring, Regex Library |
| **SDD-014** | Untranslated Queue Filter & Checkpoint Sync Engine | **Approved** | ข้อกำหนดอัลกอริทึมคัดกรองคิวบริสุทธิ์, Multi-Section Consolidation, Atomic Sync |
| **SDD-015** | RPG Maker Plugin Parameter Extractor & Injector | **Approved** | ข้อกำหนด `PluginASTParser`, `RecursiveJsonUnpacker/Packer`, Classifier, CSV Bridge |
| **SDD-016** | MessageCodeMasker and Tag Parity Specification | **Approved** | ข้อกำหนด `MessageCodeMasker`, Paired/Self-closing Tags Regex, Auto-Repair Logic |
| **SDD-017** | Place Entity Harvester and Dialogue Alignment | **Approved — ไม่มีโค้ดรองรับ** (`harvest_places.py` ถูกลบใน `f7a29ee`) | ข้อกำหนด `PlaceEntityHarvester`, `SeedSanitizer`, Dialogue Preposition Matcher |
| SDD-001 – SDD-003, SDD-007, SDD-009 | Early Data Models / Context Engine / Prompt Contracts / Mapping Engine / Profile Consolidator | Draft (Historical) | อ้าง `tlas_profile_consolidator.py` ฯลฯ ที่ไม่มีในโค้ดปัจจุบัน |

---

## 3. เมทริกซ์การตรวจสอบย้อนกลับทางสถาปัตยกรรม (Traceability Matrix)

| Requirement / Problem Area | Architectural Decision (ADR) | System Blueprints (SAD) | Detailed Design (SDD) | Verification Tool / Script |
|---|---|---|---|---|
| **Elimination of Pronoun Drift** | [ADR-015](adr/ADR-015-Global-Relational-Architecture-Without-Timeline.md) | [SAD-010](architecture/SAD-010-TLAS-Global-Relational-Architecture.md) | [SDD-011](design/SDD-011-Python-Consensus-and-Pronoun-Engine.md), [SDD-010](design/SDD-010-TLAS-Global-Character-and-Speech-Schema.md) | `python atf.py verify` (`verify_localization_triad.py`) |
| **Control Code & Escape Integrity** | [ADR-019](adr/ADR-019-Control-Code-Masking-and-Bidirectional-Parity-Preservation.md) | [SAD-014](architecture/SAD-014-Control-Code-Masking-and-Sanitization-Engine.md) | [SDD-016](design/SDD-016-MessageCodeMasker-and-Tag-Parity-Specification.md) | `python src/atf/core/control_code_masker.py` (self-test), `python src/atf/core/lqa_translation_auditor.py` |
| **Line-Count Parity (100% Parity)** | [ADR-016](adr/ADR-016-Smart-Line-Splitting-and-Strict-Invariant-Restoration.md) | [SAD-011](architecture/SAD-011-Typography-Alignment-and-Line-Break-Parity.md) | [SDD-013](design/SDD-013-SmartLineSplitter-and-Typography-Restoration.md) | `python src/atf/core/smart_line_splitter.py --test` |
| **Compound Word Integrity** | [ADR-016](adr/ADR-016-Smart-Line-Splitting-and-Strict-Invariant-Restoration.md) | [SAD-011](architecture/SAD-011-Typography-Alignment-and-Line-Break-Parity.md) | [SDD-013](design/SDD-013-SmartLineSplitter-and-Typography-Restoration.md) | `python src/atf/core/smart_line_splitter.py --test` |
| **Fault-Tolerant Checkpoint & Resume** | [ADR-017](adr/ADR-017-Atomic-Checkpoint-Persistence-and-Queue-Filtering.md) | [SAD-012](architecture/SAD-012-Fault-Tolerant-Translation-Runner-and-State-Sync.md) | [SDD-014](design/SDD-014-Untranslated-Queue-Filter-and-Checkpoint-Sync-Specification.md) | `python atf.py translate --dry-run` (checkpoint ใน `chatgpt_translator_runner.py`: `_load_checkpoint` / `_save_checkpoint`) |
| **Universal Ren'Py Evidence & Triad-Safe Translation** | [ADR-037](adr/ADR-037-Universal-RenPy-Evidence-Flow-and-Triad-Safe-Resume.md) | [SAD-012](architecture/SAD-012-Fault-Tolerant-Translation-Runner-and-State-Sync.md) | [SDD-011](design/SDD-011-Python-Consensus-and-Pronoun-Engine.md), [SDD-014](design/SDD-014-Untranslated-Queue-Filter-and-Checkpoint-Sync-Specification.md) | `prepare-audit --audit-only`, `verify_localization_triad.py` |
| **Plugin UI Localization** | [ADR-018](adr/ADR-018-RPG-Maker-MV-Plugin-Parameter-Extraction-and-AST-Injection.md) | [SAD-013](architecture/SAD-013-RPG-Maker-MV-Plugin-Localization-Pipeline.md) | [SDD-015](design/SDD-015-Plugin-Parameter-Extractor-and-Injector-Specification.md) | `extract_plugin_texts.py`, `inject_plugin_texts.py` |
| **Dialogue-Corroborated Places** | [ADR-023](adr/ADR-023-Dialogue-Corroborated-Place-Entity-Extraction.md) | [SAD-002](architecture/SAD-002-TLAS-Architecture.md) | [SDD-017](design/SDD-017-Place-Entity-Harvester-and-Dialogue-Alignment.md) | ไม่มีเครื่องมือปัจจุบัน (สคริปต์ถูกลบ); ชื่อสถานที่จากฐานข้อมูลเกมมาจาก `prepare-glossary` |

---

## 4. สถานะความสอดคล้องเอกสารกับโค้ด (Doc–Code Drift Register, ตรวจเมื่อ 2026-12-16)

ADR เป็นบันทึกประวัติการตัดสินใจ จึงไม่แก้เนื้อหาย้อนหลัง ตารางนี้บอกว่าส่วนใดของเอกสาร **ไม่ตรงกับโค้ดปัจจุบัน** และของจริงอยู่ที่ไหน

| เอกสาร | อ้างถึง (ไม่มีในโค้ดแล้ว) | ของจริงในปัจจุบัน |
| :--- | :--- | :--- |
| SAD-011, SDD-013 | `inspect_line_breaks.py`, `repair_line_breaks.py`, `sync_checkpoint_to_csv.py` | `core/smart_line_splitter.py` (เรียกอัตโนมัติใน `translate`; CLI `--file/--checkpoint/--test/--restore`) |
| SAD-012, SDD-014 | `translation_runner.py`, `sync_checkpoint_to_csv.py`, `diagnose_untranslated_discrepancy.py`, คลาส `CheckpointConsolidator` / `PureQueueFilter` | `tools/chatgpt_translator_runner.py` (`translate --empty-only`, checkpoint ในตัว) |
| SAD-013 | `verify_plugin_syntax.py` | ตรวจไวยากรณ์อยู่ใน `tools/inject_plugin_texts.py` (`verify`, `--dry-run`) |
| SDD-017, ADR-023 | `harvest_places.py`, คลาส `PlaceEntityHarvester` / `SeedSanitizer` | ไม่มี — ยังไม่ถูกพัฒนาใหม่หลังลบใน `f7a29ee` |
| ADR-019 | `RPGMakerControlCodeDriver`, `RenPyControlCodeDriver`, `UnityTMPControlCodeDriver` | `core/control_code_masker.py` (`MessageCodeMasker` คลาสเดียว ไม่แยก driver) |
| ADR-020, ADR-021 | `verify_translation_completion.py`, `repair_items_alignment.py`, `audit_and_fix_pseudo_translated.py` | `atf.py verify`, `atf.py clean-table` |
| ADR-024 | `import_delta_glossary.py`, `trace_game_scenes.py` | `atf.py translate-glossary`, `atf.py prepare-scenes` |
| ADR-025, ADR-035 | `tlas_consensus_engine.py` | `build_character_whitelist.py`, `analyze_character_profiles.py`, `sync_profiles_and_matrix.py` |
| ADR-030 – ADR-033 | `localize_images.py` | `tools/image_chat_localizer.py` (คำสั่งย่อยเดิมครบ) |
| ADR-004, ADR-014, SAD-002, SAD-006, SDD-004, SDD-006, SDD-009 | `tlas_analyzer.py`, `tlas_profile_consolidator.py`, `tlas_timeline_generator.py` ฯลฯ | ระบบ Timeline ถูกแทนด้วย ADR-015 (TLAS v4.0) |
| `export` (โค้ด) | อ่านคีย์ `output_translated_csv` จาก manifest | `setup` ไม่เคยเขียนคีย์นี้ — ใช้ `output_enriched_csv` (เขียนโดย `prepare-table`) |

