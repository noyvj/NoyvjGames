"""Pattern Match -- the Toolbox: 18 pattern tools, each collected the first time a pattern that uses it clears a tape.

The ids are the ones matcher.Pattern.tools reports, plus "capture" (using ( ) to pull values out on a Pull It Out or practice extract tape)."""

# (id, mark, name, what it does, a small example)
TOOLS = (
    ("literal", "abc", "Plain characters", "Catch themselves, in order.", "ZX catches ~~ZX7~~"),
    ("escape", "\\.", "Backslash", "Makes a mark mean itself.", r"7\.5 catches 7.5, not 7x5"),
    ("dot", ".", "Any one", "Stands for any single character.", "BE.CON catches BE#CON"),
    ("set", "[abc]", "A set", "One of the characters listed.", "K[AI]T catches KAT and KIT"),
    ("range", "[a-z]", "A run", "One character from a run.", "[1-4] catches 3, not 5"),
    ("not", "[^x]", "All but", "Any one character except those listed.", "ID=[^#] skips ID=#"),
    ("digit", "\\d", "Digit", "Any one digit.", r"\d\d catches 42"),
    ("word", "\\w", "Word character", "A letter, a digit or _.", r"\w+ catches Cinder"),
    ("space", "\\s", "Space", "A space.", r"GO\sHOME"),
    ("optional", "?", "Maybe", "Once, or not at all.", "RX-?7 catches RX7 and RX-7"),
    ("plus", "+", "Once or more", "At least one of what is before it.", "hm+ catches hmmm"),
    ("star", "*", "Any number", "None, one or many of what is before it.", "no*w catches nw"),
    ("count", "{n,m}", "A count", "Exactly n, or between n and m.", r"\d{2,4} catches 123"),
    ("start", "^", "Start", "Only at the start of the line.", "^TX"),
    ("end", "$", "End", "Only at the end of the line.", "OVER$"),
    ("boundary", "\\b", "Word edge", "Where a word begins or ends.", r"\bice\b skips price"),
    ("either", "|", "Either", "The left side or the right side.", "TERN|LARK"),
    ("group", "( )", "Brackets", "Hold a piece together, and keep what it caught.", "(ping )+done"),
)
IDS = tuple(t[0] for t in TOOLS)
TOTAL = len(IDS)


def shelf(known):
    return [{"id": i, "mark": mark, "name": name, "line": line, "example": example, "known": i in known} for i, mark, name, line, example in TOOLS]
