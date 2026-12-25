# ATF DaisyBet — Defect Ledger (Baseline)

- **Project:** DaisyBet 1.0.2-pc (Ren'Py, Spanish → Thai)
- **Baseline date:** 2026-12-11
- **Mode:** read-only audit; no pipeline, LLM, SDK, export, or game/source edit was run
- **Acceptance gate:** Critical = 0, total error rate ≤ 5% of inspected units
- **Current verdict:** **NOT ACCEPTED** — 2 Critical, 7 Major, 1 Minor open

Legend: `Critical` = blocks acceptance / data loss / shipped-text corruption; `Major` = systemic quality or evidence gap; `Minor` = localized consistency issue. Status is `Open` unless stated.

## Summary

| ID | Severity | Stage | Status | Owner | Title |
|---|---|---|---|---|---|
| D-001 | Critical | export / mod packaging | Open (tracked from Butler) | ATF Systems Engineer | `{tu}` placeholder loss 147/834 (17.63%) + 5 `%d` cells became `#ERROR!` |
| D-002 | Major | glossary / runtime | Open (tracked from Butler) | ATF Systems Engineer | Default player name `Alex` is not localized |
| D-003 | Major | prepare-scenes | Open | ATF Systems Engineer | `scene_packets.json` has 0/8,241 `speaker_locked` / evidence fields |
| D-004 | Major | prepare-triad / resume | Open | ATF Systems Engineer | Triad checkpoint is legacy v2.0 with 0 fingerprints |
| D-005 | Critical | prepare-table / process | Open | ATF Systems Engineer | `prepare-table --fresh` wiped all 9,947 `Initial` cells without approval evidence |
| D-006 | Major | glossary / profiles / prompt | Open | ATF Systems Engineer | `Protagonist` has no profile or pair rules for 3,490 lines |
| D-007 | Major | prepare-triad / prepare-table | Open | ATF Systems Engineer | Speaker attribution drifted on 2,135/9,947 rows; no adjudication or TM invalidation |
| D-008 | Major | prepare-triad | Open | ATF Systems Engineer | Triad map has 0/8,241 non-empty `reasoning` fields; 5 role mismatches |
| D-009 | Minor | prepare-table | Open | ATF Systems Engineer | 25 dynamic `[linea_txt!q]` rows treated as translatable units |
| D-010 | Major | prepare-glossary / whitelist | Open | ATF Systems Engineer | Glossary counts disagree with whitelist and Places/Items contain non-entities |

---

## D-001 — `{tu}` placeholder loss in the shipped Thai mod

- **Severity:** Critical
- **Stage:** export / mod packaging (the old mod zip is the only shipped artifact)
- **Status:** Open — tracked from Butler's D-001 card; **do not send a duplicate card**
- **Owner:** ATF Systems Engineer
- **Expected:** every `{tu}` in a source string appears exactly once in the target string; `{tu}` is never replaced by a person's name; printf placeholders survive.
- **Actual:** 147 of 834 rows containing `{tu}` have a parity mismatch (17.63%) across `game/tl/Thai/*.rpy` in `Daisy Bet_thai_mod (by Kotoba Works).zip`. Some rows replaced `{tu}` with `อีวาน` (Iván); others dropped it. Five `%d` rows became `#ERROR!` (`blackdaisy_init.rpy`, `blackdaisy_mapa.rpy` ×3, `blackdaisy_tanda.rpy`).
- **Evidence:**
  - Zip: `E:\GameTranslator\ATF_Output\DaisyBet-1.0.2-pc (output)\Daisy Bet_thai_mod (by Kotoba Works).zip` (SHA-256 `7f0e757d…e4bbb9`, 7,063,967 bytes, mtime 2026-12-10 16:06:47).
  - Examples in `game/tl/Thai/atf_carried_english_nucleo.rpy`: lines 1049, 1053, 1073, 1077, 1097, 1101, 1121, 1145, 1149, 1221, 1245, 1249.
  - `game/tl/Thai/blackdaisy_init.rpy:50`, `blackdaisy_mapa.rpy:350/358/366`, `blackdaisy_tanda.rpy:658` → `#ERROR!`.
- **Reproduction:** `python qa\harness\qa_inventory.py --output-dir "E:\GameTranslator\ATF_Output\DaisyBet-1.0.2-pc (output)"` → `MOD-001 FAIL 147/834`, `MOD-002 FAIL 5/9,922`, `MOD-003 WARN 5`.
- **Suspected mechanism:** the translator treats `{tu}` as a name/pronoun and localizes it; there is no pre-export placeholder gate. The `%d` failures come from a literal leading `+` being interpreted as a spreadsheet formula, producing `#ERROR!` before the TL file is written.
- **Acceptance test:**
  1. Re-export the mod and run the harness: `MOD-001 = 0/834`, `MOD-002 = 0/9,922`, `MOD-003 = 0`.
  2. Manual sample of 20 previously failing rows shows `{tu}` exactly once and no `อีวาน` substitution.
  3. All five `+%d` rows render the number at runtime, not `#ERROR!`.

---

## D-002 — Default player name `Alex` is not localized

- **Severity:** Major
- **Stage:** glossary / runtime text
- **Status:** Open — tracked from Butler's D-002 card; **do not send a duplicate card**
- **Owner:** ATF Systems Engineer
- **Expected:** the default player name shown at runtime is Thai (e.g. `อเล็กซ์`), or an explicit localization rule maps `Alex` for Thai; the name appears in the glossary or a documented runtime table.
- **Actual:** `NOMBRE_TU_DEFECTO = "Alex"` in `game/python-packages/blackdaisy/sim/texto.py:54`; `con_tu()` (lines 58–61) substitutes the name **after** translation. `tlas/tlas_glossary.json` has no `Alex` entry. In the old mod, `Alex` appears only in `game/blackdaisy_opciones.rpy`.
- **Evidence:** `texto.py:54` and `58–61`; `tlas_glossary.json` (8 Characters, no Alex); old mod zip `game/blackdaisy_opciones.rpy`.
- **Call-path coverage:** 18 direct `PTXT.con_tu(...)` call sites — `blackdaisy_amigos.rpy:47/78/197`, `blackdaisy_celular.rpy:125/130`, `blackdaisy_conversa.rpy:107`, `blackdaisy_fiado.rpy:139`, `blackdaisy_init.rpy:495/1058/1174`, `blackdaisy_mapa.rpy:877/880`, `blackdaisy_noche.rpy:375`, `blackdaisy_servir.rpy:774`, `blackdaisy_tanda.rpy:794/846/849`, `blackdaisy_tienda.rpy:1515` — plus the `texto_historia()` path in `blackdaisy_conversa.rpy`. The substitution reaches dialogue, narration, and screen text, not only `{tu}` rows.
- **Old-mod impact:** the zip has **1,519** `{tu}` occurrences in `atf_carried_english_nucleo.rpy` and **2** in `blackdaisy_mapa.rpy`; at runtime every occurrence is replaced with `Alex` unless a Thai name table intervenes.
- **Reproduction:** `Select-String` on `texto.py` for `NOMBRE_TU_DEFECTO`; harness `GLO-003 FAIL missing`.
- **Suspected mechanism:** the player name is runtime data, not a CSV cell; the translation pipeline never sees it, and no glossary entry or post-translation name table exists.
- **Acceptance test:**
  1. Fresh save with empty custom name displays a Thai default name in at least 3 scenes.
  2. A custom Thai name (e.g. `สมชาย`) survives `con_tu()` unchanged.
  3. Glossary or a dedicated name table contains the default with a documented rationale.

---

## D-003 — `scene_packets.json` lacks `speaker_locked` and evidence fields

- **Severity:** Major
- **Stage:** prepare-scenes
- **Status:** Open
- **Owner:** ATF Systems Engineer
- **Expected (ADR-037 §2, §11, §29–32):** every packet dialogue carries `speaker_locked` and structured speaker evidence (locked/candidates/source reference/table key/evidence kind/matched text/all speakers). The authoritative `speaker` is copied only from locked evidence.
- **Actual:** 0 of 8,241 packet dialogues contain `speaker_locked`; the nine keys are `csv_row`, `row_idx`, `tl_file`, `tl_line`, `speaker`, `raw_text`, `clean_text`, `text`, `is_choice`. 1,259 of 8,241 entries have an empty `speaker`. The current source already writes the fields (`src/atf/renpy/pipeline.py:152–186`), so the JSON is a stale pre-contract artifact (mtime 2026-12-10 18:13:48).
- **Evidence:** `E:\...\tlas\scene_packets.json` (SHA-256 `ac4dc0fc…49d265`); `pipeline.py:146–189`; ADR-037 lines 18, 27, 32.
- **Reproduction:** harness `PKT-003 FAIL 0/8,241`; `PKT-004 WARN 1,259/8,241`.
- **Suspected mechanism:** `prepare-scenes` was not re-run after the ADR-037 evidence change; triad/table consumed the old packet file. This makes the speaker lock unverifiable and the triad resume unsafe.
- **Acceptance test:**
  1. Refresh packets (user-run; no `--fresh`).
  2. `PKT-003 = 8,241/8,241`; every entry has a boolean `speaker_locked` plus evidence fields.
  3. For every row, the table `Speaker` equals the locked packet speaker or the row is explicitly unresolved.
  4. Packet count remains 988 / 8,241.

---

## D-004 — Triad checkpoint is legacy v2.0 with no fingerprints

- **Severity:** Major
- **Stage:** prepare-triad / resume
- **Status:** Open
- **Owner:** ATF Systems Engineer
- **Expected (ADR-037 §6, §22, §33):** checkpoint schema 3, with a per-batch input fingerprint; a completed batch is reused only when its fingerprint matches the current input; malformed checkpoints fail closed.
- **Actual:** `tlas/checkpoints/triad_resolution_checkpoint.json` is `version: "2.0"`, timestamp `2026-12-11T04:14:25`, with 94 completed batch **name strings** and 8,241 resolved triads. There are **0** fingerprint fields anywhere in the file. The current source declares `TRIAD_CACHE_SCHEMA_VERSION = 3` and `_triad_batch_fingerprint()` (`src/atf/tools/resolve_scene_triad_ai.py:860–877`).
- **Evidence:** checkpoint (SHA-256 `e830071f…ac59bd`); source lines 860–877 and `_save_triad_checkpoint` around 894; ADR-037 line 33.
- **Reproduction:** harness `CP-001 FAIL 2.0`, `CP-002 FAIL 0`.
- **Suspected mechanism:** the checkpoint predates the v3 migration; the resume path sees batch names and treats them as complete without binding them to changed packets/prompts.
- **Acceptance test:**
  1. Checkpoint reports `version: "3.0"` and at least one fingerprint per reusable batch.
  2. Change one packet's speaker/text; resume reprocesses only the affected batch and leaves others untouched.
  3. Corrupt the checkpoint; resume fails closed without overwriting it.

---

## D-005 — `prepare-table --fresh` wiped all 9,947 `Initial` cells without approval evidence

- **Severity:** Critical
- **Stage:** prepare-table / process control
- **Status:** Open
- **Owner:** ATF Systems Engineer
- **Expected:** `--fresh` is never used without written user approval; a destructive run snapshots the current CSV and documents the approval; `Initial` is preserved or recoverable.
- **Actual:** `tlas/logs/atf_runtime_status.json` records `cmdline: ["atf.py", "prepare-table", "--fresh"]`, PID `24596`, started `2026-12-11T07:00:52`, completed `2026-12-11T07:01:01`. The current CSV has **0 / 9,947** filled `Initial` cells. The backup created by that run (`processed_dialogues_v3_20261211_070101.bak.csv`) also has 0 filled cells and is a copy of the already-empty pre-run CSV (source mtime 00:06:12). The last filled snapshot is `processed_dialogues_v3_20261211_000611.bak.csv` (9,947/9,947 filled).
- **Evidence:**
  - `atf_runtime_status.json` (SHA-256 `c273b18c…fc55b`).
  - `pipeline.py:1342–1347`: `if fresh: tm_data = None` and the log line “ล้างคอลัมน์ Initial … 100%”.
  - `pipeline.py:1367–1374`: backs up only the current CSV, which was already empty.
  - Current CSV: SHA-256 `c584dbb9…3ee36f`, 1,757,856 bytes, mtime 07:01:01.
  - 00:06 snapshot: 9,947 rows, 9,947 filled, unique Notes 9,947.
- **Reproduction:** harness `RUN-001 WARN atf.py prepare-table --fresh`, `CSV-003 WARN 0/9,947`; compare the two backups.
- **Suspected mechanism:** `--fresh` is accepted as an unknown CLI token (`atf.py` detects it in `unknown` and passes `fresh=True`), with no approval gate. The runtime status file is overwritten per run, so the earlier wipe at ~00:06 has no recorded command.
- **Recovery evidence:** `qa\harness\restore_initial_by_note.py` can fill **9,947 / 9,947** cells from the 00:06 snapshot by `Note` + normalized `Original` (0 duplicate Notes, 0 missing, 0 text mismatches). It writes a **new** CSV and preserves current speaker columns. This is a recovery aid, not acceptance: 2,135 rows have speaker drift (D-007) and must be re-reviewed.
- **Acceptance test:**
  1. Restore or re-translate all 9,947 cells; `CSV-003` > 0 with a documented source.
  2. Add an approval gate: `--fresh` requires an explicit ticket/flag and writes an append-only audit record.
  3. A dry-run test shows `--fresh` refused without approval and permitted with it.
  4. No destructive run can overwrite the only filled snapshot.

---

## D-006 — `Protagonist` has no profile or pair rules

- **Severity:** Major
- **Stage:** glossary / profiles / translation prompt
- **Status:** Open
- **Owner:** ATF Systems Engineer
- **Expected:** the player character's pronoun/gender policy is documented, and the 250 spoken + 3,240 addressed lines have explicit self/target/ending rules (or a documented neutral fallback).
- **Actual:** `Protagonist` is absent from `character_whitelist.json` (7 qualified, 0 ambient), absent from `tlas/profiles/` (7 profiles: Daisy, Fer, Iván, Lucía, Marco, Nico, Pau), and has **0** rules in `global_pronoun_matrix.json` (36 specific pair rules, none involving `Protagonist`). It speaks 250 lines and is addressed by 3,240 lines (42.3% of the 8,241 packet rows). `Desde tu celular` (24 lines) is also unprofiled.
- **Evidence:** `character_whitelist.json` (SHA-256 `d27cf73a…96b849`); `profiles/`; `global_pronoun_matrix.json`; triad map counts.
- **Reproduction:** harness `PRO-001 WARN`; query the matrix for `Protagonist` → 0 rules.
- **Suspected mechanism:** the resolver treats the player as a dynamic name (`dynamic_name_chars`) and excludes it from the character whitelist; the prompt then falls back to the base style or neutral Thai, so self-pronouns can drift across 250 lines and the 3,240 addressed lines have no target rule.
- **Acceptance test:**
  1. Document whether the protagonist is male/female/player-selectable and the chosen Thai self-pronoun policy.
  2. Add a profile or explicit fallback pair rules; the prompt includes them.
  3. LQA sample of 30 protagonist lines and 30 addressed lines shows 0 pronoun-policy violations.

---

## D-007 — Speaker attribution drifted on 2,135 rows; no adjudication or TM invalidation

- **Severity:** Major
- **Stage:** prepare-triad / prepare-table
- **Status:** Open
- **Owner:** ATF Systems Engineer
- **Expected:** a stable, adjudicated speaker set; any change is reported; translation memory is invalidated when speaker/listener/third-person changes.
- **Actual:** comparing the current CSV to the last filled snapshot by `Note` (all 9,947 Notes match): **2,135 / 9,947 rows (21.46%)** changed `Speaker`; 25 rows changed `Original` by whitespace/U+200B only. Examples:
  - `renpy_tl:atf_carried_english_nucleo.rpy:11534` — Daisy → Marco.
  - `renpy_tl:...:28502` — Protagonist → Marco.
  - `renpy_tl:...:30402` — Fer → Daisy.
  - `renpy_tl:...:886` — Pau → Protagonist.
  The triad map has 0 `reasoning` entries (D-008), so the changes are not auditable.
- **Evidence:** `DRIFT-001` in the harness; 00:06 snapshot (SHA-256 of file content not stored, but Note set = 9,947); current CSV.
- **Reproduction:** `python qa\harness\qa_inventory.py …` → `DRIFT-001 WARN 2,135/9,947`; align by `Note` and diff `Speaker`.
- **Suspected mechanism:** the 04:14 triad run rewrote speaker/listener/third-person, then the 07:01 table rebuild applied the new values. No speaker-diff report, golden set, or TM invalidation was produced. The old translations were built with the old speaker set.
- **Acceptance test:**
  1. Produce a Note-keyed diff for all 2,135 rows with a source-scene justification.
  2. Freeze a golden speaker set; future runs fail on unadjudicated drift.
  3. Translation memory keys include speaker/listener/third-person; changed rows are re-translated or explicitly waived.

---

## D-008 — Triad map has no per-row reasoning; 5 role mismatches

- **Severity:** Major
- **Stage:** prepare-triad
- **Status:** Open
- **Owner:** ATF Systems Engineer
- **Expected:** each triad row carries reasoning/evidence (or a stable link to a batch/row evidence record); role normalization is consistent with the CSV.
- **Actual:** `reasoning` is `""` for **8,241 / 8,241** entries. `logs/triad_resolution.jsonl` has 274 batch records with a useful `scene_summary`, but every per-item `reasoning` is also empty. Five rows have a normalized role mismatch: 8458 (`Dialogue` vs `Narration/Story`), 8964–8966 (`Monologue` vs `Dialogue/Story`), 9197 (`Dialogue` vs `Narration/Story`). All five are `[linea_txt!q]` dynamic rows.
- **Evidence:** `triad_resolution_map.json` (SHA-256 `6db6705a…38eb0c`); `logs/triad_resolution.jsonl`; harness `TRI-005/TRI-006`.
- **Reproduction:** harness `TRI-006 FAIL 0/8,241`; inspect batch `blackdaisy_amigos.rpy__scene_001` (rows 8455–8459) — the `scene_summary` explicitly says the real text is variable-substituted and the listener/third person cannot be determined, yet the map assigns definitive triads.
- **Suspected mechanism:** the resolver persists only the final labels and drops the model's reasoning; the prompt's per-item reasoning field is empty or ignored. Placeholder rows are forced through the same path.
- **Acceptance test:**
  1. Every map entry has non-empty reasoning/evidence, or a resolvable link to a row-level evidence record.
  2. `TRI-005 = 0` after role normalization or explicit exclusion of dynamic rows.
  3. Manual audit of 20 random rows matches the map.

---

## D-009 — 25 dynamic `[linea_txt!q]` rows treated as translatable units

- **Severity:** Minor
- **Stage:** prepare-table
- **Status:** Open
- **Owner:** ATF Systems Engineer
- **Expected:** variable-substitution say strings (`[linea_txt!q]`) are marked non-translatable or excluded; role/triad inference does not force a definitive label on them; the translatable unit count is 9,922, not 9,947.
- **Actual:** 25 CSV rows have `Original == "[linea_txt!q]"` (0.25%). They appear in `blackdaisy_amigos.rpy` (lines 197–207), `blackdaisy_servir.rpy` (774–784), and other scenes. The old mod zip has 9,922 `old`/`new` pairs, exactly 25 fewer than the CSV; these 25 are not exported. Five of them are the role mismatches in D-008. The old `Initial` for all 25 is the literal placeholder, confirming they are not real translation units.
- **Evidence:** CSV rows 8455–8459, 8964–8971, 9194–9198, 9515–9518; `game/blackdaisy_amigos.rpy:197–207`; old mod zip pair count 9,922.
- **Reproduction:** filter `Original == "[linea_txt!q]"`; compare 9,947 CSV rows to 9,922 mod pairs.
- **Suspected mechanism:** `RenpyTlParser` includes every `say` statement, including variable-only strings; the extractor does not mark `is_placeholder` or skip `[var!q]` patterns.
- **Acceptance test:**
  1. Table has a placeholder marker or excludes the 25 rows; 9,922 translatable units.
  2. `TRI-005 = 0`; no `[linea_txt!q]` row in the translation batch.
  3. Runtime spot-check of the affected scenes still shows the substituted text.

---

## D-010 — Glossary counts disagree with whitelist; Places/Items contain non-entities

- **Severity:** Major
- **Stage:** prepare-glossary / whitelist
- **Status:** Open
- **Owner:** ATF Systems Engineer
- **Expected:** glossary character set and `dialogue_count` match the evidence-based whitelist; Places/Items contain only game entities, with a reviewable `enforce` decision.
- **Actual:**
  - `Characters` has 8 entries vs 7 in the whitelist (extra: `Desde tu celular`, count 0).
  - `dialogue_count` mismatches: Daisy 11 vs 3,277; Marco 4 vs 693; Iván 3 vs 101; Nico 3 vs 962; Pau 1 vs 269; Fer 0 vs 216; Lucía 0 vs 39; `Desde tu celular` 0 vs not in whitelist.
  - `Places` includes `Abrir la cocina` (imperative “open the kitchen”) and `EN LA GALERÍA` (all caps).
  - `Items` includes `Clipboard`, `Console`, `Es tu cama.`, `Esa botella carga.` (UI/technical/sentence fragments), all with `enforce: true`.
- **Evidence:** `tlas/tlas_glossary.json` (SHA-256 `8586cca8…66b9`); `tlas/character_whitelist.json`; harness `GLO-001/GLO-002`.
- **Reproduction:** harness `GLO-001 FAIL 8 vs 7`, `GLO-002 FAIL 8 mismatches`; list `Places`/`Items`.
- **Suspected mechanism:** the glossary is built by a generic entity extractor plus LLM review and is not joined back to the whitelist; `dialogue_count` counts definition/frequency occurrences rather than dialogue rows; `enforce: true` is applied without an entity-type review.
- **Acceptance test:**
  1. Glossary characters = whitelist characters (7); every `dialogue_count` equals the whitelist value.
  2. `Places`/`Items` contain 0 imperative/technical/sentence entries; each `enforce: true` has a review note.
  3. `Desde tu celular` is explicitly classified as ambient/excluded, with a reason.

---

## Observations — checked but not filed as defects

1. **Packet/map counts are not a defect.** Butler's key-level check is confirmed: 8,241 packet dialogues = 8,062 dialogue/narration + 179 UI; 1,706 UI rows are outside packets by design; packet `csv_row` and triad map match 8,241/8,241.
2. **SFX lexicon empty (0 active patterns).** A source scan found 0 SFX-like dialogue/narration rows and the checkpoint has 73 dictionary entries (not SFX). There is not enough evidence to call this a defect; verify with audio/screen text before adding a card.
3. **`Preferences` audit is `Skipped`.** The game already has `screen preferences()` and an `IDIOMAS` menu (`blackdaisy_opciones.rpy:148`, `blackdaisy_idioma.rpy:32`). The skip may be intentional. Runtime check required; not a defect yet.
4. **25 whitespace-only `Original` changes.** They are normalization (leading/trailing spaces, U+200B), not text changes. Exact-match TM must normalize; no separate card.
5. **6 symbol-only rows and 14 short UI strings.** Low risk; not errors.
6. **`%d` `#ERROR!` is part of D-001**, not a separate card.
7. **The old mod zip (2026-12-10 16:06) predates the current triad/table.** It cannot prove current translation quality, but it is the only shipped artifact, so D-001/D-002 remain valid and Critical/Major.

## Change log

- **2026-12-11:** baseline created. D-001 and D-002 imported from Butler's cards; no duplicate defect sent. D-003–D-010 added from the read-only audit. No pipeline, LLM, SDK, export, or source edit was run.
- **2026-12-11:** defect report sent to ATF Systems Engineer (message `09e5362a-4d9b-4c88-9e3e-c77e4dc62119`); baseline summary sent to Butler (message `7a09d70f-3d52-4d12-84cf-c87b162e36ea`, reply to `29a37137-f68c-49a9-a329-8c4591f53b30`).
