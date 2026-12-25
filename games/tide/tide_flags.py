"""R4-PI-28: signal flags. The flags are this harbour's own code (not the international one): three shapes and nine
patterns, so every letter differs by shape or pattern, never by colour alone."""

from tide_keep import button, has_keep, keep_add, keep_ids, note, section

SHAPES = ("square", "swallowtail", "pennant")
PATTERNS = ("plain", "with a level band", "with an upright band", "with a cross", "with a saltire", "with a disc",
            "with a border", "with a diagonal half", "quartered")
_OUTLINES = {"square": "M2 2H38V30H2Z", "swallowtail": "M2 2H38L28 16 38 30H2Z", "pennant": "M2 2L38 16 2 30Z"}
_MARKS = {
    "plain": "",
    "with a level band": '<rect x="0" y="12" width="40" height="8" fill="#f2d14b"/>',
    "with an upright band": '<rect x="12" y="0" width="8" height="32" fill="#f2d14b"/>',
    "with a cross": '<path d="M13 0H19V13H40V19H19V32H13V19H0V13H13Z" fill="#f2d14b"/>',
    "with a saltire": '<path d="M0 0L40 32M40 0L0 32" stroke="#f2d14b" stroke-width="5" transform="translate(-4 0)"/>',
    "with a disc": '<circle cx="15" cy="16" r="6" fill="#f2d14b"/>',
    "with a border": '<path d="M7 7H24V25H7Z" fill="none" stroke="#f2d14b" stroke-width="4"/>',
    "with a diagonal half": '<path d="M0 32L40 0V32Z" fill="#f2d14b"/>',
    "quartered": '<path d="M0 0H18V16H0ZM18 16H40V32H18Z" fill="#f2d14b"/>',
}
MESSAGES = (
    ("TIDE HIGH", "The tide board at the ferry has read high for a week."),
    ("BOAT HOME", "The Kittiwake is in. Dov waves his cap."),
    ("REEF SAFE", "Mira reports the young oysters are setting on the north racks."),
    ("LIGHT ON", "Nell has lit the lamp early tonight."),
    ("STORM SOON", "Gulls are walking. Sandbags come out of the shed."),
    ("SAVE SAND", "The children have made a sign about it."),
    ("MEET AT SIX", "The council has moved the meeting to the school."),
    ("WELL DONE", "Somebody has painted this on the sluice gate."),
)


def flag_of(letter):
    index = ord(letter) - ord("A")
    return SHAPES[index // len(PATTERNS)], PATTERNS[index % len(PATTERNS)]


def flag_words(letter):
    shape, pattern = flag_of(letter)
    return f"{shape} flag, {pattern}"


def flag_svg(letter, label=None):
    shape, pattern = flag_of(letter)
    clip = f"hb-clip-{shape}"
    return (f'<svg viewBox="0 0 40 32" class="flag" role="img" aria-label="{label or flag_words(letter)}">'
            f'<clipPath id="{clip}"><path d="{_OUTLINES[shape]}"/></clipPath>'
            f'<g clip-path="url(#{clip})"><rect width="40" height="32" fill="#1f5f9e"/>{_MARKS[pattern]}</g>'
            f'<path d="{_OUTLINES[shape]}" fill="none" stroke="currentColor"/></svg>')


def letters_of(message):
    return [c for c in MESSAGES[message][0] if c != " "]


def key_letters():
    return sorted({c for text, _reward in MESSAGES for c in text if c != " "})


_flags = {"message": 0, "answer": ""}


def flags_body(state):
    number, answer = _flags["message"], _flags["answer"]
    text, reward = MESSAGES[number]
    picks = "".join(button("flags", "message", ("\u2713 " if has_keep("flags", str(i)) else "") + str(i + 1), arg=i, pressed=i == number)
                    for i in range(len(MESSAGES)))
    hoist = []
    for word in text.split():
        hoist.append('<span class="flag-word">' + "".join(flag_svg(c) for c in word) + "</span>")
    key = "".join(f'<button type="button" class="secondary flag-key" id="hb-flags-letter-{c}" data-action="flags:letter" data-arg="{c}" '
                  f'aria-label="{c}: {flag_words(c)}">{flag_svg(c, c)}<span>{c}</span></button>' for c in key_letters())
    solved = answer == "".join(letters_of(number))
    shown, position = [], 0
    for word in text.split():
        shown.append("".join(answer[position + i] if position + i < len(answer) else "_" for i in range(len(word))))
        position += len(word)
    result = note(f"Message read: {text}. {reward}") if solved else note("Tap the letter that matches each flag in turn.")
    return (f'<div class="hb-row" role="group" aria-label="Message">{picks}</div>'
            f'<div class="flag-hoist" role="group" aria-label="Signal hoist">{"".join(hoist)}</div>'
            f'<p class="comparison-message flag-answer" role="status">{" / ".join(shown)}</p>{result}'
            f'<div class="hb-row">{button("flags", "undo", "Take one letter back")}{button("flags", "clear", "Clear")}</div>'
            f'<div class="flag-key-grid" role="group" aria-label="Flag key">{key}</div>'
            + note(f"Messages read: {len(keep_ids('flags'))} of {len(MESSAGES)}."))


def flags_act(state, name, arg):
    want = "".join(letters_of(_flags["message"]))
    if name == "message" and arg.isdigit() and int(arg) < len(MESSAGES):
        _flags.update(message=int(arg), answer="")
        return f"Message {int(arg) + 1}."
    if name in ("undo", "clear"):
        _flags["answer"] = _flags["answer"][:-1] if name == "undo" else ""
        return "Done."
    if name != "letter" or len(arg) != 1 or arg not in key_letters() or len(_flags["answer"]) >= len(want):
        return ""
    if arg != want[len(_flags["answer"])]:
        return f"That flag is not {arg}. Look at its shape and pattern."
    _flags["answer"] += arg
    if _flags["answer"] != want:
        return arg
    keep_add("flags", str(_flags["message"]))
    return "Message read: " + MESSAGES[_flags["message"]][0]


section("flags", "puzzles", "Signal flags", "Boats and the lighthouse talk in flags. Match each flag to its letter to read the message.", flags_body, flags_act)
