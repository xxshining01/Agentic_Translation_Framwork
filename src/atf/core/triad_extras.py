"""Per-line Triad data used by both the translator and the auditor (ADR-040 C): parts / quotes / group / listener_desc / channel / speaker_fix.

One place decides the pronoun set for a line, so the translator and the auditor always agree.
"""
import json
import os
import re
from collections import Counter
from typing import Any, Dict, List, Optional, Tuple

from atf.core.taxonomy_pronoun_engine import _ending_registers, _space, load_project_taxonomy, resolve_from_vector, space_setting
from atf.core.text_conventions import line_body

EXTRA_KEYS = ("parts", "quotes", "group", "listener_desc", "channel", "speaker_fix")


def _norm(text: Any) -> str:
    return re.sub(r"\s+", "", line_body(text))


def _scene_contexts(log_path: str) -> Dict[str, Tuple[int, Dict[str, str]]]:
    """csv_row -> (batch number, {"A>B": CTX_*}) from prepare-triad's log; the newest entry containing a row wins.
    A batch that packs several scenes has one shared label per pair, so it cannot say which scene it belongs to: no label (pair default)."""
    out: Dict[str, Tuple[int, Dict[str, str]]] = {}
    if not os.path.exists(log_path):
        return out
    with open(log_path, encoding="utf-8") as f:
        for n, line in enumerate(f):
            try:
                entry = json.loads(line)
            except ValueError:
                continue  # line cut off when the program was stopped
            if not isinstance(entry, dict):
                continue
            ctx: Dict[str, str] = {}
            if len(entry.get("scene_summaries") or {}) <= 1:
                for c in entry.get("cast") or []:
                    for r in (c.get("relations") or []) if isinstance(c, dict) else []:
                        if isinstance(r, dict) and r.get("context"):
                            ctx[f"{str(c.get('name')).strip()}>{str(r.get('to')).strip()}"] = str(r["context"]).strip().upper()
            for it in entry.get("items") or []:
                if isinstance(it, dict) and it.get("csv_row") is not None:
                    out[str(it["csv_row"])] = (n, ctx)
    return out


def load_triad_extras(map_path: str, taxonomy: Optional[Dict[str, Any]] = None) -> Dict[str, Dict[str, Any]]:
    """Rows of the Triad map that have extra fields, plus what the pronoun lock needs: ctx (scene label per pair),
    switch (the source itself changed register; holds until it turns polite or the scene part ends), no_third. The key is the CSV line (header = 1), with the source text normalised for checking."""
    try:
        with open(map_path, encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError):
        return {}
    out = {}
    rows = _scene_contexts(os.path.join(os.path.dirname(os.path.abspath(map_path)), "logs", "triad_resolution.jsonl"))
    cues = [(re.compile(c["pattern"]), c.get("bounds") or {}) for lang in (space_setting(taxonomy, "register_switch_cues") or {}).values()
            if isinstance(lang, list) for c in lang]
    active: Dict[Tuple[int, str], Dict[str, Any]] = {}
    for k, e in sorted((data or {}).items(), key=lambda x: int(x[0]) if str(x[0]).isdigit() else 0):
        if not isinstance(e, dict):
            continue
        ex = {f: e[f] for f in EXTRA_KEYS if e.get(f)}
        if str(e.get("third_person") or "").strip().lower() == "none":
            ex["no_third"] = True
        if str(k) in rows:
            batch, ctx = rows[str(k)]
            if ctx:
                ex["ctx"] = ctx
            pair = (batch, f"{e.get('speaker')}>{e.get('listener')}")
            hit = next((b for rx, b in cues if rx.search(str(e.get("original") or ""))), None)
            if hit is not None:
                active[pair] = hit
            if active.get(pair):
                ex["switch"] = active[pair]
        if ex:
            ex["_body"] = _norm(e.get("original"))
            out[str(k)] = ex
    return out


