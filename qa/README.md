# QA — DaisyBet ATF Acceptance

โฟลเดอร์นี้เก็บ baseline, defect ledger และ harness สำหรับตรวจรับงาน ATF ของ DaisyBet (Ren'Py, Spanish → Thai)

## สถานะปัจจุบัน

- **Baseline:** 2026-12-11
- **Verdict:** **NOT ACCEPTED**
- **Critical:** 2 (D-001, D-005)
- **Major:** 7 (D-002, D-003, D-004, D-006, D-007, D-008, D-010)
- **Minor:** 1 (D-009)
- **หลักฐาน:** read-only; ไม่ได้รัน pipeline/LLM/SDK/export หรือแก้เกม/source

## โครงสร้าง

```
qa/
  README.md
  defect_ledger.md                 # defect cards: expected/actual/evidence/reproduction/acceptance
  reports/
    baseline_2026-12-11.md         # baseline report + commands + acceptance tests
    placeholder_parity_2026-12-11.md
  harness/
    qa_inventory.py                # read-only inventory/regression check
    restore_initial_by_note.py     # optional recovery helper (writes a NEW csv only)
    README.md
```

## เริ่มตรงไหน

1. อ่าน `reports/baseline_2026-12-11.md` สำหรับภาพรวมและคำสั่ง
2. อ่าน `defect_ledger.md` สำหรับรายละเอียดแต่ละใบ
3. รัน harness:

```powershell
Set-Location "D:\Agentic Translation Framework (ATF) Project"
python "qa\harness\qa_inventory.py" --output-dir "E:\GameTranslator\ATF_Output\DaisyBet-1.0.2-pc (output)"
```

## ข้อห้าม

- ห้ามใช้ `prepare-table --fresh`, `prepare-triad --fresh`, `translate --reset-checkpoint` โดยไม่มี written approval + snapshot
- ห้ามแก้ไฟล์ใน `game/`, `tl/`, CSV, packets, triad map, checkpoint หรือ glossary จากฝั่ง QA โดยตรง
- การกู้ `Initial` ต้องเขียนไฟล์ใหม่เท่านั้น (ดู `restore_initial_by_note.py`)

## เกณฑ์รับงาน

- Critical = 0
- error rate รวม ≤ 5% จากหน่วยที่ตรวจจริง
- ผ่าน acceptance tests AT-01..AT-10 ใน baseline report
