"""TODO-NEXT section PW inside a game: the entries under Tools and the quiet cards."""

from pw_game_support import open_game, open_tools


def test_suggestion_answers_only_when_asked_and_skips_secrets(chromium):
    h = open_game(chromium)
    assert h.page.query_selector(".noyvj-suggestion") is None
    open_tools(h)
    h.page.click("#noyvj-tool-suggest")
    seen = [h.page.inner_text(".noyvj-suggestion")]
    for _ in range(4):
        h.page.click(".noyvj-suggestion-another")
        seen.append(h.page.inner_text(".noyvj-suggestion"))
    assert seen[0] == 'Try for "Ten Trees". Grow 10 trees. 3 of 10'
    assert not any("???" in s or "First Drop" in s for s in seen)
    assert not h.errors
    h.close()


def test_checklist_lists_everything_and_keeps_secrets_until_asked(chromium):
    h = open_game(chromium)
    open_tools(h)
    h.page.click("#noyvj-tool-checklist")
    h.page.wait_for_selector("[data-checklist-id=far]")
    assert "100% is all 4 of these. You have 1." in h.page.inner_text("dialog.noyvj-dialog")
    assert "Water once." in h.page.inner_text("[data-checklist-id=first]")
    hidden = h.page.is_hidden("[data-checklist-id=hush] [data-secret]")
    assert hidden
    h.page.click(".noyvj-reveal")
    assert h.page.is_visible("text=Plant at night.")
    h.close()


def test_a_note_for_tomorrow_greets_the_next_visit_only(chromium):
    h = open_game(chromium)
    open_tools(h)
    h.page.click("#noyvj-tool-note")
    h.page.fill("#noyvj-tomorrow", "Try the   river map next")
    h.page.click("#noyvj-tomorrow-save")
    assert h.page.query_selector("[data-notice=tomorrow]") is None
    h.page.reload()
    h.page.wait_for_selector("[data-notice=tomorrow]")
    assert "Try the river map next" in h.page.inner_text("[data-notice=tomorrow]")
    h.page.click("[data-notice=tomorrow] >> text=Got it")
    h.page.reload()
    h.page.wait_for_function("window.NoyvjSession")
    assert h.page.query_selector("[data-notice=tomorrow]") is None
    assert not h.errors
    h.close()