def extras_for_row(extras: Dict[str, Dict[str, Any]], r_idx: int, orig_text: str) -> Dict[str, Any]:
    """r_idx = position in the CSV rows list (header = 0). Applied only when the row text still matches (prevents row shift)."""
    ex = extras.get(str(r_idx + 1))
    if not ex or (ex.get("_body") and ex["_body"] != _norm(orig_text)):
        return {}
    return {k: v for k, v in ex.items() if k != "_body"}


def group_style(group: Dict[str, Any], speaker_gender: str, taxonomy: Dict[str, Any]) -> Dict[str, Any]:
    """Group plural pronouns from the speaker's stance toward the group, via the same pronoun space (stance vectors are taxonomy data)."""
    stances = space_setting(taxonomy, "group_stances") or {}
    vec = stances.get(str(group.get("stance") or ""))
    if not vec:
        return {}
    demo = {"speaker_gender": speaker_gender or "", "target_gender": str(group.get("gender") or ""), "target_number": "PLURAL"}
    return resolve_from_vector(vec, demo, taxonomy)


def _fits(vec: Dict[str, float], bounds: Dict[str, Any]) -> bool:
    return all(float(b.get("min", -9)) <= vec.get(d, 0.0) <= float(b.get("max", 9)) for d, b in bounds.items())


def pick_mode(modes: List[Dict[str, Any]], context: str = "", switch: Optional[Dict[str, Any]] = None, min_count: int = 2) -> Dict[str, Any]:
    """Which of the pair's registers this scene uses: the one observed in the same context at least min_count times, else the main one.
    An explicit register change in the source overrides it, but only to a register the pair really has."""
    chosen = next((m for m in modes if m.get("context") == context and int(m.get("count") or 0) >= min_count), modes[0])
    if switch and not _fits(chosen.get("vector") or {}, switch):
        chosen = next((m for m in modes if _fits(m.get("vector") or {}, switch)), chosen)
    return chosen


def _first(value: Any) -> str:
    return next((p.strip() for p in str(value or "").split("/") if p.strip() and p.strip().lower() != "none"), "")


def main_self_pronoun(lookup: Dict[Tuple[str, str], Dict[str, Any]], speaker: str) -> str:
    """The speaker's usual word for themself: from the pair with the most observations (thoughts use the same word as speech)."""
    rank = sorted(((-int(((st.get("modes") or [{}])[0]).get("count") or 0), l, _first(st.get("self_pronoun")))
                   for (s, l), st in lookup.items() if s == speaker and l not in ("Self", "Group")))
    return next((w for _, _, w in rank if w), "")


def lock_style(style: Dict[str, Any], lookup: Dict[Tuple[str, str], Dict[str, Any]], speaker: str, listener: str,
               extras: Dict[str, Any], speaker_gender: str, taxonomy: Dict[str, Any]) -> Dict[str, Any]:
    """Option set -> exactly one word per slot for this scene (ADR-039 amendment 2026-12-20). Code chooses, the LLM does not."""
    style = dict(style)
    if listener == "Self":
        locked = style.get("derivation_rule") == "PREVIOUS_PATCH_LOCK"  # คำแทนตัวในความคิดตามแพตช์ก่อน
        word = (_first(style.get("self_pronoun")) if locked else "") or main_self_pronoun(lookup, speaker) or _first(style.get("self_pronoun"))
        style.update(self_pronoun=word, self_options=[word] if word else [])
        return style
    modes = style.get("modes") or []
    mode = pick_mode(modes, (extras.get("ctx") or {}).get(f"{speaker}>{listener}", ""), extras.get("switch"),
                     int(space_setting(taxonomy, "min_mode_count") or 2)) if modes else {}
    side = bool(mode) and mode is not modes[0]
    for slot in ("self", "target"):
        word = _first(style.get(f"{slot}_pronoun"))
        alt = _first(mode.get(slot)) if side else ""
        if alt and alt in (style.get(f"{slot}_options") or []):  # a word removed from the taxonomy/matrix stays removed
            word = alt
        if word:
            style.update({f"{slot}_pronoun": word, f"{slot}_options": [word]})
    if side and bool(mode.get("polite")) != bool(modes[0].get("polite")):
        polite = (_ending_registers(taxonomy).get("polite_by_gender") or {}).get(str(speaker_gender or "").upper(), "")
        style.update(ending_particle=polite if mode["polite"] else "", formality_level=3 if mode["polite"] else 2)
    return style


