"""Per-game text conventions (ADR-040).

Each game marks inner thoughts, text messages, phone calls and so on differently: (), "", a colour,
a "―" prefix, or a name tag such as "Text from A". So this module never assumes a meaning in code. It
1) uses statistics to find candidate markers that recur on the lines, and
2) gives the LLM examples with surrounding lines and asks it once per game what each marker means.
Results are stored in tlas/text_conventions.json; a user can edit them (set "user_set": true to stop a relearn
from overwriting).
"""
import json
import re
import unicodedata
from collections import Counter, defaultdict
from typing import Any, Callable, Dict, Iterable, List, Optional

MEANINGS = ("inner_thought", "off_screen_voice", "text_message", "phone", "written", "broadcast",
            "sound_effect", "quote", "emphasis", "narration", "none")
CHANNEL_MEANINGS = {"text_message", "phone", "written", "broadcast", "off_screen_voice"}
_CTRL_RE = re.compile(r"\\[A-Za-z]+\d*(?:\[[^\]]*\]|<[^>]*>)?")
_OPEN_RE = re.compile(r"\\([A-Za-z]+)\[([^\]]+)\]")
_NON_SPEAKERS = {"", "Untagged", "System", "Choice", "Narrator", "None"}


def line_body(text: Any) -> str:
    return _CTRL_RE.sub("", str(text or "")).strip()


def _is_pair(a: str, b: str) -> bool:
    ca, cb = unicodedata.category(a), unicodedata.category(b)
    return (ca in ("Ps", "Pi") and cb in ("Pe", "Pf")) or (a == b and a in "\"'*~")


def line_markers(d: Dict[str, Any], cast: Iterable[str] = ()) -> List[str]:
    """Marker IDs on one line: wrap (encloses the whole line), inner (encloses only part of it), style code, prefix symbol, name-tag template."""
    raw = str(d.get("clean_text") or "")
    body = line_body(raw)
    out: List[str] = []
    if len(body) >= 2 and _is_pair(body[0], body[-1]):
        out.append(f"wrap:{body[0]}…{body[-1]}")
    else:
        m = re.search(r"([^\w\s])[^\n]{1,80}?([^\w\s])\s*$", body)
        if m and _is_pair(m.group(1), m.group(2)) and m.start() > 0:
            out.append(f"inner:{m.group(1)}…{m.group(2)}")
        elif body and unicodedata.category(body[0])[0] in "PS" and body[0] not in "…・.。、!！?？":
            out.append(f"prefix:{body[0]}")
    for m in _OPEN_RE.finditer(raw):
        close = raw.rfind("\\" + m.group(1) + "[")
        if close > m.start() and body and line_body(raw[m.end():close]) == body:
            out.append(f"style:\\{m.group(1)}[{m.group(2)}]")
            break
    spk = str(d.get("speaker") or "").strip()
    for c in cast:
        if c and c != spk and len(c) >= 2 and c in spk:
            out.append("tag:" + spk.replace(c, "{name}"))
            break
    return out


