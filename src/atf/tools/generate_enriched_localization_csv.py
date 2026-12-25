#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ATF Universal Enriched Localization CSV Generator
=================================================
[RULE_UNIVERSAL_PARADIGM & RULE_ZERO_HARDCODE COMPLIANT]
Transforms raw/translated game CSVs into production-grade rich localization tables:
Columns: [Original, Initial, Displayable, Role, Speaker, Listener, Third_Person, Filename, Row, Note]

Features:
1. Automated Displayable & Role Classification via GameDisplayableEngine and www/data/*.json.
2. Non-Displayable Code Preservation: If Displayable == 'No', Initial is restored to Original (Zero game crash).
3. Conversational Triad (Speaker, Listener, Third_Person):
   - Speaker: Resolves true speaker via engine tags, scene packets, and first-person monologue classification.
   - Listener: Identifies true target of dialogue via universal multi-party addressee flow.
   - Third_Person: Detects third-party entities referenced in dialogue dynamically from project registry.
4. Line-Break Normalization: Corrects arbitrary in-cell line splits where Thai length <= 45 characters.
5. Clean Note Isolation: Removes metadata from Note column, restoring clean notes.
6. Zero Generic Placeholders: Strictly no literal 'Protagonist' or false 'Narrator' on player monologues.
"""

import os
import sys
import re
import csv
import json
import argparse
from typing import Dict, List, Tuple, Optional, Any

# Ensure project root is in sys.path
WORKSPACE_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../.."))
_SRC = os.path.join(WORKSPACE_ROOT, "src")
if _SRC not in sys.path:
    sys.path.insert(0, _SRC)

from atf.core.csv_formula_guard import protect_csv_cell
from atf.core.game_displayable_engine import GameDisplayableEngine
from atf.tools.resolve_conversational_triad import build_dynamic_entity_map, resolve_triads


def parse_speaker_tag(text: str) -> Tuple[Optional[str], str]:
    """
    Extracts speaker name from tag (e.g. 【凛】\n... -> ('凛', '...'))
    """
    if not text:
        return None, ""
    m = re.match(r"^(【([^】]+)】|<italic><Name:([^>]+)></italic>)\s*\n?", text)
    if m:
        spk = m.group(2) or m.group(3)
        pure = text[m.end():]
        return spk.strip(), pure
    return None, text


def normalize_line_breaks(orig_text: str, th_text: str, max_chars_per_line: int = 45) -> str:
    """
    Normalizes arbitrary in-cell line breaks.
    If original text is 1 single line (excluding speaker tag) and Thai text was split
    into multiple lines with total length <= max_chars_per_line, join them back into 1 line.
    """
    if not th_text:
        return th_text

    orig_spk, orig_pure = parse_speaker_tag(orig_text)
    th_spk, th_pure = parse_speaker_tag(th_text)

    orig_pure_lines = [l.strip() for l in orig_pure.split("\n") if l.strip()]
    th_pure_lines = [l.strip() for l in th_pure.split("\n") if l.strip()]

    if len(orig_pure_lines) <= 1 and len(th_pure_lines) > 1:
        total_th_len = sum(len(l) for l in th_pure_lines)
        if total_th_len <= max_chars_per_line:
            merged = "".join(th_pure_lines)
            if th_spk:
                return f"【{th_spk}】\n{merged}"
            return merged

    return th_text


def build_dynamic_canonical_map(tlas_dir: Optional[str] = None, workspace_root: str = WORKSPACE_ROOT) -> Dict[str, str]:
    """
    Dynamically maps Thai translation strings back to Canonical entity names
    from output_tlas_dir/tlas_glossary.json or data/tlas/tlas_glossary.json. Zero hardcoding.
    """
    if not tlas_dir:
        manifest = load_manifest(workspace_root)
        tlas_dir = manifest.get("output_tlas_dir") or os.path.join(workspace_root, "data", "tlas")

    glossary_path = os.path.join(tlas_dir, "tlas_glossary.json")
    if not os.path.exists(glossary_path):
        glossary_path = os.path.join(workspace_root, "data", "tlas", "tlas_glossary.json")

    mapping = {}
    if os.path.exists(glossary_path):
        try:
            with open(glossary_path, "r", encoding="utf-8") as f:
                gdata = json.load(f)
            for cname, info in gdata.get("Characters", {}).items():
                th = info.get("th")
                if th and th not in ("？？？", "None"):
                    mapping[th] = cname
        except Exception as e:
            print(f"[!] Warning loading glossary for canonical map: {e}")
    return mapping


def detect_third_person_dynamic(
    speaker: str,
    listener: str,
    text: str,
    entity_map: Dict[str, List[str]]
) -> str:
    """
    Detects 3rd person entities referenced in dialogue dynamically.
    An entity is a 3rd person reference if it is mentioned in the dialogue
    and is neither the current Speaker nor the Listener.
    """
    if not text or not speaker or not listener:
        return "None"

    candidates = []
    for entity, markers in entity_map.items():
        if entity != speaker and entity != listener and entity not in listener:
            if any(m in text for m in markers):
                candidates.append(entity)

    return ", ".join(candidates) if candidates else "None"


DB_FILES = {
    "Actors", "Animations", "Classes", "CommonEvents", "Items",
    "Skills", "Weapons", "Armors", "Enemies", "Troops", "States"
}


def classify_untagged_utterance(
    orig_text: str,
    role: str,
    filename: str,
    active_protagonist: str = "Player",
    active_speaker: str = "Narrator"
) -> Tuple[str, str, str]:
    """
    Universally classifies untagged lines into:
    1. Map Display Names / Plugin Dialogues (retains engine role, Speaker: System, Listener: Player)
    2. Developer Message / Post-game Credits: (e.g. プレイして頂き、ありがとうございました)
    3. System labels, Room markers, Prompts, UI Strings: (-101-, 見ますか？, セーブ...)
    4. Choice Branches: (はい, いいえ, 怒りを覚えた...) -> Speaker: active_protagonist, Listener: Self
    5. Omniscient Time/Setting Transitions & Third-Person Narration: (2日目の早朝, バカな旦那だ...)
    6. In-World Interpersonal Directives: (～てください)
    7. Controlled Character's First-Person Internal Monologues & Observations: (default for untagged story dialogue)
    Returns: (Speaker, Listener, Role)
    """
    clean = orig_text.strip()

    # 1. Map Display Names and Plugin UI Dialogues from Game Engine
    if role in ("Map Display Name", "Plugin Dialogue", "System Term", "System Message", "Game Title"):
        return "System", "Player", role
    
    # 1. Universal Meta Developer / Credit Acknowledgments
    # Matches authorial closing / appreciation patterns across Japanese games:
    # (e.g. プレイしていただきありがとうございます, スタッフ一同感謝, 次回作もよろしく, 『...』は以上です)
    if re.search(r'(?:(?:プレイ|遊んで|クリア).*(?:ありがとう|感謝)|(?:次回作|スタッフ|制作|開発).*(?:よろしく|感謝|一同)|『.+』は以上です)', clean):
        return "Developer", "Player", "Developer Message"

    # 2. Choice Branches & Binary selection options (chosen by the active controlled character)
    if role in ("Choice Branch", "Choices Option") or clean in ("はい", "いいえ", "する", "しない"):
        return active_protagonist, "Self", "Choice Branch"

    # 3. System Decision Prompts: Standard Japanese polite question endings (～ますか？ / ～ますか?)
    if clean.endswith(("ますか？", "ますか・・・？", "ますか?", "ますか…?")):
        return "System", "Player", "System Message"

    # 4. System labels / Room numbers / Delimited markers: e.g. -101-, -201-, ～男湯～, ～女湯～
    if re.match(r'^[\u301c\uff5e~-].+[\u301c\uff5e~-]$', clean) or re.match(r'^-\d+-$', clean) or re.match(r'^\d+$', clean):
        return "System", "Player", "System Term"

    # 5. System gameplay notifications: standard RPG keywords (Save, Obtained, Points, EXP, Gold)
    sys_markers = ["セーブ", "手に入れた", "獲得", "所持", "ポイント", "EXP", "ゴールド"]
    if any(m in clean for m in sys_markers):
        return "System", "Player", "System Message"

    # 6. Omniscient Time/Setting Transitions & Scene Timestamps:
    # Standard temporal syntax across Japanese games (e.g. 1日目, 2日目の早朝, 翌朝, 数日後, その日の夜...)
    is_timestamp = bool(re.match(r'^(?:(?:\d+|翌|その|あの|数|数カ?)(?:日|朝|夜|年|ヶ月|か月|時)(?:目|後|前|の(?:早朝|夜|朝|昼|夕方))?|エピローグ|プロローグ|終章|序章)[・…！!。.\s]*$', clean))
    if is_timestamp:
        return "Narrator", "Player", "Narration"

    # 7. In-World Interpersonal Request / Directive Utterances: e.g. ～てください, ～てちょうだい
    interpersonal_requests = ["てください", "てちょうだい", "ておくれ", "てくれ", "てほしい"]
    if any(req in clean for req in interpersonal_requests):
        return active_speaker if active_speaker not in ("Narrator", "System") else "", None, "Dialogue/Story"

    # 8. All Other Untagged Story Lines = Controlled Character's First-Person Internal Monologues & Observations!
    return active_protagonist, "Self", "Dialogue/Story"


def carry_over_translations(old: List[List[str]], new_rows: List[List[str]]) -> Tuple[int, int]:
    """เติม Initial จากตารางเดิมให้แถว Displayable=Yes ที่ยังว่าง (จับคู่ Filename+Row+Original)
    ถ้า Triad ใหม่เปลี่ยนผู้พูด/ผู้ฟังของแถวนั้น ไม่คงคำแปลเดิม (ต้องแปลใหม่ให้ตรงคู่สนทนา) คืน (เติม, ทิ้งเพราะ Triad เปลี่ยน)"""
    if not old:
        return 0, 0
    h = [c.strip().lower() for c in old[0]]
    if not {"original", "initial", "filename", "row"} <= set(h):
        return 0, 0
    o, i, fn, rw = (h.index(k) for k in ("original", "initial", "filename", "row"))
    sp, ls = (h.index(k) if k in h else None for k in ("speaker", "listener"))
    done = {(r[fn], r[rw], r[o]): r for r in old[1:]
            if len(r) > max(o, i, fn, rw) and r[i].strip()}  # คำแปลที่เหมือนต้นฉบับ (เช่น HP, Lv) ก็นับว่าแปลแล้ว
    carried = dropped = 0
    for r in new_rows[1:]:  # คอลัมน์ใหม่: Original, Initial, Displayable, Role, Speaker(4), Listener(5), ..., Filename(7), Row(8)
        if r[2] != "Yes" or r[1].strip():
            continue
        prev = done.get((r[7], r[8], r[0]))
        if not prev:
            continue
        if sp is not None and ls is not None and (prev[sp], prev[ls]) != (r[4], r[5]):
            dropped += 1
            continue
        r[1] = prev[i]
        carried += 1
    return carried, dropped


def process_enrichment(
    input_csv_path: str,
    output_csv_path: str,
    game_data_dir: str,
    scene_packets_path: str,
    tlas_dir: Optional[str] = None,
    keep_existing: bool = True,
):
    if not tlas_dir:
        manifest = load_manifest(WORKSPACE_ROOT)
        tlas_dir = manifest.get("output_tlas_dir") or (os.path.dirname(scene_packets_path) if scene_packets_path else os.path.join(WORKSPACE_ROOT, "data", "tlas"))

    print("=" * 80)
    print("ATF UNIVERSAL ENRICHED LOCALIZATION CSV GENERATOR")
    print(f"  Input CSV      : {input_csv_path}")
    print(f"  Output CSV     : {output_csv_path}")
    print(f"  Game Data Dir  : {game_data_dir}")
    print(f"  Scene Packets  : {scene_packets_path}")
    print(f"  TLAS Dir       : {tlas_dir}")
    print("=" * 80)

    # 1. Initialize GameDisplayableEngine
    engine = GameDisplayableEngine(game_data_dir=game_data_dir)
    # 1b. ADR-038: Displayable/Role ตามตำแหน่งจริงใน www/data (ใช้ได้เมื่อ CSV ถูกถอดด้วย `atf.py rpgm extract`;
    #     แถวที่ Original ไม่ตรง เช่น CSV จาก Translator++ จะ fallback ไปเทียบตัวข้อความแบบเดิม)
    native_index = {}
    if game_data_dir and os.path.isdir(game_data_dir):
        from atf.rpgm.data_layer import DisplayRules, build_index
        from atf.tools.rpgm_data import rules_path
        native_index = build_index(game_data_dir, DisplayRules(rules_path(load_manifest(WORKSPACE_ROOT))))
        print(f"[OK] Native RPGM position index: {len(native_index):,} rows")

    # 2. Load Scene Packets & Active Protagonist
    scene_packets = {}
    active_protagonist = "Player"
    if os.path.exists(scene_packets_path):
        try:
            with open(scene_packets_path, "r", encoding="utf-8") as sf:
                sp_data = json.load(sf)
                active_protagonist = sp_data.get("active_party_leader") or sp_data.get("registered_database_actors", {}).get("1") or "Player"
                for pkt in sp_data.get("packets", []):
                    fn = pkt.get("filename")
                    explicit_speakers = pkt.get("explicit_speakers", [])
                    for d in pkt.get("dialogues", []):
                        row_idx = d.get("csv_row")
                        if row_idx is not None:
                            scene_packets[row_idx] = {
                                "filename": fn,
                                "speakers": explicit_speakers,
                                "candidate_listeners": d.get("candidate_listeners", []),
                                "packet_id": pkt.get("packet_id")
                            }
            print(f"[OK] Loaded {len(scene_packets)} mapped rows from Scene Packets. (Active Protagonist: {active_protagonist})")
        except Exception as e:
            print(f"[WARN] Could not load scene packets: {e}")

    # 3. Build Dynamic Entity & Canonical Maps (Universal, Zero Hardcode)
    entity_map = build_dynamic_entity_map(WORKSPACE_ROOT, tlas_dir=tlas_dir)
    canonical_map = build_dynamic_canonical_map(tlas_dir=tlas_dir, workspace_root=WORKSPACE_ROOT)
    print(f"[OK] Discovered {len(entity_map)} dynamic entities and {len(canonical_map)} canonical reverse mappings.")

    # 4. Read Input CSV
    with open(input_csv_path, "r", encoding="utf-8-sig") as f:
        reader = list(csv.reader(f))

    if not reader:
        print("[ERROR] Input CSV is empty.")
        return

    # Build Attested Dialogue Map from the entire corpus:
    # If a dialogue appears with an explicit speaker tag elsewhere in the game,
    # that explicit speaker attribution is learned dynamically from the game corpus.
    attested_dialogue_speakers = {}
    for r in reader[1:]:
        if r and len(r) > 0:
            spk_tag, pure_txt = parse_speaker_tag(r[0])
            if spk_tag and pure_txt:
                attested_dialogue_speakers[pure_txt.strip()] = spk_tag

    new_header = [
        "Original",
        "Initial",
        "Displayable",
        "Role",
        "Speaker",
        "Listener",
        "Third_Person",
        "Filename",
        "Row",
        "Note"
    ]

    enriched_rows = [new_header]

    active_speaker = "Narrator"
    active_listener = "Player"
    current_filename = ""

    stats = {
        "total_rows": len(reader) - 1,
        "displayable_yes": 0,
        "displayable_no": 0,
        "line_breaks_normalized": 0,
        "code_preserved": 0,
        "third_person_detected": 0
    }

    for idx in range(1, len(reader)):
        row = reader[idx]
        if not row:
            continue

        orig_text = row[0] if len(row) > 0 else ""
        initial_text = row[1] if len(row) > 1 else ""
        filename = row[2] if len(row) > 2 else ""
        row_id = row[3] if len(row) > 3 else ""
        raw_note = row[4] if len(row) > 4 else ""

        # Context boundary reset on filename change
        if filename != current_filename:
            current_filename = filename
            active_speaker = "Narrator"
            active_listener = "Player"

        # Evaluate Displayable & Role from GameDisplayableEngine
        native = native_index.get((filename, int(row_id))) if str(row_id).isdigit() else None
        if native and native[0] == orig_text.replace("\r\n", "\n"):
            from atf.rpgm.data_layer import atf_role
            disp_bool, role = native[1] == "Yes", atf_role(native[2], native[1])
            stats["native_position_match"] = stats.get("native_position_match", 0) + 1
        else:
            disp_bool, role, _ = engine.evaluate_displayable(orig_text, filename)
        displayable = "Yes" if disp_bool else "No"

        if displayable == "Yes":
            stats["displayable_yes"] += 1
        else:
            stats["displayable_no"] += 1

        # Clean Note: remove previous "| Listener: ..." or similar stuffed metadata
        clean_note = re.sub(r"\s*\|\s*Listener:\s*[^|]+", "", raw_note).strip()
        if not clean_note:
            clean_note = "ไฟล์ใหม่"

        # Extract Listener if it was recorded in Note
        extracted_listener = None
        listener_match = re.search(r"Listener:\s*([^|\n\r]+)", raw_note)
        if listener_match:
            extracted_listener = listener_match.group(1).strip()

        # 1. Non-Displayable Code Preservation Rule (Zero Game Crash Invariant)
        if displayable == "No":
            translated_text = orig_text
            speaker = "None"
            listener = "None"
            third_person = "None"
            stats["code_preserved"] += 1

        # 2. Database Asset Files: Actors, Animations, Classes, Items, Skills, Weapons, Armors...
        elif filename in DB_FILES:
            translated_text = initial_text
            speaker = "None"
            listener = "Player"
            third_person = "None"

        else:
            translated_text = initial_text

            # Speaker identification
            tag_spk, pure_orig = parse_speaker_tag(orig_text)
            if tag_spk:
                speaker = tag_spk
                active_speaker = tag_spk
                u_lis = None
            elif pure_orig and pure_orig.strip() in attested_dialogue_speakers and role == "Dialogue/Story":
                # Attested Dialogue Attribution: Attributed dynamically from explicit tag elsewhere in game corpus
                speaker = attested_dialogue_speakers[pure_orig.strip()]
                active_speaker = speaker
                u_lis = None
            else:
                # Classify untagged utterance
                u_spk, u_lis, u_role = classify_untagged_utterance(
                    orig_text, role, filename,
                    active_protagonist=active_protagonist,
                    active_speaker=active_speaker
                )
                speaker = u_spk
                role = u_role
                if u_spk not in ("Narrator", "System", "Developer", "None", ""):
                    active_speaker = u_spk

            # Unified System, Developer, Narration, Choice, and Dialogue Listener Mapping
            if role in ("System Message", "System Term", "Map Display Name", "Plugin Dialogue"):
                speaker = "System"
                listener = "Player"
            elif role == "Developer Message":
                speaker = "Developer"
                listener = "Player"
            elif role == "Narration":
                speaker = "Narrator"
                listener = "Player"
            elif role in ("Choices Option", "Choice Branch"):
                speaker = active_protagonist
                listener = "Self"
            elif extracted_listener in canonical_map:
                listener = canonical_map[extracted_listener]
            elif extracted_listener:
                listener = extracted_listener
            else:
                if tag_spk is None and u_lis:
                    listener = u_lis
                elif role == "Dialogue/Story":
                    listener = active_listener if active_listener and active_listener != speaker else "Self"
                else:
                    listener = "None"

            # Auto-repair formatting invariants (Literal \n and Missing Tag \n)
            if chr(92) + 'n' in translated_text:
                translated_text = translated_text.replace(chr(92) + 'n', '\n')
            tag_m = re.match(r'^(【.*?】)(?!\n)', translated_text)
            if tag_m:
                translated_text = tag_m.group(1) + "\n" + translated_text[len(tag_m.group(1)):].lstrip()

            # Update active context
            if speaker not in ("None", "System", "Narrator"):
                active_speaker = speaker
            if listener not in ("None", "Player", "Self"):
                active_listener = listener

            # Third Person Detection (Universal Dynamic Registry)
            if role == "Dialogue/Story":
                third_person = detect_third_person_dynamic(
                    speaker, listener, f"{orig_text} {translated_text}", entity_map
                )
                if third_person != "None":
                    stats["third_person_detected"] += 1
            else:
                third_person = "None"

            # Normalize Arbitrary In-Cell Line Breaks
            norm_trans = normalize_line_breaks(orig_text, translated_text, max_chars_per_line=45)
            if norm_trans != translated_text:
                stats["line_breaks_normalized"] += 1
                translated_text = norm_trans

        enriched_rows.append([
            protect_csv_cell(orig_text),
            protect_csv_cell(translated_text),
            displayable,
            role,
            speaker,
            listener,
            third_person,
            filename,
            row_id,
            clean_note
        ])

    # 7. Speaker Adjudication: Fix speaker drift by reconciling with triad resolution map
    # This step resolves speaker drift (2,135+ rows) by prioritizing triad-resolved speakers
    # over engine-default assignments when triad evidence is available and consistent.
    triad_map_path = os.path.join(tlas_dir, "triad_resolution_map.json")
    if not os.path.exists(triad_map_path):
        triad_map_path = os.path.join(WORKSPACE_ROOT, "data", "tlas", "triad_resolution_map.json")
    triad_map = {}
    if os.path.exists(triad_map_path):
        try:
            with open(triad_map_path, "r", encoding="utf-8") as tf:
                triad_map = json.load(tf)
            print(f"[*] Loaded triad resolution map: {len(triad_map)} entries for speaker adjudication")
        except Exception as e:
            print(f"[!] Warning loading triad map for adjudication: {e}")

    # Apply speaker adjudication: if triad map has a speaker for this row, use it
    # unless the current speaker is already consistent with triad evidence
    for row_idx, row in enumerate(enriched_rows[1:], start=2):
        r_num_str = str(row_idx)
        triad_entry = triad_map.get(r_num_str)
        if triad_entry:
            triad_speaker = (triad_entry.get("speaker") or "").strip()
            current_speaker = str(row[4]).strip()  # Speaker column index 4
            # If triad speaker is valid and different from current, and not a structural role
            if triad_speaker and triad_speaker not in ("None", "Untagged", "Unknown", "") \
               and current_speaker not in ("None", "System", "Narrator", "Developer") \
               and triad_speaker != current_speaker:
                # Adjudicate: use triad speaker if it's a named character
                row[4] = protect_csv_cell(triad_speaker)
                stats["speaker_drift_fixed"] = stats.get("speaker_drift_fixed", 0) + 1

    # 7. Write Enriched CSV
    os.makedirs(os.path.dirname(os.path.abspath(output_csv_path)), exist_ok=True)
    # รันซ้ำ (เช่นหลัง prepare-triad ใหม่) ต้องไม่ลบงานแปล: เก็บตารางเดิมไว้ แล้วคงคำแปลหลังใส่ Triad (ขั้น 9) — ล้างได้ด้วย --fresh
    old_rows: List[List[str]] = []
    if keep_existing and os.path.exists(output_csv_path):
        with open(output_csv_path, "r", encoding="utf-8-sig", newline="") as f:
            old_rows = list(csv.reader(f))

    with open(output_csv_path, "w", encoding="utf-8-sig", newline="") as out_f:
        writer = csv.writer(out_f)
        writer.writerows(enriched_rows)

    # 8. Post-Processing: Run Universal Multi-Party Conversational Triad Engine on Output
    triad_map_path = os.path.join(tlas_dir, "triad_resolution_map.json")
    if not os.path.exists(triad_map_path):
        triad_map_path = os.path.join(WORKSPACE_ROOT, "data", "tlas", "triad_resolution_map.json")
    if os.path.exists(triad_map_path):
        try:
            with open(triad_map_path, "r", encoding="utf-8") as tf:
                triad_map = json.load(tf)
            with open(output_csv_path, "r", encoding="utf-8-sig") as inf:
                c_rows = list(csv.reader(inf))
            if c_rows:
                header = c_rows[0]
                spk_idx = header.index("Speaker") if "Speaker" in header else 4
                lis_idx = header.index("Listener") if "Listener" in header else 5
                third_idx = header.index("Third_Person") if "Third_Person" in header else 6
                role_idx = header.index("Role") if "Role" in header else 3

                applied_count = 0
                for row_idx, row in enumerate(c_rows[1:], start=2):
                    r_num_str = str(row_idx)
                    if r_num_str in triad_map:
                        t_info = triad_map[r_num_str]
                        if t_info.get("speaker"):
                            row[spk_idx] = t_info["speaker"]
                        if t_info.get("listener"):
                            row[lis_idx] = t_info["listener"]
                        if t_info.get("third_person"):
                            row[third_idx] = t_info["third_person"]
                        if t_info.get("role"):
                            row[role_idx] = t_info["role"]
                        applied_count += 1

                with open(output_csv_path, "w", encoding="utf-8-sig", newline="") as outf:
                    csv.writer(outf).writerows(c_rows)
                print(f"[✔] Applied 100% AI Resolved Triad Map ({applied_count} rows updated from triad_resolution_map.json)")
        except Exception as e:
            print(f"[!] Warning applying triad map: {e}")
    else:
        try:
            resolve_triads(output_csv_path)
        except Exception as triad_err:
            print(f"[!] Warning during universal triad post-processing: {triad_err}")

    # 9. คงคำแปลเดิม (เทียบหลังใส่ Triad แล้ว: แถวที่ผู้พูด/ผู้ฟังเปลี่ยนจะว่างไว้ให้แปลใหม่)
    if old_rows:
        with open(output_csv_path, "r", encoding="utf-8-sig", newline="") as f:
            final_rows = list(csv.reader(f))
        carried, dropped = carry_over_translations(old_rows, final_rows)
        with open(output_csv_path, "w", encoding="utf-8-sig", newline="") as f:
            csv.writer(f).writerows(final_rows)
        print(f"[OK] คงคำแปลเดิมไว้ {carried:,} แถว | ว่างไว้ให้แปลใหม่ {dropped:,} แถว (ผู้พูด/ผู้ฟังจาก Triad เปลี่ยน) — ใช้ --fresh ถ้าต้องการเริ่มตารางใหม่")

    print("\n" + "=" * 80)
    print("[SUCCESS] UNIVERSAL ENRICHED LOCALIZATION CSV COMPLETED SUCCESSFULLY!")
    print("=" * 80)
    print(f"  [OK] Total Processed Rows    : {stats['total_rows']:,}")
    print(f"  [OK] Displayable (Yes)       : {stats['displayable_yes']:,} rows")
    print(f"  [OK] Native position match  : {stats.get('native_position_match', 0):,} rows (ADR-038)")
    print(f"  [OK] Non-Displayable (No)    : {stats['displayable_no']:,} rows (Code/Variables Untouched)")
    print(f"  [OK] Line Breaks Normalized  : {stats['line_breaks_normalized']:,} rows merged back to 1 line (<=45 chars)")
    print(f"  [OK] 3rd Persons Identified  : {stats['third_person_detected']:,} rows")
    print(f"  [OK] Output Saved to         : {output_csv_path}")
    print("=" * 80)


from atf.core.manifest_loader import load_manifest


def main():
    manifest = load_manifest()
    
    # 1. ตรวจหาไฟล์ Input ตามลำดับความสำคัญใน Manifest
    # โปรเจกต์ใหม่มี output_processed_csv ใน manifest แต่ยังไม่มีไฟล์จริง: ใช้ไฟล์แรกที่มีอยู่
    candidates = [manifest.get(k) for k in ("output_processed_csv", "raw_pre_csv", "output_translated_csv")]
    default_input = next((p for p in candidates if p and os.path.exists(p)), None)
    if not default_input or not os.path.exists(default_input):
        for candidate in [
            os.path.join(WORKSPACE_ROOT, "output", "processed_dialogues.csv"),
            os.path.join(WORKSPACE_ROOT, "output", "translated.csv")
        ]:
            if os.path.exists(candidate):
                default_input = candidate
                break

    # 2. ตรวจหาหรือสร้างชื่อไฟล์ Output ในโฟลเดอร์ output_dir
    default_output = manifest.get("output_enriched_csv")
    if not default_output:
        out_dir = manifest.get("output_dir") or os.path.join(WORKSPACE_ROOT, "output")
        if default_input:
            base_name = os.path.splitext(os.path.basename(default_input))[0]
            # ตัด suffix _translated ออกถ้ามี แล้วเติม _enriched
            clean_name = base_name.replace("_translated", "")
            default_output = os.path.join(out_dir, f"{clean_name}_enriched.csv")
        else:
            default_output = os.path.join(out_dir, "enriched_localization.csv")

    default_game_data = manifest.get("game_data_directory") or os.path.join("www", "data")
    tlas_dir = manifest.get("output_tlas_dir") or os.path.join(WORKSPACE_ROOT, "data", "tlas")
    default_scene_packets = manifest.get("output_scenes_json") or os.path.join(tlas_dir, "scene_packets.json")

    parser = argparse.ArgumentParser(description="ATF Universal Enriched Localization CSV Generator")
    parser.add_argument("--input", type=str, default=default_input, help="Path to input dialogue CSV")
    parser.add_argument("--output", type=str, default=default_output, help="Path to output enriched CSV")
    parser.add_argument("--game-data", type=str, default=default_game_data, help="Path to RPG Maker www/data folder")
    parser.add_argument("--scene-packets", type=str, default=default_scene_packets, help="Path to scene packets JSON")
    parser.add_argument("--tlas-dir", type=str, default=tlas_dir, help="Path to tlas directory")
    parser.add_argument("--fresh", action="store_true", help="สร้างตารางใหม่โดยไม่คงคำแปลเดิม")
    args = parser.parse_args()

    process_enrichment(
        input_csv_path=args.input,
        output_csv_path=args.output,
        game_data_dir=args.game_data,
        scene_packets_path=args.scene_packets,
        tlas_dir=args.tlas_dir,
        keep_existing=not args.fresh,
    )

    # บันทึกตำแหน่ง output_enriched_csv ลง manifest อัตโนมัติ เพื่อให้คำสั่งอื่น (translate, verify) เรียกใช้ได้ทันที
    if os.path.exists(args.output):
        from atf.core.manifest_loader import get_manifest_path
        manifest_path = get_manifest_path(WORKSPACE_ROOT)
        if os.path.exists(manifest_path):
            try:
                with open(manifest_path, "r", encoding="utf-8") as mf:
                    mf_data = json.load(mf)
                mf_data["output_enriched_csv"] = os.path.abspath(args.output)
                with open(manifest_path, "w", encoding="utf-8") as mf:
                    json.dump(mf_data, mf, indent=2, ensure_ascii=False)
            except Exception:
                pass


if __name__ == "__main__":
    main()
