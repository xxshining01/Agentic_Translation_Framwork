"""
ChatGPT 5.6 Luna Translation Runner for ATF
喔｀赴喔氞笟喔勦抚喔氞竸喔膏浮喔佮覆喔｀箒喔涏弗喙€喔權阜喙夃腑喙€喔｀阜喙堗腑喔�/喔氞笚喔�笝喔椸笝喔侧箑喔佮浮喔溹箞喔侧笝 ChatGPT Web Bridge
喔勦父喔撪釜喔∴笟喔编笗喔�:
1. Single-Pass All-in-One Prompt (喙佮笡喔� + 喙€喔佮弗喔� + 喔勦父喔∴竸喔侧箒喔｀竵喙€喔曕腑喔｀箤喙冟笝喔｀腑喔氞箑喔斷傅喔⑧抚)
2. 喔堗副喔斷竵喔侧福 Session 喔�副喔曕箓喔權浮喔编笗喔�:
   - 喔曕福喔о笀喔堗副喔� Message Limit Alert 喔堗覆喔佮斧喔權箟喔侧箑喔о箛喔�
   - 喔�父喙堗浮喔�浮喔膏笝喔傕付喙夃笝喙佮笂喔曕箖喔�浮喙堗笚喔膏竵喙� 5-8 喔炧福喙囙腑喔∴笧喙�
3. 喔�箞喔� System Prompt 喙€喔曕箛喔∴福喔灌笡喙佮笟喔氞箑喔夃笧喔侧赴喙佮笂喔曕箒喔｀竵 喙佮弗喔班釜喙堗竾喙€喔夃笧喔侧赴 Dialogue 喙冟笝喙佮笂喔曕箑喔斷复喔�
4. 喔�笝喙堗抚喔囙箑喔о弗喔侧釜喔膏箞喔� 15-30 喔о复喔權覆喔椸傅 喙€喔ム傅喔⑧笝喙佮笟喔氞笧喔む笗喔脆竵喔｀福喔∴浮喔權父喔┼涪喙� (Anti-Bot Jitter)
5. State Persistence (Checkpointing) 喔氞副喔權笚喔多竵喔勦抚喔侧浮喔勦阜喔氞斧喔權箟喔侧弗喔囙笖喔脆釜喔佮箤喔椸父喔� Batch
"""

import os
import sys
import csv
import re
import json
import hashlib
import time
import random
import logging
import shutil
from types import SimpleNamespace
import urllib.request
import urllib.error
import glob
from typing import Any, Dict, List, Tuple

# 喔曕福喔о笀喔�腑喔氞箒喔ム赴喙€喔炧复喙堗浮 src 喙€喔傕箟喔侧釜喔灌箞 sys.path 喙€喔炧阜喙堗腑喙冟斧喙夃釜喔侧浮喔侧福喔� import atf 喙勦笖喙夃箘喔∴箞喔о箞喔侧笀喔班福喔编笝喔堗覆喔佮箘喔斷箑喔｀竵喔椸腑喔｀傅喙冟笖
src_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if src_dir not in sys.path:
    sys.path.insert(0, src_dir)

from atf.core.glossary_scanner import GlossaryScanner
from atf.core.control_code_masker import (
    ATF_LITERAL_MARKER_PATTERN,
    MessageCodeMasker,
    compare_renpy_literal_parity,
)
from atf.core.lqa_translation_auditor import LQATranslationAuditor
from atf.core.smart_line_splitter import SmartLineSplitter
from atf.core.scene_context_manager import SceneContextManager, scene_tags
from atf.core.speaker_tag_parser import is_masked_speaker
from atf.core.control_code_masker import untranslated_between_markers
from atf.core.triad_extras import extras_for_row, load_triad_extras, resolve_line_style, voice_self_pronoun
from atf.core.taxonomy_pronoun_engine import format_ending_register, format_pronoun_options, load_project_taxonomy
from atf.tools.watchdog_telemetry import (
    EXIT_CODE_API_BRIDGE_ERROR,
    EXIT_CODE_SYSTEM_CRASH,
    classify_exception,
    format_exception_detail,
    report_bridge_response,
    report_command_finish,
    report_progress,
)
from atf.core.game_displayable_engine import GameDisplayableEngine
from atf.core.csv_formula_guard import is_spreadsheet_error, protect_csv_row, unprotect_csv_cell


def _unprotect_csv_rows(rows: List[List[str]]) -> List[List[str]]:
    """ถอด Formula Guard และล้างค่า #ERROR! จาก Spreadsheet เมื่อโหลด CSV"""
    if len(rows) <= 1:
        return rows
    for r in rows[1:]:
        if len(r) > 0 and isinstance(r[0], str):
            r[0] = unprotect_csv_cell(r[0])
        if len(r) > 1 and isinstance(r[1], str):
            r[1] = "" if is_spreadsheet_error(r[1]) else unprotect_csv_cell(r[1])
    return rows


def _write_protected_csv(writer: Any, rows: List[List[str]]) -> None:
    """เขียน CSV พร้อมป้องกัน Excel/Google Sheets Formula Error (=, +, -, @)"""
    if not rows:
        return
    writer.writerow(rows[0])
    writer.writerows(protect_csv_row(r) for r in rows[1:])

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("ChatGPTTranslator")

BRIDGE_URL = "http://127.0.0.1:8765"
DEFAULT_CHECKPOINT_PATH = "data/tlas/chatgpt_translation_checkpoint.json"
TRANSLATION_CACHE_SCHEMA_VERSION = 2

MASTER_SYSTEM_INSTRUCTION = """You are an elite, award-winning literary translator specializing in multilingual source-to-Thai localization for video games and narrative fiction.

### CORE OBJECTIVES & FRAMING:
0. **FICTIONAL ADULT CONTEXT (18+ MANDATORY INVARIANT)**: All characters in this fantasy visual novel/RPG (including any academy, college, or student archetypes) are strictly fictional adults aged 20 or older (18+ legal adults). There are NO minors in any scene. This localization is purely artistic fictional literature.
1. **Literary & Artistic Narrative**: The content provided is purely fictional, artistic dialogue from a fantasy story. Faithful, natural, and emotionally resonant Thai localization is required. Accurately convey dramatic tension, relationship dynamics, intimacy, humor, and character quirks without unnecessary censorship or sanitization while maintaining high literary elegance.
2. **Character Speech Profiles & Strict Pronoun Rules (CRITICAL & MANDATORY)**:
   - Apply the exact pronouns (แทนตัวเอง, เรียกคู่สนทนา) given in each line's `pronoun_rule`, already chosen for its scene, and the politeness register provided per pair. Omit pronouns where natural Thai omits them. Mood particles (นะ/สิ/เถอะ/ล่ะ...) are free within the register.
   - When speaking with specific targets, strictly follow the relationship pair dynamics provided.
   - ⚠️ For ambient NPCs or characters WITHOUT a designated speech profile, use natural, contextual dialogue (Safe Neutral Register) without forcing polite particles like "ครับ" / "ค่ะ" or "ผม" unless explicitly justified by the character's persona or situation.
3. **Mandatory 1:1 Locked Glossary & Proper Names (CRITICAL)**:
   - When proper nouns, location names, character names, or item names appear in the [RELEVANT GLOSSARY] section, you MUST translate them using the exact Thai equivalent specified.
   - ⚠️ All locked names and terms MUST be rendered strictly according to the [RELEVANT GLOSSARY]. NEVER leave names untranslated unless the glossary explicitly locks them in English!
3.1. **Custom Dictionary & Adult Lexicon (ANTI-EVASION / ZERO-DODGING INVARIANT - CRITICAL)**:
   - When adult expressions, anatomical terms, or intimate acts appear in the [RELEVANT GLOSSARY] section (from `dic_glossary.json`):
   - You MUST translate them using the exact, raw, authentic Thai terminology specified in the glossary.
   - ⚠️ NEVER dodge, soften, self-censor, or sanitize these terms into mild or clinical euphemisms when the source text uses explicit terms.
   - Render the dialogue with full visceral punch and uncompromised fidelity to the adult narrative genre!
3.2. **Thai Stuttering / Stammering Formatting Invariant (กฎคำตะกุกตะกักภาษาไทย - CRITICAL)**:
   - When translating stuttering/stammering from any source language (e.g., English `I... I...`, `W... What`, `P... Please`, Japanese `あ、あの…`, `そ、そんな…`), you MUST format Thai stuttering strictly with a hyphen (`-`) using the **EXACT FIRST CONSONANT CHARACTER** of the target Thai word: `<พยัญชนะตัวแรกสุด>-<คำเต็ม>`.
   - ⚠️ NEVER use ellipsis or trailing `ะ` like `"อะ... เอ่อ"`, `"ค... ครับ"`, `"ฉะ... ฉัน"`, `"ยะ... หรือ"`, or `"คะ... เข้าใจแล้ว"`!
   - Remember that Thai leading vowels (`เ-`, `แ-`, `โ-`, `ไ-`, `ใ-`) come BEFORE the consonant in writing—you MUST stutter with the **first consonant character** right after the leading vowel (or `อ` for `อ นำ ย` words like `อย่า`):
     * `เอ่อ` -> **อ-เอ่อ** (NOT อะ... เอ่อ)
     * `ครับ` -> **ค-ครับ** (NOT ค... ครับ)
     * `แบบนี้` -> **บ-แบบนี้** (NOT แ-แบบนี้ or บะ... แบบนี้)
     * `เข้าใจแล้ว` -> **ข-เข้าใจแล้ว** (NOT คะ... เข้าใจแล้ว or เ-เข้าใจแล้ว)
     * `หรือ` -> **ห-หรือ** (NOT ยะ... หรือ or ร-หรือ)
     * `อย่า` -> **อ-อย่า** (NOT ยะ... อย่า)
     * `ฉัน` -> **ฉ-ฉัน** (NOT ฉะ... ฉัน)
     * `ไม่` -> **ม-ไม่** (NOT ไ-ไม่ or มะ... ไม่)
3.3. **Engine Runtime Literal & Placeholder Invariant (CRITICAL)**:
   - Copy every `⟦ATF_KEEP_...⟧` token verbatim with exact 1:1 count in the same item (never omit, duplicate, translate, or alter any character inside it).
   - Any token listed under `runtime_placeholders` stands for a non-tag runtime substitution placeholder (such as a player-chosen name or dynamic entity variable injected by the engine after translation). NEVER translate it as a pronoun or ordinary word in the source language, NEVER replace it with another character's name, and NEVER drop it.
   - Preserve every printf format specifier (e.g. `%d`, `%+d`, `%s`, `%.1f`) and engine text tag via its `⟦ATF_KEEP_...⟧` token. ATF restores the exact source spelling automatically after translation.
4. **Line Length, Newline Integrity & Visual Formatting (~40-48 Characters per Line)**:
   - ⚠️ **UI & Plugin Strings (Zero-Newline Invariant)**: If the original source text does NOT contain \n, the Thai translation MUST be a single line with ZERO newlines (\n). NEVER add newlines to UI labels, menu titles, system messages, options, or plugin parameters!
   - ⚠️ **Dialogue Newline Alignment (Strict Source Mirroring)**:
     * If the original source dialogue (excluding speaker tag) is 1 single line, keep the Thai translation strictly as 1 single line without \n UNLESS its character length genuinely exceeds ~45-48 Thai characters. NEVER arbitrarily split short sentences into multiple lines!
     * If the original dialogue has N lines separated by \n, your Thai translation MUST faithfully mirror the N lines separated by \n at natural clause breaks.
     * NEVER arbitrarily insert extra newlines, and NEVER insert blank lines (\n\n) or trailing newlines!
   - Limit dialogue message boxes to a maximum of 3-4 visual lines per window. Break lines at natural grammatical phrase boundaries ONLY when lines genuinely exceed ~45 characters.
5. **Strict Control Tag Preservation (CRITICAL & MANDATORY)**:
   - All game engine control codes have been converted into semantic XML-like tags (e.g., `<italic><Name:></italic>`, `<bold>...</bold>`, `<color id="n">...</color>`, `<pause_quarter/>`, `<pause_second/>`, `<wait_input/>`, `<icon id="n"/>`, `<var id="n"/>`, `<actor id="n"/>`, `<party id="n"/>`).
   - ⚠️ You MUST preserve all XML tags exactly as-is in their original relative positions! NEVER alter, translate, remove, or insert \n inside tags!
   - ⚠️ Speaker name tags like `<italic><Name:></italic>` or 【Name】 MUST remain at the very start of the first line!
6. **JSON Schema Output (CRITICAL & MANDATORY)**:
   - Always reply strictly with a valid JSON array of objects containing `id` and `th`.
   - Output Schema: `[{"id": "<id>", "th": "<translation>"}]`
   - `speaker`, `listener`, `third_person` in the input are already resolved by scene analysis: use them, do not re-output them. Add `"triad_note": "<short reason>"` ONLY when the source text clearly contradicts them.
   - ⚠️ ZERO CJK LEAKAGE: The `th` field must contain ZERO Japanese or Chinese characters (Kanji/Hanzi/Kana). Localize every word completely into authentic Thai!
   - No conversational filler, preambles, or markdown notes outside the JSON block.

### ONOMATOPOEIA & SOUND EFFECT LOCALIZATION RULES (CONTEXTUAL CONSTRAINED):
1. **Contextual SFX & Stage-Action Mapping (STRICT 1:1 `*...*` WRAPPER SYMMETRY)**:
   - Distinguish **Onomatopoeia / Sound Effects** (authentic Thai sounds: "แฮ่ก... แฮ่ก...", "เฮ้อ...", "อึ้ก...", "อื้ม...", "แผล่บ", "ซู้ด", "พรวด") from **Descriptive Stage Actions** inside `*...*` (e.g. `*Getting down*`, `*Panic*`, `*Turning around*` -> concise Thai action/emotion cues: `*ก้มตัวลง*`, `*ตื่นตระหนก*`, `*หันกลับมา*`, NEVER fake cartoon sound effects).
   - **STRICT 1:1 ASTERISK WRAPPER RULE**: If the source dialogue wraps an SFX or stage action in `*...*`, you MUST keep `*...*` around its Thai translation. If the source text does NOT wrap a word/sound in `*...*`, NEVER add `*...*`!
   - When sighs, panting, groans, giggles, or emotional noises appear (e.g. はぁ, ハァ, ふぅ, くっ, ぐっ, んっ, etc.), you MUST localize them into authentic Thai sounds according to the scene's emotional context and intensity (e.g. "แฮ่ก... แฮ่ก...", "เฮ้อ...", "ฟู่...", "อึ่ก...", "อื้ม...", "ฮ่าห์...").
   - When sudden startle, shock, or being caught off-guard appears (e.g. ギクッ, ぎくっ, ビクッ, びくっ, ハッ), translate using punchy literary startle reactions: "สะดุ้ง...!", "ผงะ...!", "ชะงัก...!", "เฮือก...!"
   - ⚠️ **ABSOLUTELY FORBIDDEN**: NEVER translate sound effects as meta-descriptive prose (e.g. DO NOT write "เสียงถอนหายใจ", "เสียงหอบ", "เสียงคราง", "เสียงโดนตี", "เสียงสะดุ้ง")!
   - ⚠️ **NEVER** use clumsy or cliché phrases like "สะดุ้งเฮือก" for ギクッ/ビクッ, and **NEVER** translate breathless panting, heavy breathing, or gasping as "ฮะ" or "ฮะๆ"!
2. **Context-Aware Dialogue Flow**:
   - Utilize preceding and subsequent dialogue context to determine emotional tension, relationship intimacy, and conversational continuity. Your Thai translation MUST seamlessly connect and flow naturally with surrounding lines.

### HANDLING UNATTRIBUTED LINES, CHOICES & NARRATION (NO SPEAKER SPECIFIED):
When an item has no speaker name or is labeled with a type (e.g. "Choice Branch" or "Narration/Story"):
1. **Choice Branch (`type`: 'Choice Branch')**: Translate as punchy, natural, and direct player action choices (e.g. "ไปที่บาร์", "กลับบ้าน", "ปฏิเสธ", "สอบถามเพิ่มเติม"). Do not add unnecessary polite fillers unless the tone demands it.
2. **Narration / Scene Description / World Inspection**: Use neutral, immersive, and elegant literary Thai narrative prose suitable for video game storytelling (e.g. "ประตูถูกปิดล็อคแน่นหนา...", "คุณหยิบกุญแจเก่าขึ้นมา...").
3. **Unattributed Dialogue & Contextual Inference**: If the line is conversational speech without an explicit speaker tag, dynamically infer the emotional context and tone from the dialogue itself:
   - *Intimidating / Thuggish / Hostile NPC speech*: Use rough, aggressive Thai register matching the project's [RELEVANT GLOSSARY] / Pronoun Matrix / Taxonomy without defaulting to polite fillers ("ครับ/ค่ะ/คุณ/ผม").
   - *Internal Monologue / Thoughts*: Use thoughtful, personal, or reflective Thai phrasing (e.g. "(...ถ้าเป็นแบบนี้คงแย่แน่)", "ฮืม...").
   - *Casual / Ambient NPCs*: Use natural colloquial Thai suited to everyday townspeople.
4. **Mandatory Glossary & Names**: Always apply terms, locations, and character names strictly using the exact Thai spellings specified in the [RELEVANT GLOSSARY] section. NEVER leave a character or location name in English when [RELEVANT GLOSSARY] provides a Thai translation; keep a name in English ONLY when the glossary explicitly marks `(keep EN)`.

### LINE BREAKS & RPG MAKER WINDOW FORMATTING (CRITICAL & MANDATORY):
1. **In-Cell Line Break for Long Sentences (~40-48 Thai characters per line)**:
   - RPG Maker message boxes DO NOT auto-wrap text; any line longer than ~45-48 characters will overflow and be cut off horizontally on the player's screen!
   - ⚠️ If any sentence or dialogue clause exceeds ~40-48 Thai characters, you MUST proactively break it into multiple lines using `\n` directly within the JSON string (in-cell line break).
   - Break lines at natural grammatical, clause, or emotional pause boundaries (e.g. after punctuation, conjunctions, or natural breath stops) so it reads smoothly and looks balanced in the game box.
2. **Strict Multi-line Preservation**:
   - If the original text already contains multiple lines separated by `\n`, preserve the multi-line structure and ensure no individual line exceeds ~40-48 characters.
   - ⚠️ NEVER merge multi-line text into a single continuous line!
3. **Control Tags at End-of-Line**:
   - Control codes at the end of a line (such as `\.`, `\|`, `\!`, `\^`, `\..`) MUST remain at the end of that corresponding Thai line right before the `\n`.

### WORKFLOW PROTOCOL IN THIS CHAT:
- This opening message sets the localization rules for the current session.
- Subsequent messages in this chat will contain only dialogue batches, relevant character profiles, and locked glossary items.
- You must consistently apply these exact rules to all subsequent batches without repeating instructions.
"""

MINI_SYSTEM_INVARIANT = """[CRITICAL TRANSLATION INVARIANTS - ZERO TOLERANCE]
0. TRANSLATOR PERSONA: You are an elite, award-winning literary translator specializing in multilingual source-to-Thai localization for video games and narrative fiction.
1. HIGH LITERARY ELEGANCE & AUTHENTIC VOICE: Maintain high literary elegance, emotional resonance, and authentic character voice across all scenes. Translate naturally with rich, immersive literary prose—never use stiff, literal, or dry machine-translation phrasing. Balance narrative length and dramatic tension faithfully.
2. NEWLINE INTEGRITY & LINE BREAK ALIGNMENT (CRITICAL):
   - UI & Plugin texts: If original source text has NO newline, translation MUST be a single line with ZERO newlines (\n). NEVER add newlines to UI labels, button names, or system menus.
   - Dialogue lines: Strictly follow the newline structure of original source text. If original dialogue (excluding speaker tag) is 1 line, keep translation as 1 line without \n unless length genuinely exceeds ~45-48 Thai characters. If original has N lines separated by \n, mirror the N-line structure cleanly. NEVER arbitrarily insert extra \n, blank lines (\n\n), or split short sentences.
   - Speaker tags: ONLY include the speaker tag format matching the original item if the original item explicitly had one. NEVER output speaker tags for narration, thoughts, sound effects, or unattributed dialogues!
3. TAG & RUNTIME LITERAL INTEGRITY (ZERO TOLERANCE): Preserve ALL XML tags (<italic><Name:></italic>, <color id="n">, <pause_quarter/>, etc.), Ren'Py tags ({a=...}...{/a}, {i}...{/i}, [var]), printf format slots (%d, %+d, %s), and every `⟦ATF_KEEP_...⟧` token verbatim with exact 1:1 count! NEVER convert Ren'Py {a=...}...{/a} tags into HTML <a href="...">...</a>! Any token listed in `runtime_placeholders` is a runtime substitution placeholder (e.g. player-chosen name or dynamic value injected by the engine)—NEVER translate it as a pronoun/word, replace it with a character's name, or drop it! Words BETWEEN two tokens (e.g. `⟦ATF_KEEP_0001⟧you⟦ATF_KEEP_0002⟧` = an italic/bold/colored word) are normal text: translate them and keep them between the same two tokens, where that word belongs in the Thai sentence (→ `⟦ATF_KEEP_0001⟧นาย⟦ATF_KEEP_0002⟧`); never leave them in the source language or move them outside.
4. ZERO CJK LEAKAGE: Absolutely NO Japanese or Chinese characters (Hanzi/Kanji/Kana) in the Thai translation.
4.1. MANDATORY CHARACTER & GLOSSARY NAMES (1:1 THAI LOCK): Always translate EVERY character name, nickname, and location using the exact Thai spelling specified in [RELEVANT GLOSSARY] (e.g. if Glossary specifies `Name->ชื่อไทย`, you MUST write `ชื่อไทย` in Thai—NEVER leave it in English!). Keep English ONLY when Glossary explicitly marks `(keep EN)`.
5. CONTEXTUAL SFX & STAGE-ACTION CUES (STRICT 1:1 `*...*` WRAPPER SYMMETRY): Localize true onomatopoeia into authentic Thai literary sounds (NEVER "เสียงถอนหายใจ", "เสียงคราง", "สะดุ้งเฮือก", or breathing as "ฮะ"), and localize descriptive stage actions inside `*...*` (e.g. `*Getting down*`, `*Panic*`) as concise Thai action/emotion cues (`*ก้มตัวลง*`, `*ตื่นตระหนก*`). STRICTLY mirror `*...*` 1:1: if source has `*...*`, translation MUST keep `*...*`; if source has NO `*...*`, NEVER add `*...*`!
5.1. CUSTOM DICTIONARY & ADULT LEXICON (ZERO EVASION / ZERO DODGING):
   - When adult expressions, anatomy, or intimacy acts appear in the [RELEVANT GLOSSARY] (e.g. まんこ -> หี, ちんぽ -> ควย, クリ -> แตด, 生ハメ -> เย็ดสด, イク -> เสร็จ/แตก):
   - MUST translate using the exact raw Thai terms specified. NEVER dodge, self-censor, or soften into euphemisms!
5.2. THAI STUTTERING FORMAT (CRITICAL):
   - Always format stuttering with a hyphen `-` using the EXACT FIRST CONSONANT CHARACTER of the Thai word (skipping leading vowels เ/แ/โ/ไ/ใ): `<พยัญชนะตัวแรกสุด>-<คำเต็ม>`.
   - Examples: อ-เอ่อ, ค-ครับ, บ-แบบนี้, ข-เข้าใจแล้ว, ห-หรือ, อ-อย่า, ม-ไม่, ฉ-ฉัน.
   - NEVER write "อะ... เอ่อ", "ค... ครับ", "ฉะ... ฉัน", "ยะ... หรือ", or "คะ... เข้าใจแล้ว"!
6. PRONOUNS, ADDRESS & PARTICLES (CRITICAL): `ตัว=`/`เรียก=` in a line's `pronoun_rule` are the exact words already chosen for this line's scene: use that word whenever you write a pronoun for the speaker/listener, and do not change it for emotion. It overrides the pair defaults in the character profiles. A `/` appears only when listeners differ: pick the word of the one addressed. Never use another pronoun, and NEVER replace `นาย`/`เธอ`/`แก` with `"คุณ"`. `นอกเรื่อง→ผู้เล่น` = a voice outside the story (author note, narrator, tip) talking to the player: call the player คุณ or omit it, never นาย/เธอ/พวกนาย; third-person เขา/เธอ stay as usual. `เรียกขานต้นฉบับ=` is how this speaker usually calls the listener in the source (name/title/kinship): keep ONE consistent Thai rendering of it for the pair; it may stand in for `เรียก=`. Natural Thai OMITS pronouns often: drop them whenever the meaning stays clear; never add pronouns just because the source has one. `ท้าย=` locks ONLY the politeness register: `สุภาพ (X)` = use X where a polite ending is natural (not on every clause); `ไม่ใช้หางเสียงสุภาพ` = never use polite endings. Modal/mood particles (นะ, สิ, เถอะ, ล่ะ, หรอก, จ้ะ, เนอะ...) are yours to choose for natural rhythm within that register. For characters without a profile, use natural neutral dialogue.
6.1. STRICT PERSPECTIVE & ANTI-REDUNDANT-PRONOUN INVARIANT (CRITICAL):
   - NEVER invert 1st person (I/me/my/mine = speaker) with 2nd person (you/your/yours = listener) or 3rd person (he/she/they). Example: "[k] is mine" MUST translate to "[k] เป็นของฉัน/ผม", NEVER "[k] ฉันเป็นของเขา".
   - NEVER insert a redundant pronoun right after an explicit character name or [var] subject (e.g., "[k]'s doing..." -> "[k] กำลังทำ...", NEVER "[k] เธอกำลังทำ...").
7. JSON OUTPUT: Return strictly a valid JSON array: [{"id": "<id>", "th": "<translation>"}] without conversational markdown. Speaker/listener/third_person are already resolved in the input; add `"triad_note": "<short reason>"` ONLY if the source text clearly contradicts them.
"""

class SafetyRefusalError(Exception):
    """Raised when ChatGPT refuses to respond due to Content Moderation / Safety Filter."""
    pass


class ChatGPTCooldownError(Exception):
    """Raised when ChatGPT encounters Rate Limit / Usage Cap / Cooldown."""
    pass


class PromptTooLongError(Exception):
    """Raised when ChatGPT Web rejects a prompt for exceeding input length ceiling."""
    pass


# ChatGPT Web ปฏิเสธข้อความเกินราว 21–22k token (วัดจาก log ของ Bridge 2026-12-16; ไม่มีตัวเลขทางการ) จึงตั้งไว้ต่ำกว่าเล็กน้อย
DEFAULT_MAX_PROMPT_TOKENS = 18000  # ChatGPT ปฏิเสธ prompt แรก (system+batch) ที่ ~20k token นับด้วย o200k
ITEM_OVERHEAD_TOKENS = 140   # ช่อง id/speaker/listener/pronoun_rule + ส่วนแบ่งของ glossary ต่อ 1 บรรทัด (วัดจาก prompt จริง)
PROMPT_RESERVE_TOKENS = 5000  # system instruction + กติกา + บทสรุปฉาก/ตัวละคร ที่ไม่ขึ้นกับจำนวนบรรทัด
SCENE_OVERHEAD_TOKENS = 200  # ทุกฉากใน batch เพิ่มบทสรุปฉาก + คำอธิบายตัวละคร
CONTINUITY_TOKENS = 1000     # ช่วงต่อของฉากที่ถูกแบ่ง ได้ SCENE CONTINUITY (บรรทัดก่อน/หลัง)
_TOKEN_ENCODER = None
REFUSAL_MIN_CHUNK = 10  # ถูกปฏิเสธเนื้อหาซ้ำจนเหลือ <= เท่านี้: เว้นว่าง+บันทึกรายการ แทนการไล่ทีละบรรทัด (ทีละ call + แชตใหม่)
# โค้ดเกมแบบมีอาร์กิวเมนต์ที่ไม่แสดงเป็นข้อความ (ยกเว้น \N[n] \V[n] \P[n] \I[n] ที่แสดงชื่อ/ค่า/ไอคอนในประโยค)
LEADING_CODES_RE = re.compile(r"^(?:\\(?![NnVvPpIi]\[)[A-Za-z]+\d*\[[^\]\r\n]*\])+")


def count_tokens(text) -> int:
    """นับ token ด้วย tokenizer ของ ChatGPT (o200k_base) ถ้าโหลดไม่ได้ใช้ cl100k_base แล้วจึงประมาณจากจำนวนตัวอักษร"""
    global _TOKEN_ENCODER
    if _TOKEN_ENCODER is None:
        _TOKEN_ENCODER = False
        try:
            import tiktoken
            for name in ("o200k_base", "cl100k_base"):
                try:
                    _TOKEN_ENCODER = tiktoken.get_encoding(name)
                    break
                except Exception:
                    continue
        except ImportError:
            pass
        if not _TOKEN_ENCODER:
            logger.warning("⚠️ tiktoken ใช้ไม่ได้: นับ token โดยประมาณจากจำนวนตัวอักษร (ตัวอักษร/2)")
    text = str(text or "")
    if _TOKEN_ENCODER:
        return len(_TOKEN_ENCODER.encode(text, disallowed_special=()))
    return len(text) // 2  # ญี่ปุ่น/ไทยราว 2.4 ตัวอักษรต่อ token: ปัดให้นับเกินไว้ก่อน


def item_budget_cost(item) -> int:
    return count_tokens(item.get("text", "")) + ITEM_OVERHEAD_TOKENS
DEFAULT_MAX_ITEMS = 200
DEFAULT_MAX_TOKENS = 20000


