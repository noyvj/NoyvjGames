"""The usage log: one JSON line per wake (calls, moves, seconds), and the wakes-per-day cap read from it.

The log is an append-only file, usage.jsonl, in the state folder. A record looks like
    {"kind": "wake", "at": "<iso time>", "day": "YYYY-MM-DD", "date": "<puzzle date>", "mode": "daily_hard",
     "seed": 123, "wake_of_day": 1, "calls": 12, "moves": 11, "seconds": 0.41, "provider": "fake",
     "won": true, "capped": null}
``day`` is the real UTC day the wake happened (that is what the 2-per-day cap counts); ``date`` is the puzzle date it
played (they differ when a test passes --date). A refused wake is logged as {"kind": "refused", ...} and does not count.
Unreadable lines are skipped, never fatal.
"""

import json
import os

FILE_NAME = "usage.jsonl"


class UsageLog:
    def __init__(self, folder):
        self.path = os.path.join(folder, FILE_NAME)

    def read(self):
        records = []
        try:
            with open(self.path, "r", encoding="utf-8") as handle:
                for line in handle:
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        record = json.loads(line)
                    except ValueError:
                        continue
                    if isinstance(record, dict):
                        records.append(record)
        except (OSError, UnicodeDecodeError):
            return records
        return records

    def append(self, record):
        os.makedirs(os.path.dirname(os.path.abspath(self.path)), exist_ok=True)
        with open(self.path, "a", encoding="utf-8") as handle:
            handle.write(json.dumps(record, sort_keys=True) + "\n")

    def wakes_on(self, day):
        """How many real wakes were logged on this UTC day."""
        return sum(1 for r in self.read() if r.get("kind") == "wake" and r.get("day") == day)

    def totals(self):
        """(wakes, calls, moves, seconds) over the whole log."""
        wakes = [r for r in self.read() if r.get("kind") == "wake"]
        return (len(wakes), sum(int(r.get("calls", 0)) for r in wakes), sum(int(r.get("moves", 0)) for r in wakes),
                round(sum(float(r.get("seconds", 0.0)) for r in wakes), 3))
