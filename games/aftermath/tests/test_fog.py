"""FY-34: the opt-in fog of war (every event still to come is hidden until it arrives) and FY-35: the one Modifiers menu."""

import re

from .pagefiles import page_text

FORECAST_IDS = (
    "next-event-display", "expected-damage-display", "flawless-hint-display", "schedule-detail", "schedule-text",
    "countdown-note", "mentor-hint", "generational-memory-display", "neighbour-aid-display",
)


def _fog(game_env, on=True):
    game_env.elements["fog-toggle"].checked = on
    game_env.elements["fog-toggle"].dispatch("change", None)


def _forecast_text(game_env):
    texts = [game_env.elements[i].innerText for i in FORECAST_IDS if i in game_env.elements]
    texts += [chip.innerText + chip.title + chip.className for chip in game_env.elements["schedule-strip"].children]
    return "\n".join(t for t in texts if t)


def _named_events(m, text):
    return [label for label in m.EVENT_LABEL.values() if label.lower() in text.lower()]


def test_fog_is_off_by_default_and_the_forecast_names_the_event(game_env):
    m = game_env.module
    assert m.run.fog is False
    assert _named_events(m, game_env.elements["next-event-display"].innerText)
    assert "fog" not in m.get_state()


def test_fog_hides_every_event_still_to_come(game_env):
    m = game_env.module
    game_env.elements["mentor-toggle"].checked = True
    game_env.elements["mentor-toggle"].dispatch("change", None)
    _fog(game_env)
    assert m.run.fog is True
    assert not _named_events(m, _forecast_text(game_env))
    assert "hidden by the fog" in game_env.elements["next-event-display"].innerText
    assert "hidden by the fog" in game_env.elements["expected-damage-display"].innerText
    assert "event-category--" not in game_env.elements["next-event-display"].className
    assert len(game_env.elements["schedule-strip"].children) == len(m.run.schedule)
    assert not _named_events(m, m.tab_title())
    assert not _named_events(m, m.unspent_confirm_message(m.run))
    assert m.real_world_event_type() is None


def test_an_event_is_shown_once_it_has_arrived_and_the_next_stays_hidden(game_env):
    m = game_env.module
    _fog(game_env)
    first = m.run.next_event_type()
    game_env.resolve_event()
    assert m.EVENT_LABEL[first] in game_env.elements["last-event-display"].innerText
    chips = game_env.elements["schedule-strip"].children
    assert m.EVENT_LABEL[first] in chips[0].innerText
    assert all("Hidden" in chip.innerText for chip in chips[1:])
    assert not _named_events(m, game_env.elements["next-event-display"].innerText)


def test_fog_changes_no_number_and_locks_once_the_run_is_under_way(game_env):
    m = game_env.module
    plain, fogged = m.RunState(run_number=4), m.RunState(run_number=4)
    assert fogged.set_fog(True)
    for state in (plain, fogged):
        state.invest_resilience()
        state.resolve_next_event()
    assert (plain.resources, plain.damage_taken) == (fogged.resources, fogged.damage_taken)
    assert fogged.set_fog(False) is False and fogged.fog is True


def test_insurance_and_bets_are_off_in_fog_and_cover_already_bought_comes_back(game_env):
    m = game_env.module
    resources = m.run.resources
    assert m.run.set_cover("insurance")
    _fog(game_env)
    assert m.run.cover is None and m.run.resources == resources
    assert m.run.cover_quote() is None and m.run.set_cover("bet") is False
    assert game_env.elements["cover-insurance-button"].hidden is True
    assert game_env.elements["cover-bet-button"].hidden is True
    assert "off in fog" in game_env.elements["event-actions-status"].innerText


def test_skill_help_and_options_give_nothing_away_in_fog(game_env):
    m = game_env.module
    _fog(game_env)
    assert not _named_events(m, m.skill_helps_text("early_warning"))
    game_env.elements["omens-toggle"].checked = True
    game_env.elements["omens-toggle"].dispatch("change", None)
    assert game_env.elements["omens-blurb"].innerText == m.FOG_HIDDEN_LINE


