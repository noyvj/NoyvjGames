"""Developer tool: rebuild tools/words.txt (see tools/brute.py) from the messages and /usr/share/dict/words.  python3 tools/make_words.py"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import brute  # noqa: E402

DICT = Path("/usr/share/dict/words")

if __name__ == "__main__":
    words = set()
    for msg in brute.messages.ALL:
        words |= set(brute.words_of(msg["plain"]))
    words |= {w.upper() for w in DICT.read_text(encoding="utf-8").split() if len(w) <= 4 and w.isalpha()}
    lines, line = [], ""
    for w in sorted(words):
        if len(line) + len(w) > 110:
            lines.append(line.strip())
            line = ""
        line += w + " "
    lines.append(line.strip())
    brute.WORDS_FILE.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(len(words), "words,", brute.WORDS_FILE.stat().st_size, "bytes")
