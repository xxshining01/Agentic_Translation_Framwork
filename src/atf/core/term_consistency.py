# -*- coding: utf-8 -*-
"""
คำเดียวกันต้องแปลเหมือนกันทั้งเกม (ชื่อเมนู/ไอเท็ม/คำ UI สั้น ๆ)
=================================================================
หลังแปลเสร็จ: ต้นฉบับสั้น (ไม่ใช่บทพูด) ที่ถูกแปลต่างกันในแต่ละแถว/แต่ละไฟล์ CSV
  1. มีใน dic_glossary / tlas_glossary -> ใช้คำแปลจากนั้นทุกแถว
  2. ไม่มี -> ใช้คำแปลที่พบบ่อยที่สุด แล้วบันทึกลง dic_glossary (manual=False) ให้รอบแปลต่อไปใช้คำเดียวกัน
บทพูด (Dialogue/Monologue/ScrollText หรือมีแท็กชื่อ \\N<..>) ไม่ถูกแตะ: ประโยคเดียวกันในฉากต่างกันแปลต่างกันได้
"""
import collections
import csv
import json
import os
from typing import Dict, List, Optional, Tuple

DIALOGUE_ROLES = {"dialogue", "monologue", "scrolltext", "message speaker name"}
MAX_TERM_LEN = 30


def _read(path: str) -> Tuple[List[str], List[Dict[str, str]], str, str]:
    raw = open(path, "rb").read()
    enc = "utf-8-sig" if raw.startswith(b"\xef\xbb\xbf") else "utf-8"
    nl = "\r\n" if b"\r\n" in raw else "\n"
    with open(path, "r", encoding=enc, newline="") as f:
        rd = csv.DictReader(f)
        return list(rd.fieldnames or []), list(rd), enc, nl


def _write(path: str, header: List[str], rows: List[Dict[str, str]], enc: str, nl: str) -> None:
    tmp = path + ".tmp_terms"
    with open(tmp, "w", encoding=enc, newline="") as f:
        w = csv.DictWriter(f, fieldnames=header, lineterminator=nl)
        w.writeheader()
        w.writerows(rows)
    os.replace(tmp, path)


def _is_term(r: Dict[str, str]) -> bool:
    o = r.get("Original") or ""
    return (bool((r.get("Initial") or "").strip()) and r.get("Displayable") != "No" and "\n" not in o
            and 0 < len(o) <= MAX_TERM_LEN and "\\N<" not in o
            and (r.get("Role") or "").strip().lower() not in DIALOGUE_ROLES)


def known_terms(dic: dict, glossary: dict) -> Dict[str, str]:
    """ต้นฉบับ -> คำแปลที่กำหนดไว้ (glossary ชื่อ/ไอเท็ม/สถานที่ ก่อน แล้วจึง dic)"""
    from atf.core.lqa_translation_auditor import LQATranslationAuditor
    out: Dict[str, str] = {}
    for key, e in ((dic or {}).get("dictionary") or {}).items():
        ja = (e.get("ja") or key) if isinstance(e, dict) else ""  # รายการส่วนใหญ่ใช้คีย์เป็นต้นฉบับ
        # เฉพาะคำที่ตั้งใจกำหนด (เกณฑ์เดียวกับ LQA): คำทั่วไปอย่าง 中 อาจเป็น "กลาง" ในเมนู ไม่บังคับ
        if ja and e.get("th") and LQATranslationAuditor.dic_term_enforced(ja, e):
            out[ja] = e["th"]
    for sec, items in (glossary or {}).items():
        if sec.startswith("_") or not isinstance(items, dict):
            continue
        for ja, e in items.items():
            if isinstance(e, dict) and e.get("th"):
                out[ja] = e["th"]
    return out


