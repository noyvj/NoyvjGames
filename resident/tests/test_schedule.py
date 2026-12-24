"""RES-8: the schedule files are templates that start nothing by themselves, and time away never turns into guilt."""

import datetime
import json
import os
import plistlib
import re

from resident import books, prompts, wake, wishes

FOLDER = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "schedule")


def read(name):
    with open(os.path.join(FOLDER, name), "rb") as handle:
        return handle.read()


def test_the_launchd_template_runs_once_a_day_and_not_on_load():
    job = plistlib.loads(read("com.noyvj.resident.plist"))
    assert job["Label"] == "com.noyvj.resident" and job["RunAtLoad"] is False
    assert job["StartCalendarInterval"] == {"Hour": 18, "Minute": 0}
    assert "KeepAlive" not in job and "StartInterval" not in job
    assert job["ProgramArguments"][-1] == "__REPO__/resident/schedule/run-wake.sh"


def test_the_scripts_run_one_wake_with_the_settings_model_and_hold_no_secrets():
    for name in ("run-wake.sh", "run-wake.cmd"):
        text = read(name).decode("utf-8")
        assert "resident.wake --provider settings --sync --quiet" in text
        assert not re.search(r"(?i)token|password|api_key|launchctl|schtasks", text)
    assert os.access(os.path.join(FOLDER, "run-wake.sh"), os.X_OK)


def test_a_long_gap_never_becomes_guilt(tmp_path):
    days = ["2026-10-05", "2026-10-06", "2027-03-01", "2027-03-02", "2028-09-09", "2028-09-10"]
    for n, day in enumerate(days):
        moment = datetime.datetime.fromisoformat(day + "T18:00:00+00:00")
        wake.run_wake(str(tmp_path), fake=True, clock=lambda m=moment: m, date=day, seed=n)
        open_wish = wishes.active(wishes.load(str(tmp_path)))
        if open_wish and n % 2:
            books.write_json(str(tmp_path), "owner.json", {"wishes": {open_wish["id"]: {"status": "dismissed"}}})
    written = (tmp_path / "diary.md").read_text(encoding="utf-8")
    for name in ("dreams.json", "wishes.json"):
        data = json.loads((tmp_path / name).read_text(encoding="utf-8"))
        written += "\n".join(str(item.get("text")) for items in data.values() for item in items)
    for line in written.split("\n"):
        if line.strip():
            assert prompts.voice_ok(line), line
