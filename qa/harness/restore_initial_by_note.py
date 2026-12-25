#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Restore the Initial column by Note from a snapshot CSV.

Safety properties:
  - Never overwrites --current or --snapshot.
  - Writes a NEW file at --out; refuses to overwrite an existing --out unless --force.
  - Only fills a blank current Initial.
  - Requires Note to match and normalized Original to match.
  - Keeps the current Speaker/Listener/Third_Person/Role/Filename/Row/Note.

This is a recovery helper for the 2026-12-11 --fresh incident. It does not
modify the game, source, packets, triad map, or checkpoint.

Usage:
  python restore_initial_by_note.py ^
    --current "E:\\...\\processed_dialogues_v3.csv" ^
    --snapshot "E:\\...\\backups\\csv\\processed_dialogues_v3_20261211_000611.bak.csv" ^
    --out "E:\\...\\processed_dialogues_v3.restored.csv"
"""

from __future__ import annotations

import argparse
import csv
import os
import re
import sys
from typing import Dict, List

csv.field_size_limit(min(sys.maxsize, 2_147_483_647))


def load_csv(path: str) -> List[Dict[str, str]]:
    with open(path, "r", encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def norm_text(value: str) -> str:
    return re.sub(r"\s+", " ", (value or "").replace("\u200b", " ")).strip()


def main() -> int:
    ap = argparse.ArgumentParser(description="Restore Initial by Note into a new CSV")
    ap.add_argument("--current", required=True, help="Current processed_dialogues_v3.csv")
    ap.add_argument("--snapshot", required=True, help="Snapshot backup with filled Initial")
    ap.add_argument("--out", required=True, help="New output CSV (must not exist unless --force)")
    ap.add_argument("--force", action="store_true", help="Allow overwriting an existing --out")
    args = ap.parse_args()

    current_path = os.path.abspath(args.current)
    snapshot_path = os.path.abspath(args.snapshot)
    out_path = os.path.abspath(args.out)

    if out_path in (current_path, snapshot_path):
        print("ERROR: --out must be a new file, not --current or --snapshot", file=sys.stderr)
        return 2
    if os.path.exists(out_path) and not args.force:
        print(f"ERROR: --out already exists: {out_path} (use --force to overwrite)", file=sys.stderr)
        return 2

    current = load_csv(current_path)
    snapshot = load_csv(snapshot_path)
    snap_by_note: Dict[str, Dict[str, str]] = {}
    dup_notes = 0
    for row in snapshot:
        note = row.get("Note") or ""
        if note in snap_by_note:
            dup_notes += 1
            continue
        snap_by_note[note] = row

    if not current:
        print("ERROR: current CSV is empty", file=sys.stderr)
        return 2
    header = list(current[0].keys())

    filled = 0
    skipped_nonempty = 0
    text_mismatch = 0
    missing_note = 0
    empty_snapshot = 0

    for row in current:
        note = row.get("Note") or ""
        if (row.get("Initial") or "").strip():
            skipped_nonempty += 1
            continue
        snap = snap_by_note.get(note)
        if snap is None:
            missing_note += 1
            continue
        snap_initial = (snap.get("Initial") or "").strip()
        if not snap_initial:
            empty_snapshot += 1
            continue
        if norm_text(row.get("Original") or "") != norm_text(snap.get("Original") or ""):
            text_mismatch += 1
            continue
        row["Initial"] = snap_initial
        filled += 1

    os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
    with open(out_path, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=header)
        writer.writeheader()
        writer.writerows(current)

    print("RESTORE SUMMARY")
    print(f"  current rows            : {len(current):,}")
    print(f"  snapshot rows           : {len(snapshot):,}")
    print(f"  snapshot duplicate Note : {dup_notes:,}")
    print(f"  Initial filled          : {filled:,}")
    print(f"  skipped (already filled): {skipped_nonempty:,}")
    print(f"  skipped (Note missing)  : {missing_note:,}")
    print(f"  skipped (Original diff) : {text_mismatch:,}")
    print(f"  skipped (snapshot empty): {empty_snapshot:,}")
    print(f"  output                  : {out_path}")
    print("NOTE: current speaker/triad columns were preserved; review the output before replacing anything.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
