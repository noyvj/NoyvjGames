"""R4-PW-28: the doodle booth keeps drawings on this device; the art desk is for the owner only."""

from pw_support import overflow


def open_booth(harness, size=(1280, 900), init=()):
    h = harness(size=size, init_scripts=list(init))
    h.goto("/doodle.html")
    h.page.wait_for_selector("#colours button")
    return h


def test_draw_with_the_keyboard_keep_it_and_make_it_the_icon(harness):
    h = open_booth(harness, size=(360, 740))
    blank = h.page.evaluate("document.getElementById('pad').toDataURL()")
    h.page.focus("#pad")
    for key in (" ", "ArrowRight", "ArrowRight", "ArrowDown", " "):
        h.page.keyboard.press(key)
    assert h.page.evaluate("document.getElementById('pad').toDataURL()") != blank
    h.page.click("#save")
    h.page.click("[data-use='0']")
    h.goto("/corner.html")
    h.page.wait_for_selector("#corner-icon")
    assert overflow(h.page) <= 0 and h.page.is_hidden("#corner-icon") is False
    h.goto("/doodle.html")
    h.page.wait_for_selector("[data-drop='0']")
    h.page.click("[data-drop='0']")
    assert h.page.query_selector("#stickers li") is None
    assert h.page.is_hidden("#desk") and not h.errors
    assert not [c for c in h.api_calls if c[0] == "PUT"]


def test_the_owner_can_send_a_drawing_to_the_art_desk(harness):
    h = harness(init_scripts=["localStorage.setItem('hub_bearer_token','t')"])
    h.api_responses[("GET", "/users/me")] = (200, {"username": "noyvj"})
    h.api_responses[("GET", "/owner/notes/art-desk")] = (200, {"value": None})
    h.api_responses[("PUT", "/owner/notes/art-desk")] = (200, {"key": "art-desk"})
    h.goto("/doodle.html")
    h.page.wait_for_selector("#desk:not([hidden])")
    h.page.fill("#desk-game", "canopy")
    h.page.click("#desk-send")
    h.page.wait_for_function("document.getElementById('desk-status').textContent === 'Sent to the art desk.'")
    put = [c for c in h.api_calls if c[0] == "PUT" and c[1] == "/owner/notes/art-desk"][0]
    assert '"game":"canopy"' in put[2] and "data:image/png" in put[2]
