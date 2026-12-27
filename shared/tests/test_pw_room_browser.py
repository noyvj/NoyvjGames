"""R4-PW-14: the two-player room in a game's Tools. The server is answered by the test."""

import json
import re
from pathlib import Path

from pw_game_support import open_game, open_tools

SIGNED_IN = "localStorage.setItem('hub_bearer_token','t')"
ROOM = {"id": "r1", "game": "demo", "code": None, "partner_joined": True, "your_turn": True,
        "log": [{"who": "partner", "message": "look"}]}


def test_take_a_turn_with_a_set_message(chromium):
    h = open_game(chromium, size=(360, 740), init_scripts=[SIGNED_IN], responses={
        ("GET", "/users/me/rooms"): (200, {"rooms": [ROOM], "max_rooms": 6}),
        ("POST", "/users/me/rooms/r1/say"): (200, ROOM)})
    h.page.wait_for_function("window.NoyvjRooms")
    assert not [c for c in h.api_calls if "/rooms" in c[1]]                  # nothing asked until opened
    open_tools(h)
    h.page.click("#noyvj-tool-room")
    h.page.wait_for_selector(".noyvj-room [data-say=found]")
    assert "Partner: Look here" in h.page.inner_text(".noyvj-room")
    h.page.click("[data-say=found]")
    h.page.wait_for_function("document.getElementById('noyvj-room-status').textContent === 'Sent.'")
    sent = [c for c in h.api_calls if c[0] == "POST" and c[1].endswith("/say")][0]
    assert json.loads(sent[2]) == {"message": "found"}
    assert h.page.evaluate("document.querySelector('dialog.noyvj-dialog[open]').scrollWidth") <= 360
    assert not h.errors
    h.close()


def test_signed_out_it_only_says_to_sign_in(chromium):
    h = open_game(chromium)
    h.page.wait_for_function("window.NoyvjRooms")
    open_tools(h)
    h.page.click("#noyvj-tool-room")
    assert "Sign in on the hub" in h.page.inner_text("dialog.noyvj-dialog[open]")
    assert not [c for c in h.api_calls if "/rooms" in c[1]]
    h.close()


def test_the_messages_match_the_server():
    root = Path(__file__).resolve().parents[2]
    server = re.search(r"MESSAGES = \(([^)]*)\)", (root / "app" / "rooms.py").read_text()).group(1)
    client = re.search(r"const WORDS = \{(.*?)\};", (root / "shared" / "pw-room.js").read_text(), re.S).group(1)
    assert re.findall(r"(\w+): \"", client) == re.findall(r'"(\w+)"', server)