def test_fog_survives_a_save_and_load_and_old_saves_load_without_it(game_env):
    m = game_env.module
    _fog(game_env)
    game_env.resolve_event()
    saved = m.get_state()
    assert saved["fog"] is True
    old = {k: v for k, v in saved.items() if k != "fog"}
    m.load_state(old)
    assert m.run.fog is False
    m.load_state(saved)
    assert m.run.fog is True and "hidden by the fog" in game_env.elements["next-event-display"].innerText


def test_a_finished_fog_run_is_labelled_and_a_challenge_run_has_no_fog(game_env):
    m = game_env.module
    _fog(game_env)
    while not m.run.is_complete():
        game_env.resolve_event()
    assert m.run_log_history[-1]["fog"] is True
    assert "fog of war" in m.run_summary_text()
    assert not m.RunState(run_number=2, normalised=True).set_fog(True)


def test_scenario_and_length_sit_inside_the_one_modifiers_menu():
    page = page_text()
    menu = re.search(r'<details id="run-options-panel".*?</details>', page, re.S).group(0)
    assert "<summary>🎲 Modifiers</summary>" in menu
    for element_id in ("scenario-select", "extended-run-toggle", "run-options-body"):
        assert f'id="{element_id}"' in menu


# ---- GE-3: Early Warning and Mutual Aid see into the fog ------------------------------------------
def _own(game_env, *skills):
    game_env.module.skill_tree.unlocked.update(skills)


def test_ge3_each_sight_skill_reveals_its_own_count_ahead(game_env):
    m = game_env.module
    for owned, visible in (((), 0), (("early_warning",), 1), (("mutual_aid_network",), 2), (("early_warning", "mutual_aid_network"), 3)):
        m.skill_tree.unlocked.clear()
        _own(game_env, *owned)
        state = m.RunState(run_number=3)
        assert state.set_fog(True)
        assert [state.fogged(i) for i in range(len(state.schedule))] == [i >= visible for i in range(len(state.schedule))]
        state.resolve_next_event()
        assert [state.fogged(i) for i in range(len(state.schedule))] == [i >= visible + 1 for i in range(len(state.schedule))]


def test_ge3_hint_names_what_is_still_missing_and_goes_once_both_are_owned(game_env):
    m = game_env.module
    _fog(game_env)
    text = game_env.elements["expected-damage-display"].innerText
    assert "Early Warning Systems shows the next event" in text and "Mutual Aid Network shows 2 more events" in text
    _own(game_env, "early_warning")
    m.render()
    assert _named_events(m, game_env.elements["next-event-display"].innerText)
    assert m.run.fog_hint() == "To see further in fog: Mutual Aid Network shows 2 more events."
    assert m.run.fog_hides_later() is True
    _own(game_env, "mutual_aid_network")
    assert m.run.fog_hint() == ""


def test_ge3_insurance_is_offered_for_a_visible_event_and_later_events_stay_out_of_lists(game_env):
    m = game_env.module
    _own(game_env, "early_warning")
    resources = m.run.resources
    assert m.run.set_cover("insurance")
    _fog(game_env)
    assert m.run.cover is not None and m.run.resources < resources
    chips = game_env.elements["schedule-strip"].children
    assert "Hidden" not in chips[0].innerText
    assert all("Hidden" in chip.innerText for chip in chips[1:])
    assert "fog hides" in m.skill_helps_text("civic_preparedness")


def test_ge3_blindfold_takes_the_early_warning_sight_away(game_env):
    m = game_env.module
    _own(game_env, "early_warning")
    state = m.RunState(run_number=2)
    assert state.set_curses(["blindfold"])
    assert state.set_fog(True)
    assert state.fogged()
