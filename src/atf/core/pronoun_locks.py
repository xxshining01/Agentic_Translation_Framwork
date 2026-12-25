#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Pronoun locks carried from a previous patch of the same game.

A game update is translated on top of an earlier, already released translation. The profiler may
derive different pronouns this time; locking each pair to the word the earlier patch used keeps the
new lines consistent with the lines whose translation was carried over.

tlas/pronoun_locks.json: {"source": <old profiles dir>, "locks": {speaker: {target: {slot: word}}}}
slots: self_pronoun, target_pronoun, third_person_pronoun ("Self" target holds only self_pronoun).
"""
import glob
import json
import os
from typing import Any, Dict, Optional, Tuple

LOCK_FILE = "pronoun_locks.json"
SLOTS = ("self_pronoun", "target_pronoun", "third_person_pronoun")


def _first(value: Any) -> str:
    return next((p.strip() for p in str(value or "").split("/") if p.strip() and p.strip().lower() != "none"), "")


def build_from_profiles(profiles_dir: str) -> Dict[str, Dict[str, Dict[str, str]]]:
    """speaker -> target -> {slot: word} from every relationship (base_state.relationships) of the old profiles."""
    locks: Dict[str, Dict[str, Dict[str, str]]] = {}
    for path in sorted(glob.glob(os.path.join(glob.escape(profiles_dir), "*.json"))):
        try:
            with open(path, encoding="utf-8") as f:
                prof = json.load(f)
        except (OSError, ValueError):
            continue
        speaker = str(prof.get("name") or os.path.splitext(os.path.basename(path))[0]).strip()
        rels = (prof.get("base_state") or {}).get("relationships") or prof.get("relationships") or []
        for rel in rels if isinstance(rels, list) else []:
            target = str((rel or {}).get("target_name") or "").strip()
            style = (rel or {}).get("speech_style")
            if not target or not isinstance(style, dict):
                continue
            slots = ("self_pronoun",) if target == "Self" else SLOTS
            words = {s: _first(style.get(s)) for s in slots if _first(style.get(s))}
            if words:
                locks.setdefault(speaker, {})[target] = words
    return locks


def write_from_previous(old_tlas_dir: str, new_tlas_dir: str) -> int:
    """Create tlas/pronoun_locks.json once (never overwritten: the user may have edited it). Returns the number of locked pairs."""
    dst = os.path.join(new_tlas_dir, LOCK_FILE)
    if os.path.exists(dst):
        return -1
    locks = build_from_profiles(os.path.join(old_tlas_dir, "profiles"))
    if not locks:
        return 0
    os.makedirs(new_tlas_dir, exist_ok=True)
    with open(dst, "w", encoding="utf-8") as f:
        json.dump({"source": os.path.join(old_tlas_dir, "profiles"), "locks": locks}, f, ensure_ascii=False, indent=2)
    return sum(len(t) for t in locks.values())


def load(tlas_dir: Optional[str]) -> Dict[str, Dict[str, Dict[str, str]]]:
    try:
        with open(os.path.join(tlas_dir or "", LOCK_FILE), encoding="utf-8") as f:
            locks = (json.load(f) or {}).get("locks") or {}
        return locks if isinstance(locks, dict) else {}
    except (OSError, ValueError, AttributeError):
        return {}


def apply(locks: Dict[str, Dict[str, Dict[str, str]]], speaker: str, target: str,
          style: Dict[str, Any]) -> Tuple[Dict[str, Any], bool]:
    """Force the locked word into each slot (one option only, so no per-scene switch can move away from it)."""
    words = (locks.get(speaker) or {}).get(target)
    out = dict(style or {})
    if not words:
        # คู่ใหม่ของตัวละครเดิม: ผู้ฟังเป็นคู่ใหม่ได้ แต่คำแทนตัวของผู้พูดต้องเหมือนที่แพตช์ก่อนใช้
        own = ((locks.get(speaker) or {}).get("Self") or {}).get("self_pronoun")
        if not own:
            return style, False
        out.update(self_pronoun=own, self_options=[own])
        return out, False
    for slot, word in words.items():
        out[slot] = word
        out[slot.replace("_pronoun", "_options")] = [word]
    out["derivation_rule"] = "PREVIOUS_PATCH_LOCK"
    return out, True
