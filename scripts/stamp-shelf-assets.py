#!/usr/bin/env python3
"""Put each movie shelf script and stylesheet's content hash in its address in shelf/index.html, so a browser
can never run a new page with an old cached file. Run after editing anything in shelf/ (a test checks it)."""

import hashlib
import re
from pathlib import Path

SHELF = Path(__file__).resolve().parents[1] / "shelf"
ASSET = re.compile(r'(src|href)="(shelf[a-z-]*\.(?:js|css))(?:\?v=[0-9a-f]*)?"')


def stamped(page: str) -> str:
    def with_hash(match):
        digest = hashlib.sha1((SHELF / match.group(2)).read_bytes()).hexdigest()[:8]
        return f'{match.group(1)}="{match.group(2)}?v={digest}"'
    return ASSET.sub(with_hash, page)


if __name__ == "__main__":
    page = SHELF / "index.html"
    page.write_text(stamped(page.read_text(encoding="utf-8")), encoding="utf-8")