def resolve_line_style(lookup: Dict[Tuple[str, str], Dict[str, Any]], speaker: str, listener: str,
                       extras: Optional[Dict[str, Any]] = None, speaker_gender: str = "",
                       taxonomy: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """speech_style for one line: a normal pair, a group with a stance, or several listeners (merged); quoted voices widen the allowed self pronouns."""
    extras = extras or {}
    taxonomy = taxonomy or load_project_taxonomy()
    style = dict(lookup.get((speaker, listener)) or {})
    if style:
        style = lock_style(style, lookup, speaker, listener, extras, speaker_gender, taxonomy)
    if not style and listener == "Group" and extras.get("group"):
        style = group_style(extras["group"], speaker_gender, taxonomy)
        style = lock_style(style, lookup, speaker, listener, extras, speaker_gender, taxonomy) if style else style
    if not style and listener:
        names = [p.strip() for p in listener.split(",") if p.strip()]
        styles = [lock_style(lookup[(speaker, n)], lookup, speaker, n, extras, speaker_gender, taxonomy) for n in names if (speaker, n) in lookup]
        if not styles and listener == "Group":
            styles = [st for (s, l), st in lookup.items() if s == speaker and l != "Self"]
        selfs = {str(st.get("self_pronoun") or "").strip() for st in styles if st.get("self_pronoun")}
        if len(selfs) == 1:
            targets = {str(st.get("target_pronoun") or "").strip() for st in styles}
            prefix = str(_space(taxonomy).get("plural_prefix") or "")
            # Every listener gets the same word -> make it plural (no fixed word in code); otherwise leave it to context
            one = next(iter(targets)) if len(targets) == 1 else ""
            tgt = one if not one or not prefix or one.startswith(prefix) else prefix + one
            tgt_opts = [] if tgt else sorted({w for st in styles for w in (st.get("target_options") or [st.get("target_pronoun")]) if w})
            # register comes from the listeners' own pairs: polite only if every listener gets polite speech
            levels = [int(st["formality_level"]) for st in styles if str(st.get("formality_level") or "").isdigit()]
            endings = {str(st.get("ending_particle") or "") for st in styles}
            style = {"self_pronoun": next(iter(selfs)), "target_pronoun": tgt, "target_options": [tgt] if tgt else tgt_opts,
                     "ending_particle": next(iter(endings)) if len(endings) == 1 else "",
                     "formality_level": min(levels) if levels else None}
    for q in extras.get("quotes") or []:
        voice_selfs = Counter(str(st.get("self_pronoun") or "") for (s, _), st in lookup.items() if s == q.get("voice") and st.get("self_pronoun"))
        if voice_selfs and style:
            style["self_options"] = list(dict.fromkeys(list(style.get("self_options") or [style.get("self_pronoun")]) + [w for w, _ in voice_selfs.most_common(2)]))
    return style


def voice_self_pronoun(lookup: Dict[Tuple[str, str], Dict[str, Any]], voice: str, to: str = "") -> str:
    st = lookup.get((voice, to)) if to else None
    if st and st.get("self_pronoun"):
        return st["self_pronoun"]
    c = Counter(str(st.get("self_pronoun") or "") for (s, _), st in lookup.items() if s == voice and st.get("self_pronoun"))
    return c.most_common(1)[0][0] if c else ""
