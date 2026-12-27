"""A player's progress kept in this browser is never replaced, or written over a save, without a way back.

Same harness page and mock backend as test_save_widget_slots_browser.py (nothing reaches the network). The harness
"game" keeps its game in this browser and puts it back while it boots, as the games with a "<slug>:state" key do, so
the state the widget first sees is already the player's own progress.
"""

import pytest

sync_api = pytest.importorskip("playwright.sync_api")

from test_save_widget_slots_browser import MockBackend, expand_widget, open_page, settle  # noqa: E402
from test_save_widget_snapshots_browser import SnapBackend, local_snaps, load_slot  # noqa: E402

# The game's own restore at boot: whatever "harness:state" holds is loaded before anything else looks.
RESTORES = """(() => { const saved = localStorage.getItem('harness:state'); if (saved) window.__state = JSON.parse(saved); })();"""


@pytest.fixture(scope="module")
def browser():
    with sync_api.sync_playwright() as p:
        try:
            b = p.chromium.launch()
        except Exception as exc:  # Chromium not installed
            pytest.skip(f"Chromium unavailable: {exc}")
        yield b
        b.close()


def test_the_autoload_keeps_a_copy_of_restored_local_progress(browser):
    backend = SnapBackend()
    backend.add(1, 11, 300)                     # an older account save
    context, page = open_page(browser, backend, hash_="#play", pre=RESTORES, store={"harness:state": '{"v":500}'})
    settle(page, 1500)
    assert page.evaluate("window.__loaded") == {"v": 11}
    assert [s["reason"] for s in local_snaps(page)] == ["load"]
    assert page.evaluate("JSON.parse(localStorage.getItem('snapshots:harness'))[0].json") == '{"v":500}'
    assert [s["save_data"] for s in backend.snaps] == [{"v": 500}]
    context.close()


def test_loading_what_is_already_on_screen_keeps_no_copy(browser):
    backend = SnapBackend()
    backend.add(1, 11, 5)
    context, page = open_page(browser, backend, hash_="#play", pre=RESTORES, store={"harness:state": '{"v":11}'})
    settle(page, 1500)
    assert page.evaluate("window.__loaded") == {"v": 11}
    assert local_snaps(page) == [] and backend.snaps == []
    context.close()


def test_a_slot_load_straight_after_a_reload_keeps_a_copy(browser):
    backend = SnapBackend()
    backend.add(1, 11, 5)
    backend.add(2, 22, 300)
    context, page = open_page(browser, backend, hash_="#play", pre=RESTORES, store={"harness:state": '{"v":11}'})
    settle(page, 1500)
    load_slot(page, 2)
    assert page.evaluate("JSON.parse(localStorage.getItem('snapshots:harness'))[0].json") == '{"v":11}'
    context.close()
