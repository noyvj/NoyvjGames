"""GG-11: story mode "The Station Crew": mood lines per region and three endings from the spread of outcomes."""

import json

from .pagefiles import page_text


def test_three_crew_lines_show_from_the_first_round(game_env):
    el = game_env.elements["station-crew"]
    assert el.hidden is False
    for name in ("Imani Okoro", "Tavi Lindqvist", "Dr. Ren Aldous"):
        assert name in el.innerHTML
    assert "The crew is settling in" in el.innerHTML


def test_every_mood_has_two_distinct_lines_for_every_crew_member(game_env):
    m = game_env.module
    for label in "ABC":
        assert set(m.CREW_LINES[label]) == {"calm", "melting", "critical", "steady"}
        for lines in m.CREW_LINES[label].values():
            assert len(lines) == 2 and lines[0] != lines[1]


def test_mood_follows_the_regions_state(game_env):
    m = game_env.module
    r = game_env.region
    assert m.region_mood(r) == "calm"
    r.temperature = m.MELT_THRESHOLD + 0.5
    assert m.region_mood(r) == "melting"
    r.temperature = m.MELT_THRESHOLD + 12
    assert m.region_mood(r) == "critical"
    r.temperature = m.MELT_THRESHOLD + 0.5
    r.rescue_rounds_left = 3
    assert m.region_mood(r) == "steady"


def test_the_line_changes_with_the_round_but_is_always_the_same_for_a_state(game_env):
    m = game_env.module
    r = game_env.region
    assert m.crew_line("A", r, 2) == m.crew_line("A", r, 2)
    assert m.crew_line("A", r, 2) != m.crew_line("A", r, 3)


def test_the_crew_comments_show_on_the_page_after_a_round(game_env):
    m = game_env.module
    for _ in range(3):
        game_env.advance_round()
    html = game_env.elements["station-crew"].innerHTML
    assert m.crew_line("B", m.region_b) in html.replace("&amp;", "&")


def _set(m, a, b, c):
    for r, t in ((m.region, a), (m.region_b, b), (m.region_c, c)):
        r.temperature = t


def test_ending_holds_when_nobody_is_critical_and_the_spread_is_small(game_env):
    m = game_env.module
    _set(m, 4.0, 4.5, 5.0)
    assert m.ending_key() == "holds"


def test_ending_uneven_when_the_spread_is_wide_without_two_critical_regions(game_env):
    m = game_env.module
    _set(m, 3.0, 8.0, 3.5)
    assert m.ending_key() == "uneven"
    _set(m, 3.0, m.MELT_THRESHOLD + 12, 3.0)  # one critical region only
    assert m.ending_key() == "uneven"


def test_ending_thin_ice_when_two_regions_are_critical(game_env):
    m = game_env.module
    _set(m, m.MELT_THRESHOLD + 12, m.MELT_THRESHOLD + 12, 3.0)
    assert m.ending_key() == "thin"


def test_the_ending_waits_until_round_four_then_reads_so_far_and_finally_when_the_run_is_over(game_env):
    m = game_env.module
    assert m.ending_line()[0] == "The crew is settling in"
    for _ in range(3):
        game_env.advance_round()
    head, title, _text = m.ending_line()
    assert head == "Ending so far" and title in {t for t, _x in m.ENDINGS.values()}
    m.runstate.run_over = True
    assert m.ending_line()[0] == "Ending"


def test_no_ending_is_a_game_over_and_each_one_keeps_a_hopeful_note(game_env):
    m = game_env.module
    assert len(m.ENDINGS) == 3
    for title, text in m.ENDINGS.values():
        assert "game over" not in (title + text).lower()
        assert len(text) > 60


def test_story_mode_changes_no_number_and_adds_nothing_to_the_save(game_env):
    m = game_env.module
    before = json.dumps(m.get_state(), sort_keys=True)
    m.render_station_crew()
    assert json.dumps(m.get_state(), sort_keys=True) == before
    assert "crew" not in " ".join(m.get_state())


def test_the_shared_story_toggle_hides_the_crew_and_only_the_crew_story_text():
    html = page_text("index.html")
    assert 'data-story-selectors=".region-flavor, #shared-research, #headline-ticker, #mascots, #station-crew"' in html
    assert 'id="station-crew"' in html and 'id="station-crew"' in page_text("pc.html")
