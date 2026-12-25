# Placeholder Parity Regression — DaisyBet Thai Mod

- **วันที่:** 2026-12-11
- **ขอบเขต:** `Daisy Bet_thai_mod (by Kotoba Works).zip` (artifact ที่ส่งมอบ) + ตารางแปลปัจจุบัน
- **วัตถุประสงค์:** ตรวจ placeholder parity ทุกชนิด และกำหนด regression check สำหรับ D-001

## 1. วิธีตรวจ

แยก `old "..."` / `new "..."` จาก `game/tl/Thai/*.rpy` ใน zip แล้วเทียบ:

| ชนิด | Regex | ระดับ |
|---|---|---|
| `{tu}` | `\{tu\}` | **Hard fail** |
| printf | `%(?:[-+ 0#]*\d*(?:\.\d+)?[diouxXeEfFgGcrs%])` | **Hard fail** |
| Ren'Py brace tags | `\{[^{}]+\}` | Hard fail เฉพาะ `{tu}`; tag อื่นเป็น warn |
| Square bracket text | `\[[^\[\]]+\]` | Warn (บางอันเป็นข้อความ UI ที่แปลได้) |
| `#ERROR!` | literal | **Hard fail** |

## 2. ผลตรวจ

### 2.1 `{tu}` — FAIL

- **147 / 834 แถว** ที่มี `{tu}` มีจำนวนไม่ตรง (17.63%)
- ตัวอย่าง `game/tl/Thai/atf_carried_english_nucleo.rpy`:

| บรรทัด | ต้นฉบับ | คำแปล | ปัญหา |
|---:|---|---|---|
| 1049 | `No te preocupes por el pagaré, {tu}.` | `…หรอก เธอ …` | `{tu}` หาย |
| 1053 | `Y a {tu} también…` | `…รินให้อีวานด้วย…` | แทนด้วย `อีวาน` |
| 1073 | `{tu}, ¿me dejas echarle una mano?` | `อีวาน ให้ฉันช่วยเธอ…` | แทนด้วย `อีวาน` |
| 1097 | `Hazle caso a {tu} en esta.` | `ตา นี้เชื่ออีวานเถอะ…` | แทนด้วย `อีวาน` |
| 1101 | `{tu} lo vio bien.` | `อีวานมองเกมขาดนะ…` | แทนด้วย `อีวาน` |
| 1121 | `{tu}, respira.` | `อีวาน หายใจลึก ๆ…` | แทนด้วย `อีวาน` |
| 1145 | `{tu}, ¿traes más chelas?` | `อีวาน นายมีเบียร์…` | แทนด้วย `อีวาน` |

- ตัวอย่างที่แทนด้วยคำอื่น: `เธอ` (line 1049), `นาย` (line 1077)
- ต้นเหตุที่สงสัย: โมเดลตีความ `{tu}` เป็นชื่อ/สรรพนามและแปลเป็นคำจริง; ไม่มี pre-export parity gate

### 2.2 printf — FAIL

- **5 / 9,922 pairs** มี placeholder ไม่ตรง; ทั้ง 5 กลายเป็น `#ERROR!`:

| ไฟล์ | บรรทัด | ต้นฉบับ | คำแปล |
|---|---:|---|---|
| `blackdaisy_init.rpy` | 50 | `+%d a la caja (ficha de la casa)` | `#ERROR!` |
| `blackdaisy_mapa.rpy` | 350 | `+%d a la lata` | `#ERROR!` |
| `blackdaisy_mapa.rpy` | 358 | `+%d a la lata: lo que gane Daisy…` | `#ERROR!` |
| `blackdaisy_mapa.rpy` | 366 | `+%d a la lata si le ganas` | `#ERROR!` |
| `blackdaisy_tanda.rpy` | 658 | `+%d a la lata (ficha de la casa)` | `#ERROR!` |

- ต้นเหตุ: `+` ต้นข้อความถูก spreadsheet ตีความเป็น formula → `#ERROR!` ก่อนเขียน TL
- ตารางปัจจุบันแก้เชิงกลไกแล้วโดยเติม U+200B นำหน้า 5 แถวนี้ (`+%d` → `\u200b+%d`) เพื่อกัน formula interpretation; ยังต้องตรวจว่า export ใหม่ไม่ทำ `#ERROR!` ซ้ำ

### 2.3 Brace tags — 150 mismatches, แต่ 147 เป็น `{tu}`

- 147 = `{tu}` (hard fail)
- 3 = การเพิ่ม closing tags ในคำแปล ซึ่งอาจถูกต้อง:
  - line 11425: `{a}` → `{a}`, `{/a}`
  - line 11429: `{a}`, `{b}` → `{a}`, `{b}`, `{/b}`, `{/a}`
  - line 11433: `{a}`, `{b}`, `{c}` → `{a}`, `{b}`, `{c}`, `{/b}`, `{/a}`
- สรุป: ไม่ควรใช้ brace-count แบบตรงตัวเป็น hard fail ทั้งหมด; ต้องยกเว้น `{tu}` และ tag-closing ที่ตั้งใจ

### 2.4 Square brackets — 10 mismatches, ไม่ใช่ defect

- ทั้ง 10 เป็น `[Juega N rondas]` → `[เล่น N รอบ]` ซึ่งเป็นข้อความ UI ที่แปลได้
- ไม่ควร fail จาก `[...]` ทั้งหมด; ควรตรวจเฉพาะ `[linea_txt!q]` แบบ dynamic

## 3. Regression check ที่ต้องเพิ่ม

### Hard fail (block export)

1. `{tu}` count ต้องเท่ากันทุกคู่
2. printf placeholder set ต้องเท่ากันทุกคู่
3. `#ERROR!`, `#REF!`, `#VALUE!` ต้องเป็น 0
4. `[linea_txt!q]` ต้องไม่ถูกแปลเป็นข้อความจริง; ต้องเป็น placeholder หรือถูก exclude

### Warn (human review)

1. `[...]` ข้อความเปลี่ยน — อนุญาตเฉพาะ UI text ที่ตั้งใจ
2. `{a}`/`{/a}` tag เพิ่ม/ลด — ตรวจว่า Ren'Py syntax ถูกต้อง
3. Whitespace/U+200B เปลี่ยน — normalize ก่อนเทียบ

### Acceptance

- Hard fail = 0 ทั้ง 4 ข้อ
- `MOD-001 = 0/834`, `MOD-002 = 0/9,922`, `MOD-003 = 0`
- Sample 20 แถวที่เคย fail ต้องแสดง `{tu}` ครบและไม่มี `อีวาน` แทนชื่อผู้เล่น

## 4. คำสั่ง reproduce

```powershell
Set-Location "D:\Agentic Translation Framework (ATF) Project"
python "qa\harness\qa_inventory.py" --output-dir "E:\GameTranslator\ATF_Output\DaisyBet-1.0.2-pc (output)"
```

ดูผล `MOD-001`, `MOD-002`, `MOD-003`, `MOD-004`
