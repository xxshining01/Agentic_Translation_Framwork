#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Universal CSV Spreadsheet Formula Guard
======================================
ป้องกันไม่ให้ Microsoft Excel / Google Sheets ตีความข้อความในเกมที่ขึ้นต้นด้วย
`=`, `+`, `-`, `@` เป็นสูตรคำนวณ (Formula) จนเกิด `#ERROR!` / `#NAME?`

หลักการ:
  - เมื่อเขียนลง CSV: เติม Zero-Width Space (`\u200b`) นำหน้าเฉพาะเซลล์ที่ขึ้นต้นด้วย `=`, `+`, `-`, `@`
    (มองไม่เห็นด้วยตาเปล่าทั้งใน Excel และ Google Sheets และไม่เพิ่มอักขระ `'` ให้รบกวน)
  - เมื่อ ATF อ่าน CSV กลับมาใช้งาน (แปล / LQA / Export / Inject): ถอด `\u200b` นำหน้าออก 100%
"""

import re
from typing import List

_FORMULA_PREFIX_RE = re.compile(r"^\s*[=+\-@]")
_PROTECTED_PREFIX_RE = re.compile(r"^\u200b+(?=\s*[=+\-@])")
_SPREADSHEET_ERROR_TOKENS = {
    "#ERROR!",
    "#NAME?",
    "#VALUE!",
    "#REF!",
    "#DIV/0!",
    "#N/A",
    "#NUM!",
    "#NULL!",
}


def protect_csv_cell(val: str) -> str:
    """เติม Zero-Width Space นำหน้าหากข้อความขึ้นต้นด้วย =, +, -, @ (Idempotent)"""
    if not val or not isinstance(val, str):
        return val
    if val.startswith("\u200b"):
        return val
    if _FORMULA_PREFIX_RE.match(val):
        return "\u200b" + val
    return val


def unprotect_csv_cell(val: str) -> str:
    """ถอด Zero-Width Space ที่เติมไว้ป้องกันสูตรออกคืนค่าต้นฉบับ 100%"""
    if not val or not isinstance(val, str):
        return val
    return _PROTECTED_PREFIX_RE.sub("", val)


def protect_csv_row(row: List[str], max_cols: int = 2) -> List[str]:
    """ป้องกันสูตรเฉพาะคอลัมน์ข้อความ (ค่าเริ่มต้น: Original และ Initial)"""
    if not row:
        return row
    out = list(row)
    limit = min(len(out), max_cols) if max_cols > 0 else len(out)
    for idx in range(limit):
        if isinstance(out[idx], str):
            out[idx] = protect_csv_cell(out[idx])
    return out


def is_spreadsheet_error(val: str) -> bool:
    """ตรวจสอบว่าเป็นค่า Error ที่หลุดมาจากสูตร Excel/Google Sheets หรือไม่"""
    if not val or not isinstance(val, str):
        return False
    return val.strip().upper() in _SPREADSHEET_ERROR_TOKENS
