"""R4-XG-9: the shared difficulty picker shows the best result on each tier."""

from extras_support import open_demo

BODY = '<div id="slot"></div><p id="achievement-toast"></p><script src="/shared/difficulty.js"></script>' \
       '<script src="/shared/sfx-cues.js" data-game-id="demo"></script>'
MOUNT = "window.NoyvjDifficulty.mount('#slot', {game: 'demo'});"
RESULTS = "() => Array.from(document.querySelectorAll('.noyvj-diff-best')).map((n) => n.hidden ? '' : n.textContent)"


def test_finished_levels_and_scores_are_shown_under_their_tier(chromium):
    harness = open_demo(chromium, body=BODY, script=MOUNT)
    page = harness.page
    assert page.evaluate(RESULTS) == ["", "", ""]
    page.evaluate("document.dispatchEvent(new CustomEvent('noyvj-level-complete'))")
    page.wait_for_function("document.querySelectorAll('.noyvj-diff-best')[1].textContent !== ''")
    assert page.evaluate(RESULTS) == ["", "Levels finished on this tier: 1", ""]
    assert page.evaluate("[window.NoyvjDifficulty.recordBest('demo', 'hard', 40, {label: 'score 40'}),"
                         " window.NoyvjDifficulty.recordBest('demo', 'hard', 30, {label: 'score 30'})]") == [True, False]
    assert page.evaluate(RESULTS)[2] == "Best: score 40"
    page.reload()
    page.wait_for_selector(".noyvj-diff-best", state="attached")
    assert page.evaluate(RESULTS) == ["", "Levels finished on this tier: 1", "Best: score 40"]
    assert not harness.errors
    harness.close()