def discover_markers(packets: List[Dict[str, Any]], cast: Iterable[str] = (), min_count: int = 8,
                     examples: int = 6) -> Dict[str, Dict[str, Any]]:
    """Count markers across the whole game and pick examples with their previous and next lines, spread across the game."""
    cast = [c for c in cast if c]
    seen: Dict[str, List[Dict[str, str]]] = defaultdict(list)
    count: Counter = Counter()
    for p in packets:
        dl = p.get("dialogues", [])
        for i, d in enumerate(dl):
            if str(d.get("speaker") or "") in ("System", "Choice") or d.get("is_choice"):
                continue  # ข้อความระบบ/เมนูไม่ใช่ธรรมเนียมของบทพูด
            for mk in line_markers(d, cast):
                count[mk] += 1
                seen[mk].append({
                    "prev": f"{dl[i-1].get('speaker')}: {line_body(dl[i-1].get('clean_text'))[:60]}" if i else "",
                    "line": f"{d.get('speaker')}: {line_body(d.get('clean_text'))[:80]}",
                    "next": f"{dl[i+1].get('speaker')}: {line_body(dl[i+1].get('clean_text'))[:60]}" if i + 1 < len(dl) else "",
                })
    out = {}
    for mk, n in count.items():
        if n < min_count:
            continue
        ex = seen[mk]
        step = max(1, len(ex) // examples)
        out[mk] = {"count": n, "examples": ex[::step][:examples]}
    return out


def build_interpret_prompt(markers: Dict[str, Dict[str, Any]]) -> (str, str):
    sys_p = ("You analyse how ONE specific game formats its dialogue text. For each marker below, decide what it "
             f"means in THIS game from the examples only. meaning must be one of: {', '.join(MEANINGS)}. "
             "confidence: high (every example agrees), medium, low. Output ONLY raw JSON: "
             '{"<marker>": {"meaning": "...", "confidence": "...", "note": "<max 15 words>"}}')
    lines = []
    for mk, info in markers.items():
        lines.append(f"### {mk}  ({info['count']} lines)")
        for e in info["examples"]:
            lines.append(f"  prev: {e['prev']}\n  >>>  {e['line']}\n  next: {e['next']}")
    return sys_p, "\n".join(lines)


def parse_interpretation(raw: str, markers: Iterable[str]) -> Dict[str, Dict[str, str]]:
    m = re.search(r"\{.*\}", raw or "", re.S)
    try:
        data = json.loads(m.group(0)) if m else {}
    except ValueError:
        return {}
    out = {}
    for mk in markers:
        v = data.get(mk)
        if isinstance(v, dict) and v.get("meaning") in MEANINGS:
            out[mk] = {"meaning": v["meaning"], "confidence": str(v.get("confidence") or "low"),
                       "note": str(v.get("note") or "")[:120]}
    return out


def load_or_learn(path: str, packets: List[Dict[str, Any]], cast: Iterable[str],
                  ask: Optional[Callable[[str, str], str]] = None, relearn: bool = False) -> Dict[str, Dict[str, Any]]:
    """Load the conventions file; learn new markers that are not yet in it (ask the LLM only when `ask` is given). Entries the user set stay as they are."""
    try:
        with open(path, encoding="utf-8") as f:
            saved = json.load(f)
    except (OSError, ValueError):
        saved = {}
    found = discover_markers(packets, cast)
    conv: Dict[str, Dict[str, Any]] = {}
    todo = {}
    for mk, info in found.items():
        old = saved.get(mk) or {}
        if old.get("user_set") or (old.get("meaning") and not relearn):
            conv[mk] = dict(old, count=info["count"])
        else:
            conv[mk] = {"count": info["count"], "meaning": "", "confidence": "", "examples": info["examples"]}
            todo[mk] = info
    if todo and ask:
        sys_p, usr_p = build_interpret_prompt(todo)
        try:
            for mk, v in parse_interpretation(ask(sys_p, usr_p), todo).items():
                conv[mk].update(v)
        except Exception as err:  # Bridge failed: continue without meanings (Triad infers from context itself)
            print(f"⚠️ [Conventions] ถามความหมายเครื่องหมายไม่สำเร็จ: {err}")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(conv, f, ensure_ascii=False, indent=1)
    return conv


def conventions_prompt(conv: Dict[str, Dict[str, Any]]) -> str:
    rows = [f"{mk} = {v['meaning']} ({v.get('confidence') or '?'}; {v.get('count')} lines)"
            for mk, v in sorted(conv.items(), key=lambda x: -int(x[1].get("count") or 0))
            if v.get("meaning") and v["meaning"] != "none"]
    unknown = [mk for mk, v in conv.items() if not v.get("meaning")]
    out = ""
    if rows:
        out += "\nTHIS game's text markers (learned from this game's own lines; shown per line as ⟨…⟩): " + "; ".join(rows) + "."
        out += (" A marker describes ONLY the text it wraps or prefixes: when a line has spoken words outside an inner/wrapped part"
                " (e.g. 'Sorry, I'm shy. (inner wish…)'), judge the listener of the spoken words normally—the wrapped part is only context."
                " inner: markers (a bracket closing a line that starts with speech) are never tagged per line: such a line is speech plus an aside.")
    if unknown:
        out += " Markers seen but not yet interpreted (infer from context): " + ", ".join(unknown[:12]) + "."
    return out


def marker_meanings(d: Dict[str, Any], conv: Dict[str, Dict[str, Any]], cast: Iterable[str] = ()) -> List[tuple]:
    """(marker, meaning, confidence) of the markers on this line that already have a meaning."""
    return [(mk, conv[mk].get("meaning"), conv[mk].get("confidence"))
            for mk in line_markers(d, cast) if mk in conv and conv[mk].get("meaning")]
