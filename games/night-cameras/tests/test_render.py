"""The pictures and words are a pure function of the case, say what is there, and stay gentle: no flashing and no grim words anywhere."""

import json
import re
from pathlib import Path

import cases
import cast
import frames
import render
from world import ALL_CAMERAS

GAME_DIR = Path(__file__).resolve().parent.parent
GRIM = re.compile(r"\b(die[sd]?|dead|death|dying|kill\w*|blood\w*|gore|scream\w*|attack\w*|murder\w*|ghost\w*|monster\w*|knife|gun|horror|jump scare|"
                  r"crash\w*|bang\w*|hurt\w*|injur\w*)\b", re.I)


def test_every_picture_is_the_same_every_time_and_shows_who_is_there():
    for case_id in cases.ORDER:
        case = cases.get(case_id)
        for n in ALL_CAMERAS:
            for t in range(1, 13):
                shot = frames.look(case, n, t)
                text = frames.words(case, shot)
                pictures = "".join(render.still(case, shot, text))
                assert pictures == "".join(render.still(case, frames.look(case, n, t), text))
                assert "<animate" not in pictures and "blink" not in pictures and not GRIM.search(text)
                if shot["down"]:
                    assert "NO SIGNAL" in pictures and not shot["panels"]
                    continue
                drawn = set(re.findall(r'data-who="(\w+)"', pictures))
                camera = case.camera(n)
                assert drawn == {w for room in camera["sees"] for w in case.people_in(room, t)}
                for who in drawn:
                    assert cast.name(who) in text


def test_a_blind_camera_never_shows_a_person():
    for case_id in cases.ORDER:
        case = cases.get(case_id)
        for camera in case.cameras:
            if camera["partial"]:
                for t in range(1, 13):
                    assert not any(p["people"] for p in frames.look(case, camera["n"], t)["panels"])


def test_the_thing_changes_on_the_frame_of_the_event():
    case = cases.get("c2n1")
    k = case.events[0]["k"]
    assert "the dock door is shut" in frames.words(case, frames.look(case, 1, k - 1))
    assert "the dock door is open" in frames.words(case, frames.look(case, 1, k))


def test_every_written_line_is_gentle():
    for data in cases.BY_ID.values():
        for text in [data["name"], data["report"]] + [e[f] for e in data["events"] for f in ("why", "remark")]:
            assert not GRIM.search(text), text
    for name in ("info.py", "explain.py", "areas.py", "cast.py"):
        assert not GRIM.search((GAME_DIR / name).read_text(encoding="utf-8")), name
    assert not GRIM.search(json.dumps(json.loads((GAME_DIR / "changelog.json").read_text(encoding="utf-8"))))


def test_the_plan_names_every_room_and_the_map_lights_areas():
    case = cases.get("c1n1")
    drawn = render.plan(case, 2)
    for room in case.rooms:
        assert case.room_name(room) in drawn
    assert not any(c["partial"] for c in case.cameras)
    assert " now" in drawn
    assert render.annex_map([]).count('class="map-area lit"') == 0
    assert render.annex_map(["lobby", "roof"]).count('class="map-area lit"') == 2
