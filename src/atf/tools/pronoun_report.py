#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""นับการสลับสรรพนามในตารางแปล (อ่านอย่างเดียว ไม่เรียก AI ไม่พิมพ์เนื้อหาบท): รันก่อน/หลังแปลเพื่อเทียบผล"""
import argparse
import csv
import os
import sys
from collections import defaultdict
from typing import Any, Dict, List, Optional

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))

from atf.core.lqa_translation_auditor import LQATranslationAuditor
from atf.core.manifest_loader import load_manifest
from atf.core.scene_context_manager import SceneContextManager
from atf.core.taxonomy_pronoun_engine import load_project_taxonomy, pronouns_used, space_setting
from atf.core.triad_extras import extras_for_row, load_triad_extras, resolve_line_style


def measure(rows: List[List[str]], auditor: Any, extras: Dict[str, Any], scene_of: Any, taxonomy: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """flips = ครั้งที่คู่เดิมในฉากเดิมเปลี่ยนคำจากบรรทัดก่อน ทั้งที่คำที่ล็อกไว้ไม่ได้เปลี่ยน; off_lock = แถวที่ใช้คำไม่ตรงล็อก"""
    col = {c.strip().lower(): i for i, c in enumerate(rows[0])}
    get = lambda r, name: r[col[name]].strip() if name in col and len(r) > col[name] else ""
    vocab = {"self": ["ผม", "ฉัน", "กู"], "target": ["คุณ", "เธอ", "แก", "มึง"]}
    third = set(space_setting(taxonomy, "audit_words_third") or [])
    last: Dict[Any, Any] = {}
    flips: Dict[Any, int] = defaultdict(int)
    off_lock, checked, pairs_no_rule = [], 0, set()
    for i, r in enumerate(rows[1:], start=1):
        orig, th, spk, lis = get(r, "original"), get(r, "initial"), get(r, "speaker"), get(r, "listener")
        if not th or not spk or not lis or lis == "None" or get(r, "displayable").lower() == "no":
            continue
        ex = extras_for_row(extras, i, orig)
        style = resolve_line_style(auditor.pairwise_lookup, spk, lis, ex, auditor.character_genders.get(spk, ""), taxonomy)
        if not style:
            pairs_no_rule.add((spk, lis))
            continue
        checked += 1
        if any(v.dimension == "PRONOUN" and v.severity == "FATAL"
               for v in auditor.audit(orig, th, row_id=i, speaker=spk, listener=lis, extras=ex).violations):
            off_lock.append(i + 1)
        if ex.get("quotes") or ex.get("parts"):
            continue
        for slot, words in vocab.items():
            if slot == "target" and lis == "Self":
                continue
            used = [w for w in pronouns_used(th, words) if slot == "self" or w not in third or ex.get("no_third")]
            if not used:
                continue
            lock = style.get(f"{slot}_pronoun")
            # คำแทนตัวต้องนิ่งทั้งฉากของผู้พูด รวมตอนคิดในใจ
            key = (get(r, "filename"), scene_of(i, orig, get(r, "filename")), spk, lis if slot == "target" else "", slot)
            prev = last.get(key)
            if prev and prev[0] != used[0] and prev[1] == lock:
                flips[(spk, lis, slot)] += 1
            last[key] = (used[0], lock)
    return {"checked": checked, "flips": dict(flips), "off_lock": off_lock, "pairs_no_rule": sorted(pairs_no_rule)}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--file", help="CSV ที่จะตรวจ (ค่าเริ่มต้น = ตาราง enriched ของโปรเจกต์)")
    args = ap.parse_args()
    manifest = load_manifest()
    path = args.file or manifest.get("output_enriched_csv") or manifest.get("output_processed_csv")
    tlas = manifest.get("output_tlas_dir")
    if not path or not os.path.exists(path) or not tlas:
        print(f"❌ ไม่พบตารางแปลหรือโฟลเดอร์ tlas: {path}")
        return 1
    with open(path, encoding="utf-8-sig", newline="") as f:
        rows = list(csv.reader(f))
    if len(rows) < 2:
        print("❌ ตารางแปลว่าง")
        return 1
    tax = load_project_taxonomy(manifest)
    extras = load_triad_extras(os.path.join(tlas, "triad_resolution_map.json"), tax)
    auditor = LQATranslationAuditor()
    auditor.taxonomy = tax
    scenes = manifest.get("output_scenes_json") or os.path.join(tlas, "rpgm_scenes_v5.json")
    sm = SceneContextManager(scenes_path=scenes, profiles_dir=os.path.join(tlas, "profiles"))
    res = measure(rows, auditor, extras, lambda i, o, fn: sm.find_scene_for_row(i, o, file_name=fn, csv_rows=rows), tax)
    modes = sum(1 for st in auditor.pairwise_lookup.values() if st.get("modes"))
    print(f"📊 ตรวจ {res['checked']:,} แถว | สลับคำในฉากโดยไม่มีเหตุ: {sum(res['flips'].values()):,} ครั้ง | ไม่ตรงคำที่ล็อก: {len(res['off_lock']):,} แถว")
    print(f"   คู่ที่มีข้อมูลบริบท (modes): {modes}/{len(auditor.pairwise_lookup)} | แถวที่มีป้ายบริบทฉาก: {sum(1 for e in extras.values() if e.get('ctx')):,}")
    if not modes:
        print("⚠️ matrix ยังไม่มี modes: ทุกฉากจะใช้คำหลักของคู่ -> รัน prepare-profiles --resynthesize-only แล้ว prepare-matrix")
    for (s, l, slot), n in sorted(res["flips"].items(), key=lambda x: -x[1])[:20]:
        print(f"   - {s} -> {l} [{'แทนตัว' if slot == 'self' else 'เรียก'}]: {n}")
    if res["off_lock"]:
        print(f"   แถว CSV ที่ไม่ตรงล็อก (100 แรก): {res['off_lock'][:100]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