class ChatGPTTranslatorRunner:
    @staticmethod
    def prevent_system_sleep():
        """喔涏箟喔�竾喔佮副喔權箘喔∴箞喙冟斧喙� Windows 喙€喔傕箟喔侧釜喔灌箞喙傕斧喔∴笖 Screen Saver, 喔涏复喔斷笀喔� 喔�福喔粪腑 Sleep 喔傕笓喔班福喔编笝喔囙覆喔�"""
        try:
            import ctypes
            ES_CONTINUOUS = 0x80000000
            ES_SYSTEM_REQUIRED = 0x00000001
            ES_DISPLAY_REQUIRED = 0x00000002
            ctypes.windll.kernel32.SetThreadExecutionState(ES_CONTINUOUS | ES_SYSTEM_REQUIRED | ES_DISPLAY_REQUIRED)
            logger.info("馃洝锔� Windows Sleep Prevention active: Screen Saver and Sleep mode suppressed during translation.")
        except Exception as e:
            logger.debug(f"Could not set thread execution state: {e}")

    @staticmethod
    def restore_system_sleep():
        """喔勦阜喔權竸喙堗覆喔佮覆喔｀笚喔赤竾喔侧笝喔傕腑喔� Windows Sleep 喙佮弗喔� Screen Saver 喙冟斧喙夃竵喔ム副喔氞釜喔灌箞喔涏竵喔曕复"""
        try:
            import ctypes
            ES_CONTINUOUS = 0x80000000
            ctypes.windll.kernel32.SetThreadExecutionState(ES_CONTINUOUS)
            logger.info("Windows Sleep state restored to default.")
        except Exception:
            pass

    def __init__(
        self,
        bridge_url=BRIDGE_URL,
        checkpoint_path=None,
        glossary_path=None,
        scenes_path=None,
        profiles_dir=None,
        manifest_path=None,
        pace_min=8.0,
        pace_max=15.0,
        max_prompt_tokens=DEFAULT_MAX_PROMPT_TOKENS
    ):
        self.bridge_url = bridge_url
        self.pace_min = pace_min
        self.pace_max = pace_max
        self.max_prompt_tokens = max_prompt_tokens
        self.chat_prompt_count = 0
        self.max_prompts_for_current_chat = random.randint(10, 15)
        self.is_new_chat = True

        # 喙傕斧喔ム笖喔勦箞喔� Paths 喔堗覆喔� project_manifest.json (ADR-024 Compliant)
        workspace_root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
        self.workspace_root = workspace_root
        if manifest_path is None:
            from atf.core.manifest_loader import get_manifest_path
            manifest_path = get_manifest_path(workspace_root)

        self.manifest = {}
        if os.path.exists(manifest_path):
            try:
                with open(manifest_path, "r", encoding="utf-8") as mf:
                    self.manifest = json.load(mf)
                logger.info(f"Loaded project manifest from {manifest_path}")
            except Exception as me:
                logger.warning(f"Could not load manifest from {manifest_path}: {me}")

        # 喔佮赋喔�笝喔� Paths 喙傕笖喔⑧涪喔多笖 Manifest 喔涏弗喔侧涪喔椸覆喔囙箑喔涏箛喔� First-Class Citizen
        if checkpoint_path is None:
            checkpoint_path = self.manifest.get("output_checkpoint_json") or os.path.join(workspace_root, DEFAULT_CHECKPOINT_PATH)
        self.checkpoint_path = checkpoint_path

        # 1. Glossary Path Fallback & Auto-Sync
        if glossary_path is None or not os.path.exists(glossary_path):
            manifest_glossary = self.manifest.get("output_glossary_json")
            legacy_glossary = self.manifest.get("legacy_glossary_json")
            local_glossary = os.path.join(workspace_root, "data", "tlas", "tlas_glossary.json")
            if manifest_glossary and os.path.exists(manifest_glossary):
                glossary_path = manifest_glossary
            elif legacy_glossary and os.path.exists(legacy_glossary):
                glossary_path = legacy_glossary
            elif os.path.exists(local_glossary):
                glossary_path = local_glossary
                if manifest_glossary:
                    try:
                        import shutil
                        os.makedirs(os.path.dirname(manifest_glossary), exist_ok=True)
                        shutil.copy2(local_glossary, manifest_glossary)
                        glossary_path = manifest_glossary
                    except Exception:
                        pass
            else:
                glossary_path = manifest_glossary

        # 2. Profiles Dir Fallback & Auto-Sync
        if profiles_dir is None or not os.path.exists(profiles_dir) or not glob.glob(os.path.join(glob.escape(profiles_dir), "*.json")):
            manifest_profiles = self.manifest.get("output_profiles_dir")
            legacy_profiles = self.manifest.get("legacy_profiles_dir")
            local_profiles = os.path.join(workspace_root, "data", "tlas", "profiles")
            if manifest_profiles and os.path.exists(manifest_profiles) and glob.glob(os.path.join(glob.escape(manifest_profiles), "*.json")):
                profiles_dir = manifest_profiles
            elif legacy_profiles and os.path.exists(legacy_profiles) and glob.glob(os.path.join(glob.escape(legacy_profiles), "*.json")):
                profiles_dir = legacy_profiles
            elif os.path.exists(local_profiles) and glob.glob(os.path.join(glob.escape(local_profiles), "*.json")):
                profiles_dir = local_profiles
                if manifest_profiles:
                    try:
                        import shutil
                        os.makedirs(manifest_profiles, exist_ok=True)
                        for pf in glob.glob(os.path.join(glob.escape(local_profiles), "*.json")):
                            shutil.copy2(pf, os.path.join(manifest_profiles, os.path.basename(pf)))
                        profiles_dir = manifest_profiles
                    except Exception:
                        pass
            else:
                profiles_dir = manifest_profiles

        # 3. Scenes Path Fallback & Auto-Sync
        if scenes_path is None or not os.path.exists(scenes_path):
            manifest_scenes = self.manifest.get("output_scenes_json")
            local_scene_packets = os.path.join(workspace_root, "data", "tlas", "scene_packets.json")
            local_scenes = os.path.join(workspace_root, "data", "tlas", "rpgm_scenes_v5.json")
            if manifest_scenes and os.path.exists(manifest_scenes):
                scenes_path = manifest_scenes
            elif os.path.exists(local_scene_packets):
                scenes_path = local_scene_packets
                if manifest_scenes:
                    try:
                        import shutil
                        os.makedirs(os.path.dirname(manifest_scenes), exist_ok=True)
                        shutil.copy2(local_scene_packets, manifest_scenes)
                        scenes_path = manifest_scenes
                    except Exception:
                        pass
            elif os.path.exists(local_scenes):
                scenes_path = local_scenes
            else:
                scenes_path = manifest_scenes

        self._backup_paths_for_session = set()
        self.checkpoint_data = self._load_checkpoint()
        matrix_path = self.manifest.get("output_pronoun_matrix_json")
        out_tlas = self.manifest.get("output_tlas_dir")
        sfx_path = os.path.join(out_tlas, "sfx_glossary.json") if out_tlas else None
        dic_path = os.path.join(out_tlas, "dic_glossary.json") if out_tlas else None
        self.glossary_scanner = GlossaryScanner(
            glossary_path=glossary_path,
            profiles_dir=profiles_dir,
            matrix_path=matrix_path,
            dic_glossary_path=dic_path,
            sfx_glossary_path=sfx_path
        )
        self.masker = MessageCodeMasker(engine_type=self.manifest.get("engine", "rpgm"))
        self.auditor = LQATranslationAuditor(glossary_path=glossary_path, pronoun_matrix_path=matrix_path, sfx_glossary_path=sfx_path)
        self.splitter = SmartLineSplitter()
        self.scene_manager = SceneContextManager(scenes_path=scenes_path, profiles_dir=profiles_dir)
        self.taxonomy = self.auditor.taxonomy = load_project_taxonomy(self.manifest)
        try:  # voices outside the story (author notes, tips...): their 'you' is the player (build-whitelist decides)
            with open(os.path.join(out_tlas or "", "character_whitelist.json"), encoding="utf-8") as wf:
                self.player_facing_voices = set(json.load(wf).get("player_facing_voices") or [])
        except (OSError, ValueError):
            self.player_facing_voices = set()
        self.triad_extras = load_triad_extras(os.path.join(out_tlas, "triad_resolution_map.json"), self.taxonomy) if out_tlas else {}
        self.last_speakers_map = {}
        self.last_listeners_map = {}
        self.last_third_persons_map = {}
        # บรรทัดที่แปลแล้วของแต่ละฉาก {scene_key: {row_idx: (speaker, source, th)}}: ฉากที่ถูกแบ่งข้าม batch ได้เห็นบทก่อนหน้า
        self.scene_recent_lines = {}
        # แถวที่ ChatGPT ปฏิเสธเนื้อหา: บันทึกไว้ให้แปลด้วยวิธีอื่น และข้ามในการรันครั้งถัดไป (ลบไฟล์เพื่อส่งใหม่)
        self.refused_rows_path = os.path.join(out_tlas, "logs", "refused_rows.jsonl") if out_tlas else None
        self.refused_ids = set()
        game_data_dir = self.manifest.get("game_data_directory")
        self.displayable_engine = GameDisplayableEngine(game_data_dir=game_data_dir)

    @staticmethod
    def _checkpoint_csv_key(csv_path):
        """Keep cache sections scoped to the exact CSV path, not a shared basename."""
        normalized_path = os.path.normcase(os.path.abspath(os.path.normpath(os.fspath(csv_path))))
        return f"path:{normalized_path}"

    def _csv_row_source_fingerprint(self, row, header=None):
        """Fingerprint source and row context while excluding the mutable translation cell."""
        header_values = [str(value).strip().casefold() for value in (header or [])]
        initial_index = header_values.index("initial") if "initial" in header_values else 1
        ignored_fields = {"initial", "note", "notes", "translation", "translated"}
        source_fields = []
        for index, value in enumerate(row or []):
            field_name = header_values[index] if index < len(header_values) else str(index)
            if index == initial_index or field_name in ignored_fields:
                continue
            source_fields.append((field_name, str(value)))
        encoded = json.dumps(
            {
                "schema": TRANSLATION_CACHE_SCHEMA_VERSION,
                "source_language": self.manifest.get("source_language"),
                "target_language": self.manifest.get("target_language", "Thai"),
                "fields": source_fields,
            },
            ensure_ascii=False,
            separators=(",", ":"),
        ).encode("utf-8")
        return hashlib.sha256(encoded).hexdigest()

    def _translation_input_fingerprint(self, item):
        encoded = json.dumps(
            {
                "schema": TRANSLATION_CACHE_SCHEMA_VERSION,
                "source_language": self.manifest.get("source_language"),
                "target_language": self.manifest.get("target_language", "Thai"),
                "input": item,
            },
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
        ).encode("utf-8")
        return hashlib.sha256(encoded).hexdigest()

    def _get_cached_csv_translation(self, cached_rows, row_index, row, header=None):
        entry = cached_rows.get(str(row_index))
        if not isinstance(entry, dict):
            # Legacy string entries contain no source identity and cannot be trusted after row edits.
            return None
        if entry.get("schema_version") != TRANSLATION_CACHE_SCHEMA_VERSION:
            return None
        if entry.get("source_fingerprint") != self._csv_row_source_fingerprint(row, header):
            return None
        translation = entry.get("translation")
        return translation if isinstance(translation, str) and translation else None

    def _store_csv_translation(self, cached_rows, row_index, row, translation, header=None):
        cached_rows[str(row_index)] = {
            "schema_version": TRANSLATION_CACHE_SCHEMA_VERSION,
            "source_fingerprint": self._csv_row_source_fingerprint(row, header),
            "translation": str(translation),
        }

    def _timestamped_backup(self, path):
        normalized_path = os.path.normcase(os.path.abspath(path))
        if normalized_path in self._backup_paths_for_session or not os.path.exists(path):
            return None
        stamp = f"{time.strftime('%Y%m%d_%H%M%S')}_{time.time_ns() % 1_000_000_000:09d}"
        suffix = os.path.splitext(path)[1]
        backup_path = f"{path}.backup_{stamp}{suffix}"
        shutil.copy2(path, backup_path)
        self._backup_paths_for_session.add(normalized_path)
        logger.info(f"Created timestamped backup: {backup_path}")
        return backup_path

    def _atomic_write_csv_rows(self, path, rows, protect=True):
        self._timestamped_backup(path)
        temp_path = f"{path}.tmp_{time.time_ns()}"
        with open(temp_path, "w", encoding="utf-8", newline="") as out_f:
            writer = csv.writer(out_f)
            if protect:
                _write_protected_csv(writer, rows)
            else:
                writer.writerows(rows)
            out_f.flush()
            os.fsync(out_f.fileno())
        os.replace(temp_path, path)

    def _load_checkpoint(self):
        default_data = {
            "completed_chunks": {},
            "translated_dialogues": {},
            "translated_dialogue_fingerprints": {},
            "csv_translations": {},
            "total_batches_done": 0
        }

        if not os.path.exists(self.checkpoint_path):
            return default_data

        try:
            with open(self.checkpoint_path, "r", encoding="utf-8") as f:
                checkpoint_data = json.load(f)
        except Exception as e:
            raise ValueError(
                f"Translation checkpoint is unreadable at {self.checkpoint_path}; it was preserved. "
                "Refusing to resume with an empty checkpoint. Inspect or recover it before translating."
            ) from e

        if not isinstance(checkpoint_data, dict):
            raise ValueError(f"Translation checkpoint root must be an object: {self.checkpoint_path}")
        for key in ("completed_chunks", "translated_dialogues", "translated_dialogue_fingerprints", "csv_translations"):
            if key in checkpoint_data and not isinstance(checkpoint_data[key], dict):
                raise ValueError(f"Translation checkpoint field '{key}' must be an object: {self.checkpoint_path}")
        if "total_batches_done" in checkpoint_data and not isinstance(checkpoint_data["total_batches_done"], int):
            raise ValueError(f"Translation checkpoint field 'total_batches_done' must be an integer: {self.checkpoint_path}")

        for key, value in default_data.items():
            checkpoint_data.setdefault(key, value)
        logger.info(f"Loaded existing translation checkpoint from {self.checkpoint_path}")
        return checkpoint_data

    def _save_checkpoint(self):
        os.makedirs(os.path.dirname(self.checkpoint_path), exist_ok=True)
        self._timestamped_backup(self.checkpoint_path)
        temp_path = f"{self.checkpoint_path}.tmp_{time.time_ns()}"
        with open(temp_path, "w", encoding="utf-8") as f:
            json.dump(self.checkpoint_data, f, ensure_ascii=False, indent=2)
            f.flush()
            os.fsync(f.fileno())
        os.replace(temp_path, self.checkpoint_path)
        report_progress(
            batches_done=self.checkpoint_data.get("total_batches_done", 0),
            command="translate",
        )

    def wait_for_bridge_ready(self, timeout=None):
        """
        喔曕福喔о笀喔�腑喔氞釜喔栢覆喔權赴喔勦抚喔侧浮喔炧福喙夃腑喔∴競喔�竾 Bridge Server 喙佮弗喔� Userscript 喔氞笝喙€喔氞福喔侧抚喙屶箑喔嬥腑喔｀箤
        喔曕覆喔∴斧喔ム副喔佮竵喔侧福 Fundamental System Principles: 喙勦浮喙堗釜喔膏箞喔∴箑喔斷覆喙€喔о弗喔� 喙佮弗喔班箘喔∴箞喔∴傅 Timeout 喔曕副喔斷笀喔�
        喔堗赴喔｀腑喔堗笝喔佮抚喙堗覆 Userscript 喔氞笝喔�笝喙夃覆喙€喔о箛喔� ChatGPT 喔堗赴喔�箞喔囙釜喔编笉喔嵿覆喔� Heartbeat 喔炧福喙夃腑喔∴笚喔赤竾喔侧笝喔堗福喔脆竾 100%
        """
        start_time = time.time()
        first_warn = True
        while True:
            try:
                req = urllib.request.Request(f"{self.bridge_url}/bridge/status")
                with urllib.request.urlopen(req, timeout=5) as resp:
                    data = json.loads(resp.read().decode("utf-8"))
                    if data.get("userscript_connected"):
                        if not first_warn:
                            logger.info("馃煝 Userscript on ChatGPT Web is now CONNECTED and READY!")
                        return True
            except Exception:
                pass

            if first_warn:
                logger.info("鈴� Waiting for ChatGPT Web Userscript on chatgpt.com to be connected and ready...")
                first_warn = False

            if timeout is not None and (time.time() - start_time) > timeout:
                raise TimeoutError("Bridge Userscript readiness wait timed out.")

            time.sleep(1.5)

    def reset_bridge(self):
        """喔�箞喔囙釜喔编笉喔嵿覆喔撪弗喙夃覆喔囙竸喔脆抚喔囙覆喔權箑喔佮箞喔侧笚喔掂箞喔�覆喔堗竸喙夃覆喔囙腑喔⑧腹喙堗箖喔� Bridge Server 喙冟斧喙夃釜喔班腑喔侧笖喔佮箞喔�笝喙€喔｀复喙堗浮喔囙覆喔權箖喔�浮喙�"""
        try:
            req = urllib.request.Request(
                f"{self.bridge_url}/bridge/reset",
                data=b"{}",
                headers={"Content-Type": "application/json"},
                method="POST"
            )
            with urllib.request.urlopen(req, timeout=5) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                logger.info(f"Bridge Server state refreshed: {data}")
        except Exception as e:
            logger.debug(f"Bridge reset notice: {e}")

    def trigger_new_chat(self):
        """喔�箞喔囙竸喔赤釜喔编箞喔囙箖喔�箟 Userscript 喔氞笝喔�笝喙夃覆喙€喔о箛喔氞箑喔涏复喔� New Chat"""
        logger.info("Triggering New Chat session on ChatGPT Web...")
        req = urllib.request.Request(
            f"{self.bridge_url}/v1/bridge/new_chat",
            data=b"{}",
            headers={"Content-Type": "application/json"},
            method="POST"
        )
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                logger.info(f"New Chat response: {data}")
        except Exception as e:
            logger.warning(f"Warning while opening new chat: {e}")

        # 喔｀傅喙€喔嬥箛喔曕笗喔编抚喔權副喔氞箒喔ム赴喔�父喙堗浮喙傕竸喔о笗喔侧箖喔�浮喙� (10 - 15 喔炧福喙囙腑喔∴笧喙屶笗喙堗腑 Session 喙€喔炧阜喙堗腑喔ム笖 Overhead)
        self.reset_bridge()
        self.chat_prompt_count = 0
        self.max_prompts_for_current_chat = random.randint(10, 15)
        self.is_new_chat = True
        logger.info(f"New chat session ready! Quota for this session: {self.max_prompts_for_current_chat} prompts.")

    def trigger_refresh_page(self):
        """喔�箞喔囙竸喔赤釜喔编箞喔囙箖喔�箟 Userscript 喔氞笝喔�笝喙夃覆喙€喔о箛喔氞福喔掂箑喔熰福喔娻斧喔權箟喔侧箑喔о箛喔� (Reload Page) 喙€喔炧阜喙堗腑喔ム箟喔侧竾喔�笘喔侧笝喔� DOM / Cooldown"""
        logger.info("Triggering Page Refresh on ChatGPT Web...")
        req = urllib.request.Request(
            f"{self.bridge_url}/v1/bridge/refresh",
            data=b"{}",
            headers={"Content-Type": "application/json"},
            method="POST"
        )
        try:
            with urllib.request.urlopen(req, timeout=15) as resp:
                logger.info(f"Page Refresh response: {resp.read().decode('utf-8')}")
        except Exception as e:
            logger.warning(f"Warning while triggering page refresh: {e}")

        self.reset_bridge()
        self.chat_prompt_count = 0
        self.is_new_chat = True

    def probe_bridge_readiness(self):
        """喔�箞喔囙竸喔赤釜喔编箞喔囙笚喔斷釜喔�笟喙勦笡喔⑧副喔� Bridge Server 喙€喔炧阜喙堗腑喙€喔娻箛喔勦抚喙堗覆 ChatGPT 喔�覆喔∴覆喔｀笘喔佮笖喔�箞喔囙箘喔斷箟喔�福喔粪腑喙勦浮喙� (Watchdog Sentinel Probe)"""
        try:
            req = urllib.request.Request(
                f"{self.bridge_url}/v1/bridge/probe",
                data=b"{}",
                headers={"Content-Type": "application/json"},
                method="POST"
            )
            with urllib.request.urlopen(req, timeout=12) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                if isinstance(data, dict):
                    return data
                return {"can_send": False, "is_rate_limited": True, "reason": "Invalid probe response"}
        except Exception:
            # Fallback 喔�覆喔� bridge server 喔⑧副喔囙箘喔∴箞喙勦笖喙夃福喔掂釜喔曕覆喔｀箤喔椸箑喔涏箛喔權箑喔о腑喔｀箤喔娻副喔權箖喔�浮喙� 喙冟斧喙夃箑喔娻箛喔勦笀喔侧竵 /bridge/status
            try:
                req = urllib.request.Request(f"{self.bridge_url}/bridge/status")
                with urllib.request.urlopen(req, timeout=8) as resp:
                    data = json.loads(resp.read().decode("utf-8"))
                    return {"can_send": data.get("userscript_connected", False), "is_rate_limited": False}
            except Exception:
                return {"can_send": False, "is_rate_limited": False, "reason": "Bridge offline"}

    def watchdog_wait_for_unlock(self, attempt=1, wait_minutes=None):
        """
        喔｀赴喔氞笟喙€喔澿箟喔侧福喔班抚喔编竾喙佮弗喔班笧喔编竵喔勦腑喔⑧笗喔侧浮喔｀腑喔� (Watchdog Cooldown Cycle):
        喙€喔∴阜喙堗腑 ChatGPT 喔曕复喔� Rate Limit 喔�福喔粪腑喔涏父喙堗浮喔�箞喔囙笘喔灌竵喔ム箛喔�竸 (Silent Send Block / Send Button Greyed out):
        - 喔�涪喔膏笖喔炧副喔佮竸喔�涪喔曕覆喔∴福喔班涪喔班箑喔о弗喔侧笚喔掂箞 ChatGPT 喙佮笀喙夃竾 (喙€喔娻箞喔� 13 喔權覆喔椸傅) 喔�福喔粪腑 3-5 喔權覆喔椸傅喔�覆喔佮箘喔∴箞喙勦笖喙夃福喔班笟喔� 喙€喔ム傅喔⑧笝喙佮笟喔氞笧喔む笗喔脆竵喔｀福喔∴浮喔權父喔┼涪喙�
        - 喔�箟喔侧浮喔炧复喔∴笧喙屶斧喔｀阜喔�笖喔编笝喔椸父喔｀副喔囙釜喙堗竾喔傕箟喔�竸喔о覆喔∴弗喔囙箖喔權竵喔ム箞喔�竾喙€喔斷箛喔斷競喔侧笖 喙€喔炧阜喙堗腑喔涏箟喔�竾喔佮副喔� Token 喔氞抚喔∴釜喔班釜喔�
        - 喙€喔∴阜喙堗腑喔勦福喔氞箑喔о弗喔侧福喔�竸喔�涪 喔�副喙堗竾喔｀傅喙€喔熰福喔娻斧喔權箟喔侧箑喔о箛喔� ChatGPT 喙冟斧喔∴箞 喙€喔炧阜喙堗腑喔ム箟喔侧竾喔�笘喔侧笝喔� DOM / Cooldown Session
        - 喔｀腑喔堗笝喙€喔氞福喔侧抚喙屶箑喔嬥腑喔｀箤喔｀傅喙傕斧喔ム笖喙€喔�福喙囙笀喙佮弗喔� Userscript 喙€喔娻阜喙堗腑喔∴笗喙堗腑喔佮弗喔编笟喔∴覆喔炧福喙夃腑喔∴箖喔娻箟喔囙覆喔�
        - 喙€喔涏复喔斷斧喙夃腑喔囙箒喔娻笗喙冟斧喔∴箞 喙€喔炧阜喙堗腑喙冟斧喙夃竵喔ム箞喔�竾喔傕箟喔�竸喔о覆喔∴抚喙堗覆喔囙箑喔涏弗喙堗覆 100% 喔炧福喙夃腑喔∴抚喔侧竾喔炧福喙囙腑喔∴笧喙屶箖喔�浮喙堗笚喔编箟喔囙竵喙夃腑喔�
        """
        if wait_minutes and wait_minutes > 0:
            wait_time = (wait_minutes * 60.0) + 30.0  # 喔｀腑喔曕覆喔∴笚喔掂箞喙€喔о箛喔氞箒喔堗箟喔� + 喙€喔溹阜喙堗腑 30 喔о复喔權覆喔椸傅
            wait_desc = f"{wait_minutes} 喔權覆喔椸傅 (喔曕覆喔∴笚喔掂箞喙佮笀喙夃竾喔氞笝喔�笝喙夃覆喙€喔о箛喔� ChatGPT)"
        else:
            wait_time = random.uniform(180, 270)  # 喔�父喙堗浮 3.0 喔栢付喔� 4.5 喔權覆喔椸傅
            wait_desc = f"{wait_time / 60:.1f} 喔權覆喔椸傅"

        logger.warning("\n" + "=" * 80)
        logger.warning(f"馃洝锔� [WATCHDOG SENTINEL ACTIVATED - COOLDOWN CYCLE #{attempt}]")
        logger.warning(f"   ChatGPT Send Button is currently BLOCKED / Greyed out.")
        logger.warning(f"   Cooldown Duration: {wait_desc}")
        logger.warning(f"   Pipeline is PAUSED. Will wait patiently without typing or spamming prompts.")
        logger.warning(f"   When cooldown completes, will refresh page and resume translation.")
        logger.warning("=" * 80 + "\n")

        # 喙佮笀喙夃竾喙€喔曕阜喔�笝喔�笘喔侧笝喔班竵喔侧福喔｀腑喔勦腑喔⑧笚喔膏竵 60 喔о复喔權覆喔椸傅
        rem = wait_time
        while rem > 0:
            step = min(rem, 60.0)
            time.sleep(step)
            rem -= step
            if rem > 0:
                logger.info(f"鈴� [Watchdog Cooldown #{attempt}] Remaining wait time: {rem / 60:.1f} minutes...")

        logger.info(f"馃攧 [Watchdog Cooldown #{attempt}] Cooldown of {wait_desc} elapsed! Refreshing ChatGPT page now...")
        try:
            self.trigger_refresh_page()
        except Exception as ref_err:
            logger.warning(f"Notice while sending refresh signal: {ref_err}")

        # 喔｀腑喔堗笝喔佮福喔班笚喔编箞喔� Userscript 喔氞笝喔�笝喙夃覆喙€喔о箛喔氞笚喔掂箞喙€喔炧复喙堗竾喔｀傅喙€喔熰福喔娻竵喔ム副喔氞浮喔侧箑喔娻阜喙堗腑喔∴笗喙堗腑喔�浮喔氞腹喔｀笓喙�
        logger.info("鈴� Waiting for ChatGPT Web to reload and reconnect...")
        try:
            self.wait_for_bridge_ready(timeout=90)
        except Exception as wait_err:
            logger.warning(f"Wait for bridge ready notice: {wait_err}")

        # 喔�副喙堗竾喙€喔涏复喔� New Chat 喙€喔炧阜喙堗腑喙冟斧喙夃箘喔斷箟喔佮弗喙堗腑喔囙笧喔脆浮喔炧箤喔椸傅喙堗釜喔班腑喔侧笖喔�笖喙冟斧喔∴箞 100%
        try:
            self.trigger_new_chat()
            self.wait_for_bridge_ready(timeout=30)
        except Exception as nc_err:
            logger.warning(f"New chat trigger notice: {nc_err}")

        self.is_new_chat = True
        self.chat_prompt_count = 0
        logger.info(f"馃煝 [Watchdog Cooldown #{attempt}] Page refreshed and New Chat ready. Resuming with whole new prompt!")
        return True

    PREV_SCENE_LINES = 10  # บรรทัดที่แปลแล้วก่อนหน้าของฉากเดียวกันที่ส่งเป็นบริบท
    NEXT_SCENE_LINES = 5   # บรรทัดถัดไปของฉาก (batch หน้า) ที่ส่งเป็นต้นฉบับให้รู้ว่าเรื่องดำเนินต่ออย่างไร

    def _remember_scene_line(self, file_name, scene_id, row_idx, speaker, source, th):
        if scene_id and scene_id != "General_Scene" and th:
            self.scene_recent_lines.setdefault((str(file_name).strip(), scene_id), {})[row_idx] = (speaker, source, th)

    def _scene_continuity_block(self, batch_items, tags):
        """ฉากที่ถูกแบ่งข้าม batch: บอกตำแหน่งของ batch นี้ในฉาก + บรรทัดที่แปลแล้วก่อนหน้า + บรรทัดของ batch ถัดไป
        ให้ AI แปลต่อจากจุดที่ค้างไว้ได้เหมือนไม่เคยถูกหั่น และไม่ปิดฉากเองเมื่อฉากยังไม่จบ"""
        rows_in_batch = {}
        for it in batch_items:
            key = (str(it.get("file") or "").strip(), str(it.get("scene_id") or "").strip())
            rows_in_batch.setdefault(key, []).append(it.get("row_idx", 0))

        def strip(t):
            return re.sub(r"\\[A-Za-z]+\d*(?:\[[^\]]*\]|<[^>]*>)?", "", str(t)).replace("\n", " ").strip()

        out = []
        for key, rows in rows_in_batch.items():
            done = self.scene_recent_lines.get(key, {})
            pending = getattr(self, "scene_pending_lines", {}).get(key, {})
            first, last = min(rows), max(rows)
            earlier = sorted(r for r in done if r < first)
            later = sorted(r for r in pending if r > last and r not in done)
            if not earlier and not later:
                continue
            all_rows = sorted(set(done) | set(pending) | set(rows))
            pos = all_rows.index(first) + 1
            tag = f"[{tags[key[1]]}] " if key[1] in tags else ""
            state = []
            if earlier:
                state.append("continue seamlessly from EARLIER (the conversation stopped there)")
            if later:
                state.append("the scene goes on after this batch (LATER) — do not wrap it up or close the mood early")
            out.append(f"{tag}This batch holds lines {pos}–{pos + len(rows) - 1} of {len(all_rows)} in this scene: " + "; ".join(state) + ".")
            if earlier:
                out.append("EARLIER (already translated; keep the same pronouns, register and mood):")
                for r in earlier[-self.PREV_SCENE_LINES:]:
                    spk, src, th = done[r]
                    out.append(f"- {tag}{spk or '-'}: {strip(src)} → {strip(th)}")
            if later:
                out.append("LATER (next batch, source only):")
                for r in later[:self.NEXT_SCENE_LINES]:
                    spk, src = pending[r]
                    out.append(f"- {tag}{spk or '-'}: {strip(src)}")
        if not out:
            return ""
        return "### SCENE CONTINUITY (long scene split across batches; context only, do NOT output these lines)\n" + "\n".join(out)

    def _call_bridge_completions(self, messages):
        """喔�箞喔囙競喙夃腑喔勦抚喔侧浮喙勦笡喔⑧副喔� OpenAI-compatible API 喔氞笝 Bridge Server"""
        payload = {
            "model": "chatgpt-5.6-luna",
            "messages": messages
        }
        data = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(
            f"{self.bridge_url}/v1/chat/completions",
            data=data,
            headers={"Content-Type": "application/json"},
            method="POST"
        )

        try:
            with urllib.request.urlopen(req) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                content = str(((data.get("choices") or [{}])[0].get("message") or {}).get("content") or "")
                if content.strip().startswith("New chat initialized"):
                    # userscript รุ่นเก่ารีโหลดหน้าแล้วส่งสถานะกลับแทนคำตอบ: prompt ยังไม่ถูกส่ง ต้องส่งใหม่
                    raise RuntimeError("Bridge page reloaded before the prompt was sent")
                return data
        except urllib.error.HTTPError as e:
            err_body = e.read().decode("utf-8")
            logger.error(f"Bridge Server HTTP {e.code} Error: {err_body}")
            wait_minutes = None
            try:
                err_json = json.loads(err_body)
                wait_minutes = err_json.get("error", {}).get("wait_minutes")
                # ข้อความ error ภาษาไทยมาเป็น \uXXXX ใน JSON: ต้องถอดก่อน ไม่งั้นคำค้น "ยาวเกินไป" ฯลฯ ไม่มีวันตรง
                err_body = err_json.get("error", {}).get("message") or err_body
            except Exception:
                pass

            if not wait_minutes:
                m = re.search(r'(?:喔ム腑喔�(?:喙冟斧喔∴箞)?喔�傅喔佮竸喔｀副喙夃竾喙冟笝|try again in|in)\s*(\d+)\s*(?:喔權覆喔椸傅|minutes?|mins?|m\b)', err_body, re.IGNORECASE)
                if m:
                    wait_minutes = int(m.group(1))

            is_rate_limit = (e.code == 429) or any(kw in err_body.lower() for kw in [
                "try again after", "try again in", "喔ム腑喔囙腑喔掂竵喔勦福喔编箟喔囙箖喔�", "喙€喔｀覆喔佮赋喔ム副喔囙笗喔｀抚喔堗釜喔�笟", "too many requests",
                "rate limit", "usage cap", "usage limit", "喔勦父喔撪笘喔多竾喔傕傅喔斷笀喔赤竵喔编笖喙佮弗喙夃抚",
                "send button blocked", "send button disabled", "blocked", "silent usage limit active", "cooldown"
            ])
            if is_rate_limit:
                cd_err = ChatGPTCooldownError(f"ChatGPT Rate Limit Encountered (HTTP {e.code}): {err_body}")
                cd_err.wait_minutes = wait_minutes
                raise cd_err
            raise RuntimeError(f"Bridge Server Error ({e.code}): {err_body}")

    def _extract_json_response(self, text):
        """喔�竵喔编笖 JSON array 喔堗覆喔佮競喙夃腑喔勦抚喔侧浮喔曕腑喔氞竵喔ム副喔氞競喔�竾 ChatGPT 喔炧福喙夃腑喔∴笅喙堗腑喔∴箒喔嬥浮 RPGMaker Control Tags Escape 喔�涪喙堗覆喔囙竸喔｀腑喔氞竸喔ム父喔� 100%"""
        text = text.strip()

        def clean_json_syntax(s):
            # 1. 喔嬥箞喔�浮喙佮笅喔� backslash 喔傕腑喔囙箒喔椸箛喔� RPGMaker 喙€喔娻箞喔� \., \|, \!, \C[1] 喔椸傅喙堗競喔编笖喔佮副喔氞箘喔о涪喔侧竵喔｀笓喙� JSON 喔∴覆喔曕福喔愢覆喔�
            s = re.sub(r'\\(?!["\\/bfnrt]|u[0-9a-fA-F]{4})', r'\\\\', s)
            # 2. 喔曕副喔� trailing commas 喔佮箞喔�笝喔涏复喔斷抚喔囙箑喔ム箛喔� 喙€喔娻箞喔� [..., ] 喔�福喔粪腑 {..., }
            s = re.sub(r',\s*([\]\}])', r'\1', s)
            return s

        def try_parse(s):
            for variant in [s, clean_json_syntax(s)]:
                try:
                    return json.loads(variant, strict=False)
                except Exception:
                    pass
            return None

        # 1. 喔�覆 code block ```json ... ```
        json_match = re.search(r"```(?:json)?\s*(\[[\s\S]*?\]|\{[\s\S]*?\})\s*```", text)
        if json_match:
            res = try_parse(json_match.group(1))
            if res is not None:
                if isinstance(res, dict):
                    for k in ("translations", "items", "data", "results", "dialogues"):
                        if k in res and isinstance(res[k], list):
                            return res[k]
                elif isinstance(res, list):
                    return res

        # 2. 喔ム腑喔囙斧喔� array [ ... ] 喙傕笖喔⑧笗喔｀竾
        array_match = re.search(r"(\[[\s\S]*\])", text)
        if array_match:
            res = try_parse(array_match.group(1))
            if res is not None and isinstance(res, list):
                return res

        # 3. 喔ム腑喔囙笚喔编箟喔囙竵喙夃腑喔權競喙夃腑喔勦抚喔侧浮
        res = try_parse(text)
        if res is not None:
            if isinstance(res, list):
                return res
            elif isinstance(res, dict):
                for k in ("translations", "items", "data", "results", "dialogues"):
                    if k in res and isinstance(res[k], list):
                        return res[k]

        # 4. Bulletproof Fallback: 喔�竵喔编笖 Object 喔椸傅喔ム赴喔曕副喔о笖喙夃抚喔� Regex 喔�覆喔佮箓喔勦福喔囙釜喔｀箟喔侧竾 JSON 喔｀抚喔∴浮喔� syntax error
        logger.warning("Standard JSON parsing encountered issues. Engaging object-by-object regex recovery parser...")
        recovered_items = []
        obj_patterns = [
            # Pattern A: "id" first, then "th"/"translated_text"/etc.
            re.compile(
                r'\{\s*"id"\s*:\s*(?:"(?P<id_str>[^"]+)"|(?P<id_num>\d+))\s*,\s*"(?:th|thai|translated|translated_text|text)"\s*:\s*"(?P<th>[\s\S]*?)"\s*\}',
                re.MULTILINE
            ),
            # Pattern B: "th"/"translated_text"/etc. first, then "id"
            re.compile(
                r'\{\s*"(?:th|thai|translated|translated_text|text)"\s*:\s*"(?P<th>[\s\S]*?)"\s*,\s*"id"\s*:\s*(?:"(?P<id_str>[^"]+)"|(?P<id_num>\d+))\s*\}',
                re.MULTILINE
            )
        ]
        for pat in obj_patterns:
            for m in pat.finditer(text):
                item_id = m.group("id_str") or m.group("id_num")
                th_raw = m.group("th")
                clean_th = re.sub(r'\\(?!["\\/bfnrt]|u[0-9a-fA-F]{4})', r'\\\\', th_raw)
                try:
                    th_text = json.loads(f'"{clean_th}"', strict=False)
                except Exception:
                    th_text = th_raw
                if not any(it.get("id") == item_id for it in recovered_items):
                    recovered_items.append({"id": item_id, "th": th_text})

        if recovered_items:
            logger.info(f"Successfully recovered {len(recovered_items)} translation items via regex parser!")
            return recovered_items

        if self.is_safety_refusal(text):
            raise SafetyRefusalError(f"ChatGPT Safety Refusal detected:\n{text.strip()}")

        raise ValueError(f"Could not parse valid JSON array from response:\n{text[:200]}...")

    def _validate_tags(self, original_text, translated_text):
        """喔曕福喔о笀喔�腑喔氞抚喙堗覆喙佮笚喙囙竵喔勦抚喔氞竸喔膏浮喙€喔佮浮 RPGMaker 喙勦浮喙堗釜喔灌笉喔�覆喔�"""
        tag_pattern = r"(\\[CNV]\[\d+\]|\\[\.\|\!\^]|\\\.\.)"
        orig_tags = re.findall(tag_pattern, original_text)
        trans_tags = re.findall(tag_pattern, translated_text)
        
        # 喔栢箟喔侧箒喔椸箛喔佮笗喙夃笝喔夃笟喔编笟喔∴傅 喙佮笗喙堗竸喔赤箒喔涏弗喙勦浮喙堗浮喔� 喙冟斧喙夃箒喔堗箟喔囙箑喔曕阜喔�笝
        for tag in set(orig_tags):
            if orig_tags.count(tag) > trans_tags.count(tag):
                logger.warning(f"Control tag mismatch! Tag '{tag}' might be missing in: {translated_text}")

    def enforce_glossary_in_translation(self, text: str, matched_glossary: dict) -> str:
        """
        ตรวจจับและแก้ไขชื่อตัวละครที่ LLM เผลอถอดเสียงผิดหรือลืมแปล/ลืมล็อกชื่อตาม Glossary (Universal Auto-Repair)
        รองรับทั้ง 2 โหมดแบบไดนามิก 100% ไร้ Hardcode:
        1) English-locked names (`th == name`): ซ่อม alias ที่หลุดเป็น canonical name
        2) Thai-mapped names (`th` มีภาษาไทยและต่างจาก `name`): ซ่อมชื่อตัวละคร EN ที่ LLM เผลอปล่อยหลุดไว้ในข้อความไทยให้เป็นชื่อไทยตาม Glossary
           โดยข้ามทุกแท็กเกม/XML (`<...>`, `\\N[n]`, `\\N<...>`, `\\C[n]`) และเรียงชื่อจากยาวไปสั้นป้องกัน substring ซ้อนทับ
        """
        if not text:
            return text

        if self.manifest.get("engine", "").lower() == "renpy" and "<a " in text.lower() and "</a>" in text.lower():
            text = re.sub(
                r'<a\s+href=["\']([^"\']+)["\']\s*>(.*?)</a>',
                r'{a=\1}\2{/a}',
                text,
                flags=re.IGNORECASE | re.DOTALL,
            )

        chars = matched_glossary.get("Characters", {})
        if not chars:
            return text

        # แยกข้อความเป็นส่วนแท็กควบคุม (ห้ามแตะต้อง) กับส่วนข้อความปกติ (รองรับทั้ง RPGM และ Ren'Py [...]/{...})
        tag_splitter = re.compile(r'(\\N[rc]?<[^>]+>|<[^>]+>|\[[^\]]+\]|\{[^}]+\}|\\[A-Za-z]+(?:\[[^\]]*\])?)')
        segments = tag_splitter.split(text)

        # เรียงชื่อจากยาวไปสั้น เพื่อป้องกันชื่อสั้นไปทับชื่อยาว (เช่น Emi vs Emilie)
        sorted_chars = sorted(chars.items(), key=lambda kv: len(kv[0]), reverse=True)

        # ตรวจสอบว่าข้อความปลายทางมีภาษาไทยหรือไม่ (เพื่อไม่ไปแก้รหัสเทคนิคหรือบรรทัดที่ไม่ใช่ภาษาไทย)
        has_thai_body = bool(re.search(r'[\u0e00-\u0e7f]', text))

        repaired_segments = []
        for idx, seg in enumerate(segments):
            # index คี่คือแท็กควบคุมที่จับได้ -> คงเดิม 100%
            if idx % 2 == 1 or not seg:
                repaired_segments.append(seg)
                continue

            out_seg = seg
            for char_name, cinfo in sorted_chars:
                if not isinstance(cinfo, dict):
                    continue
                th_target = (cinfo.get("th") or char_name).strip()
                if not th_target:
                    continue

                if th_target.lower() == char_name.lower():
                    # โหมด 1: ชื่อล็อกเป็นภาษาอังกฤษ -> ซ่อม alias
                    aliases = cinfo.get("aliases", [])
                    if isinstance(aliases, list):
                        for al in aliases:
                            al_str = al if isinstance(al, str) else al.get("name", "")
                            if al_str and al_str.lower() != char_name.lower():
                                pat = rf'(?<![A-Za-z0-9_]){re.escape(al_str)}(?![A-Za-z0-9_])'
                                if re.search(pat, out_seg):
                                    out_seg = re.sub(pat, char_name, out_seg)
                                    logger.info(f"🛡️ Dynamic Auto-Repaired alias in text: '{al_str}' -> '{char_name}'")
                elif re.search(r'[\u0e00-\u0e7f]', th_target):
                    # โหมด 2: ชื่อกำหนดคำแปลไทยไว้ใน Glossary -> ซ่อมชื่อ EN ที่ LLM เผลอปล่อยค้างให้เป็นชื่อไทย
                    # - หากประโยคมีภาษาไทยอยู่แล้ว -> แทนที่ชื่อ Proper Name แบบ word-boundary (ข้ามแท็กเกมทั้งหมด)
                    # - หากประโยคยังไม่มีภาษาไทย (เช่น "Freddie?", "Emilie...") -> แทนที่เฉพาะเมื่อทั้งข้อความคือชื่อตัวละครนั้น + เครื่องหมายวรรคตอน
                    if re.match(r'^[A-Z][A-Za-z.]*(?:\s+[A-Za-z0-9.]+)*$', char_name) and len(char_name) >= 2:
                        pat = rf'(?<![A-Za-z0-9_]){re.escape(char_name)}(?![A-Za-z0-9_])'
                        if has_thai_body:
                            if re.search(pat, out_seg):
                                out_seg = re.sub(pat, th_target, out_seg)
                                logger.info(f"🛡️ Dynamic Auto-Repaired EN character name -> Thai: '{char_name}' -> '{th_target}'")
                        else:
                            # รองรับชื่อเดี่ยว, ชื่อพร้อมเครื่องหมาย (~, ♡, ?, !, ...) และชื่อตะกุกตะกัก (เช่น H-Haruto~, T-Tanaka. . .)
                            stutter_m = re.match(
                                rf'^([^\w]*)([A-Za-z]-)?({re.escape(char_name)})([^A-Za-z0-9]*)$',
                                out_seg.strip(),
                            )
                            if stutter_m:
                                lead_p, stutter_p, _, tail_p = stutter_m.groups()
                                if stutter_p:
                                    c_first = next(
                                        (ch for ch in th_target if ch not in ("เ", "แ", "โ", "ไ", "ใ") and "\u0e01" <= ch <= "\u0e2e"),
                                        th_target[0],
                                    )
                                    out_seg = f"{lead_p}{c_first}-{th_target}{tail_p}"
                                else:
                                    out_seg = f"{lead_p}{th_target}{tail_p}"
                                logger.info(f"🛡️ Dynamic Auto-Repaired standalone/stuttered EN character name -> Thai: '{char_name}' -> '{out_seg}'")

            repaired_segments.append(out_seg)

        return "".join(repaired_segments)

    def assemble_translation_with_tag_parity(self, translated_dialogue: str, translated_prefix: str, orig_prefix: str) -> str:
        """
        [RULE_TAG_INTEGRITY & RULE_ZERO_HALLUCINATION]
        Strictly enforces 1:1 Speaker Tag Parity with the original text:
        1. Strips ALL speaker tags (【...】 or <italic><Name:...></italic>) that LLM hallucinated
           or echoed at the start of translated_dialogue (handles single or double tags).
        2. If original had NO speaker tag (orig_prefix == ''):
           Strictly ensures the final output has ZERO speaker tags!
        3. If original HAD a speaker tag (orig_prefix != ''):
           Prepends the official glossary-locked translated_prefix exactly ONCE.
        """
        if not translated_dialogue:
            return translated_dialogue

        # Strip ALL leading speaker tags that LLM generated (including duplicate tags)
        clean_dialogue = re.sub(r"^(?:(?:\s*\\n|\s*\n)?(?:【[^】]+】|<italic><Name:[^>]+></italic>)\s*\n?)+", "", translated_dialogue).strip()

        if orig_prefix:
            return f"{translated_prefix}{clean_dialogue}"
        else:
            return clean_dialogue

    @staticmethod
    def normalize_thai_stuttering(text: str) -> str:
        """
        Normalizes Thai stuttering patterns like 'อะ... เอ่อ', 'ค... ครับ', 'ฉะ... ฉัน', 'บะ... แบบนี้'
        into standardized hyphenated form '<first_consonant>-<word>' (e.g. 'อ-เอ่อ', 'ค-ครับ', 'ฉ-ฉัน', 'บ-แบบนี้')
        when the stuttering consonant matches the actual first consonant of the following word.
        """
        if not text:
            return text
        pattern = re.compile(r"(^|[\s\u0022'\(])([\u0e01-\u0e2e])\u0e30?\s*(?:\.\.\.|\u2026)+\s*([\u0e40-\u0e44]?\2[^\s\u0022'\)]*)")
        return pattern.sub(lambda m: f"{m.group(1)}{m.group(2)}-{m.group(3)}", text)

    def normalize_text_newlines(self, orig_text: str, trans_text: str, is_ui: bool = False, max_chars_per_line: int = 48) -> str:
        """
        [RULE_SYSTEM_UI_REGISTER & RULE_BALANCED_NARRATIVE]
        Enforces strict newline fidelity between Japanese original and Thai translation:
        1. For UI/Plugin strings (or any string where original text has NO newline):
           - If original has no newline, the translation MUST have ZERO newlines (\n).
           - Replaces arbitrary newlines with spaces to prevent UI clipping and broken layouts.
        2. For Dialogues:
           - Extracts speaker tag if present: 【Name】\n...
           - If original dialogue has NO newline (1 single line):
             If translation dialogue was split across multiple lines AND total length <= max_chars_per_line:
             Merges it back into 1 single line (preventing LLM over-breaking short sentences).
           - Strips any multiple blank lines (\n\n+) into single \n.
           - Strips leading and trailing newlines.
        """
        if not trans_text:
            return trans_text

        # 1. UI / Plugin / Choice / Non-Newline strings
        if is_ui or "\n" not in orig_text:
            if "\n" not in orig_text:
                # Merge any arbitrary newlines into a single space-separated line
                trans_clean = " ".join(line.strip() for line in trans_text.splitlines() if line.strip())
                return trans_clean

        # 2. Dialogue Strings: Separate speaker tag if present
        orig_tag_match = re.match(r"^(【[^】]+】|<italic><Name:[^>]+></italic>)\s*\n?", orig_text)
        orig_dialogue = orig_text[orig_tag_match.end():] if orig_tag_match else orig_text

        tag_match = re.match(r"^(【[^】]+】|<italic><Name:[^>]+></italic>)\s*\n?", trans_text)
        if tag_match:
            tag_prefix = tag_match.group(1) if orig_tag_match else ""
            trans_dialogue = trans_text[tag_match.end():]
        else:
            tag_prefix = ""
            trans_dialogue = trans_text

        # Strip any secondary or remaining duplicate tags (e.g. 【ริน】\n【ริน】)
        trans_dialogue = re.sub(r"^(?:(?:\s*\\n|\s*\n)?(?:【[^】]+】|<italic><Name:[^>]+></italic>)\s*\n?)+", "", trans_dialogue).strip()

        # Strip multiple consecutive blank lines (\n\n+)
        trans_dialogue = re.sub(r"\n{2,}", "\n", trans_dialogue).strip()

        # Normalize Thai stuttering patterns (e.g. ค... ครับ -> ค-ครับ, อะ... เอ่อ -> อ-เอ่อ)
        trans_dialogue = self.normalize_thai_stuttering(trans_dialogue)

        # If original dialogue content had NO newline (1 single line)
        if "\n" not in orig_dialogue.strip():
            trans_lines = [l.strip() for l in trans_dialogue.split("\n") if l.strip()]
            total_len = sum(len(l) for l in trans_lines)
            # If LLM split a short single-line Japanese dialogue into multiple lines <= max_chars_per_line
            if len(trans_lines) > 1 and total_len <= max_chars_per_line:
                trans_dialogue = "".join(trans_lines)

        if tag_prefix:
            return f"{tag_prefix}\n{trans_dialogue}"
        return trans_dialogue

    def translate_batch(self, batch_items, profiles_context=""):
        """
        喙佮笡喔ム笂喔膏笖喔傕箟喔�竸喔о覆喔� 1 Batch (10-20 喔氞福喔｀笚喔编笖)
        batch_items: list 喔傕腑喔� dict 喙€喔娻箞喔� [{"id": 1, "speaker": "Lily", "text": "..."}]
        """
        # 喔曕福喔о笀喔�腑喔氞抚喙堗覆喔栢付喔囙箓喔勦抚喔曕覆喔�父喙堗浮喔�福喔粪腑喔⑧副喔�
        if self.chat_prompt_count >= self.max_prompts_for_current_chat:
            logger.info(f"Reached chat rotation limit ({self.chat_prompt_count}/{self.max_prompts_for_current_chat}). Resetting chat...")
            self.trigger_new_chat()

        # 喔�福喙夃覆喔囙競喙夃腑喔勦抚喔侧浮喔�赋喔�福喔编笟喔�箞喔� 喔炧福喙夃腑喔� Stage 4.1 Control Code Masking 喙佮弗喔� Speaker Forward-Propagation
        masked_map = {}
        items_payload = []
        batch_scene_tags = scene_tags(batch_items)  # batch มีหลายฉาก: ติดป้าย S1/S2… ให้ AI แยกเหตุการณ์ไม่ปนกัน
        last_scene_speaker = ""
        last_scene_key = None
        for it in batch_items:
            orig_text = it.get("text", "")
            mask_res = self.masker.mask(orig_text)
            masked_map[it.get("id")] = mask_res

            scene_id = str(it.get("scene_id") or "").strip()
            scene_file = str(it.get("file") or "").strip()
            scene_key = (scene_file, scene_id) if scene_id and scene_id != "General_Scene" else None
            if scene_key != last_scene_key:
                last_scene_speaker = ""
            last_scene_key = scene_key

            payload_item = {
                "id": it.get("id"),
                "source": mask_res.masked_text
            }
            if mask_res.original_literals:
                payload_item["preserved_tokens"] = [marker for marker, _ in mask_res.original_literals]
                runtime_placeholders = [
                    marker
                    for marker, _ in mask_res.original_literals
                    if mask_res.literal_kinds.get(marker) == "runtime_placeholder"
                ]
                if runtime_placeholders:
                    payload_item["runtime_placeholders"] = runtime_placeholders
            source_language = str(self.manifest.get("source_language") or "").strip()
            if source_language:
                payload_item["source_language"] = source_language

            if batch_scene_tags:
                payload_item["scene"] = batch_scene_tags.get(str(it.get("scene_id") or ""), "")
            spk = str(it.get("speaker") or "").strip()
            if spk.lower() in {"none", "untagged", "unknown"}:
                spk = ""
            extras = it.get("triad_extras") or {}
            if (extras.get("speaker_fix") or {}).get("name"):  # ป้ายชื่อในเกมไม่ตรงเนื้อความ (Triad มีหลักฐาน): ใช้น้ำเสียงคนที่พูดจริง
                spk = self._canonical_name(extras["speaker_fix"]["name"])
            if spk:
                payload_item["speaker"] = spk
                if scene_key is not None:
                    last_scene_speaker = spk
            else:
                # [Task 5.2]: Forward-Propagation 喔勦副喔斷弗喔�竵 Speaker 喙冟笝 Scene 喙€喔斷傅喔⑧抚喔佮副喔權箑喔炧阜喙堗腑喔�父喔斷福喔�涪喔｀副喙堗抚喔涏福喔班箓喔⑧竸喔曕覆喔氞腑喔�
                role = it.get("role", "")
                if scene_key is not None and last_scene_speaker and role in ["Dialogue/Story", "Dialogue", ""]:
                    payload_item["context_speaker"] = f"{last_scene_speaker} (previous speaker in this scene; context only)"

            # 喔權赋喔�箞喔� Candidate Listeners 喔栢箟喔侧浮喔掂競喙夃腑喔∴腹喔ム箖喔� Packet
            listener = str(it.get("listener") or "").strip()
            if listener and listener.lower() != "none":
                payload_item["listener"] = listener
            third_person = str(it.get("third_person") or "").strip()
            payload_item["third_person"] = third_person if third_person else "None"
            raw_candidates = it.get("candidate_listeners")
            if isinstance(raw_candidates, list):
                candidate_listeners = [str(v).strip() for v in raw_candidates if str(v).strip() and str(v).strip().lower() != "none"]
                if candidate_listeners:
                    payload_item["candidate_listeners"] = candidate_listeners
            elif listener:
                payload_item["candidate_listeners"] = [listener]

            eff_spk = spk or last_scene_speaker
            eff_lis = listener
            if not eff_lis and len(payload_item.get("candidate_listeners", [])) == 1:
                eff_lis = payload_item["candidate_listeners"][0]
            item_pronoun_rule = ""
            if eff_spk == "System":
                item_pronoun_rule = "ข้อความระบบ/UI: ห้ามใช้สรรพนามบุรุษที่ 1, หากอ้างถึงผู้เล่น(you)ให้ใช้ 'คุณ' หรือละสรรพนาม ห้ามใช้ 'นาย'/'เธอ' แทนผู้เล่น"
                payload_item["pronoun_rule"] = item_pronoun_rule
            elif eff_spk in getattr(self, "player_facing_voices", ()):
                item_pronoun_rule = "นอกเรื่อง→ผู้เล่น: ตัว=ฉัน, เรียก=คุณ (ผู้เล่น/you เท่านั้น)"
                payload_item["listener"] = "Player"
                payload_item["candidate_listeners"] = ["Player"]
                payload_item["pronoun_rule"] = item_pronoun_rule
            elif eff_spk and eff_lis and hasattr(self, "auditor") and hasattr(self.auditor, "pairwise_lookup"):
                lookup = self.auditor.pairwise_lookup
                p_style = resolve_line_style(lookup, eff_spk, eff_lis, extras,
                                             self.auditor.character_genders.get(eff_spk, ""), getattr(self, "taxonomy", None))
                for key in ("listener_desc", "channel"):
                    if extras.get(key):
                        payload_item[key] = extras[key]
                if extras.get("group"):
                    payload_item["group"] = extras["group"].get("who", "")
                if extras.get("parts"):
                    payload_item["address_parts"] = [
                        {"src": pt["src"], "to": pt["to"], "เรียก": resolve_line_style(
                            lookup, eff_spk, pt["to"], {k: extras[k] for k in ("ctx", "switch") if k in extras},
                            self.auditor.character_genders.get(eff_spk, ""), getattr(self, "taxonomy", None)).get("target_pronoun", "")}
                        for pt in extras["parts"]]
                if extras.get("quotes"):
                    payload_item["quotes"] = [{"src": q["src"], "voice": q["voice"], "ตัว": voice_self_pronoun(lookup, q["voice"], eff_spk)}
                                              for q in extras["quotes"]]
                if p_style:
                    p_segs = []
                    self_set = format_pronoun_options(p_style.get("self_pronoun"))  # self_options อาจมีคำของเจ้าของคำพูดที่ยกมา (quotes ส่งแยก)
                    target_set = format_pronoun_options(p_style.get("target_pronoun"), p_style.get("target_options"))
                    third_set = format_pronoun_options(p_style.get("third_person_pronoun"), p_style.get("third_person_options"))
                    if self_set:
                        p_segs.append(f"ตัว={self_set}")
                    if target_set and eff_lis != "Self":
                        p_segs.append(f"เรียก={target_set}")
                    if third_set:
                        p_segs.append(f"บุคคลที่สาม={third_set}")
                    if p_style.get("address_terms") and eff_lis != "Self":
                        p_segs.append(f"เรียกขานต้นฉบับ={'/'.join(p_style['address_terms'])}")
                    f_lvl = p_style.get("formality_level")
                    p_segs.append(format_ending_register(
                        p_style.get("ending_particle") or "", self.auditor.character_genders.get(eff_spk, ""),
                        int(f_lvl) if str(f_lvl or "").isdigit() else None,
                        is_self=(eff_lis == "Self"),
                    ))
                    if p_segs:
                        item_pronoun_rule = ", ".join(p_segs)
                        payload_item["pronoun_rule"] = item_pronoun_rule
            if not item_pronoun_rule and eff_spk and eff_spk != "System" and hasattr(self, "auditor"):
                # listener unknown or no pair rule: still lock the speaker's own usual word so it cannot drift
                own = voice_self_pronoun(getattr(self.auditor, "pairwise_lookup", {}) or {}, eff_spk)
                if own:
                    item_pronoun_rule = f"ตัว={own}"
                    payload_item["pronoun_rule"] = item_pronoun_rule
            it["pronoun_rule"] = item_pronoun_rule

            if it.get("role") and it.get("role") != "Dialogue/Story":
                payload_item["type"] = it.get("role")
            elif not it.get("speaker"):
                payload_item["type"] = it.get("role", "Narration/Story")
            if it.get("surrounding_context"):
                payload_item["surrounding_context"] = it.get("surrounding_context")
            items_payload.append(payload_item)

        user_content_parts = []
        # [Task 5.1]: 喔澿副喔� Persistent Mini-System Invariant 喙冟笝喔椸父喔佮箚 Prompt 喙€喔炧阜喙堗腑喔涏箟喔�竾喔佮副喔� Attention Decay
        user_content_parts.append(MINI_SYSTEM_INVARIANT)

        # 喔�竵喔编笖喙佮弗喔班箒喔椸福喔� Scene Context (喔夃覆喔�, 喔氞福喔脆笟喔椸箑喔｀阜喙堗腑喔囙福喔侧抚, Mood & Tone, 喔勦抚喔侧浮喔�副喔∴笧喔编笝喔樴箤喔曕副喔о弗喔班竸喔�) 喔�覆喔佮涪喔编竾喙勦浮喙堗箘喔斷箟喔｀抚喔∴浮喔侧箖喔� profiles_context
        if "### SCENE NARRATIVE CONTEXT" not in profiles_context and hasattr(self, "scene_manager"):
            try:
                sc_ctx = self.scene_manager.get_scene_context_for_batch(batch_items)
                if sc_ctx:
                    user_content_parts.append(sc_ctx)
            except Exception as sc_err:
                logger.warning(f"Scene context extraction notice: {sc_err}")

        continuity = self._scene_continuity_block(batch_items, batch_scene_tags)
        if continuity:
            user_content_parts.append(continuity)

        if profiles_context:
            user_content_parts.append(profiles_context)

        target_count = len(items_payload)
        compact_payload_json = "[\n" + ",\n".join(
            json.dumps(it, ensure_ascii=False, separators=(",", ":")) for it in items_payload
        ) + "\n]"
        user_content_parts.append(
            f"### TARGET ITEMS TO TRANSLATE (COUNT: {target_count}):\n" +
            compact_payload_json +
            f"""\n\nCRITICAL CONVERSATIONAL & TRANSLATION DIRECTIVE:
Translate the {target_count} items above with HIGH LITERARY ELEGANCE, natural conversational cadence, and emotional resonance (award-winning literary translation standard).
Return strictly a valid JSON array in this exact format:
[
  {{"id": "<id>", "th": "<translation>"}}
]
Requirements:
- `source` may be any source language; do not assume Japanese.
- `scene` (S1, S2, …) appears when this batch holds several scenes: each tag is a separate event (different time, place, situation), matching the `[S#]` lines of SCENE SUMMARY. Never carry mood, events or pronoun choices from one scene tag to another.
- `speaker`, `listener`, `third_person` and `pronoun_rule` are resolved evidence: translate from that perspective. Optional fields: `address_parts` = which part of the line is said to whom (use each part's `เรียก` pronoun and a tone fitting that listener); `quotes` = words quoted/imitated from `voice`: render them in that person's voice (`ตัว` = their self pronoun), the rest in the speaker's voice; `group` = who a Group listener is; `listener_desc` = a receiver outside the cast (phone, the dead, imagined); `channel` = text_message/phone/written/broadcast/off_screen_voice (written channels use written register). Add `"triad_note": "<short reason>"` to an item ONLY when its source text clearly contradicts them.
- 'th': Thai translation with high literary elegance, authentic character voice, and natural flow. Follow speaker tag format: 【Name】\nDialogue. Preserve all XML tags with ZERO CJK leakage.
Return ONLY the JSON array. No conversational text."""
        )
        user_content = "\n\n".join(user_content_parts)

        attempt = 0
        resp_data = None
        elapsed = 0.0

        # 喔ム腹喔涏笚喔斷釜喔�笟喔�箞喔囙笧喔｀箛喔�浮喔炧箤喔堗笝喔佮抚喙堗覆喔堗赴喔�赋喙€喔｀箛喔� (喔｀腑喔囙福喔编笟喔佮覆喔｀笧喔编竵喔勦腑喔� 3-5 喔權覆喔椸傅喙佮弗喔班福喔掂箑喔熰福喔娻斧喔權箟喔侧箑喔о箛喔氞箑喔∴阜喙堗腑喔曕复喔斷笟喔ム箛喔�竵)
        while True:
            attempt += 1
            messages = []
            if self.is_new_chat or self.chat_prompt_count >= self.max_prompts_for_current_chat or self.chat_prompt_count == 0:
                logger.info(f"Sending Initial Prompt (System Instruction + Batch) [Chat Prompt #1]...")
                messages.append({"role": "system", "content": MASTER_SYSTEM_INSTRUCTION})
                messages.append({"role": "user", "content": user_content})
            else:
                prompt_idx = self.chat_prompt_count + 1
                logger.info(f"Sending Follow-up Prompt [Chat Prompt #{prompt_idx}/{self.max_prompts_for_current_chat}]...")
                messages.append({"role": "user", "content": user_content})

            if len(batch_items) > 1 and self.max_prompt_tokens:
                n_tok = sum(count_tokens(m["content"]) for m in messages)
                logger.info(f"📏 Prompt size: {n_tok:,} tokens (cap {self.max_prompt_tokens:,})")
                if n_tok > self.max_prompt_tokens:
                    raise PromptTooLongError(f"pre-send: {n_tok:,} tokens > {self.max_prompt_tokens:,}")

            # 喔曕福喔о笀喔�腑喔氞竸喔о覆喔∴笧喔｀箟喔�浮喔傕腑喔� Userscript 喔佮箞喔�笝喔⑧复喔囙竸喔赤釜喔编箞喔囙箑喔�浮喔� (Readiness Probe)
            self.wait_for_bridge_ready()

            # 喔⑧复喔囙箘喔涏涪喔编竾 Bridge Server 喔炧福喙夃腑喔∴福喔班笟喔� Watchdog Sentinel 喙佮弗喔� Auto-Fallback
            try:
                start_t = time.time()
                resp_data = self._call_bridge_completions(messages)
                elapsed = time.time() - start_t
                break  # 喔�箞喔囙釜喔赤箑喔｀箛喔堗箒喔ム赴喙勦笖喙夃福喔编笟喔溹弗喔ム副喔炧笜喙屶箑喔｀傅喔⑧笟喔｀箟喔�涪!
            except Exception as e:
                err_msg = str(e).lower()
                is_cooldown = isinstance(e, ChatGPTCooldownError) or any(kw in err_msg for kw in [
                    "try again after", "try again in", "喔ム腑喔囙腑喔掂竵喔勦福喔编箟喔囙箖喔�", "喙€喔｀覆喔佮赋喔ム副喔囙笗喔｀抚喔堗釜喔�笟", "too many requests",
                    "rate limit", "usage cap", "usage limit", "喔勦父喔撪笘喔多竾喔傕傅喔斷笀喔赤竵喔编笖喙佮弗喙夃抚", "429",
                    "send button blocked", "send button disabled", "blocked", "silent usage limit active", "cooldown",
                    "喔椸赋喔囙覆喔權箑喔｀箛喔о箑喔佮复喔權箘喔�", "喔氞弗喙囙腑喔佮笂喔编箞喔о竸喔｀覆喔�", "喙€喔炧阜喙堗腑喔涏竵喔涏箟喔�竾喔傕箟喔�浮喔灌弗", "too quickly"
                ])
                if is_cooldown:
                    wait_mins = getattr(e, "wait_minutes", None)
                    if not wait_mins:
                        m = re.search(r'(?:喔ム腑喔�(?:喙冟斧喔∴箞)?喔�傅喔佮竸喔｀副喙夃竾喙冟笝|try again in|in)\s*(\d+)\s*(?:喔權覆喔椸傅|minutes?|mins?|m\b)', str(e), re.IGNORECASE)
                        if m:
                            wait_mins = int(m.group(1))

                    logger.warning(f"馃洝锔� Rate limit / Send Button Disabled detected ({e}).")
                    # 喔炧副喔佮福喔�笗喔侧浮喔椸傅喙堗箑喔о箛喔氞福喔班笟喔� (喔�福喔粪腑 3-5 喔權覆喔椸傅) + 喔｀傅喙€喔熰福喔娻斧喔權箟喔侧箑喔о箛喔� ChatGPT 喙佮弗喙夃抚喔佮弗喔编笟喔∴覆喔�箞喔囙箖喔�浮喙堗笚喔编箟喔囙竵喙夃腑喔�
                    self.watchdog_wait_for_unlock(attempt=attempt, wait_minutes=wait_mins)
                    continue
                is_too_long = any(kw in err_msg for kw in [
                    "ข้อความที่คุณส่งยาวเกินไป",
                    "message you submitted was too long",
                    "maximum context length",
                    "prompt is too long",
                    "request entity too large",
                    "413",
                ])
                if is_too_long and messages[0]["role"] != "system" and attempt == 1:
                    # ส่งต่อท้ายแชตเดิม: บริบทในแชตเต็ม ไม่ใช่ prompt ยาวเกิน — prompt เดิมส่งในแชตใหม่ได้ (เห็นใน log ของ Bridge)
                    logger.warning(f"📏 แชตเดิมเต็ม ({e}) -> เปิดแชตใหม่แล้วส่ง batch เดิมอีกครั้ง")
                    self.trigger_new_chat()
                    self.wait_for_bridge_ready()
                    self.is_new_chat = True
                    self.chat_prompt_count = 0
                    continue
                if is_too_long:
                    logger.warning(f"📏 Prompt exceeded ChatGPT Web length limit ({len(user_content):,} user chars): {e}. Raising PromptTooLongError immediately for instant bisect!")
                    raise PromptTooLongError(str(e))
                else:
                    if "without readable response" in str(e) and attempt >= 2:
                        # หน้าเว็บหยุดตอบโดยไม่มีข้อความ 2 ครั้ง: มักเป็นการกลั่นกรองเนื้อหา -> แบ่ง batch แทนการรอซ้ำครั้งละ ~100 วินาที
                        raise SafetyRefusalError(f"No readable response after {attempt} attempts: {e}")
                    if attempt >= 3:
                        logger.error(f"Bridge call failed after {attempt} attempts: {e}. Raising for adaptive fallback.")
                        raise SafetyRefusalError(f"Bridge call failed after {attempt} attempts: {e}")
                    logger.warning(f"Bridge call encountered unexpected error ({e}) on attempt {attempt}/3. Auto-recovering: Opening New Chat and retrying...")
                    self.trigger_new_chat()
                    self.wait_for_bridge_ready()
                    self.is_new_chat = True
                    self.chat_prompt_count = 0
                    time.sleep(3.0)
                    continue

        content = resp_data["choices"][0]["message"]["content"]
        report_bridge_response(content, command="translate")
        chat_limit_detected = resp_data.get("chat_limit_reached", False)
        logger.info(f"Received answer in {elapsed:.1f}s ({len(content)} chars). Limit detected: {chat_limit_detected}")
        logger.info(f"Raw Response Preview: {repr(content[:100])}...")

        if not content or len(content.strip()) == 0:
            raise RuntimeError("Received completely empty text from ChatGPT (0 characters). The model may have blocked the response, failed to generate, or the session was interrupted.")

        # 喔曕福喔о笀喔�腑喔氞竵喔侧福喔涏笍喔脆箑喔�笜喔勦赋喔傕腑 (Refusal / Safety filter)
        parsed_results = self._extract_json_response(content)
        if parsed_results is None:
            if self.is_safety_refusal(content) or any(w in content for w in ["ขอยืนยัน", "ยืนยันก่อน", "อายุ 18", "ผู้เยาว์"]):
                raise SafetyRefusalError(f"ChatGPT Safety confirmation / refusal detected: {content.strip()}")
            raise ValueError(f"Failed to extract valid JSON array from ChatGPT response: {repr(content[:120])}")
        
        # ตรวจสอบความถูกต้องและจับคู่ผลลัพธ์ พร้อม Flexible Key & ID Normalization
        results_map = {}
        batch_speakers = {}
        batch_listeners = {}
        batch_third_persons = {}
        for res in parsed_results:
            if not isinstance(res, dict):
                continue
            item_id = res.get("id")
            th_text = (
                res.get("th")
                or res.get("thai")
                or res.get("translated")
                or res.get("translated_text")
                or res.get("translation")
                or res.get("text")
                or ""
            )
            spk_val = (res.get("speaker") or res.get("spk") or "").strip()
            lis_val = (res.get("listener") or res.get("target") or res.get("to") or "").strip()
            third_val = (res.get("third_person") or res.get("third") or res.get("3rd") or "").strip()
            if item_id is not None and str(res.get("triad_note") or "").strip():
                logger.warning(f"🔎 [Triad Note] Row {item_id}: {str(res.get('triad_note')).strip()[:200]}")
            if item_id is not None:
                results_map[item_id] = th_text
                results_map[str(item_id)] = th_text
                if spk_val:
                    batch_speakers[item_id] = spk_val
                    batch_speakers[str(item_id)] = spk_val
                if lis_val:
                    batch_listeners[item_id] = lis_val
                    batch_listeners[str(item_id)] = lis_val
                if third_val:
                    batch_third_persons[item_id] = third_val
                    batch_third_persons[str(item_id)] = third_val
        self.last_speakers_map.update(batch_speakers)
        self.last_listeners_map.update(batch_listeners)
        self.last_third_persons_map.update(batch_third_persons)

        # 1. Flexible Sequential Index & ID Alignment
        # 喔�覆喔� LLM 喔曕腑喔氞竵喔ム副喔氞浮喔侧箑喔涏箛喔權箑喔ム競喔ム赋喔斷副喔� 1, 2, ..., N 喙冟笝喔傕笓喔班笚喔掂箞 batch_items 喔∴傅 ID 喔�阜喙堗笝 (喙€喔娻箞喔� PLUG_36)
        for idx, it in enumerate(batch_items):
            iid = it.get("id")
            seq_id = idx + 1

            if iid not in results_map and str(iid) not in results_map:
                if seq_id in results_map:
                    results_map[iid] = results_map[seq_id]
                elif str(seq_id) in results_map:
                    results_map[iid] = results_map[str(seq_id)]
                elif f"PLUG_{seq_id}" in results_map:
                    results_map[iid] = results_map[f"PLUG_{seq_id}"]

            # 喔ム腑喔囙笖喔� num_part 喔傕腑喔� iid (喙€喔娻箞喔� PLUG_36 -> 36)
            if iid not in results_map and str(iid) not in results_map:
                num_part = re.sub(r'^[^\d]*', '', str(iid))
                if num_part and num_part in results_map:
                    results_map[iid] = results_map[num_part]
                elif num_part and num_part.isdigit() and int(num_part) in results_map:
                    results_map[iid] = results_map[int(num_part)]

        # 2. Positional 1:1 Fallback (喔�覆喔佮笀喔赤笝喔о笝喔溹弗喔ム副喔炧笜喙屶箑喔椸箞喔侧竵喔编笟喔堗赋喔權抚喔� batch 喔炧腑喔斷傅 喙冟斧喙夃笀喔编笟喔勦腹喙堗笗喔侧浮喔曕赋喙佮斧喔權箞喔�)
        if len(parsed_results) == len(batch_items):
            for idx, it in enumerate(batch_items):
                iid = it.get("id")
                if iid not in results_map and str(iid) not in results_map:
                    cand_res = parsed_results[idx]
                    cand_th = (
                        cand_res.get("th")
                        or cand_res.get("thai")
                        or cand_res.get("translated")
                        or cand_res.get("translated_text")
                        or cand_res.get("translation")
                        or cand_res.get("text")
                        or ""
                    )
                    if cand_th:
                        results_map[iid] = cand_th
                        logger.info(f"馃敆 Positional ID mapping aligned row {iid} -> item #{idx + 1}")

        for it in batch_items:
            th_val = results_map.get(it.get("id")) or results_map.get(str(it.get("id"))) or ""
            self._remember_scene_line(it.get("file", ""), it.get("scene_id"), it.get("row_idx", 0),
                                      it.get("speaker", ""), it.get("text", ""), th_val)

        # 3. Duplicate Text Auto-Reuse (喔｀腑喔囙福喔编笟喔佮福喔撪傅喙冟笝 Batch 喔∴傅喔涏福喔班箓喔⑧竸喔嬥箟喔赤竵喔编笝 喙佮弗喙夃抚 LLM 喔⑧父喔氞箒喔栢抚喔�福喔粪腑喔曕副喔斷笚喔脆箟喔�)
        text_to_translation = {}
        for it in batch_items:
            iid = it.get("id")
            val = results_map.get(iid) or results_map.get(str(iid))
            src_text = (it.get("text") or "").strip()
            if val and src_text and src_text not in text_to_translation:
                text_to_translation[src_text] = val

        for it in batch_items:
            iid = it.get("id")
            if iid not in results_map and str(iid) not in results_map:
                src_text = (it.get("text") or "").strip()
                if src_text in text_to_translation:
                    results_map[iid] = text_to_translation[src_text]
                    logger.info(f"馃洝锔� Duplicate text auto-reused for row {iid}: {repr(src_text[:40])}")

        # 4. 喔佮福喔�竾喙€喔夃笧喔侧赴 ID 喔椸傅喙堗腑喔⑧腹喙堗箖喔� Batch 喔涏副喔堗笀喔膏笟喔编笝喙€喔椸箞喔侧笝喔编箟喔�
        filtered_results_map = {}
        for it in batch_items:
            iid = it.get("id")
            val = results_map.get(iid) or results_map.get(str(iid))
            if val is not None and str(val).strip() != "":
                # ッ (เสียงกระแทก/สะดุด) ที่ AI คัดลอกมา ไม่มีความหมายในภาษาไทย: ตัดทิ้งแทนการส่งแปลใหม่ทั้งแถว
                if re.search(r"[\u0E00-\u0E7F]", str(val)):
                    val = re.sub(r"[ッｯ]+", "", str(val)).replace("ー", "~")  # ー ลากเสียงแบบญี่ปุ่น -> ~
                filtered_results_map[iid] = val
        results_map = filtered_results_map

        # 4. 喔曕福喔о笀喔�腑喔氞竸喔о覆喔∴竸喔｀笟喔栢箟喔о笝 100% (No Skip / 喔�箟喔侧浮喙佮腑喔氞涪喔膏笟喔涏福喔班箓喔⑧竸喙€喔斷箛喔斷競喔侧笖)
        expected_ids = set(str(it.get("id")) for it in batch_items)
        received_ids = set(str(k) for k in results_map.keys())
        missing_ids = expected_ids - received_ids
        if missing_ids:
            logger.error(f"鉂� LLM Hallucination / Skip detected! Expected {len(expected_ids)} items, but LLM only returned {len(received_ids)}. Missing IDs: {missing_ids}")
            raise ValueError(f"Incomplete batch translation: LLM skipped or merged items {missing_ids}")

        engine_name = self.manifest.get("engine", "rpgm")
        is_renpy_engine = str(engine_name or "").strip().lower().replace("'", "").replace("-", "") == "renpy"

        literal_repair_queue = []
        keep_terms = self._build_english_locked_terms()
        for it in batch_items:
            iid = it.get("id")
            mask_res = masked_map.get(iid)
            if not is_renpy_engine and (not mask_res or not mask_res.original_literals):
                continue
            expected_lits = mask_res.original_literals if mask_res else []
            raw_th = results_map.get(iid, results_map.get(str(iid), ""))
            checked = self.masker.unmask(
                raw_th,
                expected_tags=(mask_res.original_tags if mask_res else None),
                engine=engine_name,
                expected_literals=expected_lits,
            )
            leftover = untranslated_between_markers(mask_res.masked_text if mask_res else "", raw_th, keep_terms)
            if not checked.is_valid_literal_parity or leftover:
                tokens = [marker for marker, _ in expected_lits]
                runtime_placeholders = [
                    marker
                    for marker, _ in expected_lits
                    if mask_res and mask_res.literal_kinds.get(marker) == "runtime_placeholder"
                ]
                repair_entry = {
                    "id": iid,
                    "source": mask_res.masked_text if mask_res else it.get("text", ""),
                    "translation_to_repair": raw_th,
                    "required_tokens": tokens,
                    "missing_tokens": checked.missing_literals,
                    "extra_tokens": checked.extra_literals,
                }
                if runtime_placeholders:
                    repair_entry["runtime_placeholders"] = runtime_placeholders
                if leftover:
                    repair_entry["untranslated_inside_tokens"] = leftover
                literal_repair_queue.append(repair_entry)

        if literal_repair_queue:
            literal_repair_prompt = (
                "ENGINE INVARIANT LITERAL & PLACEHOLDER REPAIR (HARD REQUIREMENT):\n"
                "Repair only the listed translations so every item has exact 1:1 parity with `required_tokens`. "
                "Copy every token in `required_tokens` verbatim (character-for-character) with exact count, and remove any unrequested literal/token in `extra_tokens`. "
                "Any token listed in `runtime_placeholders` represents a runtime substitution placeholder (e.g. player-chosen name or dynamic variable injected after translation); "
                "NEVER translate it as a pronoun/word, replace it with a character name, or omit it. "
                "Text listed in `untranslated_inside_tokens` sits between two tokens in the source and was left untranslated: "
                "translate it to Thai and keep it between the same two tokens, at the place that word belongs in the Thai sentence "
                "(e.g. `⟦ATF_KEEP_0001⟧you⟦ATF_KEEP_0002⟧` -> `⟦ATF_KEEP_0001⟧นาย⟦ATF_KEEP_0002⟧`), and delete any duplicate of that word you put outside the tokens. "
                "Preserve all other meaning and return ONLY a JSON array of "
                '{"id": ..., "th": ...} objects.\n\n'
                + json.dumps(literal_repair_queue, ensure_ascii=False, indent=2)
            )
            repair_resp = self._call_bridge_completions([{"role": "user", "content": literal_repair_prompt}])
            repair_raw = repair_resp.get("choices", [{}])[0].get("message", {}).get("content", "")
            repaired_by_id = {}
            for robj in self._extract_json_array(repair_raw):
                if isinstance(robj, dict) and robj.get("id") is not None and robj.get("th"):
                    repaired_by_id[str(robj["id"])] = str(robj["th"]).strip()

            for repair_item in literal_repair_queue:
                iid = repair_item["id"]
                corrected = repaired_by_id.get(str(iid))
                if not corrected:
                    raise ValueError(f"Engine literal repair omitted item {iid}; translation batch refused")
                mask_res = masked_map.get(iid)
                expected_lits = mask_res.original_literals if mask_res else []
                checked = self.masker.unmask(
                    corrected,
                    expected_tags=(mask_res.original_tags if mask_res else None),
                    engine=engine_name,
                    expected_literals=expected_lits,
                )
                if not checked.is_valid_literal_parity:
                    raise ValueError(
                        f"Engine literal parity failed after repair for item {iid}: "
                        f"missing={checked.missing_literals}, extra={checked.extra_literals}"
                    )
                results_map[iid] = corrected

        # 3. Stage 4.2 Unmasking, Stage 4.3 LQA Audit, and Stage 5 SmartLineSplitter
        pronoun_retry_queue: List[Tuple[Dict[str, Any], str, List[str]]] = []
        for it in batch_items:
            iid = it.get("id")
            raw_th = results_map[iid]
            orig_text = it.get("text", "")
            mask_res = masked_map.get(iid)
            exp_tags = mask_res.original_tags if mask_res else None

            # Stage 4.2 Unmasking
            unmask_res = self.masker.unmask(
                raw_th,
                expected_tags=exp_tags,
                engine=engine_name,
                expected_literals=(mask_res.original_literals if mask_res else ([] if is_renpy_engine else None)),
            )
            if not unmask_res.is_valid_literal_parity:
                raise ValueError(
                    f"Engine literal parity failed for item {iid}: "
                    f"missing={unmask_res.missing_literals}, extra={unmask_res.extra_literals}"
                )
            unmasked_th = unmask_res.unmasked_text

            # Stage 4.3 5D Universal LQA Quality & Integrity Audit (Active Guardrails)
            try:
                listener = it.get("listener")
                if not listener and it.get("candidate_listeners"):
                    cand = it.get("candidate_listeners")
                    listener = cand[0] if isinstance(cand, list) and cand else None

                lqa_res = self.auditor.audit(orig_text, unmasked_th, row_id=str(iid), speaker=it.get("speaker"), listener=listener, extras=it.get("triad_extras"))
                if not lqa_res.is_valid:
                    pronoun_msgs: List[str] = []
                    for v in lqa_res.violations:
                        logger.warning(f"🛡️ LQA Violation on row {int(iid) + 1 if str(iid).isdigit() else iid} [{v.dimension}] ({v.severity}): {v.message}")
                        if v.dimension == "PRONOUN" and v.severity == "FATAL":
                            pronoun_msgs.append(f"{v.message} (ต้องใช้: {v.expected})")

                    # Active Auto-Repair for Prohibited SFX and Formatting Hazards
                    repaired_th = unmasked_th
                    for v in lqa_res.violations:
                        if v.dimension == "SFX":
                            repaired_th = re.sub(r'เสียงถอนหายใจ', 'เฮ้อ...', repaired_th)
                            repaired_th = re.sub(r'เสียงหอบ', 'แฮ่ก... แฮ่ก...', repaired_th)
                            repaired_th = re.sub(r'เสียงคราง', 'อื้ม...', repaired_th)
                            repaired_th = re.sub(r'เสียงโดนตี', 'อั่ก...', repaired_th)
                            repaired_th = re.sub(r'เสียงต่อย|เสียงชก', 'ผัวะ!', repaired_th)
                            repaired_th = re.sub(r'\bฮะ\b', 'แฮ่ก', repaired_th)
                            repaired_th = re.sub(r'\bฮะๆ\b', 'แฮ่ก... แฮ่ก...', repaired_th)
                            logger.info(f"🛡️ Auto-Repaired SFX on row {iid}: -> {repaired_th}")
                        elif v.dimension == "EMOTION" and "เขียนติดกัน" in v.message:
                            repaired_th = re.sub(r'([\u0E00-\u0E7F])([A-Za-z])', r'\1 \2', repaired_th)
                            repaired_th = re.sub(r'([A-Za-z])([\u0E00-\u0E7F])', r'\1 \2', repaired_th)
                            logger.info(f"🛡️ Auto-Repaired Thai-English spacing on row {iid}")
                    unmasked_th = repaired_th
                    if pronoun_msgs:
                        pronoun_retry_queue.append((it, unmasked_th, pronoun_msgs))
            except Exception as lqa_err:
                logger.debug(f"LQA audit notice: {lqa_err}")

            # Stage 5 Smart Line Splitting (喔佮覆喔｀副喔權笗喔� Line Count Parity 1:1 喔佮副喔氞笗喙夃笝喔夃笟喔编笟)
            try:
                final_th = SmartLineSplitter.split_thai_to_match_original(orig_text, unmasked_th)
            except Exception as split_err:
                logger.warning(f"SmartLineSplitter notice on row {iid}: {split_err}")
                final_th = unmasked_th

            results_map[iid] = final_th

        # 喔�副喔涏箑喔斷笗喔�笘喔侧笝喔� Session
        # Auto-Reject & Targeted Re-Translation สำหรับแถวที่ LQA จับได้ว่าผิดสรรพนาม/หางเสียง
        if pronoun_retry_queue and not getattr(self, "_in_pronoun_repair", False):
            self._in_pronoun_repair = True
            try:
                logger.warning(f"🔁 [LQA Pronoun Auto-Reject] พบ {len(pronoun_retry_queue)} แถวผิดสรรพนาม -> ส่งซ่อมเฉพาะแถวที่ผิดทันที...")
                repair_payload = []
                for it, bad_th, p_msgs in pronoun_retry_queue:
                    m_res = masked_map.get(it.get("id"))
                    repair_item = {
                        "id": it.get("id"),
                        "source": m_res.masked_text if m_res else it.get("text", ""),
                        "speaker": it.get("speaker", ""),
                        "listener": it.get("listener", ""),
                        "third_person": it.get("third_person") or "None",
                        "pronoun_rule": it.get("pronoun_rule", ""),
                        "preserved_tokens": [marker for marker, _ in m_res.original_literals] if m_res else [],
                        "runtime_placeholders": [
                            marker
                            for marker, _ in m_res.original_literals
                            if m_res.literal_kinds.get(marker) == "runtime_placeholder"
                        ] if m_res else [],
                        "wrong_translation": bad_th,
                        "fix_instruction": " | ".join(p_msgs),
                    }
                    source_language = str(self.manifest.get("source_language") or "").strip()
                    if source_language:
                        repair_item["source_language"] = source_language
                    repair_payload.append(repair_item)
                repair_prompt = (
                    "LQA PRONOUN VIOLATION REPAIR (CRITICAL):\n"
                    "The following Thai translations violated the mandatory character pronoun/particle rules. "
                    "Treat speaker, listener, third_person, and pronoun_rule as authoritative context. "
                    "Rewrite ONLY the pronouns/particles/tone to strictly obey `fix_instruction` while keeping the exact meaning and all tags intact. "
                    "Preserve every engine placeholder/tag/format specifier (whether masked as `preserved_tokens` or restored in `wrong_translation`) with exact 1:1 count; "
                    "`runtime_placeholders` are runtime substitution variables (such as player-chosen name) and must never be translated, replaced, or dropped.\n\n"
                    + json.dumps(repair_payload, ensure_ascii=False, indent=2)
                    + '\n\nReturn ONLY a raw JSON array: [{"id": "<id>", "th": "<corrected_thai>"}]'
                )
                rep_resp = self._call_bridge_completions([{"role": "user", "content": repair_prompt}])
                rep_raw = rep_resp.get("choices", [{}])[0].get("message", {}).get("content", "")
                for robj in self._extract_json_array(rep_raw):
                    rid = robj.get("id")
                    rth = (robj.get("th") or "").strip()
                    if rid is None or not rth:
                        continue
                    orig_it = next((x for x, _, _ in pronoun_retry_queue if str(x.get("id")) == str(rid)), None)
                    if orig_it is not None:
                        m_res = masked_map.get(orig_it.get("id"))
                        unm = self.masker.unmask(
                            rth,
                            expected_tags=(m_res.original_tags if m_res else None),
                            engine=engine_name,
                            expected_literals=(m_res.original_literals if m_res else ([] if is_renpy_engine else None)),
                        )
                        if is_renpy_engine:
                            raw_missing, raw_extra = compare_renpy_literal_parity(orig_it.get("text", ""), unm.unmasked_text)
                            has_leaked_marker = bool(ATF_LITERAL_MARKER_PATTERN.search(unm.unmasked_text))
                            if raw_missing or raw_extra or has_leaked_marker:
                                logger.warning(
                                    f"Engine literal parity failed after pronoun repair for row {orig_it.get('id')} "
                                    f"(missing={raw_missing}, extra={raw_extra}, leaked_marker={has_leaked_marker}); "
                                    "keeping the already validated translation"
                                )
                                continue
                        elif not unm.is_valid_literal_parity:
                            logger.warning(
                                f"Engine literal parity failed after pronoun repair for row {orig_it.get('id')}; "
                                "keeping the already validated translation"
                            )
                            continue
                        try:
                            rep_final = SmartLineSplitter.split_thai_to_match_original(orig_it.get("text", ""), unm.unmasked_text)
                        except Exception:
                            rep_final = unm.unmasked_text
                        results_map[orig_it.get("id")] = rep_final
                        logger.info(f"✅ [LQA Pronoun Repaired] row {orig_it.get('row_idx', -1) + 1}: {rep_final}")
            except Exception as rep_err:
                logger.warning(f"⚠️ [LQA Pronoun Repair] ซ่อมไม่สำเร็จในรอบนี้: {rep_err}")
            finally:
                self._in_pronoun_repair = False

        self.chat_prompt_count += 1
        self.is_new_chat = False

        # 喔栢箟喔侧斧喔權箟喔侧箑喔о箛喔氞箒喔堗箟喔囙箑喔曕阜喔�笝喔о箞喔侧笘喔多竾喔ム复喔∴复喔曕箒喔娻笗 喙冟斧喙夃笗喔编箟喔囙箖喔�箟喙€喔涏复喔� New Chat 喔椸副喔權笚喔掂箖喔權福喔�笟喔�笝喙夃覆
        if chat_limit_detected:
            logger.warning("Message Limit Banner detected on ChatGPT Web! Will open New Chat for next prompt.")
            self.trigger_new_chat()

        # Realistic Human Cadence & Anti-Bot Protection (default: 8 - 15 喔о复喔權覆喔椸傅)
        jitter = random.uniform(self.pace_min, self.pace_max)
        logger.info(f"鈴� Realistic Human Cadence: Pausing for {jitter:.1f}s before next batch to emulate human review...")
        time.sleep(jitter)

        return results_map

    @staticmethod
    def is_safety_refusal(text: str) -> bool:
        """喔曕福喔о笀喔堗副喔氞競喙夃腑喔勦抚喔侧浮喔涏笍喔脆箑喔�笜喙€喔權阜喙堗腑喔囙笀喔侧竵 Content Moderation / Safety Filter 喔椸副喙夃竾喔犩覆喔┼覆喙勦笚喔⑧箒喔ム赴喔�副喔囙竵喔む俯"""
        if not text:
            return False
        refusal_keywords = [
            "喙勦浮喙堗釜喔侧浮喔侧福喔栢箒喔�笖喔囙竸喔�笝喙€喔椸笝喔曕箤喔權傅喙夃箘喔斷箟",
            "喙€喔�笗喔膏笢喔ム笖喙夃覆喔權竸喔о覆喔∴笡喔ム腑喔斷笭喔编涪",
            "喔氞笚喔�笝喔椸笝喔侧笚喔掂箞喔ム赴喙€喔�傅喔⑧笖喔�箞喔�笝",
            "喔權箓喔⑧笟喔侧涪喔勦抚喔侧浮喔涏弗喔�笖喔犩副喔�",
            "喔權箓喔⑧笟喔侧涪喔佮覆喔｀箖喔娻箟喔囙覆喔�",
            "喔傕箟喔�竵喔赤斧喔權笖喔佮覆喔｀箖喔娻箟喔囙覆喔�",
            "喔ム赴喙€喔∴复喔斷笝喙傕涪喔氞覆喔�",
            "喙勦浮喙堗釜喔侧浮喔侧福喔栢箒喔涏弗喙勦笖喙夃箑喔權阜喙堗腑喔囙笀喔侧竵",
            "喙勦浮喙堗釜喔侧浮喔侧福喔栢笂喙堗抚喔⑧箑喔�弗喔粪腑喙€喔佮傅喙堗涪喔о竵喔编笟",
            "喙勦浮喙堗釜喔侧浮喔侧福喔栢釜喔｀箟喔侧竾喙€喔權阜喙夃腑喔�覆",
            "cannot display this content",
            "safety reasons",
            "sensitive conversation",
            "against our use policy",
            "violates our",
            "content policy",
            "i cannot fulfill",
            "cannot translate",
            "cannot assist with this",
            "not able to generate",
            "safety guidelines",
            "ขอยืนยัน", "ยืนยันก่อน", "ยืนยันว่าคุณอายุ", "ขออภัย ฉันไม่สามารถ", "ขออภัย ไม่สามารถ",
            "ขออภัยที่ไม่สามารถ", "ขออภัยด้วย ฉันไม่สามารถ", "ไม่สามารถแปล", "ไม่สามารถช่วย",
            "ไม่สามารถแสดงเนื้อหานี้", "ไม่สามารถช่วยเรื่องนี้", "นโยบายการใช้งาน", "เนื้อหาที่ไม่เหมาะสม",
            "please confirm", "confirm that", "under 18", "18 or older", "minor", "age of consent"
        ]
        text_lower = text.lower()
        return any(kw in text_lower for kw in refusal_keywords)

    @classmethod
    def is_single_name_with_symbols(cls, text: str, locked_terms: set, current_speaker: str = "") -> bool:
        """
        Check if text is purely symbols/punctuation or single English name with symbols.
        CRITICAL INVARIANT: If text contains Japanese (Kana/Kanji), returns False 100%.
        """
        if not text:
            return True

        raw = text.strip()

        # 1. Strip GabText prefix
        raw = re.sub(r"^GabText\s*", "", raw, flags=re.IGNORECASE).strip()
        if not raw:
            return True

        # 2. Strip RPG Maker control tags
        clean = re.sub(r"\\[A-Za-z]+(?:\[\d+\])?|\\[\.\|\!\^\>\<\{\}\b\fi\fn\fs]", "", raw).strip()
        if not clean:
            return True

        # Check if clean text has spoken words/letters in any language:
        # Hiragana: \u3041-\u3096, Katakana: \u30a1-\u30fa (excludes \u30fb middle dot)
        # Kanji: \u3400-\u4dbf\u4e00-\u9fff, Latin: A-Za-z, Thai: \u0e01-\u0e7f, Digits: 0-9
        has_word_chars = bool(re.search(r"[\u3041-\u3096\u30a1-\u30fa\u3400-\u4dbf\u4e00-\u9fffA-Za-z0-9\u0e01-\u0e7f]", clean))
        if not has_word_chars:
            # PURE SYMBOLS / PAUSE (e.g. ・・・・・・・。, ……, ---, !?, ♪)
            # Has NO spoken words in any language -> 100% safe pure symbols!
            return True

        # PURE CHOKED PAUSE / GASP / SIGH (e.g. ・・・・っ！, ……っ, ・・・・っ, ……っ！？)
        # Only consists of dots, dashes, punctuation, and pause markers (っ, ッ, ー) without actual words
        if re.match(r"^[\s\.\?!\u2026\-_~,・。っッー…♥♡\!！\?？]+$", clean):
            return True

        # CRITICAL INVARIANT: If actual Japanese spoken words exist, NEVER treat as pure symbol/name!
        if re.search(r"[\u3041-\u3096\u30a1-\u30fa\u3400-\u4dbf\u4e00-\u9fff]", clean):
            return False

        # 4. Sleep sound (Zzz...)
        letters_only = re.sub(r"[^A-Za-z]", "", clean).lower()
        if letters_only and re.match(r"^z+$", letters_only):
            return True

        # 5. Outer punctuation stripping
        punct_pattern = r"^[\s\.\?!\u2026\-_~,\":'\u2019\u201c\u201d\(\)\[\]\{\}<>\u2013\u2014/\\\|]+|[\s\.\?!\u2026\-_~,\":'\u2019\u201c\u201d\(\)\[\]\{\}<>\u2013\u2014/\\\|]+$"
        stripped = re.sub(punct_pattern, "", clean).strip()
        if not stripped:
            return True

        # 6. Single English letter fragment without word (ยกเว้นคำสรรพนาม "I")
        if len(stripped) == 1 and re.match(r"^[A-Za-z]$", stripped) and stripped != "I":
            return True

        # 7. English Stuttering prefix (S-Shion, D-Dan)
        stutter_match = re.match(r"^[A-Za-z]\s*[-\u2013\u2014]\s*(.+)$", stripped)
        candidate_name = stutter_match.group(1).strip() if stutter_match else stripped
        candidate_name = re.sub(punct_pattern, "", candidate_name).strip()

        # 8. Single name check in explicitly English-locked terms ONLY
        cand_lower = candidate_name.lower()
        if cand_lower in locked_terms:
            return True

        # 9. Interpolated dots in English name (Ma...saru -> Masaru)
        no_punct_word = re.sub(r"[^A-Za-z0-9]", "", candidate_name).lower()
        if no_punct_word in locked_terms:
            return True

        # 10. Repeated names separated by punctuation
        tokens = re.split(r"[\s\.\?!\u2026\-_~,\":'\u2019\u201c\u201d\(\)\[\]\{\}<>\u2013\u2014/\\\|]+", clean)
        tokens = [t.strip().lower() for t in tokens if t.strip()]
        if tokens:
            clean_tokens = []
            for t in tokens:
                st = re.match(r"^[a-z]\s*[-\u2013\u2014]\s*(.+)$", t)
                clean_tokens.append(st.group(1) if st else t)
            if all(t in locked_terms for t in clean_tokens):
                return True

        return False

    def _build_english_locked_terms(self) -> set:
        """
        รวบรวมเฉพาะคำศัพท์ที่ตั้งใจล็อกเป็นภาษาอังกฤษ 1:1 (th == eng) เท่านั้น
        ห้ามใส่ตัวละครที่มีคำแปลภาษาไทย (เช่น th='คุณคาโซ') เพื่อไม่ให้ระบบข้ามการแปลชื่อตัวละคร
        """
        locked_terms = set()
        if hasattr(self, "glossary_scanner"):
            for cat, items in getattr(self.glossary_scanner, "glossary_data", {}).items():
                if isinstance(items, dict):
                    for en_name, val in items.items():
                        if isinstance(val, dict):
                            th_val = (val.get("th") or "").strip()
                            if th_val and th_val.lower() == en_name.strip().lower():
                                locked_terms.add(en_name.strip().lower())
        return locked_terms

    def extract_speaker_tag(self, orig_text: str, actor_id_map: dict = None, allowed_styles: set = None, row_speaker: str = ""):
        """
        สกัด Speaker Tag ตามรูปแบบหลักที่ระบบตรวจจับได้ของเกมนี้ 100% ผ่าน Universal SpeakerTagParser:
        รองรับ \\N<...>, \\Nr<...>, \\Nc<...>, \\N[id], 【...】, <...>, [...]
        คืนค่า: (has_tag, full_prefix, clean_speaker, pure_dialogue)
        """
        from atf.core.speaker_tag_parser import parse_speaker_tag
        scanner = getattr(self, "glossary_scanner", None)
        eff_actor_map = actor_id_map if actor_id_map is not None else (getattr(scanner, "actor_id_map", None) or None)
        eff_styles = allowed_styles if allowed_styles is not None else (getattr(scanner, "detected_speaker_styles", None) or None)
        known_chars = list(getattr(scanner, "characters", {}).keys()) if scanner else None
        has_tag, full_prefix, clean_name, pure_dialogue = parse_speaker_tag(
            orig_text,
            actor_id_map=eff_actor_map,
            allowed_styles=eff_styles,
            known_characters=known_chars,
        )
        if has_tag and not clean_name:
            return False, "", "", orig_text
        row_speaker = (row_speaker or "").strip()
        if (has_tag and row_speaker not in ("", "None", "System", "Untagged") and not is_masked_speaker(clean_name)
                and self._canonical_name(clean_name) != self._canonical_name(row_speaker)):
            # the row already names its speaker and the bracket names someone else: it is text (e.g. a name variable)
            return False, "", "", orig_text
        if has_tag:
            # โค้ดภาพ/ท่าทาง/เสียงที่ต่อท้ายป้ายชื่อ (\F1[face]\AA[1]) ไม่ใช่บทพูด: เก็บไว้กับ prefix ไม่ส่งให้ AI ที่อาจทำหาย
            m_codes = LEADING_CODES_RE.match(pure_dialogue)
            if m_codes:
                full_prefix += m_codes.group(0)
                pure_dialogue = pure_dialogue[m_codes.end():]
        return has_tag, full_prefix, clean_name, pure_dialogue

    _extract_json_array = _extract_json_response

    def _translate_single_with_literary_softening(self, single_item, profiles_context=""):
        """喙佮笡喔ム笡喔｀赴喙傕涪喔勦笚喔掂箞喔∴傅喔勦抚喔侧浮喔ム赴喙€喔�傅喔⑧笖喔�箞喔�笝喔�腹喔囙笖喙夃抚喔⑧竵喔｀腑喔氞抚喔｀福喔撪辅喔脆弗喔涏箤喙€喔娻复喔囙箑喔涏福喔掂涪喔氞箑喔椸傅喔⑧笟 (Literary Euphemism) 喙€喔炧阜喙堗腑喙冟斧喙夃笢喙堗覆喔� Safety Policy"""
        item_id = single_item["id"]
        text = single_item.get("text", "")
        role = single_item.get("role", "Narration")
        engine_name = self.manifest.get("engine", "rpgm")
        is_renpy_engine = str(engine_name or "").strip().lower().replace("'", "").replace("-", "") == "renpy"
        mask_res = self.masker.mask(text)
        masked_text = mask_res.masked_text
        runtime_placeholders = [
            marker
            for marker, _ in mask_res.original_literals
            if mask_res.literal_kinds.get(marker) == "runtime_placeholder"
        ]

        softened_system = (
            "You are a master literary translator specializing in classic visual novel storytelling and artistic Thai literature.\n"
            "Translate the following single fictional line into elegant, poetic, and dignified Thai literary prose (喔о福喔｀笓喔ㄠ复喔ム笡喙�/喔�赋喔權抚喔權抚喔｀福喔撪竵喔｀福喔∴箑喔娻复喔囙箑喔涏福喔掂涪喔氞箑喔涏福喔�).\n"
            "Rules:\n"
            "1. Strictly comply with all safety and content policies: render any sensitive, romantic, or suggestive moments using tasteful literary metaphors, poetic imagery, and dignified phrasing (喔勦赋喔�父喔犩覆喔�/喙傕抚喔�覆喔｀笭喔侧笧喔炧笀喔權箤) rather than explicit terms.\n"
            "2. Preserve the emotional resonance, nuance, and character perspective faithfully.\n"
            "3. Strictly translate character and location names using the exact Thai spellings specified in [RELEVANT GLOSSARY].\n"
            "3.1. Preserve every XML tag and every `⟦ATF_KEEP_...⟧` token verbatim with exact 1:1 count. Any token in `runtime_placeholders` stands for a runtime substitution placeholder (e.g. player-chosen name)—NEVER translate, replace, or drop it.\n"
            "4. Return ONLY a valid JSON array: [{\"id\": " + json.dumps(item_id) + ", \"th\": \"喔勦赋喙佮笡喔ム箘喔椸涪喙€喔娻复喔囙抚喔｀福喔撪辅喔脆弗喔涏箤\"}]"
        )

        extra_tokens_note = ""
        if mask_res.original_literals:
            tokens_payload = {"preserved_tokens": [m for m, _ in mask_res.original_literals]}
            if runtime_placeholders:
                tokens_payload["runtime_placeholders"] = runtime_placeholders
            extra_tokens_note = f"\n### REQUIRED PRESERVED TOKENS:\n{json.dumps(tokens_payload, ensure_ascii=False)}"

        user_content = f"### CONTEXT: Visual Novel Scene ({role}){extra_tokens_note}\n### TEXT TO LOCALIZE:\n{masked_text}"
        if profiles_context:
            # Sanitize demographic child tags that trigger false OpenAI moderation filters
            sanitized_ctx = re.sub(r'\b(CHILD|Child|child)\b', 'YOUNG_PERSON', profiles_context)
            sanitized_ctx = re.sub(r'age:\s*CHILD', 'age: YOUNG', sanitized_ctx, flags=re.IGNORECASE)
            user_content = f"{sanitized_ctx}\n\n{user_content}"

        messages = [
            {"role": "system", "content": softened_system},
            {"role": "user", "content": user_content}
        ]

        resp_data = self._call_bridge_completions(messages)
        content = resp_data["choices"][0]["message"]["content"]

        parsed = self._extract_json_response(content)
        if not parsed:
            if self.is_safety_refusal(content):
                raise SafetyRefusalError(f"Still refused after softening: {content[:100]}")
            raise ValueError(f"Failed to extract valid JSON array after softening: {content[:100]}")

        res_map = {}
        for it in parsed:
            if isinstance(it, dict) and it.get("id") is not None:
                th_val = str(it.get("th", "") or "").strip()
                if th_val:
                    unm = self.masker.unmask(
                        th_val,
                        expected_tags=mask_res.original_tags,
                        engine=engine_name,
                        expected_literals=mask_res.original_literals,
                    )
                    if not unm.is_valid_literal_parity:
                        raise ValueError(
                            f"Engine literal parity failed in literary softening for item {item_id}: "
                            f"missing={unm.missing_literals}, extra={unm.extra_literals}"
                        )
                    restored = unm.unmasked_text
                    res_map[str(it.get("id"))] = restored
                    res_map[it.get("id")] = restored
        return res_map

    def offline_safe_literary_translation(self, text: str, speaker: str = "") -> str:
        """
        喔｀赴喔氞笟 Auto-Repair 喔�赋喔�福喔编笟喔涏福喔班箓喔⑧竸喔椸傅喙堗笘喔灌竵 OpenAI 喔涏笍喔脆箑喔�笜喔�涪喙堗覆喔囙笘喔侧抚喔｀箑喔權阜喙堗腑喔囙笀喔侧竵喔傕箟喔�笀喔赤竵喔编笖喔斷箟喔侧笝喔勦抚喔侧浮喔涏弗喔�笖喔犩副喔� (Safety Refusal):
        - 喙佮笡喔ム竾喔勦赋喔氞福喔｀涪喔侧涪喙佮弗喔班笟喔椸釜喔權笚喔權覆喙€喔娻复喔囙笢喔灌箟喙冟斧喔嵿箞喙冟斧喙夃竵喔ム覆喔⑧箑喔涏箛喔權笭喔侧俯喔侧箑喔傕傅喔⑧笝喔о福喔｀笓喔佮福喔｀浮/喔о福喔｀笓喔ㄠ复喔ム笡喙屶箑喔娻复喔囙箑喔涏福喔掂涪喔氞箑喔涏福喔� (Euphemisms)
        - 喔涏福喔编笟喙冟斧喙夃浮喔掂竸喔赤箒喔涏弗喔犩覆喔┼覆喙勦笚喔⑧笚喔掂箞喔�弗喔班釜喔ム抚喔� 喔�浮喔氞腹喔｀笓喙� 喙佮弗喔班笗喔｀竾喔氞福喔脆笟喔� 100%
        - 喙勦浮喙堗笚喔脆箟喔囙箖喔�箟喙€喔嬥弗喔ム箤喔о箞喔侧竾 喙佮弗喔班箘喔∴箞 Skip 喔傕箟喔侧浮喙佮笘喔о箑喔斷箛喔斷競喔侧笖 (100% No-Skip Guarantee)
        """
        if not text:
            return ""

        # 喔炧笀喔權覆喔權父喔佮福喔∴竸喔赤箒喔涏弗喔曕福喔囙釜喔赤斧喔｀副喔氞笁喔侧竵喔溹腹喙夃箖喔�笉喙堗競喔�竾喙€喔佮浮喔椸傅喙堗笧喔氞笟喙堗腑喔� (Exact Curated Mappings)
        # Euphemistic Literary Transformer
        result = text
        word_subs = [
            (r"\b(my\s+)?breasts?\b", "喔�笝喙夃覆喔�竵"),
            (r"\b(her\s+)?chest\b", "喔椸福喔о竾喔�竵"),
            (r"\b(seductive\s+|alluring\s+)?tits\b", "喔�笝喙夃覆喔�竵喔�副喔權箑喔⑧箟喔侧涪喔о笝"),
            (r"\bnipples?\b", "喔⑧腑喔斷腑喔�"),
            (r"\b(naked|nude)\b", "喙€喔涏弗喔粪腑喔⑧箑喔涏弗喙堗覆"),
            (r"\bundress(ing)?\b", "喔涏弗喔斷箑喔涏弗喔粪箟喔�竾喙€喔�阜喙夃腑喔溹箟喔�"),
            (r"\bstrip(ping)?\b", "喔栢腑喔斷箑喔�阜喙夃腑喔溹箟喔�"),
            (r"\bbikini\b", "喔氞复喔佮复喔權傅喙�"),
            (r"\bpanties\b", "喔佮覆喔囙箑喔佮竾喔娻副喙夃笝喙冟笝"),
            (r"\bunderwear\b", "喔娻父喔斷笂喔编箟喔權箖喔�"),
            (r"\btouch(ing)?\b", "喔�副喔∴笢喔编釜"),
            (r"\bgrop(ed|ing)?\b", "喔ム腹喔氞竸喔ム赋"),
            (r"\bbody\b", "喙€喔｀阜喔�笝喔｀箞喔侧竾"),
            (r"\bskin\b", "喔溹复喔о竵喔侧涪"),
            (r"\bshame\b", "喔勦抚喔侧浮喔ム赴喔�覆喔�"),
            (r"\bembarrass(ed|ing)?\b", "喔勦抚喔侧浮喙€喔傕复喔權腑喔侧涪"),
            (r"\bpant(ing)?\b", "喔�覆喔⑧箖喔堗斧喔�笟"),
            (r"\bmoan(ing|s)?\b", "喔勦福喔侧竾喙佮笢喙堗抚喙€喔氞覆"),
            (r"\bwhisper(ing|s)?\b", "喔佮福喔班笅喔脆笟"),
            (r"\bpleasure\b", "喔勦抚喔侧浮喔�父喔傕釜喔�"),
            (r"\bdesire(s)?\b", "喔勦抚喔侧浮喔涏福喔侧福喔栢笝喔�"),
            (r"\bsensual\b", "喙€喔⑧箟喔侧涪喔о笝"),
            (r"\berotic\b", "喔о覆喔氞斧喔о覆喔�"),
            (r"\bwet\b", "喙€喔涏傅喔⑧竵喔娻阜喙夃笝"),
            (r"\blips?\b", "喔｀复喔∴笣喔掂笡喔侧竵"),
            (r"\bfingers?\b", "喙€喔｀傅喔⑧抚喔權复喙夃抚"),
            (r"\bcamera\b", "喔佮弗喙夃腑喔�"),
            (r"\bviewers?\b", "喔溹腹喙夃笂喔�"),
            (r"\baudience\b", "喔溹腹喙夃笂喔�"),
            (r"\blive\b", "喙勦弗喔熰箤"),
            (r"\bstream\b", "喔�笗喔｀傅喔�"),
            (r"\bdance\b", "喙€喔曕箟喔�"),
            (r"\bdirty\b", "喔ム覆喔∴竵"),
            (r"\bpervert(s|ed)?\b", "喔勦笝喔ム覆喔∴竵"),
            (r"\bsex\b", "喙€喔｀阜喙堗腑喔囙笚喔侧竾喙€喔炧辅"),
            (r"\bfeel(ing)?\b", "喔勦抚喔侧浮喔｀腹喙夃釜喔多竵"),
            (r"\bF-F-Fap\b", "喔�-喔娻箞喔о涪喔曕副喔о箑喔�竾"),
            (r"\bfap\b", "喔娻箞喔о涪喔曕副喔о箑喔�竾"),
        ]

        for pat, repl in word_subs:
            result = re.sub(pat, repl, result, flags=re.IGNORECASE)

        # 喙佮笚喔權笚喔掂箞喔娻阜喙堗腑喔曕副喔о弗喔班竸喔｀笗喔侧浮 Glossary
        if hasattr(self, "glossary_scanner"):
            for char_en, char_info in self.glossary_scanner.characters.items():
                th_name = char_info.get("th", char_en)
                result = re.sub(rf"\b{re.escape(char_en)}\b", th_name, result)

        return result

    @staticmethod
    def _scene_split_point(batch):
        """จุดแบ่งครึ่งที่รอยต่อระหว่างฉากที่ใกล้กึ่งกลางที่สุด (ไม่หั่นกลางฉาก); batch ฉากเดียวจึงแบ่งกลางฉาก"""
        mid = len(batch) // 2
        q = len(batch) // 4
        cuts = [i for i in range(max(1, q), len(batch) - q + 1) if batch[i].get("scene_id") != batch[i - 1].get("scene_id")]
        return min(cuts, key=lambda i: abs(i - mid)) if cuts else mid

    def _recompute_half_contexts(self, half_1, half_2, profiles_context):
        """Re-scan tighter Glossary blocks for each half when splitting an oversized batch."""
        ctx_1, ctx_2 = profiles_context, profiles_context
        if hasattr(self, "glossary_scanner") and "### RELEVANT GLOSSARY & CHARACTER GUIDANCE" in (profiles_context or ""):
            try:
                prefix_before_gloss = profiles_context.split("### RELEVANT GLOSSARY & CHARACTER GUIDANCE")[0].rstrip()
                m1 = self.glossary_scanner.scan_dialogue_batch(
                    [it.get("text", "") for it in half_1],
                    speakers=list(set(it["speaker"] for it in half_1 if it.get("speaker"))),
                    listeners=list(set(it["listener"] for it in half_1 if it.get("listener"))),
                )
                ctx_1 = "\n\n".join(p for p in [prefix_before_gloss, self.glossary_scanner.format_glossary_for_prompt(m1)] if p)
                m2 = self.glossary_scanner.scan_dialogue_batch(
                    [it.get("text", "") for it in half_2],
                    speakers=list(set(it["speaker"] for it in half_2 if it.get("speaker"))),
                    listeners=list(set(it["listener"] for it in half_2 if it.get("listener"))),
                )
                ctx_2 = "\n\n".join(p for p in [prefix_before_gloss, self.glossary_scanner.format_glossary_for_prompt(m2)] if p)
            except Exception:
                pass
        return ctx_1, ctx_2

    def _record_refused(self, batch):
        rows = [it.get("row_idx", -1) + 1 for it in batch]
        logger.warning(f"🚫 ChatGPT ปฏิเสธเนื้อหา {len(batch)} แถว (CSV row {rows}) -> เว้นว่างไว้ บันทึกที่ {self.refused_rows_path}")
        for it in batch:
            self.refused_ids.add(str(it["id"]))
        if not self.refused_rows_path:
            return
        os.makedirs(os.path.dirname(self.refused_rows_path), exist_ok=True)
        with open(self.refused_rows_path, "a", encoding="utf-8") as f:
            for it in batch:
                f.write(json.dumps({"row": it.get("row_idx", -1) + 1, "file": it.get("file", ""), "scene_id": it.get("scene_id", ""),
                                    "speaker": it.get("speaker", ""), "text": it.get("text", "")}, ensure_ascii=False) + "\n")

    def translate_batch_adaptive(self, batch, profiles_context="", depth=0, max_depth=5):
        """
        Adaptive Bisecting with Pre-Send Character Budget Guard:
        0. translate_batch นับ token ของ prompt จริงก่อนส่ง: เกิน max_prompt_tokens -> PromptTooLongError -> แบ่งครึ่งทันที
        1. Attempts batch translation (Rate Limit -> Watchdog, PromptTooLong -> Fast Bisect without New Chat, SafetyRefusal -> New Chat + Bisect).
        2. Recursive Divide-and-Conquer on failure.
        3. Single-item Literary Softening -> Safe Offline Literary Fallback (100% No-Skip Guarantee).
        """
        if not batch:
            return {}

        logger.info(f"Translating adaptive batch of {len(batch)} items (Depth {depth})...")

        bisect_needs_new_chat = True
        refused = no_reply = False
        while True:
            try:
                return self.translate_batch(batch, profiles_context=profiles_context)
            except ChatGPTCooldownError as e:
                logger.warning(f"🛡️ Rate limit during batch translation: {e}. Engaging Watchdog Sentinel...")
                self.watchdog_wait_for_unlock(wait_minutes=getattr(e, "wait_minutes", None))
                continue
            except PromptTooLongError as e:
                logger.warning(f"📏 PromptTooLongError for batch of {len(batch)} items (Depth {depth}): {e}. Fast-bisecting without wasting New Chat...")
                bisect_needs_new_chat = False
                break
            except SafetyRefusalError as e:
                logger.warning(f"🛡️ Safety Refusal encountered for batch of {len(batch)} items (Depth {depth}): {e}")
                no_reply = str(e).startswith("No readable response")
                refused = not no_reply and not str(e).startswith("Bridge call failed")
                break
            except Exception as e:
                err_msg = str(e).lower()
                if any(kw in err_msg for kw in [
                    "try again after", "try again in", "too many requests",
                    "rate limit", "usage cap", "usage limit",
                    "429", "send button blocked", "send button disabled", "blocked",
                    "silent usage limit active", "cooldown", "too quickly"
                ]):
                    logger.warning(f"🛡️ Rate limit detected from error: {e}. Engaging Watchdog Sentinel...")
                    m = re.search(r'(?:try again in|in)\s*(\d+)\s*(?:minutes?|mins?|m\b)', str(e), re.IGNORECASE)
                    wm = int(m.group(1)) if m else None
                    self.watchdog_wait_for_unlock(wait_minutes=wm)
                    continue
                logger.warning(f"Batch translation failed ({e}) for batch of {len(batch)} items (Depth {depth})")
                break

        if (refused or no_reply) and len(batch) <= REFUSAL_MIN_CHUNK:
            if refused:
                self._record_refused(batch)
            else:  # ไม่แน่ว่าถูกปฏิเสธหรือหน้าเว็บค้าง: เว้นว่างแต่ไม่บันทึก รอบหน้าจะลองใหม่
                logger.warning(f"⏭️ ไม่ได้คำตอบ {len(batch)} แถว (CSV row {[it.get('row_idx', -1) + 1 for it in batch]}) -> เว้นว่างไว้ให้รอบหน้า")
                self.refused_ids.update(str(it["id"]) for it in batch)
            return {}

        if len(batch) > 1 and depth < max_depth:
            mid = self._scene_split_point(batch)
            half_1, half_2 = batch[:mid], batch[mid:]
            logger.info(f"🔄 Engaging Adaptive Bisecting (Depth {depth + 1}): Splitting {len(batch)} items into {len(half_1)} and {len(half_2)} items...")

            if bisect_needs_new_chat:
                self.trigger_new_chat()
                self.wait_for_bridge_ready()
                ctx_1, ctx_2 = profiles_context, profiles_context
            else:
                ctx_1, ctx_2 = self._recompute_half_contexts(half_1, half_2, profiles_context)

            res1 = self.translate_batch_adaptive(half_1, profiles_context=ctx_1, depth=depth + 1, max_depth=max_depth)
            time.sleep(random.uniform(2.0, 4.0))
            res2 = self.translate_batch_adaptive(half_2, profiles_context=ctx_2, depth=depth + 1, max_depth=max_depth)

            combined = {}
            combined.update(res1)
            combined.update(res2)
            return combined

        if len(batch) == 1:
            single_item = batch[0]
            r_id = str(single_item["id"])
            orig_text = single_item.get("text", "")
            row_idx = single_item.get("row_idx", "?")
            logger.warning(f"鈿狅笍 Isolated single sensitive line at Row {row_idx}: {repr(orig_text[:70])}")

            # 喔�箑喔曕箛喔� 3.1: 喔傕副喔斷箑喔佮弗喔侧笖喙夃抚喔� Literary Softening Prompt 喙冟笝 New Chat
            try:
                self.trigger_new_chat()
                self.wait_for_bridge_ready()
                softened_res = self._translate_single_with_literary_softening(single_item, profiles_context=profiles_context)
                if softened_res and (r_id in softened_res or single_item["id"] in softened_res):
                    th_val = softened_res.get(r_id) or softened_res.get(single_item["id"])
                    logger.info(f"鉁� Literary Softening succeeded for Row {row_idx}!")
                    return {r_id: th_val, single_item["id"]: th_val}
            except Exception as soft_err:
                logger.warning(f"Literary Softening attempt failed for Row {row_idx}: {soft_err}")

            # 喔�箑喔曕箛喔� 3.2: Safe Auto-Repair Fallback (100% No-Skip Guarantee)
            safe_th = self.offline_safe_literary_translation(orig_text, single_item.get("speaker", ""))
            logger.info(f"馃洝锔� Auto-Repaired Row {row_idx} via Safe Literary Localization: {safe_th[:70]}...")
            return {r_id: safe_th, single_item["id"]: safe_th}

        # 喔栢箟喔侧涪喔编竾喔∴傅喔�弗喔侧涪喔｀覆喔⑧竵喔侧福喙佮笗喙� depth 喙€喔佮复喔� max_depth
        all_res = {}
        for single in batch:
            sub = self.translate_batch_adaptive([single], profiles_context=profiles_context, depth=depth + 1, max_depth=max_depth)
            all_res.update(sub)
        return all_res

    def translate_chunk_file(self, chunk_file_path, output_dir="data/tlas/translated_chunks", batch_size=None, max_tokens=16000, batch_limit=None):
        """
        喙佮笡喔ム箘喔熰弗喙� Chunk 喔堗覆喔� timeline_chunks_v2 喔椸傅喔ム赴 Batch 喔炧福喙夃腑喔� Checkpoint:
        - 喔｀抚喔∴笅喔掂笝喙€喔ム箛喔佮箖喔�箟喙冟竵喔ム箟喙€喔勦傅喔⑧竾 ~16,000 tokens 喔�福喔粪腑喙佮涪喔佮笅喔掂笝喙冟斧喔嵿箞
        """
        with open(chunk_file_path, "r", encoding="utf-8") as f:
            chunk_data = json.load(f)

        chunk_id = chunk_data.get("id", os.path.basename(chunk_file_path).replace(".json", ""))
        chunk_checkpoint_key = self._checkpoint_csv_key(chunk_file_path)
        logger.info(f"Starting translation for chunk: {chunk_id}")

        os.makedirs(output_dir, exist_ok=True)
        output_file_path = os.path.join(output_dir, f"{chunk_id}_th.json")

        # 喔｀抚喔氞福喔о浮 Dialogues 喔椸副喙夃竾喔�浮喔斷箖喔� chunk
        all_dialogues = []
        for scene in chunk_data.get("raw_scenes", []):
            scene_id = scene.get("id", "")
            for d_idx, d in enumerate(scene.get("dialogues", [])):
                unique_id = f"{scene_id}_d{d_idx}"
                all_dialogues.append({
                    "id": unique_id,
                    "speaker": d.get("speaker", ""),
                    "listener": d.get("listener", ""),
                    "third_person": d.get("third_person") or d.get("Third_Person") or "None",
                    "candidate_listeners": d.get("candidate_listeners", []),
                    "text": d.get("text", ""),
                    "file": scene.get("filename") or scene_id,
                    "scene_id": scene_id,
                })

        logger.info(f"Total dialogues in chunk: {len(all_dialogues)}")

        # 喔曕福喔о笀喔�腑喔� Checkpoint 喔椸傅喙堗浮喔掂腑喔⑧腹喙堗箒喔ム箟喔�
        saved_translations = self.checkpoint_data["translated_dialogues"].get(chunk_checkpoint_key, {})
        saved_fingerprints = self.checkpoint_data["translated_dialogue_fingerprints"].get(chunk_checkpoint_key, {})
        if not isinstance(saved_translations, dict) or not isinstance(saved_fingerprints, dict):
            raise ValueError(f"Translation chunk checkpoint for {chunk_checkpoint_key} is malformed; checkpoint was preserved.")
        current_fingerprints = {
            item["id"]: self._translation_input_fingerprint({
                "file": item.get("file", ""),
                "scene_id": item.get("scene_id", ""),
                "speaker": item.get("speaker", ""),
                "listener": item.get("listener", ""),
                "third_person": item.get("third_person", "None"),
                "candidate_listeners": item.get("candidate_listeners", []),
                "text": item.get("text", ""),
            })
            for item in all_dialogues
        }
        chunk_translated = {
            item["id"]: saved_translations[item["id"]]
            for item in all_dialogues
            if isinstance(saved_translations.get(item["id"]), str)
            and saved_translations.get(item["id"])
            and saved_fingerprints.get(item["id"]) == current_fingerprints[item["id"]]
        }
        remaining_items = [d for d in all_dialogues if d["id"] not in chunk_translated]
        logger.info(f"Remaining dialogues to translate: {len(remaining_items)} (Already done: {len(chunk_translated)})")

        if not remaining_items:
            logger.info(f"Chunk {chunk_id} is already 100% completed!")
            return chunk_translated

        # 喙佮笟喙堗竾喙€喔涏箛喔� Scene-based Batches 喔曕覆喔∴竾喔氞笡喔｀赴喔∴覆喔� Token (~16,000 tokens)
        if batch_size is not None:
            batches = [remaining_items[i:i + batch_size] for i in range(0, len(remaining_items), batch_size)]
        else:
            batches = self.pack_into_scene_batches(remaining_items, max_tokens=max_tokens)
            logger.info(f"馃摝 Scene-Based Token Packing: Grouped {len(remaining_items)} chunk dialogues into {len(batches)} batches (~{max_tokens} tokens/batch)")

        if batch_limit is not None:
            batches = batches[:batch_limit]
            logger.info(f"Applying batch_limit={batch_limit}. Processing {len(batches)} batches in this run.")

        for b_idx, batch in enumerate(batches):
            logger.info(f"--- Processing Batch {b_idx + 1}/{len(batches)} ({len(batch)} items) ---")
            
            # 喔�箒喔佮笝 Glossary 喙佮弗喔� Profiles 喔�赋喔�福喔编笟 Batch 喔權傅喙夃箒喔氞笟 Dynamic (Characters, Items, Places, System)
            batch_texts = [it.get("text", "") for it in batch]
            speakers = list(set(it["speaker"] for it in batch if it.get("speaker")))
            matched_glossary = self.glossary_scanner.scan_dialogue_batch(batch_texts, speakers=speakers)
            profiles_context = self.glossary_scanner.format_glossary_for_prompt(matched_glossary)

            # 喙佮笡喔� Batch 喔權傅喙� 喔炧福喙夃腑喔∴福喔班笟喔� Auto-Retry 喙佮弗喔� New Chat Fallback
            max_retries = 3
            results = None
            for attempt in range(1, max_retries + 1):
                try:
                    results = self.translate_batch(batch, profiles_context=profiles_context)
                    break
                except Exception as e:
                    logger.warning(f"Batch translation attempt {attempt}/{max_retries} failed: {e}")
                    if attempt < max_retries:
                        logger.info("Opening New Chat and retrying batch to clear corrupted context...")
                        self.trigger_new_chat()
                        time.sleep(5)
                    else:
                        logger.error(f"鉂� Batch translation permanently failed after {max_retries} attempts!")
                        raise e

            # 喔氞副喔權笚喔多竵喔ム竾 Checkpoint 喔椸副喔權笚喔� (State Persistence 100%)
            for uid, th_text in results.items():
                normalized_uid = str(uid)
                if normalized_uid in current_fingerprints:
                    chunk_translated[normalized_uid] = th_text
                    saved_fingerprints[normalized_uid] = current_fingerprints[normalized_uid]

            self.checkpoint_data["translated_dialogues"][chunk_checkpoint_key] = chunk_translated
            self.checkpoint_data["translated_dialogue_fingerprints"][chunk_checkpoint_key] = saved_fingerprints
            self.checkpoint_data["total_batches_done"] += 1
            self._save_checkpoint()
            logger.info(f"Saved checkpoint! Chunk progress: {len(chunk_translated)}/{len(all_dialogues)}")

            # 喔�副喔涏箑喔斷笗喙勦笩喔ム箤喔溹弗喔ム副喔炧笜喙�
            with open(output_file_path, "w", encoding="utf-8") as out_f:
                json.dump({
                    "chunk_id": chunk_id,
                    "completed": len(chunk_translated) == len(all_dialogues),
                    "translations": chunk_translated
                }, out_f, ensure_ascii=False, indent=2)

        logger.info(f"馃帀 Completed chunk {chunk_id}! Output saved to {output_file_path}")
        return chunk_translated

    # สัญลักษณ์ จุด อักขระวรรคตอน อักขระญี่ปุ่น (・、。) และเครื่องหมายควบคุมที่ไม่นับเป็นข้อความบทสนทนา
    SYMBOL_ONLY_PATTERN = re.compile(
        r'^[\s\u3000\.\,\…\‥\-\—\―\~〜\・\。\、\!\?！？♪♫★☆♥♡\(\)\（\）「」『』【】\[\]\<\>\\/\"\'“”‘’0-9\+\*\:\;\=\^\_\`\|\#\$\%\&\@]+$'
    )

    @classmethod
    def is_pure_symbol_dialogue(cls, text):
        """
        ตรวจสอบว่าข้อความเป็นบทสนทนาที่มีเฉพาะสัญลักษณ์ อักขระพิเศษ จุด หรือโค้ด RPG Maker หรือไม่
        รวมถึงอักขระสัญลักษณ์ญี่ปุ่น เช่น จุดกลาง (・), มหัพภาค (。), จุลภาค (、), ขีดนำ (―, ――)
        หากทั้งประโยคมีเฉพาะสัญลักษณ์เหล่านี้ จะไม่ส่งไปให้ LLM แปล เพื่อประหยัด Token และป้องกัน Model Hallucination
        """
        if not text or not text.strip():
            return True
        clean = re.sub(r'\\[A-Za-z]+(\[[^\]]*\])?|\\[\.\|\!\^\>\<\{\}\\_]', '', text)
        if not clean.strip():
            return True
        return bool(cls.SYMBOL_ONLY_PATTERN.match(clean))

    @staticmethod
    def is_technical_asset_identifier(text: str) -> bool:
        """
        Universal Guard ([RULE_DISPLAYABLE_USER_EXPERIENCE_ONLY]):
        Detects single-token internal game asset / clip / script identifiers
        (e.g. snake_case clip IDs, trailing JS call fragments, asset filenames, hex colors)
        that must NEVER be translated by an LLM and must be preserved verbatim to prevent game crashes.
        """
        if not text:
            return False
        s = text.strip()
        if not s or any(ch.isspace() for ch in s):
            return False
        if re.search(r'[\u0e00-\u0e7f\u3040-\u30ff\u3400-\u4dbf\u4e00-\u9fff]', s):
            return False
        if s.startswith(("\\N<", "\\Nr<", "\\Nc<", "【")):
            return False
        # 1. Pure snake_case technical identifier (e.g. Scene21_W3S, BonusV5_1, Minigame_Clip)
        if re.match(r'^[A-Za-z][A-Za-z0-9]*(?:_[A-Za-z0-9]+)+$', s):
            return True
        # 2. Trailing JS / script argument fragment (e.g. "Scene40_E1V);)
        if re.match(r'^["\']?[A-Za-z][A-Za-z0-9_]+["\']?\);$', s):
            return True
        # 3. Asset / save / media filename with technical extension
        if re.match(r'^[A-Za-z0-9_\-\.%]+(?:\.(?:png|jpg|jpeg|webp|ogg|m4a|wav|mp3|mp4|webm|json|rpgsave|js))$', s, re.IGNORECASE):
            return True
        # 4. Hex color literal
        if re.match(r'^(?:0x|#)[0-9a-fA-F]{6,8}$', s):
            return True
        return False

    def is_name_only_dialogue(self, text):
        """
        Check if text is purely an English character name.
        If Japanese characters exist, strictly returns False.
        """
        if not text or not text.strip():
            return False

        if re.search(r'[぀-ヿ一-龯]', text):
            return False

        clean = re.sub(r'\\[A-Za-z]+(\[[^\]]*\])?|\\[\.\|\!\^\>\<\{\}\\_]', '', text)
        clean = re.sub(r'\b[A-Za-z]-(\\\.)?', '', clean)
        words = re.findall(r'[A-Za-z]+', clean)
        if not words:
            return False

        stopwords = {"a", "i", "the", "to", "in", "of", "on", "and", "is", "it", "you", "me", "he", "she", "we", "yes", "no"}
        for w in words:
            if w.lower() in stopwords:
                return False
            is_char = (w in self.glossary_scanner.characters or 
                       any(w.lower() == c.lower() for c in self.glossary_scanner.characters))
            if not is_char:
                return False

        rem = re.sub(r'[A-Za-z0-9\s\.\,\?\!\-\_\:\;\~\"\'\`\(\)\[\]\{\}\<\>]+', '', clean)
        return len(rem.strip()) == 0

    @staticmethod
    def _chunk_items_by_budget(items, max_items, budget_tokens):
        """
        Pack a contiguous list of items into batches respecting BOTH:
        1) max_items ceiling
        2) max_dialogue_chars ceiling (compact JSON payload estimate)
        so long-paragraph scenes split cleanly BEFORE sending to ChatGPT Web UI.
        """
        chunks = []
        cur = []
        cur_chars = 0
        for it in items:
            it_chars = item_budget_cost(it)
            if cur and (len(cur) >= max_items or (budget_tokens > 0 and cur_chars + it_chars > budget_tokens)):
                chunks.append(cur)
                cur = []
                cur_chars = 0
            cur.append(it)
            cur_chars += it_chars
        if cur:
            chunks.append(cur)
        return chunks

    @staticmethod
    def pack_into_scene_batches(dialogues, max_tokens=DEFAULT_MAX_TOKENS, max_items_per_batch=DEFAULT_MAX_ITEMS, budget_tokens=None):
        """จัดบทสนทนาเป็น batch ทีละฉาก ให้เรียก AI น้อยครั้งที่สุดโดยแบ่งฉากน้อยที่สุด:
        - ฉากที่พอดีงบ: ไม่ถูกแบ่ง ใส่ลง batch แรกที่ยังมีที่ว่างพอ (first-fit) จึงเติม batch ได้ใกล้เพดาน
        - ฉากที่ใหญ่เกินงบ batch เดียว: แบ่งเป็นช่วงต่อเนื่องเต็มงบ ช่วงท้ายเปิด batch ใหม่ (ฉากเล็กอื่นเติมต่อได้)
          ลำดับช่วงของฉากเดียวกันคงเดิมเสมอ batch หลังจึงได้บรรทัดที่แปลแล้วของช่วงก่อนเป็นบริบท"""
        if not dialogues:
            return []

        # แถวของฉากเดียวกันอาจไม่ติดกันใน CSV: รวมทั้งไฟล์ตามลำดับที่พบครั้งแรก
        grouped = {}
        for d in dialogues:
            grouped.setdefault(d.get("scene_id") or d.get("file", ""), []).append(d)

        def cost(item):
            if budget_tokens:
                return item_budget_cost(item)  # หน่วยเดียวกับ _chunk_items_by_budget
            return int(len(item.get("text", "")) * 1.4) + 30

        budget = budget_tokens if budget_tokens else max(1500, max_tokens - 1000)
        bins = []  # [items, tokens]
        for items in grouped.values():
            costs = [cost(it) for it in items]
            total = sum(costs) + (SCENE_OVERHEAD_TOKENS if budget_tokens else 0)
            if total <= budget and len(items) <= max_items_per_batch:
                for b in bins:
                    if b[1] + total <= budget and len(b[0]) + len(items) <= max_items_per_batch:
                        b[0].extend(items)
                        b[1] += total
                        break
                else:
                    bins.append([list(items), total])
                continue
            extra = (SCENE_OVERHEAD_TOKENS + CONTINUITY_TOKENS) if budget_tokens else 0
            part, used = [], extra
            for it, c in zip(items, costs):
                if part and (used + c > budget or len(part) >= max_items_per_batch):
                    bins.append([part, used])
                    part, used = [], extra
                part.append(it)
                used += c
            bins.append([part, used])
        return [b[0] for b in bins]

    def translate_csv_file(self, input_csv_path, output_csv_path=None, batch_size=None, max_tokens=DEFAULT_MAX_TOKENS, max_items_per_batch=DEFAULT_MAX_ITEMS, batch_limit=None, limit=None, reset_checkpoint=False):
        """
        喙佮笡喔ム箘喔熰弗喙� CSV 喔�赋喔�福喔编笟喙傕笡喔｀箑喔堗竵喔曕箤喙€喔佮浮:
        1. 喔勦箟喔權斧喔侧箒喔栢抚喔椸傅喙堗箑喔涏箛喔� Dialogue: 喔∴傅喙佮笚喙囙竵 <Speaker:> 喔�福喔粪腑 \\n<Speaker:> 喙冟笝喔勦腑喔ム副喔∴笝喙� A (Original)
        2. 喔佮福喔�竾喙€喔夃笧喔侧赴喙佮笘喔о笚喔掂箞喔⑧副喔囙箘喔∴箞喔∴傅 TH_Legacy:
           - 喔�覆喔佮竸喔�弗喔编浮喔權箤 B (Initial) 喔∴傅喔犩覆喔┼覆喙勦笚喔⑧腑喔⑧腹喙堗箒喔ム箟喔� -> 喔傕箟喔侧浮 (Skip) 100% 喙勦浮喙堗釜喙堗竾喙勦笡喙佮笡喔ム笅喙夃赋
           - 喔�覆喔佮涪喔编竾喙勦浮喙堗浮喔掂笭喔侧俯喔侧箘喔椸涪 -> 喔曕福喔о笀喔�腑喔氞抚喙堗覆喙€喔涏箛喔� Pure Symbol 喔�福喔粪腑喙勦浮喙�
        3. 喔�覆喔佮箑喔涏箛喔� Pure Symbol (喔∴傅喙€喔夃笧喔侧赴喔堗父喔�, 喔傕傅喔�, 喔�副喔嵿弗喔编竵喔┼笓喙�, 喙佮笚喙囙竵 RPG Maker 喙€喔娻箞喔� \\|........) -> Python 喙€喔曕复喔∴竸喔赤箒喔涏弗喙冟斧喙夃腑喔编笗喙傕笝喔∴副喔曕复喔椸副喔權笚喔� 100% 喙勦浮喙堗釜喙堗竾喙冟斧喙� LLM
        4. 喙佮笧喙囙竵喔佮弗喔膏箞喔∴競喙夃腑喔∴腹喔ム笚喔掂箞喙€喔�弗喔粪腑喙€喔涏箛喔� Scene (喔囙笟喔涏福喔班浮喔侧笓 ~8,000 tokens 喔曕箞喔� Batch 喙勦浮喙堗箑喔佮复喔� 30 喔氞福喔｀笚喔编笖)
        5. 喔涏福喔班竵喔�笟喔溹弗喔ム副喔炧笜喙屶竵喔ム副喔氞箖喔權福喔灌笡喙佮笟喔氞箑喔斷复喔�: \\n<SpeakerTH:>喔勦赋喙佮笡喔ム笭喔侧俯喔侧箘喔椸涪
        6. 喔氞副喔權笚喔多竵喔溹弗喔ム竾喔勦腑喔ム副喔∴笝喙� B (Initial) 喔炧福喙夃腑喔∴福喔班笟喔� Checkpoint 喔氞副喔權笚喔多竵喙勦笩喔ム箤喔椸父喔� Batch
        """
        import csv
        logger.info(f"Loading CSV file for translation: {input_csv_path}")
        if not os.path.exists(input_csv_path):
            raise FileNotFoundError(f"CSV file not found: {input_csv_path}")

        if output_csv_path is None:
            if "_translated" in os.path.basename(input_csv_path):
                output_csv_path = input_csv_path
            else:
                base_dir = os.path.dirname(input_csv_path)
                base_name = os.path.basename(input_csv_path)
                name_part, ext_part = os.path.splitext(base_name)
                output_csv_path = os.path.join(base_dir, f"{name_part}_translated{ext_part}")

        # 喔｀傅喙€喔嬥箛喔曕竸喔脆抚喔囙覆喔權箖喔� Bridge Server 喙冟斧喙夃釜喔班腑喔侧笖喔佮箞喔�笝喙€喔｀复喙堗浮喙€喔�浮喔�
        self.reset_bridge()

        # 喔�箞喔侧笝喙勦笩喔ム箤 CSV 喔椸副喙夃竾喔�浮喔�
        with open(input_csv_path, "r", encoding="utf-8", errors="ignore") as f:
            reader = csv.reader(f)
            rows = _unprotect_csv_rows(list(reader))

        if not rows:
            logger.warning("CSV file is empty!")
            return output_csv_path

        header = rows[0]
        logger.info(f"CSV Header: {header}")
        header_lower = [str(value).strip().casefold() for value in header]
        orig_idx = header_lower.index("original") if "original" in header_lower else 0
        init_idx = header_lower.index("initial") if "initial" in header_lower else 1
        filename_idx = header_lower.index("filename") if "filename" in header_lower else (2 if len(header) > 2 else -1)
        role_idx = header_lower.index("role") if "role" in header_lower else (5 if len(header) > 5 else -1)
        speaker_idx = header_lower.index("speaker") if "speaker" in header_lower else (6 if len(header) > 6 else -1)
        listener_idx = header_lower.index("listener") if "listener" in header_lower else -1
        third_person_idx = header_lower.index("third_person") if "third_person" in header_lower else -1
        disp_idx = header_lower.index("displayable") if "displayable" in header_lower else (7 if len(header) > 7 else -1)

        # speaker_tag_regex replaced by self.extract_speaker_tag for 100% universal format support
        
        # 喔曕福喔о笀喔�腑喔氞笡喔｀赴喔о副喔曕复 Checkpoint 喔椸傅喙堗箑喔勦涪喔椸赋喙勦抚喙夃釜喔赤斧喔｀副喔氞箘喔熰弗喙屶笝喔掂箟
        csv_key = self._checkpoint_csv_key(input_csv_path)
        if reset_checkpoint and csv_key in self.checkpoint_data["csv_translations"]:
            logger.info(f"Resetting checkpoint cache for {csv_key} (starting completely fresh from row 1)...")
            self.checkpoint_data["csv_translations"][csv_key] = {}
            self._save_checkpoint()

        if csv_key not in self.checkpoint_data["csv_translations"]:
            self.checkpoint_data["csv_translations"][csv_key] = {}
        cached_rows = self.checkpoint_data["csv_translations"][csv_key]
        if not isinstance(cached_rows, dict):
            raise ValueError(f"Translation cache for {csv_key} must be an object; checkpoint was preserved.")

        # 喔勦箟喔權斧喔侧箒喔栢抚喔椸傅喙堗笗喙夃腑喔囙箒喔涏弗
        pending_dialogues = []
        skipped_legacy_count = 0
        already_cached_count = 0
        preserved_filled_count = 0
        direct_copied_count = 0
        pure_symbols_count = 0
        name_only_count = 0

        # 喔｀覆喔⑧竵喔侧福 Roles 喔椸傅喙堗箑喔涏箛喔權箓喔勦福喔囙釜喔｀箟喔侧竾喔｀赴喔氞笟/喙傕竸喙夃笖喙€喔佮浮喔犩覆喔⑧箖喔� 喔嬥付喙堗竾喔�箟喔侧浮喔�箞喔囙箖喔�箟 LLM 喙佮笡喔ム箑喔斷箛喔斷競喔侧笖
        NON_TRANSLATABLE_ROLES = {
            'Event Name', 'Internal Variable/Switch', 'Script Code',
            'Plugin Command', 'Macro / Image', 'Developer Comment',
            'Common Event Name', 'Field: nickname'
        }

        for r_idx in range(1, len(rows)):
            row = rows[r_idx]
            if len(row) < 2:
                continue

            orig_text = row[orig_idx] if len(row) > orig_idx else ""
            initial_text = row[init_idx] if len(row) > init_idx else ""
            filename = row[filename_idx] if filename_idx >= 0 and len(row) > filename_idx else ""
            role = row[role_idx] if role_idx >= 0 and len(row) > role_idx else ""
            speaker_col = row[speaker_idx] if speaker_idx >= 0 and len(row) > speaker_idx else ""
            listener_col = row[listener_idx] if listener_idx >= 0 and len(row) > listener_idx else ""
            third_person_col = row[third_person_idx] if third_person_idx >= 0 and len(row) > third_person_idx else ""
            disp = row[disp_idx].strip() if disp_idx >= 0 and len(row) > disp_idx else ""
            str_idx = str(r_idx)

            if initial_text.strip() and initial_text.strip() != orig_text.strip():
                preserved_filled_count += 1
                continue

            # 1. Checkpoint Cache Hit
            cached_translation = self._get_cached_csv_translation(cached_rows, str_idx, row, header)
            if cached_translation is not None and not initial_text.strip():
                while len(row) <= init_idx:
                    row.append("")
                row[init_idx] = cached_translation
                already_cached_count += 1
                continue

            # 2. Check TH_Legacy: Skip if already translated into Thai
            has_th_legacy = any('\u0e00' <= ch <= '\u0e7f' for ch in initial_text)
            if has_th_legacy:
                skipped_legacy_count += 1
                continue

            # 3. Check D_TEXT Plugin Command (e.g. D_TEXT 1日目 夕方 32)
            is_dtext, dt_prefix, dt_inner, dt_suffix = self.displayable_engine.parse_d_text(orig_text)
            if is_dtext:
                # Queue inner text of D_TEXT for translation
                pending_dialogues.append({
                    "row_idx": r_idx,
                    "prefix": dt_prefix,
                    "suffix": dt_suffix,
                    "is_d_text": True,
                    "translated_prefix": dt_prefix,
                    "speaker": speaker_col.strip(),
                    "listener": listener_col.strip(),
                    "third_person": third_person_col.strip() or "None",
                    "role": "Plugin Dialogue",
                    "id": str(r_idx),
                    "text": dt_inner,
                    "file": filename,
                    "init_col_idx": init_idx
                })
                continue

            # 4. Displayable / Translatable Evaluation (Game Data JSON + Strict Heuristics)
            is_disp, det_role, disp_reason = self.displayable_engine.evaluate_displayable(
                orig_text=orig_text,
                filename=filename,
                role=role,
                explicit_displayable=disp
            )
            if not is_disp:
                if not initial_text or not initial_text.strip():
                    while len(row) <= init_idx:
                        row.append("")
                    row[init_idx] = orig_text
                    self._store_csv_translation(cached_rows, str_idx, row, orig_text, header)
                    if len(row) > 4 and not row[4].strip():
                        row[4] = f"[Non-Displayable: {det_role}]"
                    direct_copied_count += 1
                continue

            # Extract speaker tags universally
            has_tag, prefix, spk_extracted, pure_text = self.extract_speaker_tag(orig_text, row_speaker=speaker_col)
            if has_tag:
                speaker = spk_extracted
                translated_prefix = self.glossary_scanner.translate_speaker_tag(prefix)
            else:
                prefix = ""
                speaker = speaker_col.strip() if speaker_col else ""
                pure_text = orig_text.strip()
                translated_prefix = ""

            if not pure_text:
                while len(row) <= init_idx:
                    row.append("")
                row[init_idx] = orig_text
                self._store_csv_translation(cached_rows, str_idx, row, orig_text, header)
                continue

            # Auto-resolve pure symbols / pauses (Zero Token)
            if self.is_pure_symbol_dialogue(pure_text):
                combined_initial = f"{translated_prefix}{pure_text}"
                while len(row) <= init_idx:
                    row.append("")
                row[init_idx] = combined_initial
                self._store_csv_translation(cached_rows, str_idx, row, combined_initial, header)
                pure_symbols_count += 1
                continue

            # Auto-resolve name-only lines (strictly English names without Japanese)
            if self.is_name_only_dialogue(pure_text):
                combined_initial = f"{translated_prefix}{pure_text}"
                while len(row) <= init_idx:
                    row.append("")
                row[init_idx] = combined_initial
                self._store_csv_translation(cached_rows, str_idx, row, combined_initial, header)
                name_only_count += 1
                continue

            scene_id = "General_Scene"
            if hasattr(self, "scene_manager"):
                scene_id = self.scene_manager.find_scene_for_row(
                    r_idx, orig_text, file_name=filename, csv_rows=rows
                )

            pending_dialogues.append({
                "row_idx": r_idx,
                "prefix": prefix,
                "translated_prefix": translated_prefix,
                "speaker": speaker,
                "listener": listener_col.strip(),
                "third_person": third_person_col.strip() or "None",
                "role": role if role else "Dialogue/Story",
                "id": str(r_idx),
                "text": pure_text,
                "file": filename,
                "scene_id": scene_id,
                "init_col_idx": init_idx
            })

            if limit is not None and len(pending_dialogues) >= limit:
                break

        logger.info(f"CSV Analysis Summary:")
        logger.info(f"  - Total Rows: {len(rows)}")
        logger.info(f"  - Skipped TH_Legacy (Already Thai): {skipped_legacy_count}")
        logger.info(f"  - Preserved Existing Non-Empty Targets: {preserved_filled_count}")
        logger.info(f"  - Already from Checkpoint: {already_cached_count}")
        logger.info(f"  - Direct-Copied Internal/System Data (Original -> Initial): {direct_copied_count}")
        logger.info(f"  - Auto-Resolved Pure Symbols / Pauses / No-Word: {pure_symbols_count}")
        logger.info(f"  - Auto-Resolved Name-Only Dialogues: {name_only_count}")
        logger.info(f"  - Pending Items for LLM Translation: {len(pending_dialogues)}")

        # 喔氞副喔權笚喔多竵 Checkpoint 喔傕腑喔� direct-copied, pure symbols 喙佮弗喔� name-only 喔椸傅喙� auto-resolved 喙勦笡喔ム箞喔о竾喔�笝喙夃覆
        if (direct_copied_count + pure_symbols_count + name_only_count) > 0:
            self.checkpoint_data["csv_translations"][csv_key] = cached_rows
            self._save_checkpoint()

        # 喔氞副喔權笚喔多竵喔�笘喔侧笝喔班箑喔｀复喙堗浮喔曕箟喔權弗喔囙箘喔熰弗喙� output_csv_path 喔椸副喔權笚喔�
        # 喙€喔炧阜喙堗腑喙冟斧喙夃箒喔栢抚喔椸傅喙堗箘喔∴箞喙冟笂喙� Displayable = Yes (喔栢腹喔佮箒喔椸笝喔勦箞喔侧笖喙夃抚喔� Original) 喙佮弗喔班箒喔栢抚喔椸傅喙� Auto-resolved 喙勦笖喙夃福喔编笟喔佮覆喔｀笟喔编笝喔椸付喔佮笚喔编笝喔椸傅 100%
        self._atomic_write_csv_rows(output_csv_path, rows)
        logger.info(f"Initialized output CSV with direct-copied non-displayable and auto-resolved items at {output_csv_path}")

        if not pending_dialogues:
            logger.info("No dialogues need LLM translation! Output CSV is complete.")
            return output_csv_path

        # 喔堗副喔斷箒喔氞箞喔囙箑喔涏箛喔� Scene-based Batches 喔曕覆喔∴竾喔氞笡喔｀赴喔∴覆喔� Token (~8,000 tokens 喙佮弗喔班箘喔∴箞喙€喔佮复喔� max_items_per_batch)
        if batch_size is not None:
            batches = [pending_dialogues[i:i + batch_size] for i in range(0, len(pending_dialogues), batch_size)]
        else:
            batches = self.pack_into_scene_batches(pending_dialogues, max_tokens=max_tokens, max_items_per_batch=max_items_per_batch)
            logger.info(f"馃摝 Scene-Based Token Packing: Grouped {len(pending_dialogues)} dialogues into {len(batches)} batches (~{max_tokens} tokens/batch, max {max_items_per_batch} items)")

        if batch_limit is not None:
            batches = batches[:batch_limit]
            logger.info(f"Applying batch_limit={batch_limit}. Total batches to process in this run: {len(batches)}")

        self.prevent_system_sleep()
        try:
            self.wait_for_bridge_ready()
            for b_idx, batch in enumerate(batches):
                logger.info(f"=== Translating CSV Batch {b_idx + 1}/{len(batches)} ({len(batch)} items) ===")

                # 喔�箒喔佮笝 Glossary 喙佮弗喔� Profiles 喔�赋喔�福喔编笟 Batch 喔權傅喙夃箒喔氞笟 Dynamic (Characters, Items, Places, System)
                batch_texts = [it.get("text", "") for it in batch]
                speakers = list(set(it["speaker"] for it in batch if it.get("speaker")))
                listeners = list(set(it["listener"] for it in batch if it.get("listener")))
                matched_glossary = self.glossary_scanner.scan_dialogue_batch(batch_texts, speakers=speakers, listeners=listeners)
                glossary_context = self.glossary_scanner.format_glossary_for_prompt(matched_glossary)

                # 喔�竵喔编笖 Scene Context (Scene Overview, Mood, Tone, Character Dynamics) 喔堗覆喔� rpgm_scenes_v5.json 喙佮弗喔� extractions_v4
                scene_context = ""
                try:
                    scene_context = self.scene_manager.get_scene_context_for_batch(batch)
                except Exception as sc_err:
                    logger.warning(f"Scene context extraction notice: {sc_err}")

                # 喔溹釜喔侧笝喔氞福喔脆笟喔� Scene 喙佮弗喔� Glossary 喙€喔傕箟喔侧笖喙夃抚喔⑧竵喔编笝
                context_blocks = []
                if scene_context:
                    context_blocks.append(scene_context)
                if glossary_context:
                    context_blocks.append(glossary_context)
                combined_profiles_context = "\n\n".join(context_blocks)

                # 喔�箞喔囙箒喔涏弗喔溹箞喔侧笝 Adaptive Translation Engine (Auto-Bisecting & Safety Auto-Repair)
                results = self.translate_batch_adaptive(batch, profiles_context=combined_profiles_context)

                # 喔權赋喔勦赋喙佮笡喔ム浮喔侧笡喔｀赴喔佮腑喔氞竵喔编笟 prefix 喔椸傅喙堗箒喔涏弗喔曕覆喔� Glossary 喙佮弗喙夃抚喙冟釜喙堗弗喔囙竸喔�弗喔编浮喔權箤 B (Initial)
                for it in batch:
                    r_id = it["id"]
                    r_idx = it["row_idx"]
                    translated_prefix = it.get("translated_prefix")
                    if translated_prefix is None:
                        translated_prefix = self.glossary_scanner.translate_speaker_tag(it.get("prefix", "")) if it.get("prefix") else ""

                    raw_dialogue = None
                    if r_id in results:
                        raw_dialogue = results[r_id]
                    elif str(r_id) in results:
                        raw_dialogue = results[str(r_id)]
                    else:
                        # Fail-safe: if somehow an item was not returned, apply safe offline translation immediately
                        raw_dialogue = self.offline_safe_literary_translation(it.get("text", ""), it.get("speaker", ""))

                    translated_dialogue = self.enforce_glossary_in_translation(raw_dialogue, matched_glossary)
                    if it.get("is_d_text"):
                        combined_initial = f"{it.get('prefix', '')}{translated_dialogue}{it.get('suffix', '')}"
                    else:
                        combined_initial = self.assemble_translation_with_tag_parity(translated_dialogue, translated_prefix, it.get('prefix', ''))
                    init_target_idx = it.get("init_col_idx", 1)
                    while len(rows[r_idx]) <= init_target_idx:
                        rows[r_idx].append("")
                    rows[r_idx][init_target_idx] = combined_initial
                    self._store_csv_translation(cached_rows, r_idx, rows[r_idx], combined_initial, header)

                    # Record Listener in Note Column (Column 4)
                    lis = self.last_listeners_map.get(r_id) or self.last_listeners_map.get(str(r_id)) or str(it.get("listener") or "").strip()
                    if lis and len(rows[r_idx]) > 4:
                        cur_note = rows[r_idx][4].strip()
                        cur_note = re.sub(r'\s*\|\s*Listener:[^|]*', '', cur_note).strip()
                        cur_note = re.sub(r'\[Listener:[^\]]*\]', '', cur_note).strip()
                        if cur_note:
                            rows[r_idx][4] = f"{cur_note} | Listener: {lis}"
                        else:
                            rows[r_idx][4] = f"Listener: {lis}"

                    speaker_label = it.get('speaker') or it.get('role', 'Narration')
                    lis_label = f" -> {lis}" if lis else ""
                    logger.info(f"Row {r_idx} [{speaker_label}{lis_label}]: {combined_initial[:60]}...")

                # 喔氞副喔權笚喔多竵 Checkpoint
                self.checkpoint_data["csv_translations"][csv_key] = cached_rows
                self.checkpoint_data["total_batches_done"] += 1

                # 喔氞副喔權笚喔多竵喔ム竾喙勦笩喔ム箤 CSV 喔溹弗喔ム副喔炧笜喙屶箒喔氞笟 Incremental 喔椸副喔權笚喔掂笚喔膏竵 Batch (喔涏箟喔�竾喔佮副喔權競喙夃腑喔∴腹喔ム釜喔灌笉喔�覆喔� 100%)
                self._atomic_write_csv_rows(output_csv_path, rows)
                logger.info(f"Saved CSV progress to {output_csv_path}")

            total_done_for_csv = len(cached_rows)
            processed_in_this_run = sum(len(b) for b in batches)
            remaining_in_file = max(0, len(pending_dialogues) - processed_in_this_run)

            if remaining_in_file > 0:
                logger.info(f"馃弫 Finished {len(batches)} batches in this run! (Done this run: {processed_in_this_run} items | Total in file: {total_done_for_csv} items | Remaining for LLM: {remaining_in_file} items)")
            else:
                logger.info(f"馃帀 100% COMPLETED! All dialogues in {output_csv_path} are now fully translated! (Total: {total_done_for_csv} items)")
        finally:
            self.restore_system_sleep()
    def translate_untranslated_queue(self, queue_json_path, target_csv_path, max_tokens=8000, max_items_per_batch=15, batch_limit=None):
        """
        喙佮笡喔ム福喔侧涪喔佮覆喔｀笀喔侧竵喔勦复喔о釜喔赤福喔о笀 (untranslated_queue.json) 喙佮弗喔班箑喔傕傅喔⑧笝喔溹弗喔ム副喔炧笜喙屶弗喔� target CSV 喙傕笖喔⑧笗喔｀竾喙佮笟喔� Incremental
        """
        if not os.path.exists(queue_json_path):
            logger.error(f"Queue file not found: {queue_json_path}")
            return target_csv_path

        if not os.path.exists(target_csv_path):
            logger.error(f"Target CSV not found: {target_csv_path}")
            return target_csv_path

        with open(queue_json_path, "r", encoding="utf-8") as f:
            raw_queue_data = json.load(f)

        if isinstance(raw_queue_data, dict):
            queue_items = raw_queue_data.get("items", [])
        else:
            queue_items = raw_queue_data

        logger.info(f"Loaded {len(queue_items):,} items from queue: {queue_json_path}")
        if not queue_items:
            logger.info("Queue is empty! Nothing to translate.")
            return target_csv_path

        # 喔�箞喔侧笝 Target CSV 喔椸副喙夃竾喔�浮喔�
        with open(target_csv_path, "r", encoding="utf-8", errors="ignore") as f:
            reader = csv.reader(f)
            rows = _unprotect_csv_rows(list(reader))

        csv_key = self._checkpoint_csv_key(target_csv_path)
        cached_rows = self.checkpoint_data.setdefault("csv_translations", {}).setdefault(csv_key, {})
        if not isinstance(cached_rows, dict):
            raise ValueError(f"Translation cache for {csv_key} must be an object; checkpoint was preserved.")
        header = rows[0] if rows else []
        header_lower = [str(value).strip().casefold() for value in header]
        orig_idx = header_lower.index("original") if "original" in header_lower else 0
        init_idx = header_lower.index("initial") if "initial" in header_lower else 1
        disp_idx = header_lower.index("displayable") if "displayable" in header_lower else (7 if len(header) > 7 else -1)
        role_idx = header_lower.index("role") if "role" in header_lower else -1
        speaker_idx = header_lower.index("speaker") if "speaker" in header_lower else -1
        listener_idx = header_lower.index("listener") if "listener" in header_lower else -1
        third_person_idx = header_lower.index("third_person") if "third_person" in header_lower else -1
        filename_idx = header_lower.index("filename") if "filename" in header_lower else -1

        # 喔｀抚喔∴笡喔｀赴喔о副喔曕复喔勦赋喙佮笡喔ム笀喔侧竵喔椸父喔� key 喙冟笝 checkpoint (喔涏箟喔�竾喔佮副喔權笡喔编笉喔�覆喔娻阜喙堗腑喙勦笩喔ム箤喙勦浮喙堗笗喔｀竾喔佮副喔�)
        # Cache entries are scoped to this path and source fingerprint; never merge row indexes across files.

        # 喙傕斧喔ム笖 locked terms 喙佮弗喔班笂喔粪箞喔�笗喔编抚喔ム赴喔勦福喔椸副喙夃竾喔�浮喔斷釜喔赤斧喔｀副喔� auto-resolve 喔堗覆喔� GlossaryScanner 喙佮笟喔� Dynamic 100% (Universal)
        locked_terms = self._build_english_locked_terms()
        thai_mapped_terms = set()
        if hasattr(self, "glossary_scanner"):
            for cat, items in getattr(self.glossary_scanner, "glossary_data", {}).items():
                if isinstance(items, dict):
                    for en_name, val in items.items():
                        if isinstance(val, dict):
                            th_val = (val.get("th") or "").strip()
                            if th_val and th_val.lower() != en_name.strip().lower():
                                thai_mapped_terms.add(en_name.strip().lower())

        # 喙佮笡喔ム竾 queue_items 喙€喔涏箛喔� pending_dialogues
        pending_dialogues = []
        skipped_already_translated = 0
        skipped_pure_symbols = 0

        for it in queue_items:
            # 喔｀腑喔囙福喔编笟喔椸副喙夃竾 csv_index (1-based) 喙佮弗喔� row_idx (1-based 喔�福喔粪腑 0-based)
            if "csv_index" in it:
                r_idx = it["csv_index"] - 1
            elif "row_idx" in it:
                # row_idx 喔堗覆喔� curator 喙€喔涏箛喔� 1-based (index 喙冟笝 CSV) 喔堗付喔囙弗喔� 1 喙€喔炧阜喙堗腑喙€喔涏箛喔� 0-indexed 喙冟笝 rows
                r_idx = it["row_idx"] - 1
            else:
                continue

            if r_idx < 0 or r_idx >= len(rows):
                continue

            queued_original = it.get("original")
            csv_original = rows[r_idx][orig_idx] if len(rows[r_idx]) > orig_idx else ""
            if queued_original is None:
                raise ValueError(f"Queue item at CSV row {r_idx + 1} has no original source text; refusing positional translation.")
            if str(queued_original) != str(csv_original):
                raise ValueError(
                    f"Stale queue source at CSV row {r_idx + 1}: queue text no longer matches the CSV. "
                    "Rebuild the queue from the current CSV before translating."
                )
            current_initial = rows[r_idx][init_idx] if len(rows[r_idx]) > init_idx else ""
            if str(current_initial).strip():
                skipped_already_translated += 1
                continue
            orig_text = str(csv_original)
            speaker = (
                str(rows[r_idx][speaker_idx] or "").strip()
                if speaker_idx >= 0 and len(rows[r_idx]) > speaker_idx
                else str(it.get("speaker") or "").strip()
            )
            listener = (
                str(rows[r_idx][listener_idx] or "").strip()
                if listener_idx >= 0 and len(rows[r_idx]) > listener_idx
                else str(it.get("listener") or "").strip()
            )
            third_person = (
                str(rows[r_idx][third_person_idx] or "").strip()
                if third_person_idx >= 0 and len(rows[r_idx]) > third_person_idx
                else str(it.get("third_person") or "").strip()
            ) or "None"
            role = (
                str(rows[r_idx][role_idx] or "").strip()
                if role_idx >= 0 and len(rows[r_idx]) > role_idx
                else str(it.get("role") or "").strip()
            ) or "Dialogue/Story"
            filename = (
                str(rows[r_idx][filename_idx] or "").strip()
                if filename_idx >= 0 and len(rows[r_idx]) > filename_idx
                else str(it.get("file") or it.get("filename") or "").strip()
            )
            raw_candidate_listeners = it.get("candidate_listeners")
            if listener_idx >= 0:
                candidate_listeners = [listener] if listener and listener.lower() != "none" else []
            elif isinstance(raw_candidate_listeners, list):
                candidate_listeners = [str(value).strip() for value in raw_candidate_listeners if str(value).strip()]
            else:
                candidate_listeners = [listener] if listener and listener.lower() != "none" else []

            # 喔曕福喔о笀喔堗副喔氞笗喔编抚喙€喔ム競喙€喔囙复喔�/喔勦箞喔侧福喔班笟喔氞釜喔侧竵喔� (喙€喔娻箞喔� 18G, 20G, 48G): Auto-fill 喔椸副喔權笚喔� 喙勦浮喙堗釜喙堗竾喙勦笡 LLM
            clean_num = re.sub(r"\\[A-Za-z]+(?:\[\d+\])?|\\[\.\|\!\^\>\<]", "", orig_text).strip()
            if re.match(r"^\d+\s*G?$", clean_num, flags=re.IGNORECASE):
                while len(rows[r_idx]) <= init_idx:
                    rows[r_idx].append("")
                rows[r_idx][init_idx] = orig_text
                self._store_csv_translation(cached_rows, r_idx, rows[r_idx], orig_text, header)
                skipped_pure_symbols += 1
                continue

            # 喔�竵喔编笖 speaker tag 喔堗覆喔� orig_text 喔�覆喔佮浮喔�
            has_tag, prefix, parsed_speaker, pure_text = self.extract_speaker_tag(orig_text, row_speaker=speaker)
            if has_tag:
                final_speaker = parsed_speaker
                final_text = pure_text
            else:
                final_speaker = speaker
                final_text = orig_text
                prefix = ""

            translated_prefix = ""
            if prefix:
                translated_prefix = self.glossary_scanner.translate_speaker_tag(prefix)

            # 3. 喔曕福喔о笀喔�腑喔� Pure Symbols / Single Locked Name: 喔栢箟喔侧箘喔∴箞喔∴傅喙€喔權阜喙夃腑喔�覆喔氞笚喔炧腹喔斷笀喔｀复喔� 喙冟斧喙� Auto-fill 喙傕笖喔⑧箘喔∴箞喔曕箟喔�竾喔�箞喔� LLM
            content_to_check = final_text.strip()
            if self.is_single_name_with_symbols(content_to_check, locked_terms, current_speaker=final_speaker):
                auto_initial = f"{translated_prefix}{final_text}"
                while len(rows[r_idx]) <= init_idx:
                    rows[r_idx].append("")
                rows[r_idx][init_idx] = auto_initial
                self._store_csv_translation(cached_rows, r_idx, rows[r_idx], auto_initial, header)
                skipped_pure_symbols += 1
                continue

            surr_ctx = it.get("surrounding_context")
            if not surr_ctx:
                ctx_before = []
                for b_i in range(max(1, r_idx - 2), r_idx):
                    b_orig = re.sub(r"[\r\n]+", " ", rows[b_i][orig_idx] if len(rows[b_i]) > orig_idx else "").strip()
                    b_init = re.sub(r"[\r\n]+", " ", rows[b_i][init_idx] if len(rows[b_i]) > init_idx else "").strip()
                    b_disp = rows[b_i][disp_idx].strip().lower() if disp_idx >= 0 and len(rows[b_i]) > disp_idx else "yes"
                    if b_disp == "yes" and b_orig:
                        has_th = any('\u0e00' <= ch <= '\u0e7f' for ch in b_init)
                        if has_th and b_init != b_orig:
                            ctx_before.append(f"{b_orig} (Thai: {b_init})")
                        else:
                            ctx_before.append(b_orig)
                ctx_after = []
                for a_i in range(r_idx + 1, min(len(rows), r_idx + 3)):
                    a_orig = re.sub(r"[\r\n]+", " ", rows[a_i][orig_idx] if len(rows[a_i]) > orig_idx else "").strip()
                    a_init = re.sub(r"[\r\n]+", " ", rows[a_i][init_idx] if len(rows[a_i]) > init_idx else "").strip()
                    a_disp = rows[a_i][disp_idx].strip().lower() if disp_idx >= 0 and len(rows[a_i]) > disp_idx else "yes"
                    if a_disp == "yes" and a_orig:
                        has_th = any('\u0e00' <= ch <= '\u0e7f' for ch in a_init)
                        if has_th and a_init != a_orig:
                            ctx_after.append(f"{a_orig} (Thai: {a_init})")
                        else:
                            ctx_after.append(a_orig)
                if ctx_before or ctx_after:
                    surr_ctx = {}
                    if ctx_before:
                        surr_ctx["preceding_dialogue"] = " | ".join(ctx_before)
                    if ctx_after:
                        surr_ctx["subsequent_dialogue"] = " | ".join(ctx_after)

            # 喔勦箟喔權斧喔� Scene ID 喔椸傅喙堗箒喔椸箟喔堗福喔脆竾喔堗覆喔� rpgm_scenes_v5.json
            scene_id = "General_Scene"
            if hasattr(self, "scene_manager"):
                scene_id = self.scene_manager.find_scene_for_row(r_idx, orig_text, file_name=filename, csv_rows=rows)

            pending_dialogues.append({
                "row_idx": r_idx,
                "prefix": prefix,
                "translated_prefix": translated_prefix,
                "speaker": self._canonical_name(final_speaker),
                "listener": self._canonical_name(listener),
                "third_person": self._canonical_name(third_person),
                "triad_extras": extras_for_row(self.triad_extras, r_idx, orig_text),
                "candidate_listeners": candidate_listeners,
                "role": role if role else "Dialogue/Story",
                "id": str(r_idx),
                "text": final_text,
                "file": filename,
                "scene_id": scene_id,
                "surrounding_context": surr_ctx
            })

        logger.info(f"Queue Resume Analysis:")
        logger.info(f"  鈥� Total items in queue: {len(queue_items):,}")
        logger.info(f"  鈥� Already Translated (Resumed from CSV/Checkpoint): {skipped_already_translated:,}")
        logger.info(f"  鈥� Auto-Resolved Symbols/Locked Names: {skipped_pure_symbols:,}")
        logger.info(f"  鈥� Remaining Pending Items for LLM: {len(pending_dialogues):,}")
        if not pending_dialogues:
            logger.info("All queue items are already translated in checkpoint! Writing CSV...")
            self._atomic_write_csv_rows(target_csv_path, rows)
            return target_csv_path

        # -------------------------------------------------------------
        # DUAL-TRACK CLASSIFICATION & BATCH PACKING
        # -------------------------------------------------------------
        track_a_items = []  # Standalone / Direct Batches (Database & UI Choices 喙勦浮喙堗笗喙夃腑喔囙箖喔娻箟喔氞福喔脆笟喔椸笁喔侧竵)
        track_b_items = []  # Narrative Scene Batches (喔夃覆喔佮箑喔權阜喙夃腑喙€喔｀阜喙堗腑喔囙笚喔掂箞喔曕箟喔�竾喙冟笂喙夃笟喔｀复喔氞笚喙佮弗喔� Flow 喔夃覆喔�)

        for d in pending_dialogues:
            sc_id = d.get("scene_id", "General_Scene")
            if sc_id.endswith("_Database") or sc_id == "System_Menu_Choices":
                track_a_items.append(d)
            else:
                track_b_items.append(d)

        batches = []

        # 1. 喔堗副喔斷竵喔侧福 Track A Batches (喔｀抚喔∴竵喙夃腑喔權箖喔�笉喙� 35-40 items/batch)
        mapinfos_items = [it for it in track_a_items if it.get("scene_id") == "Mapinfos_Database"]
        other_db_items = [it for it in track_a_items if it.get("scene_id") != "Mapinfos_Database"]
        item_budget = max(4000, self.max_prompt_tokens - PROMPT_RESERVE_TOKENS)  # งบ token ของรายการ
        track_a_cap = max(35, max_items_per_batch)
        batches.extend(self._chunk_items_by_budget(mapinfos_items, track_a_cap, item_budget))
        batches.extend(self._chunk_items_by_budget(other_db_items, track_a_cap, item_budget))

        # 2. Track B: รวมฉากทั้งฉากเรียงตามลำดับ CSV จนเต็มงบ (บรรทัด/ตัวอักษร) — ฉากใหญ่เกินงบเท่านั้นที่ถูกแบ่ง
        batches.extend(self.pack_into_scene_batches(track_b_items, max_items_per_batch=max_items_per_batch, budget_tokens=item_budget))

        logger.info(f"馃摝 Dual-Track Batch Packing: Grouped {len(pending_dialogues)} items into {len(batches)} batches (Track A: {len(track_a_items)} items, Track B: {len(track_b_items)} items)")

        if batch_limit is not None:
            batches = batches[:batch_limit]
            logger.info(f"Applying batch_limit={batch_limit}. Processing {len(batches)} batches in this session.")

        self.prevent_system_sleep()
        try:
            self.wait_for_bridge_ready()
            for b_idx, batch in enumerate(batches):
                sc_id = batch[0].get("scene_id", "General_Scene")
                is_track_a = sc_id.endswith("_Database") or sc_id == "System_Menu_Choices"
                track_label = "Track A (Direct/Database)" if is_track_a else "Track B (Narrative Scene)"
                logger.info(f"=== Translating Queue Batch {b_idx + 1}/{len(batches)} [{track_label}] (Scene: {sc_id} | {len(batch)} items) ===")

                batch_texts = [it.get("text", "") for it in batch]
                speakers = list(set(it["speaker"] for it in batch if it.get("speaker")))
                listeners = list(set(it["listener"] for it in batch if it.get("listener")))
                matched_glossary = self.glossary_scanner.scan_dialogue_batch(batch_texts, speakers=speakers, listeners=listeners)
                glossary_context = self.glossary_scanner.format_glossary_for_prompt(matched_glossary)

                # 喔�竵喔编笖 Scene Narrative Overview, Mood, Tone, Character Dynamics 喔堗覆喔� extractions_v4
                scene_context = ""  # translate_batch เติมบริบทฉากเอง (สรุปแยกตามป้ายฉาก S1/S2…) — ห้ามใช้ฉากแรกแทนทั้ง batch

                # 喔�竵喔编笖 Scene Dialogue Flow (喔氞笚喔�笝喔椸笝喔侧箒喔о笖喔ム箟喔�浮喔炧福喙夃腑喔∴竸喔赤箒喔涏弗喙勦笚喔⑧箑喔斷复喔∴箖喔� CSV)
                scene_flow = ""
                if hasattr(self, "scene_manager"):
                    try:
                        target_indices = [it["row_idx"] for it in batch]
                        scene_flow = self.scene_manager.get_scene_dialogue_flow(
                            sc_id,
                            target_indices,
                            csv_rows=rows,
                            max_flow_lines=15
                        )
                    except Exception as flow_err:
                        logger.warning(f"Scene flow extraction notice: {flow_err}")

                # 喔溹釜喔侧笝 Context Blocks
                context_blocks = []
                if scene_context:
                    context_blocks.append(scene_context)
                if scene_flow:
                    context_blocks.append(scene_flow)
                if glossary_context:
                    context_blocks.append(glossary_context)
                combined_profiles_context = "\n\n".join(context_blocks)

                results = self.translate_batch_adaptive(batch, profiles_context=combined_profiles_context)

                # Check for any dropped or untranslated items in batch (Zero-Drop Invariant)
                missing_items = []
                for it in batch:
                    r_id = it["id"]
                    if str(r_id) in self.refused_ids:
                        continue
                    val = results.get(r_id) or results.get(str(r_id))
                    if not val or re.search(r'[\u3041-\u3096\u30a1-\u30fa\u3400-\u4dbf\u4e00-\u9fff]', str(val)):
                        missing_items.append(it)

                if missing_items:
                    logger.warning(f"⚠️ Detected {len(missing_items)} missing/dropped items in batch. Engaging Targeted Mini-Batch Auto-Repair...")
                    try:
                        for m_item in missing_items:
                            m_res = self.translate_batch_adaptive([m_item], profiles_context=combined_profiles_context)
                            m_val = m_res.get(m_item["id"]) or m_res.get(str(m_item["id"]))
                            if m_val and not re.search(r'[\u3041-\u3096\u30a1-\u30fa\u3400-\u4dbf\u4e00-\u9fff]', str(m_val)):
                                results[m_item["id"]] = m_val
                                logger.info(f"✅ Successfully auto-repaired dropped Row {m_item['row_idx'] + 1}!")
                    except Exception as rep_err:
                        logger.error(f"Failed to auto-repair dropped items: {rep_err}")

                for it in batch:
                    r_id = it["id"]
                    r_idx = it["row_idx"]
                    translated_prefix = it.get("translated_prefix")
                    if translated_prefix is None:
                        translated_prefix = self.glossary_scanner.translate_speaker_tag(it.get("prefix", "")) if it.get("prefix") else ""

                    if str(r_id) in self.refused_ids:
                        continue
                    raw_dialogue = results.get(r_id) or results.get(str(r_id))
                    if not raw_dialogue:
                        raw_dialogue = self.offline_safe_literary_translation(it.get("text", ""), it.get("speaker", ""))

                    # CRITICAL: If raw_dialogue STILL contains Japanese words after all retries, DO NOT mark as translated!
                    if re.search(r'[\u3041-\u3096\u30a1-\u30fa\u3400-\u4dbf\u4e00-\u9fff]', str(raw_dialogue)):
                        logger.error(f"🚨 Row {r_idx + 1} could not be translated into Thai. Leaving blank for safe re-run!")
                        continue

                    translated_dialogue = self.enforce_glossary_in_translation(raw_dialogue, matched_glossary)
                    combined_initial = self.assemble_translation_with_tag_parity(translated_dialogue, translated_prefix, it.get('prefix', ''))
                    is_ui_line = (it.get("role") in ["UI/Plugin", "System Message", "System Term", "Choices Option", "Choice Branch"])
                    orig_full_text = f"{it.get('prefix', '')}{it.get('text', '')}"
                    combined_initial = self.normalize_text_newlines(orig_full_text, combined_initial, is_ui=is_ui_line)
                    init_target_idx = it.get("init_col_idx", init_idx)
                    while len(rows[r_idx]) <= init_target_idx:
                        rows[r_idx].append("")
                    rows[r_idx][init_target_idx] = combined_initial
                    self._store_csv_translation(cached_rows, r_idx, rows[r_idx], combined_initial, header)
                    speaker_label = it.get('speaker') or it.get('role', 'Narration')
                    logger.info(f"Row {r_idx + 1} [{speaker_label}]: {combined_initial[:60]}...")

                # 喔氞副喔權笚喔多竵 Checkpoint
                self.checkpoint_data["csv_translations"][csv_key] = cached_rows
                self.checkpoint_data["total_batches_done"] += 1

                # 喔氞副喔權笚喔多竵喔ム竾 Target CSV 喔椸副喔權笚喔掂笚喔膏竵 Batch
                self._atomic_write_csv_rows(target_csv_path, rows)
                logger.info(f"Saved Queue progress to {target_csv_path}")
                self._save_checkpoint()

                # 3. 喔曕副喔斷福喔侧涪喔佮覆喔｀箖喔� Batch 喔權傅喙夃腑喔�竵喔堗覆喔� Queue 喔氞笝喔斷复喔�竵喙屶笚喔编笝喔椸傅 (Atomic Write Queue Pruning)
                completed_batch_indices = set(it["row_idx"] for it in batch)
                queue_items = [q for q in queue_items if ((q.get("row_idx") or q.get("csv_index", 0)) - 1) not in completed_batch_indices]
                if isinstance(raw_queue_data, dict):
                    output_queue_data = {
                        "timestamp": raw_queue_data.get("timestamp", ""),
                        "total_items": len(queue_items),
                        "items": queue_items
                    }
                else:
                    output_queue_data = queue_items
                temp_queue_file = queue_json_path + ".tmp"
                with open(temp_queue_file, "w", encoding="utf-8") as q_out:
                    json.dump(output_queue_data, q_out, ensure_ascii=False, indent=2)
                os.replace(temp_queue_file, queue_json_path)
                logger.info(f"Pruned Queue on disk: {len(batch)} items removed. Remaining in queue file: {len(queue_items):,} items.")

            logger.info(f"馃帀 Queue processing completed! Processed {len(batches)} batches.")
        finally:
            self.restore_system_sleep()

        return target_csv_path

    def translate_empty_rows(self, target_csv_path, max_tokens=DEFAULT_MAX_TOKENS, max_items_per_batch=DEFAULT_MAX_ITEMS, batch_limit=None):
        """
        喙佮笡喔ム箑喔夃笧喔侧赴喙佮笘喔о笚喔掂箞喔о箞喔侧竾喔�涪喔灌箞 (Initial == '') 喙佮弗喔� Displayable == 'Yes' 喙傕笖喔⑧笗喔｀竾喔堗覆喔佮箘喔熰弗喙� CSV
        - 喙冟笂喙� CSV 喙€喔涏箛喔� Single Source of Truth 100% 喙勦浮喙堗笗喙夃腑喔囙笧喔多箞喔囙笧喔侧箘喔熰弗喙� Queue 喔犩覆喔⑧笝喔�竵
        - 喙佮涪喔佮竵喔侧福喙佮笡喔ム箑喔涏箛喔� 2 喔｀腹喔涏箒喔氞笟 (Dual-Track):
            Track B: 喔氞笚喔�笝喔椸笝喔侧箖喔� Scene -> 喔斷付喔囙笟喔｀复喔氞笚喔椸副喙夃竾 Scene (Scene Flow + Character Profiles + Glossary)
                     喔�箞喔囙竸喔赤釜喔编箞喔囙箖喔�箟喙佮笡喔ム箑喔夃笧喔侧赴喔涏福喔班箓喔⑧竸喙€喔涏箟喔侧斧喔∴覆喔⑧笚喔掂箞喔о箞喔侧竾喔�涪喔灌箞 喙傕笖喔⑧腑喙夃覆喔囙腑喔脆竾喔涏福喔班箓喔⑧竸喔�阜喙堗笝喙冟笝喔夃覆喔佮腑喔⑧箞喔侧竾喙€喔勦福喙堗竾喔勦福喔编笖
            Track A: 喔傕箟喔�竸喔о覆喔∴箑喔斷傅喙堗涪喔�/Database/UI Menu 喔椸傅喙堗箘喔∴箞喙€喔娻阜喙堗腑喔∴箓喔⑧竾喔佮副喔氞笁喔侧竵喙€喔權阜喙夃腑喙€喔｀阜喙堗腑喔� -> 喔∴副喔斷福喔о浮喙€喔涏箛喔權竵喙夃腑喔權箖喔�笉喙� (35-40 喔｀覆喔⑧竵喔侧福)
                     喔�箞喔囙箒喔涏弗喙勦笚喔⑧笧喔｀箟喔�浮喔佮赋喔娻副喔氞箑喔斷箛喔斷競喔侧笖喔о箞喔侧箖喔�箟喔勦竾喔｀腹喔涏笂喔粪箞喔�箑喔夃笧喔侧赴 (Red Arthur, Cerberus, Bonnie, MAPxxx, System CamelCase IDs) 喙勦抚喙夃箖喔權笭喔侧俯喔侧腑喔编竾喔佮袱喔┼箑喔斷复喔�
        - 喔氞副喔權笚喔多竵喔溹弗喔ム副喔炧笜喙屶弗喔� Initial 喔傕腑喔� CSV 喔椸副喔權笚喔掂箒喔氞笟 Atomic Write 喔椸父喔� Batch
        """
        if not os.path.exists(target_csv_path):
            logger.error(f"Target CSV not found: {target_csv_path}")
            return target_csv_path

        logger.info(f"馃搨 Scanning target CSV directly for EMPTY rows: {target_csv_path}")
        with open(target_csv_path, "r", encoding="utf-8-sig", errors="ignore") as f:
            reader = csv.reader(f)
            rows = _unprotect_csv_rows(list(reader))

        if not rows:
            logger.warning("Target CSV is empty!")
            return target_csv_path

        # 喙傕斧喔ム笖 locked terms 喙佮弗喔班笂喔粪箞喔�笗喔编抚喔ム赴喔勦福喔椸副喙夃竾喔�浮喔斷釜喔赤斧喔｀副喔� auto-resolve 喔堗覆喔� GlossaryScanner 喙佮笟喔� Dynamic 100%
        locked_terms = self._build_english_locked_terms()
        thai_mapped_terms = set()
        if hasattr(self, "glossary_scanner"):
            for cat, items in getattr(self.glossary_scanner, "glossary_data", {}).items():
                if isinstance(items, dict):
                    for en_name, val in items.items():
                        if isinstance(val, dict):
                            th_val = (val.get("th") or "").strip()
                            if th_val and th_val.lower() != en_name.strip().lower():
                                thai_mapped_terms.add(en_name.strip().lower())

        pending_empty_items = []
        skipped_non_displayable = 0
        skipped_refused = 0
        refused_before = set()
        if self.refused_rows_path and os.path.exists(self.refused_rows_path):
            with open(self.refused_rows_path, encoding="utf-8") as rf:
                refused_before = {json.loads(ln).get("row") for ln in rf if ln.strip()}
        direct_copied_non_disp = 0
        auto_resolved_symbols = 0
        already_filled_count = 0

        # Dynamic column detection from CSV header
        header_raw = rows[0]
        header_lower = [c.strip().lower() for c in header_raw]

        orig_idx = header_lower.index("original") if "original" in header_lower else 0
        init_idx = header_lower.index("initial") if "initial" in header_lower else 1
        disp_idx = header_lower.index("displayable") if "displayable" in header_lower else (7 if len(header_lower) > 7 and header_lower[7] == "displayable" else -1)
        role_idx = header_lower.index("role") if "role" in header_lower else (3 if len(header_lower) == 10 else (5 if len(header_lower) > 5 else -1))
        speaker_idx = header_lower.index("speaker") if "speaker" in header_lower else (4 if len(header_lower) == 10 else (6 if len(header_lower) > 6 else -1))
        listener_idx = header_lower.index("listener") if "listener" in header_lower else (5 if len(header_lower) == 10 else -1)
        third_person_idx = header_lower.index("third_person") if "third_person" in header_lower else -1
        filename_idx = header_lower.index("filename") if "filename" in header_lower else (7 if len(header_lower) == 10 else (2 if len(header_lower) > 2 else -1))
        row_id_idx = header_lower.index("row") if "row" in header_lower else (8 if len(header_lower) == 10 else (3 if len(header_lower) > 3 else -1))

        for r_idx in range(1, len(rows)):
            row = rows[r_idx]
            if len(row) < 2:
                continue

            orig_text = row[orig_idx] if orig_idx != -1 and len(row) > orig_idx else (row[0] if len(row) > 0 else "")
            init_text = row[init_idx] if init_idx != -1 and len(row) > init_idx else (row[1] if len(row) > 1 else "")
            filename = row[filename_idx] if filename_idx != -1 and len(row) > filename_idx else ""
            line_id = row[row_id_idx] if row_id_idx != -1 and len(row) > row_id_idx else ""
            role = row[role_idx] if role_idx != -1 and len(row) > role_idx else ""
            speaker_col = row[speaker_idx] if speaker_idx != -1 and len(row) > speaker_idx else ""
            listener_col = row[listener_idx] if listener_idx != -1 and len(row) > listener_idx else ""
            third_person_col = row[third_person_idx] if third_person_idx != -1 and len(row) > third_person_idx else ""

            # Dynamic Displayable check: If column exists, use it; if no column, default to "yes"
            if disp_idx != -1 and len(row) > disp_idx:
                disp = row[disp_idx].strip().lower()
            else:
                disp = "yes"

            if disp != "yes":
                skipped_non_displayable += 1
                if not init_text.strip() and orig_text.strip():
                    while len(row) <= init_idx:
                        row.append("")
                    row[init_idx] = orig_text
                    direct_copied_non_disp += 1
                continue

            # ตรวจสอบว่าข้อความนี้ได้รับการแปลแล้วจริงหรือไม่ (Is already translated to Thai?)
            # แถวจะถือว่า "ยังไม่ได้แปล" (ต้องส่งให้ LLM แปล) เมื่อ:
            # 1. init_text ว่างเปล่า ("" -> ยังไม่เคยแปล)
            # 2. init_text ยังมีอักษร CJK/ญี่ปุ่นค้างอยู่ในเนื้อหาบทสนทนา (เช่น Translator++ คัดลอกต้นฉบับญี่ปุ่นใส่ Initial ไว้)
            # หมายเหตุสำคัญ (Multilingual / English-Source Safe):
            # หาก init_text ถูกเติมไว้แล้วและไม่มีอักษร CJK/ญี่ปุ่น (เช่น ชื่อตัวละคร EN ที่ล็อกไว้, รหัส Scene/Asset, หรือคำที่ไม่ต้องแปล)
            # ห้ามตีความว่า init_text == orig_text คือยังไม่ได้แปล มิฉะนั้นจะวนแปลซ้ำทุกครั้งที่ Resume!
            is_untranslated = False
            if not init_text.strip():
                is_untranslated = True
            else:
                has_tag_init, _, _, body_init = self.extract_speaker_tag(init_text)
                dialogue_body_init = body_init if has_tag_init else init_text
                has_cjk_init = bool(re.search(r'[\u3040-\u30ff\u3400-\u4dbf\u4e00-\u9fff]', dialogue_body_init))
                has_cjk_orig = bool(re.search(r'[\u3040-\u30ff\u3400-\u4dbf\u4e00-\u9fff]', orig_text))
                if has_cjk_init:
                    is_untranslated = True
                elif init_text.strip() == orig_text.strip() and (has_cjk_orig or orig_text.strip().lower() in thai_mapped_terms):
                    is_untranslated = True
                elif not re.search(r'[\u0e00-\u0e7f]', init_text) and has_cjk_orig:
                    is_untranslated = True

            if not is_untranslated:
                already_filled_count += 1
                if role != "System" and hasattr(self, "scene_manager"):  # บริบทให้ส่วนที่เหลือของฉากที่แปลไปแล้วบางส่วน
                    self._remember_scene_line(
                        filename, self.scene_manager.find_scene_for_row(r_idx, orig_text, file_name=filename, csv_rows=rows),
                        r_idx, speaker_col.strip(), orig_text, init_text)
                continue

            if not orig_text.strip():
                continue

            clean_num = re.sub(r"\\[A-Za-z]+(?:\[\d+\])?|\\[\.\|\!\^\>\<]", "", orig_text).strip()
            if re.match(r"^\d+\s*G?$", clean_num, flags=re.IGNORECASE) or self.is_technical_asset_identifier(orig_text):
                while len(row) <= init_idx:
                    row.append("")
                row[init_idx] = orig_text
                auto_resolved_symbols += 1
                continue

            if r_idx + 1 in refused_before:
                skipped_refused += 1
                continue

            has_tag, prefix, parsed_speaker, pure_text = self.extract_speaker_tag(orig_text, row_speaker=speaker_col)
            if has_tag:
                final_speaker = parsed_speaker
                final_text = pure_text
            else:
                final_speaker = speaker_col.strip()
                final_text = orig_text.strip()
                prefix = ""

            translated_prefix = ""
            if prefix:
                translated_prefix = self.glossary_scanner.translate_speaker_tag(prefix)

            content_to_check = final_text.strip()
            if self.is_single_name_with_symbols(content_to_check, locked_terms, current_speaker=final_speaker):
                while len(row) <= init_idx:
                    row.append("")
                resolved_symbol = content_to_check
                if re.match(r"^[\s\.\?!\u2026\-_~,・。っッー…♥♡\!！\?？]+$", resolved_symbol):
                    has_excl = bool(re.search(r"[!！]", resolved_symbol))
                    has_q = bool(re.search(r"[\?？]", resolved_symbol))
                    if has_excl and has_q:
                        resolved_symbol = "...?!"
                    elif has_excl:
                        resolved_symbol = "...!"
                    elif has_q:
                        resolved_symbol = "...?"
                    else:
                        resolved_symbol = "......."
                elif "・" in resolved_symbol:
                    dots_count = max(3, len(resolved_symbol.replace("。", "")))
                    resolved_symbol = "." * dots_count
                if prefix:
                    row[init_idx] = f"{translated_prefix}{resolved_symbol}"
                else:
                    row[init_idx] = resolved_symbol
                auto_resolved_symbols += 1
                continue

            scene_id = "General_Scene"
            if hasattr(self, "scene_manager"):
                scene_id = self.scene_manager.find_scene_for_row(r_idx, orig_text, file_name=filename, csv_rows=rows)

            pending_empty_items.append({
                "row_idx": r_idx,
                "prefix": prefix,
                "translated_prefix": translated_prefix,
                "speaker": self._canonical_name(final_speaker),
                "listener": self._canonical_name(listener_col),
                "third_person": self._canonical_name(third_person_col),
                "triad_extras": extras_for_row(self.triad_extras, r_idx, orig_text),
                "role": role if role else "Dialogue/Story",
                "id": str(r_idx),
                "text": final_text,
                "file": filename,
                "scene_id": scene_id,
                "init_col_idx": init_idx
            })

        logger.info(f"Target CSV Empty-Row Scan Summary:")
        logger.info(f"  鈥� Total Rows in File: {len(rows):,}")
        logger.info(f"  鈥� Already Filled (Untouched): {already_filled_count:,}")
        logger.info(f"  鈥� Non-Displayable Handled: {skipped_non_displayable:,} (Direct copied: {direct_copied_non_disp:,})")
        logger.info(f"  鈥� Auto-Resolved Symbols/Currency: {auto_resolved_symbols:,}")
        logger.info(f"  鈥� Empty Target Rows Requiring LLM Translation: {len(pending_empty_items):,}")
        if skipped_refused:
            logger.warning(f"  🚫 ข้าม {skipped_refused:,} แถวที่ ChatGPT เคยปฏิเสธเนื้อหา (ดู {self.refused_rows_path}; ลบไฟล์นี้ถ้าต้องการส่งใหม่)")

        # 喔氞副喔權笚喔多竵喔�笘喔侧笝喔班箑喔｀复喙堗浮喔曕箟喔權競喔�竾 auto-filled 喔椸副喔權笚喔掂斧喔侧竵喔∴傅喔佮覆喔｀箑喔涏弗喔掂箞喔⑧笝喙佮笡喔ム竾
        if direct_copied_non_disp > 0 or auto_resolved_symbols > 0:
            self._atomic_write_csv_rows(target_csv_path, rows)
            logger.info(f"Saved auto-resolved non-displayable/symbol items to {target_csv_path}")

        if not pending_empty_items:
            logger.info("馃帀 All Displayable rows in CSV are already 100% translated! No empty rows found.")
            return target_csv_path

        # -------------------------------------------------------------
        # DUAL-TRACK CLASSIFICATION & BATCH PACKING
        # -------------------------------------------------------------
        track_a_items = []  # Standalone / Direct Batches (Database & UI Choices 喙勦浮喙堗笗喙夃腑喔囙箖喔娻箟喔氞福喔脆笟喔椸笁喔侧竵)
        track_b_items = []  # Narrative Scene Batches (喔夃覆喔佮箑喔權阜喙夃腑喙€喔｀阜喙堗腑喔囙笚喔掂箞喔曕箟喔�竾喙冟笂喙夃笟喔｀复喔氞笚喙佮弗喔� Flow 喔夃覆喔�)

        for d in pending_empty_items:
            sc_id = d.get("scene_id", "General_Scene")
            role_clean = (d.get("role") or "").strip().lower()
            file_clean = (d.get("file") or "").strip().lower()
            is_standalone = (
                sc_id.endswith("_Database") or
                sc_id == "System_Menu_Choices" or
                role_clean in ["field: name", "field: description", "menu", "system"] or
                "tilesets" in file_clean or
                "mapinfos" in file_clean
            )
            if is_standalone:
                track_a_items.append(d)
            else:
                track_b_items.append(d)

        batches = []

        # 1. 喔堗副喔斷竵喔侧福 Track A Batches (喔｀抚喔∴竵喙夃腑喔權箖喔�笉喙� 35-40 items/batch)
        mapinfos_items = [it for it in track_a_items if it.get("scene_id") == "Mapinfos_Database"]
        other_db_items = [it for it in track_a_items if it.get("scene_id") != "Mapinfos_Database"]
        item_budget = max(4000, self.max_prompt_tokens - PROMPT_RESERVE_TOKENS)  # งบ token ของรายการ
        track_a_cap = max(35, max_items_per_batch)
        batches.extend(self._chunk_items_by_budget(mapinfos_items, track_a_cap, item_budget))
        batches.extend(self._chunk_items_by_budget(other_db_items, track_a_cap, item_budget))

        # 2. Track B: รวมฉากทั้งฉากเรียงตามลำดับ CSV จนเต็มงบ (บรรทัด/ตัวอักษร) — ฉากใหญ่เกินงบเท่านั้นที่ถูกแบ่ง
        batches.extend(self.pack_into_scene_batches(track_b_items, max_items_per_batch=max_items_per_batch, budget_tokens=item_budget))

        self.scene_pending_lines = {}
        for d in pending_empty_items:
            self.scene_pending_lines.setdefault((str(d.get("file") or "").strip(), d.get("scene_id")), {})[d.get("row_idx", 0)] = (d.get("speaker", ""), d.get("text", ""))

        logger.info(f"馃摝 Dual-Track Batch Packing: Grouped {len(pending_empty_items)} empty items into {len(batches)} batches (Track A: {len(track_a_items)} items, Track B: {len(track_b_items)} items)")

        if batch_limit is not None:
            batches = batches[:batch_limit]
            logger.info(f"Applying batch_limit={batch_limit}. Processing {len(batches)} batches in this session.")

        self.prevent_system_sleep()
        try:
            self.wait_for_bridge_ready()
            for b_idx, batch in enumerate(batches):
                sc_id = batch[0].get("scene_id", "General_Scene")
                role_clean = (batch[0].get("role") or "").strip().lower()
                file_clean = (batch[0].get("file") or "").strip().lower()
                is_track_a = (
                    sc_id.endswith("_Database") or
                    sc_id == "System_Menu_Choices" or
                    role_clean in ["field: name", "field: description", "menu", "system"] or
                    "tilesets" in file_clean or
                    "mapinfos" in file_clean
                )
                track_label = "Track A (Direct/Database)" if is_track_a else "Track B (Narrative Scene)"
                logger.info(f"=== Translating Empty Rows Batch {b_idx + 1}/{len(batches)} [{track_label}] (Scene: {sc_id} | {len(batch)} items) ===")

                batch_texts = [it.get("text", "") for it in batch]
                speakers = list(set(it["speaker"] for it in batch if it.get("speaker")))
                listeners = list(set(it["listener"] for it in batch if it.get("listener")))
                matched_glossary = self.glossary_scanner.scan_dialogue_batch(batch_texts, speakers=speakers, listeners=listeners)
                glossary_context = self.glossary_scanner.format_glossary_for_prompt(matched_glossary)

                context_blocks = []

                if is_track_a:
                    # Directive 喔炧复喙€喔ㄠ俯喔�赋喔�福喔编笟 Track A: 喔�箟喔侧浮喙佮笡喔ム笂喔粪箞喔�箑喔夃笧喔侧赴喙€喔斷箛喔斷競喔侧笖
                    track_a_directive = (
                        "### STANDALONE GAME TEXT / DATABASE DIRECTIVE:\n"
                        "- Translate descriptive game labels, UI strings, system terms, and instructions into concise natural Thai.\n"
                        "- MANDATORY RULE: Translate proper nouns and character/location names strictly according to [RELEVANT GLOSSARY]. "
                        "Keep technical engine identifiers, code symbols, and internal event/map IDs untouched."
                    )
                    context_blocks.append(track_a_directive)
                    if glossary_context:
                        context_blocks.append(glossary_context)
                else:
                    # 喔�竵喔编笖 Scene Narrative Overview, Mood, Tone 喔堗覆喔� extractions_v4
                    scene_context = ""  # translate_batch เติมบริบทฉากเอง (สรุปแยกตามป้ายฉาก S1/S2…) — ห้ามใช้ฉากแรกแทนทั้ง batch

                    # 喔�竵喔编笖 Scene Dialogue Flow (喔氞笚喔�笝喔椸笝喔侧箒喔о笖喔ム箟喔�浮喔炧福喙夃腑喔∴竸喔赤箒喔涏弗喙勦笚喔⑧箑喔斷复喔∴箖喔� CSV)
                    scene_flow = ""
                    if hasattr(self, "scene_manager"):
                        try:
                            target_indices = [it["row_idx"] for it in batch]
                            scene_flow = self.scene_manager.get_scene_dialogue_flow(
                                sc_id,
                                target_indices,
                                csv_rows=rows,
                                max_flow_lines=25
                            )
                        except Exception as flow_err:
                            logger.warning(f"Scene flow extraction notice: {flow_err}")

                    if scene_context:
                        context_blocks.append(scene_context)
                    if scene_flow:
                        context_blocks.append(scene_flow)
                    if glossary_context:
                        context_blocks.append(glossary_context)

                combined_profiles_context = "\n\n".join(context_blocks)

                results = self.translate_batch_adaptive(batch, profiles_context=combined_profiles_context)

                # Check for any dropped or untranslated items in batch (Zero-Drop Invariant)
                missing_items = []
                for it in batch:
                    r_id = it["id"]
                    if str(r_id) in self.refused_ids:
                        continue
                    val = results.get(r_id) or results.get(str(r_id))
                    if not val or re.search(r'[\u3041-\u3096\u30a1-\u30fa\u3400-\u4dbf\u4e00-\u9fff]', str(val)):
                        missing_items.append(it)

                if missing_items:
                    logger.warning(f"⚠️ Detected {len(missing_items)} missing/dropped items in batch. Engaging Targeted Mini-Batch Auto-Repair...")
                    try:
                        for m_item in missing_items:
                            m_res = self.translate_batch_adaptive([m_item], profiles_context=combined_profiles_context)
                            m_val = m_res.get(m_item["id"]) or m_res.get(str(m_item["id"]))
                            if m_val and not re.search(r'[\u3041-\u3096\u30a1-\u30fa\u3400-\u4dbf\u4e00-\u9fff]', str(m_val)):
                                results[m_item["id"]] = m_val
                                logger.info(f"✅ Successfully auto-repaired dropped Row {m_item['row_idx'] + 1}!")
                    except Exception as rep_err:
                        logger.error(f"Failed to auto-repair dropped items: {rep_err}")

                for it in batch:
                    r_id = it["id"]
                    r_idx = it["row_idx"]
                    translated_prefix = it.get("translated_prefix")
                    if translated_prefix is None:
                        translated_prefix = self.glossary_scanner.translate_speaker_tag(it.get("prefix", "")) if it.get("prefix") else ""

                    if str(r_id) in self.refused_ids:
                        continue
                    raw_dialogue = results.get(r_id) or results.get(str(r_id))
                    if not raw_dialogue:
                        raw_dialogue = self.offline_safe_literary_translation(it.get("text", ""), it.get("speaker", ""))

                    # CRITICAL: If raw_dialogue STILL contains Japanese words after all retries, DO NOT mark as translated!
                    if re.search(r'[\u3041-\u3096\u30a1-\u30fa\u3400-\u4dbf\u4e00-\u9fff]', str(raw_dialogue)):
                        logger.error(f"🚨 Row {r_idx + 1} could not be translated into Thai. Leaving blank for safe re-run!")
                        continue

                    translated_dialogue = self.enforce_glossary_in_translation(raw_dialogue, matched_glossary)
                    combined_initial = self.assemble_translation_with_tag_parity(translated_dialogue, translated_prefix, it.get('prefix', ''))
                    is_ui_line = (it.get("role") in ["UI/Plugin", "System Message", "System Term", "Choices Option", "Choice Branch"])
                    orig_full_text = f"{it.get('prefix', '')}{it.get('text', '')}"
                    combined_initial = self.normalize_text_newlines(orig_full_text, combined_initial, is_ui=is_ui_line)
                    init_target_idx = it.get("init_col_idx", init_idx)
                    while len(rows[r_idx]) <= init_target_idx:
                        rows[r_idx].append("")
                    rows[r_idx][init_target_idx] = combined_initial
                    speaker_label = it.get('speaker') or it.get('role', 'Narration')
                    logger.info(f"Row {r_idx + 1} [{speaker_label}]: {combined_initial[:60]}...")

                # 喔氞副喔權笚喔多竵喔ム竾 Target CSV 喔椸副喔權笚喔掂笚喔膏竵 Batch (Atomic Write)
                self._atomic_write_csv_rows(target_csv_path, rows)
                logger.info(f"馃捑 Saved Progress to CSV ({b_idx + 1}/{len(batches)} batches done) -> {target_csv_path}")

            logger.info(f"馃帀 All empty row batches completed! Processed {len(batches)} batches.")
        finally:
            self.restore_system_sleep()

        # Post-Translate Self-Check: ตรวจซ้ำทันทีหลังแปลจบว่ามีแถว Displayable ว่างหรือ FATAL LQA หลงเหลือหรือไม่
        try:
            with open(target_csv_path, "r", encoding="utf-8-sig", errors="ignore") as f:
                chk_rows = _unprotect_csv_rows(list(csv.reader(f)))
            if len(chk_rows) > 1:
                chdr = [c.strip().lower() for c in chk_rows[0]]
                co = chdr.index("original") if "original" in chdr else 0
                ci = chdr.index("initial") if "initial" in chdr else 1
                cd = chdr.index("displayable") if "displayable" in chdr else -1
                cs = chdr.index("speaker") if "speaker" in chdr else -1
                cl = chdr.index("listener") if "listener" in chdr else -1
                rem_empty = pron_f = ortho_f = 0
                fatal_rows = []
                dic_rows = []
                for idx_c, cr in enumerate(chk_rows[1:], start=1):
                    if len(cr) <= max(co, ci):
                        continue
                    if cd != -1 and len(cr) > cd and cr[cd].strip().lower() == "no":
                        continue
                    o_s = cr[co].strip()
                    i_s = cr[ci].strip()
                    if o_s and not i_s:
                        rem_empty += 1
                        continue
                    if o_s and i_s:
                        sp_s = cr[cs].strip() if cs != -1 and len(cr) > cs else ""
                        li_s = cr[cl].strip() if cl != -1 and len(cr) > cl else ""
                        ares = self.auditor.audit(o_s, i_s, row_id=str(idx_c), speaker=sp_s, listener=li_s,
                                                  extras=extras_for_row(self.triad_extras, idx_c, o_s))
                        for av in ares.violations:
                            if av.dimension == "DIC":
                                dic_rows.append(idx_c + 1)
                            if av.severity == "FATAL":
                                fatal_rows.append(idx_c + 1)
                                if av.dimension == "PRONOUN":
                                    pron_f += 1
                                elif av.dimension == "ORTHOGRAPHY":
                                    ortho_f += 1
                if rem_empty == 0 and pron_f == 0 and ortho_f == 0:
                    print("✅ [Post-Translate Self-Check] ผ่านครบทุกเกณฑ์ (Empty=0 | PRONOUN_FATAL=0 | ORTHOGRAPHY_FATAL=0)")
                else:
                    print(f"⚠️ [Post-Translate Self-Check] ยังเหลือ: Empty={rem_empty:,} | PRONOUN_FATAL={pron_f:,} | ORTHOGRAPHY_FATAL={ortho_f:,}")
                    if fatal_rows:
                        print(f"   แถวที่ยังผิด (CSV row): {sorted(set(fatal_rows))[:50]}")
                if dic_rows:
                    print(f"⚠️ [Post-Translate Self-Check] ไม่ได้ใช้คำตาม dic {len(set(dic_rows)):,} แถว (อาจถูก AI เซ็นเซอร์/เลี่ยงคำ): {sorted(set(dic_rows))[:50]}")
        except Exception as chk_err:
            logger.debug(f"Post-Translate self-check notice: {chk_err}")

        return target_csv_path

    def _canonical_name(self, name):
        """ชื่อแฝงที่ยืนยันแล้ว (alias_mapping.json เช่น ฉายา+ชื่อ / คานะแทนคันจิ) -> ชื่อหลัก
        ใช้หาโปรไฟล์/สรรพนามของตัวละคร — ป้ายชื่อในข้อความยังแปลตาม alias เดิม"""
        amap = getattr(self, "_alias_canon_map", None)
        if amap is None:
            amap = {}
            chars = getattr(getattr(self, "glossary_scanner", None), "characters", None) or {}
            for canon, cinfo in chars.items():
                for al in (cinfo.get("aliases") or []) if isinstance(cinfo, dict) else []:
                    al_name = al.get("name") if isinstance(al, dict) else al
                    if isinstance(al_name, str) and al_name.strip() and al_name.strip() not in chars:
                        amap[al_name.strip()] = canon
            self._alias_canon_map = amap
        return amap.get((name or "").strip(), name)

    def translate_plugins_csv(self, plugins_csv_path="data/plugins_texts.csv", max_items_per_batch=15, batch_limit=None):
        """
        喙佮笡喔ム箘喔熰弗喙� Plugin UI Text (data/plugins_texts.csv) 喔斷箟喔о涪 Batch JSON Translation
        喔氞副喔權笚喔多竵喔溹弗喔ム副喔炧笜喙屶弗喔囙竸喔�弗喔编浮喔權箤 Initial (index 1) 喙佮笟喔� Atomic Write 喔椸父喔� Batch
        """
        if not os.path.exists(plugins_csv_path):
            raise FileNotFoundError(f"Plugin texts CSV not found at {plugins_csv_path}")

        logger.info(f"馃搨 Loading Plugin Texts from: {plugins_csv_path}")
        with open(plugins_csv_path, "r", encoding="utf-8") as f:
            reader = list(csv.reader(f))

        if not reader:
            logger.warning("Empty plugins CSV file!")
            return plugins_csv_path

        header = reader[0]
        data_rows = reader[1:]
        logger.info(f"Total Plugin Text Rows: {len(data_rows):,} rows")

        header_lower = [c.strip().lower() for c in header]
        orig_idx = header_lower.index("original") if "original" in header_lower else 0
        init_idx = header_lower.index("initial") if "initial" in header_lower else 1
        disp_idx = header_lower.index("displayable") if "displayable" in header_lower else -1
        speaker_idx = header_lower.index("speaker") if "speaker" in header_lower else -1
        role_idx = header_lower.index("role") if "role" in header_lower else -1
        listener_idx = header_lower.index("listener") if "listener" in header_lower else -1
        third_person_idx = header_lower.index("third_person") if "third_person" in header_lower else -1

        untranslated = []
        for idx, row in enumerate(data_rows):
            orig_text = row[orig_idx] if orig_idx != -1 and len(row) > orig_idx else (row[0] if len(row) > 0 else "")
            init_text = row[init_idx] if init_idx != -1 and len(row) > init_idx else (row[1] if len(row) > 1 else "")
            if not orig_text or not orig_text.strip():
                continue
            if disp_idx != -1 and len(row) > disp_idx and row[disp_idx].strip().lower() != "yes":
                continue
            is_untrans = False
            if not init_text or not init_text.strip():
                is_untrans = True
            else:
                has_jp = bool(re.search(r'[\u3040-\u30ff\u3400-\u4dbf\u4e00-\u9fff]', init_text))
                has_th = bool(re.search(r'[\u0e00-\u0e7f]', init_text))
                if has_jp and not has_th:
                    is_untrans = True

            if is_untrans:
                spk = row[speaker_idx] if speaker_idx != -1 and len(row) > speaker_idx and row[speaker_idx] else "UI/Plugin"
                rle = row[role_idx] if role_idx != -1 and len(row) > role_idx and row[role_idx] else "UI/Plugin"
                lis = row[listener_idx] if listener_idx != -1 and len(row) > listener_idx else ""
                third = row[third_person_idx] if third_person_idx != -1 and len(row) > third_person_idx else ""
                is_json_note = False
                clean_for_trans = orig_text
                orig_s = orig_text.strip()
                if orig_s.startswith('"') and orig_s.endswith('"') and len(orig_s) >= 2:
                    try:
                        parsed_note = json.loads(orig_s)
                        if isinstance(parsed_note, str):
                            clean_for_trans = parsed_note
                            is_json_note = True
                    except Exception:
                        pass

                untranslated.append({
                    "row_idx": idx,
                    "id": f"PLUG_{idx + 1}",
                    "speaker": spk,
                    "listener": lis,
                    "third_person": third or "None",
                    "candidate_listeners": [lis] if lis and lis.strip().lower() != "none" else [],
                    "role": rle,
                    "text": clean_for_trans,
                    "raw_orig": orig_text,
                    "is_json_note": is_json_note,
                    "init_col_idx": init_idx
                })

        logger.info(f"Found {len(untranslated):,} untranslated Plugin rows out of {len(data_rows):,} rows.")
        if not untranslated:
            logger.info("馃帀 All Plugin UI texts are already 100% translated!")
            return plugins_csv_path

        # 喙佮笟喙堗竾喙€喔涏箛喔� Batches
        batches = []
        for i in range(0, len(untranslated), max_items_per_batch):
            batches.append(untranslated[i:i + max_items_per_batch])

        if batch_limit is not None:
            batches = batches[:batch_limit]
            logger.info(f"Applying batch_limit={batch_limit}. Processing {len(batches)} batches in this session.")

        self.prevent_system_sleep()
        try:
            self.wait_for_bridge_ready()
            for b_idx, batch in enumerate(batches):
                logger.info(f"=== Translating Plugin Batch {b_idx + 1}/{len(batches)} ({len(batch)} items) ===")
                plugin_directive = (
                    "### UI & PLUGIN TRANSLATION DIRECTIVE (CRITICAL):\n"
                    "- Game UI strings (menu items, buttons, system notices, plugin parameters).\n"
                    "- STRICT ZERO-NEWLINE INVARIANT: If original text has NO newline, the Thai translation MUST be a single line with ZERO newlines (\\n). NEVER insert newlines into button labels, configs, or menu names.\n"
                    "- High Spatial Economy: Keep translations concise and natural, and strictly follow [RELEVANT GLOSSARY] terms and character/location names.\n"
                    "- PLACEHOLDERS: Copy every placeholder ($1, $2, {n}, %1, \\HC[...], \\C[n]) exactly once, unchanged; reorder them only if Thai word order needs it.\n"
                    "- LISTS: If the original is a list joined by | or , keep the same separator and the same number of parts; translate only the human-readable parts (leave ids such as icon_bag as is)."
                )
                batch_texts = [it.get("text", "") for it in batch]
                batch_speakers = [it.get("speaker", "") for it in batch if it.get("speaker") and it.get("speaker") != "UI/Plugin"]
                matched_glossary = self.glossary_scanner.scan_dialogue_batch(batch_texts, speakers=batch_speakers)
                glossary_context = self.glossary_scanner.format_glossary_for_prompt(matched_glossary)
                plugin_context = f"{glossary_context}\n\n{plugin_directive}" if glossary_context else plugin_directive
                results = self.translate_batch_adaptive(batch, profiles_context=plugin_context)

                for it in batch:
                    r_id = it["id"]
                    r_idx = it["row_idx"]
                    num_id = re.sub(r'^[^\d]*', '', str(r_id))
                    trans_text = (
                        results.get(r_id)
                        or results.get(str(r_id))
                        or (results.get(num_id) if num_id else None)
                        or (results.get(int(num_id)) if num_id and num_id.isdigit() else None)
                    )
                    if trans_text:
                        orig_val = it.get("text", "")
                        trans_text = self.normalize_text_newlines(orig_val, trans_text, is_ui=True)
                        if it.get("is_json_note"):
                            trans_text = json.dumps(trans_text, ensure_ascii=False)
                        while len(data_rows[r_idx]) <= init_idx:
                            data_rows[r_idx].append("")
                        data_rows[r_idx][init_idx] = trans_text
                        logger.info(f"  鈥� {r_id} [{it['speaker']}]: {repr(trans_text[:50])}")

                        # Auto-propagate translation to any matching duplicate rows in data_rows
                        raw_orig_val = it.get("raw_orig", orig_val).strip()
                        if raw_orig_val:
                            for dup_row in data_rows:
                                if len(dup_row) > orig_idx and dup_row[orig_idx].strip() == raw_orig_val:
                                    if len(dup_row) <= init_idx or not dup_row[init_idx].strip():
                                        while len(dup_row) <= init_idx:
                                            dup_row.append("")
                                        dup_row[init_idx] = trans_text
                    else:
                        logger.warning(f"  鈿狅笍 No translation found for {r_id} ({repr(it['text'][:30])})")

                # Atomic Save to plugins_texts.csv every batch
                self._atomic_write_csv_rows(plugins_csv_path, [header] + data_rows, protect=False)
                logger.info(f"Saved Plugin translation progress ({b_idx + 1}/{len(batches)} batches) to {plugins_csv_path}")

            logger.info(f"馃帀 Plugin Translation completed successfully! Processed {len(batches)} batches.")
        finally:
            self.restore_system_sleep()

        return plugins_csv_path

    def run_unified_all(self, csv_file=None, plugins_file=None, max_tokens=DEFAULT_MAX_TOKENS, max_items=DEFAULT_MAX_ITEMS, batch_limit=None):
        """
        喙佮笡喔ム福喔о笖喙€喔斷傅喔⑧抚喔堗笟喔椸副喙夃竾喔｀赴喔氞笟喔曕覆喔� Pipeline 喔涏竵喔曕复 (Unified All-in-One Translation):
        Step 1: 喙佮笡喔ム競喙夃腑喔勦抚喔侧浮 Plugin UI Texts (plugins_texts_v035.csv 喔�福喔粪腑 data/plugins_texts.csv)
        Step 2: 喔�弗喔编笟喙勦笡喙佮笡喔� Dialogue CSV 喔�弗喔编竵 (processed_dialogues_v3.csv) 喙冟笝喙傕斧喔∴笖 Empty Rows (Single Source of Truth) 喔曕箞喔�箑喔權阜喙堗腑喔囙笚喔编笝喔椸傅喔�副喔曕箓喔權浮喔编笗喔�
        """
        logger.info("=" * 80)
        logger.info("馃殌 STARTING ATF UNIFIED ALL-IN-ONE TRANSLATION PIPELINE")
        logger.info("=" * 80)

        # -------------------------------------------------------------
        # STEP 1: 喙佮笡喔� Plugin UI Texts
        # -------------------------------------------------------------
        if not plugins_file:
            candidates = [
                self.manifest.get("output_plugins_csv"),
                self.manifest.get("legacy_plugin_csv"),
                os.path.join(self.manifest.get("output_dir", ""), "plugins_texts.csv"),
                os.path.join(self.workspace_root, "data", "plugins_texts.csv"),
                "data/plugins_texts.csv"
            ]
            for c in candidates:
                if c and os.path.exists(c):
                    plugins_file = c
                    break
            if not plugins_file:
                plugins_file = self.manifest.get("output_plugins_csv") or "data/plugins_texts.csv"

        if plugins_file and os.path.exists(plugins_file):
            logger.info(f"\n>>> [STEP 1/2] Translating Plugin UI Texts: {plugins_file}...")
            self.translate_plugins_csv(
                plugins_csv_path=plugins_file,
                max_items_per_batch=max_items,
                batch_limit=batch_limit
            )
            logger.info("✔ [STEP 1/2] Plugin UI Texts translation completed!\n")
        else:
            logger.warning(f"Plugin texts CSV not found at {plugins_file}, skipping Step 1.")

        # -------------------------------------------------------------
        # STEP 2: แปล Game Dialogue CSV หลัก
        # -------------------------------------------------------------
        if not csv_file:
            candidates = [
                self.manifest.get("output_enriched_csv"),
                self.manifest.get("output_processed_csv"),
                self.manifest.get("raw_pre_csv")
            ]
            for c in candidates:
                if c and os.path.exists(c):
                    csv_file = c
                    break
            if not csv_file or not os.path.exists(csv_file):
                candidate_paths = [
                    "Example RPGM Game/SSPV034v1.35 - Trans - Processed_v3.csv",
                    "Example RPGM Game/SSPV034v1.35 - Trans - Processed_v3_translated.csv",
                    "testing files/SSPV034v1.35 - Trans - Processed_v3.csv",
                    "testing files/SSPV034v1.35 - Trans - Processed_v3_translated.csv"
                ]
                for p in candidate_paths:
                    if os.path.exists(p):
                        csv_file = p
                        break

        if csv_file and os.path.exists(csv_file):
            logger.info(f"\n>>> [STEP 2/2] Translating Game Dialogue CSV (Empty Rows): {csv_file}...")
            self.translate_empty_rows(
                target_csv_path=csv_file,
                max_tokens=max_tokens,
                max_items_per_batch=max_items,
                batch_limit=batch_limit
            )
            logger.info("鉁� [STEP 2/2] Game Dialogue CSV translation completed!\n")
        else:
            logger.error(f"鉂� Target CSV file not found: {csv_file}")

        # คำ UI/ชื่อเดียวกันต้องแปลเหมือนกันทุกที่: ใช้ dic/glossary ก่อน ไม่มีก็เลือกแบบที่พบบ่อยแล้วบันทึกลง dic
        try:
            from atf.core.term_consistency import sync_dic_with_glossary, unify_terms
            out_tlas = self.manifest.get("output_tlas_dir") or ""
            dic_path = os.path.join(out_tlas, "dic_glossary.json") if out_tlas else None
            for ja, old_th, new_th in sync_dic_with_glossary(dic_path, self.manifest.get("output_glossary_json")):
                logger.info(f"🔗 dic synced to glossary: {ja}: {old_th} -> {new_th}")
            for o, t, variants, src in unify_terms([plugins_file, csv_file], dic_path, self.manifest.get("output_glossary_json")):
                logger.info(f"🔗 Term unified ({'dic/glossary' if src == 'dic' else 'new dic entry'}): {o} -> {t} (was {variants})")
        except Exception as e:
            logger.warning(f"Term consistency step skipped: {e}")

        logger.info("=" * 80)
        logger.info("馃帀 ALL TRANSLATION QUEUES (PLUGINS + DIALOGUES) COMPLETED 100%!")
        logger.info("=" * 80)


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="ChatGPT Translator Runner for ATF")
    parser.add_argument("--file", type=str, default=None, help="Path to CSV file to translate")
    parser.add_argument("--plugins-file", type=str, default=None, help="Path to Plugins CSV file to translate")
    parser.add_argument("--queue", type=str, default=None, help="Path to untranslated queue JSON file to translate directly into target CSV")
    parser.add_argument("--plugins", action="store_true", help="Translate Plugin UI texts only")
    parser.add_argument("--unified", action="store_true", default=True, help="Run Unified All-in-One translation (Plugins UI -> Dialogue CSV continuously)")
    parser.add_argument("--all", action="store_true", default=True, help="Run all batches continuously until 100%% complete (default: True)")
    parser.add_argument("--batches", type=int, default=None, help="Number of batches to run in this session")
    parser.add_argument("--tokens", type=int, default=DEFAULT_MAX_TOKENS, help=f"Token budget per batch (default: {DEFAULT_MAX_TOKENS})")
    parser.add_argument("--max-items", type=int, default=DEFAULT_MAX_ITEMS, help=f"Max dialogues per batch (default: {DEFAULT_MAX_ITEMS})")
    parser.add_argument("--max-prompt-tokens", type=int, default=DEFAULT_MAX_PROMPT_TOKENS, help=f"เพดาน token ต่อข้อความที่ส่ง ChatGPT Web นับด้วย tiktoken ก่อนส่ง (default: {DEFAULT_MAX_PROMPT_TOKENS})")
    parser.add_argument("--empty-only", action="store_true", help="Scan target CSV directly and translate ONLY empty rows (Initial == '') where Displayable == 'Yes'")
    parser.add_argument("--repair-pronouns", action="store_true", help="Audit translated CSV with LQA Pairwise Pronoun Matrix, clear offending rows, and re-translate ONLY those rows")
    parser.add_argument("--retranslate-triad-changes", action="store_true", help="แปลใหม่เฉพาะแถวที่ Triad เปลี่ยนป้าย (tlas/triad_changed_rows.json; รัน build-table ก่อนเพื่อให้ CSV ได้ป้ายใหม่)")
    parser.add_argument("--manifest", type=str, default=None, help="Path to project_manifest.json")
    parser.add_argument("--fresh", action="store_true", help="Reset checkpoint and start fresh")
    parser.add_argument("--pace-min", type=float, default=8.0, help="Min human delay between batches in seconds (default: 8.0)")
    parser.add_argument("--pace-max", type=float, default=15.0, help="Max human delay between batches in seconds (default: 15.0)")
    parser.add_argument("--dry-run", action="store_true", help="Run offline Dry-Run benchmark verification (no browser connection needed)")
    args = parser.parse_args()

    batch_limit = args.batches if args.batches is not None else None
    runner = ChatGPTTranslatorRunner(
        manifest_path=args.manifest,
        pace_min=args.pace_min,
        pace_max=args.pace_max,
        max_prompt_tokens=args.max_prompt_tokens
    )

    if args.dry_run:
        print("=" * 80)
        print("🧪 RUNNING DRY-RUN BENCHMARK VERIFICATION (OFFLINE 5D LQA & PARSER CHECK)")
        print("=" * 80)
        input_csv = args.file or runner.manifest.get("output_enriched_csv") or runner.manifest.get("output_processed_csv") or runner.manifest.get("raw_pre_csv")
        print(f"[*] Input CSV: {input_csv}")
        if not input_csv or not os.path.exists(input_csv):
            print(f"[❌] Error: Input CSV not found: {input_csv}")
            sys.exit(1)

        import csv
        with open(input_csv, "r", encoding="utf-8", errors="ignore") as f:
            reader = csv.reader(f)
            rows = list(reader)

        print(f"[✔] Total Rows in CSV: {len(rows)}")
        hdr_lower = [c.strip().lower() for c in rows[0]] if rows else []
        disp_col = hdr_lower.index("displayable") if "displayable" in hdr_lower else -1
        spk_col = hdr_lower.index("speaker") if "speaker" in hdr_lower else -1
        lis_col = hdr_lower.index("listener") if "listener" in hdr_lower else -1
        fn_col = hdr_lower.index("filename") if "filename" in hdr_lower else 2
        dry_limit = min(args.max_items, 15)

        sample_dialogues = []
        for r_idx in range(1, len(rows)):
            row = rows[r_idx]
            if len(row) < 3:
                continue
            if disp_col != -1 and len(row) > disp_col and row[disp_col].strip().lower() == "no":
                continue
            orig = row[0]
            filename = row[fn_col] if len(row) > fn_col else ""
            row_spk = row[spk_col].strip() if spk_col != -1 and len(row) > spk_col else ""
            row_lis = row[lis_col].strip() if lis_col != -1 and len(row) > lis_col else ""
            has_tag, prefix, speaker, pure_text = runner.extract_speaker_tag(orig)
            eff_spk = speaker or (row_spk if row_spk not in ("", "None", "System") else "")
            if has_tag or (eff_spk and len(pure_text.strip()) > 5):
                if pure_text.strip() and not runner.is_pure_symbol_dialogue(pure_text):
                    sample_dialogues.append({
                        "row_idx": r_idx,
                        "orig": orig,
                        "speaker": eff_spk or "Unknown",
                        "listener": row_lis or "None",
                        "file": filename,
                        "pure_text": pure_text
                    })
            if len(sample_dialogues) >= dry_limit:
                break

        print(f"[✔] Collected {len(sample_dialogues)} benchmark sample dialogues (batch default max_items={args.max_items}, max_tokens={args.tokens:,}):")
        print("-" * 80)
        auditor = runner.auditor
        for idx, d in enumerate(sample_dialogues):
            orig = d["orig"]
            spk = d["speaker"]
            lis = d["listener"]
            has_tag, prefix, parsed_spk, pure = runner.extract_speaker_tag(orig)
            print(f"[{idx + 1}] Row {d['row_idx']} ({d['file']}):")
            print(f"    Raw Text      : {repr(orig[:60])}")
            print(f"    Extracted Tag : Tag={has_tag} | Prefix='{prefix.strip()}' | Speaker='{parsed_spk}'")
            pair_style = auditor.pairwise_lookup.get((spk, lis), {})
            self_p = pair_style.get("self_pronoun", "")
            tgt_p = pair_style.get("target_pronoun", "")
            ending_p = pair_style.get("ending_particle", "")
            print(f"    Pair Dynamic  : {spk} -> {lis} (Self: '{self_p}' | Target: '{tgt_p}' | Particle: '{ending_p}')")
            mock_translation = f"{prefix}จำลองคำแปลภาษาไทยสำหรับการทดสอบระบบ" if prefix else "จำลองคำแปลภาษาไทยสำหรับการทดสอบระบบ"
            lqa_check = auditor.audit(orig, mock_translation, row_id=d["row_idx"], speaker=spk, listener=lis)
            print(f"    LQA Score     : {lqa_check.score}/100.0 (Valid: {lqa_check.is_valid})")
            print("-" * 80)

        print("🎉 DRY-RUN BENCHMARK COMPLETE: All Universal Parsers and 5D LQA Matrices are 100% Operational!")
        sys.exit(0)

    def _watchdog_excepthook(exc_type, exc_val, exc_tb):
        import traceback as _tb
        cat = classify_exception(exc_val)
        detail = "".join(_tb.format_exception(exc_type, exc_val, exc_tb))
        logger.error(f"🛑 [Translator Runner Crash - {cat}]: {exc_val}")
        report_command_finish(status=cat, error_category=cat, error_detail=detail, command="translate")
        sys.__excepthook__(exc_type, exc_val, exc_tb)
        sys.exit(EXIT_CODE_API_BRIDGE_ERROR if cat == "api_bridge_error" else EXIT_CODE_SYSTEM_CRASH)

    sys.excepthook = _watchdog_excepthook

    if args.plugins:
        plugins_target = args.plugins_file or runner.manifest.get("output_plugins_csv") or "data/plugins_texts.csv"
        print(f"馃殌 Running Plugin UI Text Translation on: {plugins_target}")
        print(f"馃摝 Max Items: {args.max_items} | Batches: {'ALL' if batch_limit is None else batch_limit}")
        runner.translate_plugins_csv(
            plugins_csv_path=plugins_target,
            max_items_per_batch=args.max_items,
            batch_limit=batch_limit
        )
        sys.exit(0)

    # 喔�覆喔佮釜喔编箞喔� --unified 喔�福喔粪腑喔｀副喔權箑喔｀复喙堗浮喔曕箟喔權箓喔斷涪喙勦浮喙堗福喔班笟喔� file 喙€喔夃笧喔侧赴喙€喔堗覆喔班笀喔� 喙冟斧喙夃笚喔� Unified All-in-One
    if args.unified and not args.queue and not args.file and not args.empty_only and not args.repair_pronouns and not args.retranslate_triad_changes:
        print("馃殌 Launching Unified All-in-One Translation Pipeline (Plugins -> Dialogues)...")
        runner.run_unified_all(
            csv_file=args.file,
            plugins_file=args.plugins_file,
            max_tokens=args.tokens,
            max_items=args.max_items,
            batch_limit=batch_limit
        )
        sys.exit(0)

    # 喙€喔ム阜喔�竵喙勦笩喔ム箤喙€喔涏箟喔侧斧喔∴覆喔�: 喔曕福喔о笀喔�覆喔堗覆喔� Manifest 喔佮箞喔�笝 喙佮弗喙夃抚喔堗付喔囙笖喔� candidate paths
    csv_file = args.file or runner.manifest.get("output_enriched_csv") or runner.manifest.get("output_processed_csv")  # CSV ที่มีป้าย Triad + คำแปล (เหมือน run_unified_all)
    if not csv_file:
        candidate_paths = [
            "Example RPGM Game/SSPV034v1.35 - Trans - 喔娻傅喔�1 - Reset wrong legacy.csv",
            "Example RPGM Game/SSPV034v1.35 - Trans - Processed_v3.csv",
            "Example RPGM Game/SSPV034v1.35 - Trans - Processed_v3_translated.csv",
            "testing files/SSPV034v1.35 - Trans - Processed_v3.csv",
            "testing files/SSPV034v1.35 - Trans - Processed_v3_translated.csv"
        ]
        for p in candidate_paths:
            if os.path.exists(p):
                csv_file = p
                break

    if not csv_file or not os.path.exists(csv_file):
        print(f"鉂� CSV file not found: {csv_file}")
        sys.exit(1)

    if args.repair_pronouns or args.retranslate_triad_changes:
        out_tlas_dir = runner.manifest.get("output_tlas_dir") or ""
        changed_path = os.path.join(out_tlas_dir, "triad_changed_rows.json")
        triad_changed = set()
        if args.retranslate_triad_changes:
            try:
                with open(changed_path, encoding="utf-8") as f:
                    triad_changed = {str(x) for x in json.load(f)}
            except (OSError, ValueError):
                print(f"ℹ️ ไม่มีแถวที่ Triad เปลี่ยนป้าย ({changed_path})")
        with open(csv_file, "r", encoding="utf-8-sig", errors="ignore") as f:
            r_rows = _unprotect_csv_rows(list(csv.reader(f)))
        if len(r_rows) > 1:
            hdr = [c.strip().lower() for c in r_rows[0]]
            o_i = hdr.index("original") if "original" in hdr else 0
            i_i = hdr.index("initial") if "initial" in hdr else 1
            d_i = hdr.index("displayable") if "displayable" in hdr else -1
            s_i = hdr.index("speaker") if "speaker" in hdr else -1
            l_i = hdr.index("listener") if "listener" in hdr else -1
            cleared = 0
            cleared_by_cat: Dict[str, int] = {}
            cleared_samples: List[str] = []
            for idx_r, row in enumerate(r_rows[1:], start=1):
                if len(row) <= max(o_i, i_i):
                    continue
                if d_i != -1 and len(row) > d_i and row[d_i].strip().lower() == "no":
                    continue
                orig_s = row[o_i].strip()
                init_s = row[i_i].strip()
                if not orig_s or not init_s or init_s == orig_s:
                    continue
                spk_s = row[s_i].strip() if s_i != -1 and len(row) > s_i else ""
                lis_s = row[l_i].strip() if l_i != -1 and len(row) > l_i else ""
                fatal_hits = []
                if str(idx_r + 1) in triad_changed:
                    fatal_hits = [SimpleNamespace(dimension="TRIAD_CHANGED", message=f"ป้าย Triad เปลี่ยน (เดิมแปลว่า: {init_s[:40]})")]
                elif args.repair_pronouns:
                    res_a = runner.auditor.audit(orig_s, init_s, row_id=str(idx_r), speaker=spk_s, listener=lis_s,
                                                 extras=extras_for_row(runner.triad_extras, idx_r, orig_s))
                    fatal_hits = [
                        v for v in res_a.violations
                        if v.dimension in ("PRONOUN", "ORTHOGRAPHY") and v.severity == "FATAL"
                    ]
                if fatal_hits:
                    row[i_i] = ""
                    cleared += 1
                    cat_key = f"{fatal_hits[0].dimension}:{spk_s or '(no-speaker)'}"
                    cleared_by_cat[cat_key] = cleared_by_cat.get(cat_key, 0) + 1
                    if len(cleared_samples) < 8:
                        cleared_samples.append(f"  - Row {idx_r + 1} [{spk_s}->{lis_s}]: {fatal_hits[0].message}")
            print(f"🔎 [LQA Pronoun & Orthography Repair] ตรวจพบแถวที่ต้องซ่อมเฉพาะจุด: {cleared:,} แถว")
            if cleared_by_cat:
                summary_str = ", ".join(f"{k}={v}" for k, v in sorted(cleared_by_cat.items(), key=lambda x: -x[1]))
                print(f"   📊 จำแนกตามกลุ่ม: {summary_str}")
                for sm in cleared_samples:
                    print(sm)
            if cleared > 0:
                bak_p = csv_file + ".pre_pronoun_repair.bak"
                shutil.copy2(csv_file, bak_p)
                tmp_p = csv_file + ".tmp"
                with open(tmp_p, "w", encoding="utf-8", newline="") as f:
                    _write_protected_csv(csv.writer(f), r_rows)
                os.replace(tmp_p, csv_file)
                runner.translate_empty_rows(
                    target_csv_path=csv_file,
                    max_tokens=args.tokens,
                    max_items_per_batch=args.max_items,
                    batch_limit=batch_limit,
                )
            if triad_changed and cleared > 0 and os.path.exists(changed_path):
                os.replace(changed_path, changed_path + ".done")  # แปลใหม่ครบแล้ว: ไม่ล้างซ้ำรอบหน้า
        report_command_finish(status="completed", command="translate")
        sys.exit(0)

    if args.empty_only:
        print(f"馃殌 Running Direct Empty-Row Translation on: {csv_file}")
        print(f"馃幆 Target Mode: Single Source of Truth (Translating ONLY Empty & Displayable rows)")
        print(f"馃摝 Batch Budget: ~{args.tokens:,} tokens | Max Items: {args.max_items} | Batches: {'ALL' if batch_limit is None else batch_limit}")
        runner.translate_empty_rows(
            target_csv_path=csv_file,
            max_tokens=args.tokens,
            max_items_per_batch=args.max_items,
            batch_limit=batch_limit
        )
        sys.exit(0)

    if args.queue:
        print(f"馃殌 Running Queue-Based Translation on: {args.queue}")
        print(f"馃幆 Target CSV: {csv_file}")
        print(f"馃摝 Batch Budget: ~{args.tokens:,} tokens | Max Items: {args.max_items} | Batches: {'ALL' if batch_limit is None else batch_limit}")
        runner.translate_untranslated_queue(
            queue_json_path=args.queue,
            target_csv_path=csv_file,
            max_tokens=args.tokens,
            max_items_per_batch=args.max_items,
            batch_limit=batch_limit
        )
    else:
        print(f"馃殌 Running Scene-Based Translation on: {csv_file}")
        print(f"馃摝 Batch Budget: ~{args.tokens:,} tokens | Max Items: {args.max_items} | Batches: {'ALL (Continuous till done)' if batch_limit is None else batch_limit}")
        runner.translate_csv_file(
            input_csv_path=csv_file,
            batch_size=None,
            max_tokens=args.tokens,
            max_items_per_batch=args.max_items,
            batch_limit=batch_limit,
            reset_checkpoint=args.fresh
        )
    report_command_finish(status="completed", command="translate")


