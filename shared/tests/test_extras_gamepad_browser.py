"""R4-XG-10: menus and boards can be moved with a game controller (a fake one here)."""

from extras_support import open_demo, open_tools

FAKE_PAD = """window.__pad = {buttons: Array.from({length: 17}, () => ({pressed: false})), axes: [0, 0]};
navigator.getGamepads = () => [window.__pad];"""
BODY = """<style>#board { display: grid; grid-template-columns: repeat(3, 60px); gap: 4px; }</style>
<div id="board"><button id="a">a</button><button id="b">b</button><button id="c">c</button>
<button id="d">d</button><button id="e">e</button><button id="f">f</button></div>
<input type="range" id="slider" min="0" max="10" value="5">"""
SCRIPT = "window.pressed = []; document.getElementById('board').addEventListener('click', (e) => window.pressed.push(e.target.id));"

PRESS = """async (i) => { window.__pad.buttons[i].pressed = true; await new Promise((r) => setTimeout(r, 60));
window.__pad.buttons[i].pressed = false; await new Promise((r) => setTimeout(r, 60)); }"""
A, B, UP, DOWN, LEFT, RIGHT, START = 0, 1, 12, 13, 14, 15, 9


def setup(chromium, **kwargs):
    harness = open_demo(chromium, body=BODY, script=SCRIPT, init_scripts=[FAKE_PAD], **kwargs)
    harness.page.wait_for_function("!!window.NoyvjPad")
    harness.page.evaluate("window.dispatchEvent(new Event('gamepadconnected'))")
    return harness


def test_the_pad_moves_over_a_board_and_presses(chromium):
    harness = setup(chromium)
    page = harness.page
    page.focus("#a")
    for button, wanted in ((RIGHT, "b"), (DOWN, "e"), (LEFT, "d"), (UP, "a")):
        page.evaluate(PRESS, button)
        assert page.evaluate("document.activeElement.id") == wanted
    page.evaluate(PRESS, A)
    assert page.evaluate("window.pressed") == ["a"]
    page.focus("#slider")
    page.evaluate(PRESS, RIGHT)
    assert page.input_value("#slider") == "6"
    assert not harness.errors
    harness.close()


def test_start_opens_tools_and_b_closes_it(chromium):
    harness = setup(chromium)
    page = harness.page
    page.evaluate(PRESS, START)
    page.wait_for_selector("dialog.noyvj-dialog[open]")
    page.evaluate(PRESS, DOWN)
    assert page.evaluate("!!document.activeElement.closest('dialog')")
    page.evaluate(PRESS, B)
    page.wait_for_selector("dialog.noyvj-dialog", state="detached")
    harness.close()


def test_switched_off_the_pad_does_nothing(chromium):
    harness = setup(chromium)
    page = harness.page
    open_tools(harness)
    page.click("#noyvj-toggle-gamepad")
    page.click("dialog .noyvj-close")
    page.focus("#a")
    page.evaluate(PRESS, RIGHT)
    assert page.evaluate("document.activeElement.id") == "a"
    harness.close()
