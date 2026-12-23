"""Developer tool (not loaded by the page): try every setting of the shift and rail decoders on a message and keep the readable results.

    python3 tools/brute.py                 check every shift and rail message against the bundled word list
    python3 tools/brute.py /path/to/words  the same, with a bigger word list added (for example /usr/share/dict/words)

"Readable" means every word of the result is in the word list. tools/words.txt is every word of every message, plus all words of one to four letters
from the public-domain Webster's Second word list (short words are the ones that could make a wrong setting look right)."""

import re
import sys
from pathlib import Path

GAME_DIR = Path(__file__).resolve().parent.parent
if str(GAME_DIR) not in sys.path:
    sys.path.insert(0, str(GAME_DIR))

import ciphers  # noqa: E402
import messages  # noqa: E402

WORDS_FILE = Path(__file__).resolve().parent / "words.txt"


def load_words(*extra):
    words = set(WORDS_FILE.read_text(encoding="utf-8").split())
    for path in extra:
        words |= {w.upper() for w in Path(path).read_text(encoding="utf-8", errors="ignore").split()}
    return words


def words_of(text):
    return [w.strip("'") for w in re.findall(r"[A-Z']+", text.upper()) if w.strip("'")]


def readable(text, words):
    found = words_of(text)
    return bool(found) and all(w in words for w in found)


def candidates(name, text):
    """Every (setting, result) a player could try by hand."""
    if name == "shift":
        return [(n, ciphers.shift(text, -n)) for n in range(26)]
    if name == "rail":
        return [(n, ciphers.rail_decode(text, n)) for n in range(2, 7)]
    raise ValueError(name)


def cipher_input(msg, index):
    """The letters the decoder number `index` (0 first) of the solution is given."""
    kind, raw = messages.encode(msg)
    text = raw if kind == "letters" else ciphers.decode_symbols(kind, raw)
    steps = messages.solution_steps(msg)
    start = 0 if kind == "letters" else 1
    for name, setting in steps[start:index]:
        text = ciphers.decode_cipher(name, setting, text)
    return text


def check(msg, words):
    """For each shift or rail step of the message: the settings that give readable text. Returns [(name, [settings])]."""
    out = []
    steps = messages.solution_steps(msg)
    for index, (name, _setting) in enumerate(steps):
        if name not in ("shift", "rail"):
            continue
        given = cipher_input(msg, index)
        hits = []
        for value, result in candidates(name, given):
            for later, setting in steps[index + 1:]:
                result = ciphers.decode_cipher(later, setting, result)
            if readable(result, words):
                hits.append(value)
        out.append((name, hits))
    return out


if __name__ == "__main__":
    words = load_words(*sys.argv[1:])
    bad = 0
    for msg in messages.ALL:
        for name, hits in check(msg, words):
            if len(hits) != 1:
                bad += 1
            print(msg["id"], name, hits)
    print("%d problem(s)" % bad)
