# ADR-041: RPG Maker Localization Quality Loop (UI coverage, Thai wrapping, images, term consistency, sanitize recovery)

- **Status:** Accepted / Implemented (2026-12-17)
- **Related:** ADR-018, ADR-020, ADR-024, ADR-038, ADR-039, ADR-040

## Context
Problems the user found when testing the first `th.json` in a real game (Miyuki-san):
1. **Many UI parts were not translated.** Text inside plugin `.js` files was never extracted into a CSV. The game's `en.json` was incomplete, and the user did not want it used as a template; it may only be used for comparison and as a source of patterns.
2. **Thai text overflowed the window.** Nothing measured rendered width. NW.js 0.49 (Chromium 86) cannot break Thai into words.
3. **Terms did not follow dic/glossary.** Examples: 淫乱度 vs 淫乱ポイント ("ระดับความร่าน" vs "แต้มความร่าน"); お得チケット was translated several ways.
   - The dic was mostly AI-generated and full of common words.
   - Nothing checked whether the translation used the dic's terms.
4. **Images containing text** (status cards) had no pipeline that shows the Thai version only in Thai mode.
5. **Alias names were not bound to the main character:** みんなの人妻ミユキ (an epithet in front of the name) and タナカ (the name written in katakana instead of kanji).
6. **ChatGPT censored itself silently.** When a scene was refused, the batch was split smaller; the AI then complied but rewrote explicit words as euphemisms, and in some rows the meaning changed (e.g. 3875, 3891).
7. **export-lang reported "22 rows do not match the data".** My (Claude's) own change made displayName a displayed field, which shifted row numbers, and a whole bar scene disappeared from th.json.

## Decision
1. **UI extraction (`plugins --extract`, `extract_plugin_texts.py`):**
   - Scans every literal in the plugin JS.
   - Lines that are code are marked Displayable=No automatically (debug text, comparison keys, file names). The user can change a mark to Yes, and the change survives the next extraction.
   - `en.json` is used only for comparison and to copy number patterns such as `$1日目`.
2. **Thai wrapping:**
   - At export, pythainlp (newmm + a custom dictionary built from the glossary) inserts a ZWSP between Thai words. Glossary names are never split.
   - At runtime, `ATF_ThaiSupport.js` measures the real window width and breaks lines at the ZWSPs.
   - It works only in Thai mode (`MveeLang.current()`), and skips the off-screen measurement done by `textWidthEx`.
   - Tested with `tests/js/thai_wrap_test.js`.
3. **Images (`image_localizer.py`):**
   - `images --scan` decrypts images that contain text.
   - `images --push` encrypts the edited image as `<name>_<lang>.rpgmvp`.
   - export-lang puts `images` into the language table, so the Thai image shows only in Thai mode.
4. **Term consistency (`term_consistency.py`):**
   - After every translate run, short non-dialogue rows get unified to one rendering. Precedence: glossary > enforced dic term > the most common rendering. The chosen term is written back to the dic.
   - When the dic conflicts with a glossary name, the glossary wins (tail match only, to prevent cases like エッチ → "หนังสือวาบหวิว").
5. **DIC audit (auditor):**
   - Only enforced terms are checked: manual entries, or categories adult/slang/item/UI/stat… with length ≥2.
   - Japanese terms need word boundaries from sudachi; Latin terms need `\b`.
   - A longer term and a glossary name both take precedence.
   - Raised as a WARNING. This check also catches rows that were censored.
6. **Alias binding (`japanese_name_link`):**
   - Epithet in front of the name (`endswith`).
   - Name written in katakana instead of kanji (sudachi reading).
   - Translation uses the main character's profile and pronouns (`_canonical_name`), while the on-screen name tag still shows the alias.
7. **Recovering censored scenes:**
   - Retranslate the whole scene with ChatGPT so it has full context; small batches are what get censored.
   - Read the DIC warnings. Rows still wrong are translated by hand. The pre-fix versions are kept in `_retranslate_before.json`.
8. **Row-shift fallback in export:**
   - If a (file, row) pair does not match, match by identical text within the same file, but only when it is unique.
   - Ambiguous text counts as a mismatch.
   - Reported as `row_shifted`.

## Consequences
- `plugins_texts.csv` grew from 81 rows to 1,066 (838 to translate, 147 auto-marked No). Rows marked Yes still need a quick review, because translating a comparison key breaks the game.
- export: mismatch 0, conflicts 0, row_shifted 22, images 2.
- The dic still has ~28 warnings that are correct in context (e.g. 気持ち悪い, 男, でる in 読んでる). The root cause is that the AI-generated dic is too broad.
- Wrapping relies on the plugin measuring width at runtime. It has not yet been tested in every window type of every game.
