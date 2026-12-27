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