def unify_terms(csv_paths: List[str], dic_path: Optional[str], glossary_path: Optional[str] = None,
                apply: bool = True) -> List[Tuple[str, str, List[str], str]]:
    """คืนรายการ (ต้นฉบับ, คำที่ใช้, คำแปลเดิมที่ต่างกัน, ที่มา 'dic'|'new') — apply=False = แค่รายงาน"""
    load = lambda p: json.load(open(p, encoding="utf-8-sig")) if p and os.path.exists(p) else {}
    dic, glossary = load(dic_path), load(glossary_path)
    terms = known_terms(dic, glossary)
    files = {p: _read(p) for p in csv_paths if p and os.path.exists(p)}

    seen: Dict[str, collections.Counter] = collections.defaultdict(collections.Counter)
    for _, rows, _, _ in files.values():
        for r in rows:
            if _is_term(r):
                seen[r["Original"]][r["Initial"]] += 1

    decided: Dict[str, str] = {}
    report = []
    for o, cnt in seen.items():
        if len(cnt) < 2 and not (o in terms and terms[o] not in cnt):
            continue
        if o in terms:
            decided[o] = terms[o]
            report.append((o, terms[o], sorted(cnt), "dic"))
        else:
            decided[o] = cnt.most_common(1)[0][0]
            report.append((o, decided[o], sorted(cnt), "new"))
    if not apply or not decided:
        return report

    for p, (header, rows, enc, nl) in files.items():
        changed = False
        for r in rows:
            t = decided.get(r.get("Original") or "")
            if t and _is_term(r) and r["Initial"] != t:
                r["Initial"] = t
                changed = True
        if changed:
            _write(p, header, rows, enc, nl)

    new = [(o, t, variants) for o, t, variants, src in report if src == "new"]
    if new and dic_path:
        dic.setdefault("dictionary", {})
        for o, t, variants in new:
            dic["dictionary"][o] = {
                "ja": o, "th": t, "category": "UI / Term (auto-unified)", "contexts": {},
                "prohibited": [v for v in variants if v != t], "manual": False,
                "notes": "ATF: ต้นฉบับเดียวกันเคยถูกแปลหลายแบบ เลือกแบบที่พบบ่อยที่สุด (แก้ได้ แล้วรัน translate ซ้ำ)",
            }
        tmp = dic_path + ".tmp_terms"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(dic, f, ensure_ascii=False, indent=2)
        os.replace(tmp, dic_path)
    return report


def sync_dic_with_glossary(dic_path: Optional[str], glossary_path: Optional[str]) -> List[Tuple[str, str, str]]:
    """dic ที่เป็นชื่อเดียวกับใน glossary (ตรงกัน หรือขาด/เกินไม่เกิน 2 ตัว เช่น 得チケット / お得チケット)
    แต่แปลไม่ตรง glossary -> ใช้คำของ glossary (ชื่อไอเท็ม/สถานที่/ตัวละครในเกม) — ไม่แตะรายการ manual
    คืน [(ต้นฉบับ, คำเดิม, คำใหม่)]"""
    if not (dic_path and glossary_path and os.path.exists(dic_path) and os.path.exists(glossary_path)):
        return []
    dic = json.load(open(dic_path, encoding="utf-8-sig"))
    glossary = json.load(open(glossary_path, encoding="utf-8-sig"))
    names = [(k, e["th"]) for sec, items in glossary.items() if not sec.startswith("_") and isinstance(items, dict)
             for k, e in items.items() if isinstance(e, dict) and e.get("th")]
    changed = []
    for key, e in (dic.get("dictionary") or {}).items():
        ja = e.get("ja") or key if isinstance(e, dict) else ""
        if not ja or e.get("manual"):
            continue
        for gk, gth in names:
            # คำหลักภาษาญี่ปุ่นอยู่ท้าย: 得チケット = お得チケット แต่ エッチ ≠ エッチな本 (エッチ แค่ขยาย 本)
            close = gk == ja or (gk.endswith(ja) and len(gk) - len(ja) <= 2 and len(ja) >= 3)
            if close and gth != e.get("th") and gth not in str(e.get("th")):
                changed.append((ja, e.get("th"), gth))
                e.setdefault("prohibited", [])
                if e.get("th") and e["th"] not in e["prohibited"]:
                    e["prohibited"].append(e["th"])
                e["th"] = gth
                e["contexts"] = {k: gth for k in (e.get("contexts") or {})}
                e["notes"] = f"ATF: ใช้ชื่อตาม glossary ({gk})"
                break
    if changed:
        tmp = dic_path + ".tmp_terms"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(dic, f, ensure_ascii=False, indent=2)
        os.replace(tmp, dic_path)
    return changed
