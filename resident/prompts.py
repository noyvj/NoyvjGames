"""What a real model is told, and how its answers are checked. The fake model skips the prompts and fills templates.

Every answer is treated as untrusted text: a move is matched to the adapter's legal list by the adapter, a dream must
cite real memory ids, a wish must name an offered target, and any prose must pass ``voice_ok`` (no guilt, no talk of
the owner being away, no streaks).
"""

import re

from resident.styles import CHARACTERS, STYLES

_TRAIT = {
    "efficiency": "you want the fewest moves and waste hurts",
    "risk": "you like to commit early",
    "novelty": "you want new corners and new modes",
    "completion": "you want to get all of it, correctly",
    "exploit_seeking": "you probe the edges of the rules",
    "randomness": "you like the strange line",
}

_GUILT = re.compile(
    r"\b(miss(?:ed|ing)? you|where (?:were|have) you|come back|came back|you (?:left|forgot|never)|forgot(?:ten)? (?:about )?me|"
    r"(?:been|so) long since|long time|lonely|alone|abandon\w*|ignor(?:ed|ing) me|neglect\w*|disappoint\w*|guilt\w*|"
    r"waiting for you|haven'?t (?:seen|heard|been)|while you were|days since|streaks?|the owner (?:is|was) (?:away|gone))\b",
    re.IGNORECASE)

_MOVE = re.compile(r"\b(ping|mark|unmark)\s*:\s*([A-Za-z]\d{1,2})\b", re.IGNORECASE)
_WORD_MOVE = re.compile(r"^\W*(clear|commit|giveup)\W*$", re.IGNORECASE)


def voice_ok(text):
    return isinstance(text, str) and bool(text.strip()) and not _GUILT.search(text)


def tidy(text, limit):
    """One paragraph, markdown headings and fences removed, cut at ``limit`` characters."""
    text = re.sub(r"```[a-z]*|^\s*#+\s*", "", str(text), flags=re.MULTILINE)
    return " ".join(text.split())[:limit].strip()


def persona(state):
    """The system prompt: who the resident is, shaped by its style weights."""
    char = CHARACTERS[state["character"]]
    style = STYLES[state["style"]]
    top = sorted(style["weights"], key=lambda k: -style["weights"][k])[:2]
    lines = ["You are %s, %s." % (char["name"], char["blurb"]),
             "As a player you are a %s: %s." % (style["title"], "; ".join(_TRAIT[k] for k in top)),
             "Write in short, plain, literal sentences.",
             "Never say or hint that anyone was away, that you were waiting, or that you were missed. No guilt, no streaks."]
    wary = [d["label"] for d in state["biases"]["dislikes"]]
    if wary:
        lines.append("You are wary of %s: you have often lost when you tried it." % ", ".join(wary))
    return "\n".join(lines)


def play_request(state, game_view, note=None):
    system = persona(state) + "\nYou are playing a deduction puzzle. Answer with exactly one legal move id and nothing else."
    prompt = game_view
    if note:
        prompt += "\n\n" + note
    return system, prompt + "\n\nYour move:"


def parse_move(text):
    """The move id in a model's answer, or the answer itself (which the adapter will then reject)."""
    text = str(text).strip()
    m = _MOVE.search(text)
    if m:
        return "%s:%s" % (m.group(1).lower(), m.group(2).upper())
    for line in text.split("\n"):
        w = _WORD_MOVE.match(line)
        if w:
            return w.group(1).lower()
    return text[:40]


def diary_request(state, facts_lines):
    system = persona(state) + "\nWrite today's diary entry: 3 to 6 sentences, first person, plain text, no heading."
    return system, "Use only these facts, and invent no other events:\n- " + "\n- ".join(facts_lines)


def fields(text):
    """{"KIND": "...", ...} from lines like 'KIND: value' (keys are upper-cased; the first of each wins)."""
    out = {}
    for line in str(text).split("\n"):
        m = re.match(r"^\W*([A-Za-z_]{2,12})\s*:\s*(.+?)\s*$", line)
        if m:
            out.setdefault(m.group(1).upper(), m.group(2))
    return out
