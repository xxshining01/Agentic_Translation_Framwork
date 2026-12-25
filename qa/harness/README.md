# QA Harness

Python 3.9+ เท่านั้น ไม่ต้องติดตั้ง dependency เพิ่ม

## `qa_inventory.py` — read-only inventory

ตรวจ contract ของ output folder โดยไม่เขียนไฟล์ใด ๆ:

- CSV: จำนวนแถว, header, `Initial` filled, role/speaker distribution
- Packets: 988 packets / 8,241 dialogues, `speaker_locked` coverage, empty speaker
- Triad: map coverage, speaker/listener/third_person/role consistency, reasoning
- Checkpoint: schema version, fingerprints, batch/row counts
- Glossary/whitelist: character set, `dialogue_count`, Alex
- Profiles: Protagonist policy
- SFX: active patterns
- Runtime status: `--fresh` evidence, single-run history
- Old mod zip: `{tu}` / printf / `#ERROR!` parity
- Speaker drift vs the last filled snapshot (Note-keyed)

```powershell
python "qa\harness\qa_inventory.py" --output-dir "E:\GameTranslator\ATF_Output\DaisyBet-1.0.2-pc (output)"
python "qa\harness\qa_inventory.py" --output-dir "..." --json
python "qa\harness\qa_inventory.py" --output-dir "..." --strict   # exit 1 on FAIL
```

Exit code: `0` = no FAIL (WARN/INFO allowed), `1` = FAIL + `--strict`, `2` = missing input.

## `restore_initial_by_note.py` — optional recovery helper

กู้ `Initial` จาก snapshot โดยจับคู่ `Note` + normalized `Original`:

- ไม่แก้ `--current` หรือ `--snapshot`
- เขียนไฟล์ใหม่ที่ `--out`; ถ้ามีอยู่แล้วต้องใส่ `--force`
- เติมเฉพาะช่อง `Initial` ที่ว่าง
- คง speaker/listener/third-person/role ของ current ไว้

```powershell
python "qa\harness\restore_initial_by_note.py" `
  --current "E:\...\processed_dialogues_v3.csv" `
  --snapshot "E:\...\backups\csv\processed_dialogues_v3_20261211_000611.bak.csv" `
  --out "E:\...\processed_dialogues_v3.restored.csv"
```

ผลทดลอง baseline: เติมได้ 9,947/9,947 แถว; แต่ 2,135 แถวมี speaker drift และ 147 แถวมี `{tu}` loss จึงต้อง review ก่อน accept

## ข้อควรระวัง

- `qa_inventory.py` อ่าน mod zip และ output folder เท่านั้น
- `restore_initial_by_note.py` ไม่ใช่การ accept งาน; เป็นเครื่องมือกู้เพื่อลดการแปลซ้ำ
- ห้ามชี้ `--out` ไปที่ไฟล์ current/snapshot
