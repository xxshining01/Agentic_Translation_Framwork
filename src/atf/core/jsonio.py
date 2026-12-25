#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""JSON I/O ที่ทุก Stage ใช้ร่วมกัน (ADR-038 ขั้น 2)"""
import json
import os
from typing import Any


def load_json_safe(path: str) -> Any:
    """อ่าน JSON (รองรับ BOM); ไม่มีไฟล์หรืออ่านไม่ได้คืน None"""
    if path and os.path.exists(path):
        try:
            with open(path, "r", encoding="utf-8-sig") as f:
                return json.load(f)
        except Exception:
            pass
    return None


def atomic_write_json(path: str, payload: Any) -> None:
    """เขียนผ่านไฟล์ .tmp แล้ว os.replace — ไฟล์เดิมไม่เสียถ้าโพรเซสตายกลางทาง"""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
    os.replace(tmp, path)
