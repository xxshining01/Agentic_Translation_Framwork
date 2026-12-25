#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ATF DaisyBet QA inventory (READ-ONLY).

Reads the current Ren'Py output folder and reports objective contract checks for:
  - processed_dialogues_v3.csv
  - tlas/scene_packets.json
  - tlas/triad_resolution_map.json
  - tlas/checkpoints/triad_resolution_checkpoint.json
  - tlas/tlas_glossary.json + tlas/character_whitelist.json
  - tlas/logs/atf_runtime_status.json
  - the shipped Thai mod zip (optional, placeholder parity only)

This script never writes to the game, source, CSV, packets, map, checkpoint,
glossary, or mod zip. It only prints a report and (optionally) JSON.

Usage:
  python qa_inventory.py --output-dir "E:\\GameTranslator\\ATF_Output\\DaisyBet-1.0.2-pc (output)"
  python qa_inventory.py --output-dir "..." --json
  python qa_inventory.py --output-dir "..." --strict

Exit code:
  0 = no FAIL checks (WARN/INFO allowed)
  1 = at least one FAIL and --strict was supplied
"""

from __future__ import annotations

import argparse
import collections
import csv
import json
import os
import re
import sys
import zipfile
from typing import Any, Dict, Iterable, List, Optional, Tuple

DEFAULT_OUTPUT = r"E:\GameTranslator\ATF_Output\DaisyBet-1.0.2-pc (output)"
EXPECTED_HEADER = [
    "Original", "Initial", "Displayable", "Role",
    "Speaker", "Listener", "Third_Person",
    "Filename", "Row", "Note",
]
ROLE_MAP = {
    "Dialogue": "Dialogue/Story",
    "Monologue": "Narration/Story",
    "System": "UI/String",
}
PRINTF_RE = re.compile(r"%(?:[-+ 0#]*\d*(?:\.\d+)?[diouxXeEfFgGcrs%])")


def load_json(path: str) -> Any:
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def load_csv(path: str) -> List[Dict[str, str]]:
    with open(path, "r", encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def norm_text(value: str) -> str:
    """Normalize whitespace-only changes used by the table rebuilder."""
    return re.sub(r"\s+", " ", (value or "").replace("\u200b", " ")).strip()


def iter_fingerprint_keys(obj: Any, prefix: str = "") -> Iterable[str]:
    if isinstance(obj, dict):
        for key, value in obj.items():
            path = f"{prefix}/{key}" if prefix else str(key)
            if "fingerprint" in str(key).lower():
                yield path
            yield from iter_fingerprint_keys(value, path)
    elif isinstance(obj, list):
        for idx, value in enumerate(obj):
            yield from iter_fingerprint_keys(value, f"{prefix}[{idx}]")


def parse_tl_pairs_from_zip(zip_path: str) -> List[Tuple[str, int, str, str]]:
    """Return (tl_file, old_line, old_text, new_text) for game/tl/Thai/*.rpy."""
    pairs: List[Tuple[str, int, str, str]] = []
    with zipfile.ZipFile(zip_path) as zf:
        for name in zf.namelist():
            if not (name.startswith("game/tl/Thai/") and name.endswith(".rpy")):
                continue
            try:
                lines = zf.read(name).decode("utf-8").splitlines()
            except UnicodeDecodeError:
                lines = zf.read(name).decode("utf-8", "replace").splitlines()
            old_text: Optional[str] = None
            old_line = 0
            for line_no, line in enumerate(lines, 1):
                m_old = re.match(r'\s*old\s+"(.*)"\s*$', line)
                if m_old:
                    old_text = m_old.group(1)
                    old_line = line_no
                    continue
                m_new = re.match(r'\s*new\s+"(.*)"\s*$', line)
                if m_new and old_text is not None:
                    pairs.append((name, old_line, old_text, m_new.group(1)))
                    old_text = None
    return pairs


class Report:
    def __init__(self) -> None:
        self.rows: List[Dict[str, str]] = []

    def add(self, check_id: str, status: str, check: str, actual: str,
            expected: str = "", evidence: str = "") -> None:
        self.rows.append({
            "id": check_id,
            "status": status,
            "check": check,
            "expected": expected,
            "actual": actual,
            "evidence": evidence,
        })

    def counts(self) -> Dict[str, int]:
        return dict(collections.Counter(r["status"] for r in self.rows))

    def print_table(self) -> None:
        print("=" * 110)
        print("ATF DaisyBet QA INVENTORY (READ-ONLY)")
        print("=" * 110)
        print(f"{'ID':<10} {'STATUS':<7} {'CHECK':<42} ACTUAL")
        print("-" * 110)
        for r in self.rows:
            print(f"{r['id']:<10} {r['status']:<7} {r['check'][:42]:<42} {r['actual']}")
            if r["expected"] and r["status"] in ("FAIL", "WARN"):
                print(f"{'':>10} {'':<7} expected: {r['expected']}")
            if r["evidence"]:
                print(f"{'':>10} {'':<7} evidence: {r['evidence']}")
        print("-" * 110)
        print("SUMMARY:", ", ".join(f"{k}={v}" for k, v in sorted(self.counts().items())))
        print("=" * 110)


def main() -> int:
    parser = argparse.ArgumentParser(description="Read-only ATF DaisyBet QA inventory")
    parser.add_argument("--output-dir", default=os.environ.get("ATF_OUTPUT_DIR", DEFAULT_OUTPUT))
    parser.add_argument("--mod-zip", default=None,
                        help="Path to the Thai mod zip. Auto-detected in output-dir when omitted.")
    parser.add_argument("--json", action="store_true", help="Print machine-readable JSON.")
    parser.add_argument("--strict", action="store_true", help="Exit 1 when any FAIL is found.")
    args = parser.parse_args()

    base = os.path.abspath(args.output_dir)
    csv_path = os.path.join(base, "processed_dialogues_v3.csv")
    tlas = os.path.join(base, "tlas")
    report = Report()

    if not os.path.isdir(base):
        print(f"ERROR: output dir not found: {base}", file=sys.stderr)
        return 2
    if not os.path.exists(csv_path):
        print(f"ERROR: CSV not found: {csv_path}", file=sys.stderr)
        return 2

    # ---------------------------------------------------------------- CSV
    csv_rows = load_csv(csv_path)
    header = list(csv_rows[0].keys()) if csv_rows else []
    report.add("CSV-001", "PASS" if len(csv_rows) == 9947 else "FAIL",
               "CSV data row count", f"{len(csv_rows):,}", "9,947",
               csv_path)
    report.add("CSV-002", "PASS" if header == EXPECTED_HEADER else "FAIL",
               "CSV header (10 columns)", f"{len(header)} columns: {header}",
               str(EXPECTED_HEADER), csv_path)

    initial_filled = sum(1 for r in csv_rows if (r.get("Initial") or "").strip())
    report.add("CSV-003", "WARN" if initial_filled == 0 else "PASS",
               "Initial column filled", f"{initial_filled:,} / {len(csv_rows):,}",
               "> 0 for a translatable baseline; 0 means the table is untranslated",
               csv_path)

    role_counts = collections.Counter(r.get("Role", "") for r in csv_rows)
    report.add("CSV-004", "INFO", "Role distribution",
               ", ".join(f"{k}={v:,}" for k, v in role_counts.most_common()),
               "", csv_path)

    speaker_counts = collections.Counter(r.get("Speaker", "") for r in csv_rows)
    report.add("CSV-005", "INFO", "Speaker distribution",
               ", ".join(f"{k}={v:,}" for k, v in speaker_counts.most_common()),
               "", csv_path)

    tu_rows = [r for r in csv_rows if "{tu}" in (r.get("Original") or "")]
    report.add("PH-001", "INFO", "CSV rows containing {tu}",
               f"{len(tu_rows):,}", "", "count only; parity is checked against the mod")

    # ------------------------------------------------------------ packets
    packets_path = os.path.join(tlas, "scene_packets.json")
    packet_dialogues: List[Dict[str, Any]] = []
    packet_count = 0
    if os.path.exists(packets_path):
        packets = load_json(packets_path)
        packet_count = len(packets.get("packets", []))
        for pkt in packets.get("packets", []):
            packet_dialogues.extend(pkt.get("dialogues", []))
    report.add("PKT-001", "PASS" if packet_count == 988 else "FAIL",
               "Scene packets", f"{packet_count:,}", "988", packets_path)
    report.add("PKT-002", "PASS" if len(packet_dialogues) == 8241 else "FAIL",
               "Packet dialogue entries", f"{len(packet_dialogues):,}", "8,241", packets_path)

    locked = sum(1 for d in packet_dialogues if "speaker_locked" in d)
    empty_speaker = sum(1 for d in packet_dialogues if not (d.get("speaker") or "").strip())
    report.add("PKT-003", "FAIL" if locked == 0 else "PASS",
               "Packet entries with speaker_locked",
               f"{locked:,} / {len(packet_dialogues):,}",
               "all entries must carry speaker_locked (ADR-037 §2/§11)",
               packets_path)
    report.add("PKT-004", "WARN" if empty_speaker else "INFO",
               "Packet entries with empty speaker",
               f"{empty_speaker:,} / {len(packet_dialogues):,}",
               "0 for a fully locked packet set", packets_path)

    # --------------------------------------------------------------- triad
    triad_path = os.path.join(tlas, "triad_resolution_map.json")
    triad = load_json(triad_path) if os.path.exists(triad_path) else {}
    report.add("TRI-001", "PASS" if len(triad) == len(packet_dialogues) else "FAIL",
               "Triad map entries vs packet rows",
               f"{len(triad):,} vs {len(packet_dialogues):,}", "equal", triad_path)

    row_by_num = {str(i): r for i, r in enumerate(csv_rows, 1)}
    role_mismatch: List[Tuple[str, str, str]] = []
    speaker_mismatch: List[Tuple[str, str, str]] = []
    listener_mismatch: List[Tuple[str, str, str]] = []
    third_mismatch: List[Tuple[str, str, str]] = []
    reasoning_filled = 0
    for key, val in triad.items():
        row = row_by_num.get(str(val.get("csv_row", key)))
        if row is None:
            continue
        if str(val.get("reasoning") or "").strip():
            reasoning_filled += 1
        expected_role = ROLE_MAP.get(str(val.get("role") or ""), str(val.get("role") or ""))
        if expected_role != (row.get("Role") or ""):
            role_mismatch.append((str(val.get("csv_row")), expected_role, row.get("Role", "")))
        if str(val.get("speaker") or "") != (row.get("Speaker") or ""):
            speaker_mismatch.append((str(val.get("csv_row")), str(val.get("speaker") or ""), row.get("Speaker", "")))
        if str(val.get("listener") or "") != (row.get("Listener") or ""):
            listener_mismatch.append((str(val.get("csv_row")), str(val.get("listener") or ""), row.get("Listener", "")))
        if str(val.get("third_person") or "") != (row.get("Third_Person") or ""):
            third_mismatch.append((str(val.get("csv_row")), str(val.get("third_person") or ""), row.get("Third_Person", "")))

    report.add("TRI-002", "PASS" if not speaker_mismatch else "FAIL",
               "Triad speaker vs CSV Speaker", f"{len(speaker_mismatch):,} mismatches",
               "0", triad_path)
    report.add("TRI-003", "PASS" if not listener_mismatch else "FAIL",
               "Triad listener vs CSV Listener", f"{len(listener_mismatch):,} mismatches",
               "0", triad_path)
    report.add("TRI-004", "PASS" if not third_mismatch else "FAIL",
               "Triad third_person vs CSV", f"{len(third_mismatch):,} mismatches",
               "0", triad_path)
    report.add("TRI-005", "FAIL" if role_mismatch else "PASS",
               "Triad role vs CSV Role", f"{len(role_mismatch):,} mismatches",
               "0 (normalized Dialogue/Monologue/System)",
               ", ".join(f"row {r[0]}: {r[1]} != {r[2]}" for r in role_mismatch[:5]))
    report.add("TRI-006", "FAIL" if reasoning_filled == 0 else "PASS",
               "Triad entries with non-empty reasoning",
               f"{reasoning_filled:,} / {len(triad):,}",
               "> 0, or a separate evidence artifact linked per row", triad_path)

    # ----------------------------------------------------------- checkpoint
    cp_path = os.path.join(tlas, "checkpoints", "triad_resolution_checkpoint.json")
    checkpoint = load_json(cp_path) if os.path.exists(cp_path) else {}
    version = str(checkpoint.get("version", ""))
    completed = checkpoint.get("completed_batches", [])
    fingerprints = list(iter_fingerprint_keys(checkpoint))
    report.add("CP-001", "PASS" if version == "3.0" else "FAIL",
               "Triad checkpoint schema version", version or "(missing)",
               "3.0 (source TRIAD_CACHE_SCHEMA_VERSION = 3)", cp_path)
    report.add("CP-002", "FAIL" if not fingerprints else "PASS",
               "Triad checkpoint fingerprint fields", f"{len(fingerprints):,}",
               ">= 1 per reusable batch", cp_path)
    report.add("CP-003", "INFO", "Triad checkpoint completed batches / resolved rows",
               f"{len(completed):,} batch keys / {len(checkpoint.get('resolved_triads', {})):,} rows",
               "", cp_path)

    # ---------------------------------------------------- glossary/whitelist
    glossary_path = os.path.join(tlas, "tlas_glossary.json")
    whitelist_path = os.path.join(tlas, "character_whitelist.json")
    glossary = load_json(glossary_path) if os.path.exists(glossary_path) else {}
    whitelist = load_json(whitelist_path) if os.path.exists(whitelist_path) else {}
    gl_chars = glossary.get("Characters", {})
    wl_chars = whitelist.get("qualified_characters", [])
    wl_counts = {str(c.get("name")): int(c.get("dialogue_count") or 0) for c in wl_chars}
    gl_counts = {str(k): int(v.get("dialogue_count") or 0) for k, v in gl_chars.items()}
    count_mismatch = {
        name: (gl_counts.get(name), wl_counts.get(name))
        for name in sorted(set(gl_counts) | set(wl_counts))
        if gl_counts.get(name) != wl_counts.get(name)
    }
    report.add("GLO-001", "PASS" if len(gl_chars) == len(wl_chars) else "FAIL",
               "Glossary characters vs whitelist", f"{len(gl_chars)} vs {len(wl_chars)}",
               "same qualified set", glossary_path)
    report.add("GLO-002", "FAIL" if count_mismatch else "PASS",
               "Glossary dialogue_count vs whitelist",
               f"{len(count_mismatch)} mismatches",
               "0; e.g. Daisy 11 vs 3,277, Marco 4 vs 693",
               ", ".join(f"{k}: {a} vs {b}" for k, (a, b) in list(count_mismatch.items())[:5]))
    report.add("GLO-003", "FAIL" if "Alex" not in gl_chars else "PASS",
               "Default player name in glossary", "Alex" if "Alex" in gl_chars else "missing",
               "Alex / อเล็กซ์ present, or an explicit runtime localization rule",
               glossary_path)

    profile_dir = os.path.join(tlas, "profiles")
    profiles = sorted(f for f in os.listdir(profile_dir) if f.endswith(".json")) if os.path.isdir(profile_dir) else []
    report.add("PRO-001", "WARN" if "Protagonist" not in [os.path.splitext(p)[0] for p in profiles] else "PASS",
               "Protagonist profile present", f"{len(profiles)} profiles: {', '.join(os.path.splitext(p)[0] for p in profiles)}",
               "Protagonist or an explicit player-character policy", profile_dir)

    # ---------------------------------------------------------------- SFX
    sfx_path = os.path.join(tlas, "sfx_glossary.json")
    if os.path.exists(sfx_path):
        sfx = load_json(sfx_path)
        active = (sfx.get("_metadata") or {}).get("total_active_patterns", len(sfx.get("sfx_lexicon", {})))
        report.add("SFX-001", "WARN" if not active else "PASS",
                   "Active SFX patterns", str(active),
                   "> 0 only if source actually contains SFX",
                   sfx_path)

    # ------------------------------------------------------------- runtime
    runtime_path = os.path.join(tlas, "logs", "atf_runtime_status.json")
    if os.path.exists(runtime_path):
        runtime = load_json(runtime_path)
        cmdline = runtime.get("cmdline") or []
        report.add("RUN-001", "WARN" if "--fresh" in cmdline else "INFO",
                   "Last runtime command used --fresh",
                   " ".join(str(x) for x in cmdline),
                   "no --fresh without written approval",
                   f"pid={runtime.get('pid')} started={runtime.get('started_at')} updated={runtime.get('updated_at')}")
        report.add("RUN-002", "WARN", "Runtime status history",
                   "single-run file (overwritten per run)",
                   "append-only audit trail for destructive commands", runtime_path)

    # ------------------------------------------------------ old mod parity
    mod_zip = args.mod_zip
    if not mod_zip:
        candidates = sorted(
            os.path.join(base, f) for f in os.listdir(base)
            if f.lower().endswith(".zip") and "thai" in f.lower()
        )
        mod_zip = candidates[0] if candidates else None
    if mod_zip and os.path.exists(mod_zip):
        pairs = parse_tl_pairs_from_zip(mod_zip)
        tu_pairs = [p for p in pairs if "{tu}" in p[2] or "{tu}" in p[3]]
        tu_bad = [p for p in tu_pairs if p[2].count("{tu}") != p[3].count("{tu}")]
        printf_bad = [
            p for p in pairs
            if sorted(PRINTF_RE.findall(p[2])) != sorted(PRINTF_RE.findall(p[3]))
        ]
        error_rows = [p for p in pairs if "#ERROR!" in p[3]]
        report.add("MOD-001", "FAIL" if tu_bad else "PASS",
                   "{tu} parity in shipped Thai mod",
                   f"{len(tu_bad):,} mismatched / {len(tu_pairs):,} rows containing {{tu}}",
                   "0", mod_zip)
        report.add("MOD-002", "FAIL" if printf_bad else "PASS",
                   "printf placeholder parity in shipped Thai mod",
                   f"{len(printf_bad):,} mismatched / {len(pairs):,} pairs",
                   "0", mod_zip)
        report.add("MOD-003", "WARN" if error_rows else "PASS",
                   "#ERROR! cells in shipped Thai mod", f"{len(error_rows):,}",
                   "0", mod_zip)
        report.add("MOD-004", "INFO", "Parsed old-mod TL pairs", f"{len(pairs):,}", "", mod_zip)
    else:
        report.add("MOD-001", "INFO", "Shipped Thai mod zip", "not found (skipped)", "", "")

    # ------------------------------------------------- speaker drift (opt)
    snapshot = os.path.join(base, "backups", "csv", "processed_dialogues_v3_20261211_000611.bak.csv")
    if os.path.exists(snapshot):
        snap_rows = load_csv(snapshot)
        snap_by_note = {r.get("Note"): r for r in snap_rows}
        common = [r for r in csv_rows if r.get("Note") in snap_by_note]
        speaker_drift = sum(1 for r in common if r.get("Speaker") != snap_by_note[r["Note"]].get("Speaker"))
        report.add("DRIFT-001", "WARN" if speaker_drift else "PASS",
                   "Speaker drift vs last filled snapshot",
                   f"{speaker_drift:,} / {len(common):,} Note-matched rows",
                   "0 unadjudicated; freeze a golden speaker set", snapshot)

    report.print_table()

    if args.json:
        print(json.dumps({
            "output_dir": base,
            "counts": report.counts(),
            "checks": report.rows,
        }, ensure_ascii=False, indent=2))

    failures = report.counts().get("FAIL", 0)
    if args.strict and failures:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
