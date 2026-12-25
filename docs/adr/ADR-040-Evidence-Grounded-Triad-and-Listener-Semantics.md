# ADR-040: Evidence-Grounded Triad & Listener Semantics

- **Status:** Accepted / Implemented (2026-12-17)
- **Related:** ADR-020 (Content-Key), ADR-037 (Triad-Safe Resume), ADR-039 (Pronoun Space)

## Context
Problems found in a real project (RPG Maker MV, 1,802 displayable lines):
1. **Spoken lines labelled as inner thoughts (Self).** Example: Kurosaki says to Miyuki 「いや私ね、てっきり期待に応えられなかったのかな～と！」 and Miyuki answers in the next line, yet the line was labelled Self.
   - The translation therefore came out without polite particles, and the auditor raised a PRONOUN FATAL.
   - **Root cause:** prompt rule 2 said "first-person lines mentioning another character = Self/Monologue". Nothing checked Self against the game's thought markers （…） or against who answers next.
2. **Asking the LLM again does not reproduce its answer.** Re-asking whole batches changed 214 rows, and many rows that had been correct broke. ChatGPT via the web cannot set temperature.
3. **A human reviewer can label correctly because they have information the LLM never received:**
   - The developer's event comments (108/408): this game has 790 comment lines in total, e.g. 「入口から指導を眺めて遠慮退出」, 「通り道を塞ぐ2人」, 「店長が倒れる音」. ATF dropped them before Triad, so the LLM never saw them.
   - Who is present in the scene without speaking (portraits, spawn commands). "Present" was built only from characters who speak.
   - The game's writing conventions, e.g. colour `\HC[5a9aff]` marks inner voice. Nobody told the LLM.
   - The task shape: 60–120 lines from 4–14 unrelated scenes per call, answered at once with no evidence.
4. **The user's definition of a listener (2026-12-17):**
   - Listener = whoever receives the message.
   - Panting, groans, effort sounds, moans, and interjections/curses standing alone carry no message, so listener = None.
   - One line may address several people in turn ("Damn — I didn't think that, A. You get it too, right, B?") → listener `A, B`. None never appears in a list.

## Decision

### A. Principle: correct because Triad understands from evidence, not because results are locked
1. **Prompt rule 2 rewritten:**
   - Inner thoughts and silent observations = Self.
   - A line spoken aloud during an exchange is Dialogue to the other person, even if it is about the speaker's own feelings.
   - Evidence that it is Dialogue: someone answers next, it continues the speaker's previous line, or it contains a vocative or second-person address.
2. **Rule 2b (the user's definition):**
   - Pure vocalisations and standalone interjections → `None/Monologue`.
   - Judge each part of a line separately. A multi-target line lists every target.
   - `normalize_triad_listener` drops None from lists automatically.
3. **Learn each game's text conventions (`core/text_conventions.py` → `tlas/text_conventions.json`).** Games mark thoughts, SMS, phone calls etc. differently: (), "", a colour, a "―" prefix, a name tag like "Text from A". Code therefore assumes no meaning at all.
   - **Discover markers statistically** (≥8 lines, System/choice lines excluded): whole-line wrap (`wrap:`), trailing wrap (`inner:`), style code (`style:`), leading symbol (`prefix:`), and name tags that embed a cast name (`tag:Text from {name}`).
   - **Ask the LLM once per game** what each marker means, from examples with the previous and next line, choosing from a closed list (inner_thought, text_message, phone, off_screen_voice, …) with a confidence.
   - The user can edit the file (`"user_set": true` protects an entry); `--relearn-conventions` re-interprets.
   - The prompt states the learned meanings and tags each line with its `⟨marker⟩`; markers without a meaning are left for Triad to infer from context.
   - **Post-LLM guard:** only high-confidence meanings of whole-line markers or name tags are enforced: inner_thought → Self; a channel (SMS/phone/…) → the `channel` field.
   - A marker is one piece of evidence, not the answer: developer notes (here 「クロサキにLINE」 sits next to the "―" lines), who is on stage, and the surrounding lines stay the main evidence.
   - Replaces the earlier `learn_text_conventions()`, which assumed brackets mean thought.
4. **Who is in the scene:**
   - `learn_portrait_owners()` finds, from statistics, the code that points at the speaker's portrait slot. This game: `\AA[n]`↔`\F<n>[img]` matched 97%; other code pairs <50%.
   - It then learns portrait → character: 31 portraits → 10 characters.
   - Characters whose portrait is on screen, or whose name appears in staging commands, are added to `On stage (may stay silent)` and to presence.
5. **Developer notes:**
   - `extract_scene_packets` keeps event Comments and Plugin Commands in `notes_before` / `notes_after` of the adjacent dialogue lines.
   - The prompt shows them as `(note: …)` (reference only; no labels are output for them).
   - Notes repeated ≥20 times across the game are boilerplate and skipped. A `[cmd]` is shown only if it names a cast member.
6. **Task shape:**
   - One scene per call; only very short NPC barks (≤3 lines) are packed together.
   - At most 40 lines per batch.
   - Every line needs an `evidence` field (≤12 words) written before the label is chosen.
7. **Guardrails** (fixed definitions where the text itself is the evidence):
   - A line with no words at all (only …/！/？/symbols) → None/Monologue.
   - Self → role Monologue always.

### B. Measurement & safety net
1. **`triad --eval-run A,B`:**
   - Runs the whole game without locks and writes to separate files in `tlas/eval/`.
   - Scores against the reviewed answer key (`triad_locks.json`) and against the other eval runs.
   - Multi-listener order does not matter; Group = a set of ≥2 people.
   - One command runs several rounds, so it does not depend on the shell's command separator (cmd does not treat `;` as one).
2. **`triad --lock-rows all|rows`:**
   - Locks reviewed rows by row + source text; a lock is not applied if the text changed.
   - It is a safety net only, not the main mechanism.
3. **`triad --recheck-self`:**
   - Re-asks only batches that contain unbracketed named lines labelled Self.
   - Rows outside the target set keep their previous result, because the LLM is unstable.

### C. Extend listener semantics for translation (implemented 2026-12-17)
Every extra field passes `validate_triad_extras()`: `src` must be a real substring of the source line, names must be known, values must be in a closed list; otherwise it is dropped. The translator reads them from the map through `core/triad_extras.py` (keyed by row and checked against the source text, so a shifted row never inherits them). **The translator and the auditor share one `resolve_line_style()`.**
1. **`parts`:** which portion of a multi-target line goes to whom, so the translator can choose pronouns and endings per pair. Example: the part addressed to a woman uses "เธอ" and a softer tone; the part addressed to a man uses "นาย".
2. **`quotes`:** quoted or imitated speech, `{src, voice, to}`. The translator renders the quoted part in the quoted person's voice. This game has real cases: Miyuki voicing Kenichi's thoughts with ボク (745–747), and 『まだまだ稼ぐぞ～！』 (1216).
3. **`group`:** `{who, gender, stance}` for Listener = Group.
   - Stance → vector in `taxonomy.pronoun_space.group_stances` → the same `resolve_from_vector(..., target_number=PLURAL)` used for pairs: respect=พวกท่าน, polite=พวกคุณ, senior=พวกเธอ, close=พวกนาย/พวกแก (male group), rough=พวกแก.
   - The hardcoded "พวกนาย" is gone: several listeners who all get the same word get `plural_prefix`+word; otherwise the translator uses `address_parts`.
4. **Listeners outside the cast:** phone callers, the dead, imagined people, animals, objects, readers of a message. Listener `Other` + `listener_desc` (e.g. "亡き妻") instead of forcing a choice from the present cast (run A picked Miyuki when the old florist was speaking to his dead wife).
5. **`channel`:** speech / thought / text message / phone / letter / broadcast. Written messages such as SMS in a game use a different register from speech.
6. **Choices are the protagonist's lines:** e.g. 「脇、好きでしょ？」 is Miyuki speaking to the boy. They need a speaker and listener just like dialogue lines, not System→Player.
7. **Wrong speaker label:** when the game's portrait or name box does not match the text (e.g. 4132 is Kenichi's narration shown under Miyuki's face), `speaker_fix` with evidence: the translator uses the real speaker's voice while the on-screen name tag stays.
8. **Auditor and retranslation must use the same semantics:**
   - The PRONOUN check must understand `parts`/`quotes`/Group so it does not raise FATAL falsely.
   - Rows whose triad label changes after translation are marked for retranslation automatically (today this was done by hand).
   - Done: `tlas/triad_changed_rows.json` is written when a row's labels or extras change versus the previous map (same source text); `translate --retranslate-triad-changes` clears and retranslates exactly those rows.
9. **Targeted voting:** `triad --eval-run V --vote-from C,D` (or `main`) re-asks only batches containing rows the runs disagree on, then takes the majority (tie = newest answer); other rows keep their value.
10. **Balanced rule 2:** a listener needs a receiver who is actually there (present, on stage, on the phone/message) and evidence (answer, vocative, 2nd person, request); otherwise Self. Words to the absent/dead/imagined are `Other`.

## Consequences
- 145 batches per round (previously ~60), taking about 1.5–2 hours per round. The user accepted this trade-off.
- The answer key is built on a human review of the old results, so it has errors too. Run A found rows where Triad was right and the key was wrong (466, 538, 1460). Every disagreement must be adjudicated: Triad wrong / key wrong / data still missing.
- **Answer key adjudicated (2026-12-17):** all 152 run-A disagreements reviewed under the new definitions; 56 key rows fixed (moans/effort sounds → None, vocatives → listener, dead wife / phone caller / gym member → Other). Backups `*.bak_before_adjudication`. The scorer now treats confirmed aliases (`alias_mapping.json`) as the same person → run A = **93.96%** (109 wrong: 55 over-assigned listeners, 14 vocalisations as Self, 9 Other).
- **User rules added after run C (2026-12-17):** climax cries (イク/出る/くる) are moans → None, addressed to nobody, not even the speaker; a sound-effect-only line belongs to the character whose voice/body makes the sound (listener None), only object/ambient sounds keep Narrator; a marker applies only to the text it wraps. Answer key updated (71 cries → None, 48 wordless → None, 18 SFX → producer; backups `*.bak_before_vocal_rule`). On the same 654 rows run C (new prompt, before these fixes) = 94.65% vs run A 91.44%.
- Reference figures (Miyuki-san):
  - The original Triad's own pre-review output scores 95.35% against the key, but this figure is biased because the key was built from it.
  - Run A with the new prompt scored 91.58% before adjudication. The main cause is rule 2 overcorrecting toward assigning a listener: Miyuki alone at home got Kenichi as listener in 24 rows, and the dead-wife lines got Miyuki. Rule 2 must be rebalanced in Part C.
- Tests: `tests/test_triad_cast_observations.py` (per-game conventions incl. "Text from X" tags, portraits, notes, wordless rule, locks, extras validation) and `tests/test_triad_extras.py` (group stances, multi-listener merge, quotes, row-shift guard, voting, change tracking).
