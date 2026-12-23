"""I-10: Side by side. The player's region and the neighbouring district in two columns (tabs on a phone), the same measure
highlighted in both columns on hover or focus. The highlight is CSS, so the wiring tests read the stylesheet."""
import json
import re
from pathlib import Path

from pagefiles import game_css
from systems_helpers import click_act

GAME_DIR = Path(__file__).resolve().parent.parent


def _open_neighbor(env):
    env.region.round_number = 3
    assert env.module.open_neighbor() is True


def test_the_panel_starts_closed_and_the_button_opens_and_closes_it(game_env):
    panel = game_env.elements["dual-panel"]
    button = game_env.elements["dual-toggle-button"]
    game_env.module.render()
    assert panel.hidden is True and button.innerText == "↔️ Side by side"
    button.dispatch("click", None)
    assert panel.hidden is False and button.innerText == "Hide Side by side"
    assert button.attributes["aria-expanded"] == "true"
    button.dispatch("click", None)
    assert panel.hidden is True and button.attributes["aria-expanded"] == "false"


def test_without_the_neighbour_it_says_when_it_opens(game_env):
    game_env.elements["dual-toggle-button"].dispatch("click", None)
    html = game_env.elements["dual-body"].innerHTML
    assert "not open yet" in html and "round 3" in html and "dual-col" not in html


def test_both_columns_list_the_same_measures(game_env):
    _open_neighbor(game_env)
    game_env.elements["dual-toggle-button"].dispatch("click", None)
    html = game_env.elements["dual-body"].innerHTML
    for side in ("region", "neighbor"):
        column = re.search(rf'<section class="dual-col dual-col--{side}".*?</section>', html, re.S).group(0)
        assert re.findall(r'data-metric="(\w+)"', column) == [
            "funds", "capacity", "housing", "services", "infrastructure", "strain", "integrated", "wellbeing",
        ]
    assert "Your region, Funds: 300" in html and "Neighbouring district, Funds: 100" in html
    assert "Your region" in html and "Neighbouring district" in html


def test_the_better_value_of_each_pair_is_marked_in_words(game_env):
    _open_neighbor(game_env)
    game_env.elements["dual-toggle-button"].dispatch("click", None)
    html = game_env.elements["dual-body"].innerHTML
    region_col = re.search(r'<section class="dual-col dual-col--region".*?</section>', html, re.S).group(0)
    neighbor_col = re.search(r'<section class="dual-col dual-col--neighbor".*?</section>', html, re.S).group(0)
    assert "Funds: 300 (ahead)" in region_col and "(ahead)" not in re.search(r"Funds: 100[^<]*", neighbor_col).group(0)
    assert "Housing capacity: 30 (ahead)" in neighbor_col  # the neighbour starts with housing, the player with none
    game_env.module.runstate.neighbor.total_arrivals = 500.0  # the neighbour is far more strained than the player's region
    game_env.module.render()
    region_col = re.search(r'<section class="dual-col dual-col--region".*?</section>', game_env.elements["dual-body"].innerHTML, re.S).group(0)
    assert "Strain: 0% (ahead)" in region_col  # for strain, the lower value is the better one
    assert game_env.module._lead(10, 40, False) == "region" and game_env.module._lead(40, 10, False) == ""
    assert game_env.module._lead(10, 10, True) == "" and game_env.module._lead(10.4, 10, True) == ""


def test_the_phone_tabs_switch_one_column_at_a_time(game_env):
    _open_neighbor(game_env)
    game_env.elements["dual-toggle-button"].dispatch("click", None)
    html = game_env.elements["dual-body"].innerHTML
    assert 'data-dual-tab="region"' in html and 'aria-selected="true" data-act="dual:tab:region"' in html
    click_act(game_env, "dual-body", "dual:tab:neighbor")
    html = game_env.elements["dual-body"].innerHTML
    assert 'data-dual-tab="neighbor"' in html and 'aria-selected="true" data-act="dual:tab:neighbor"' in html
    assert game_env.module.dual_action("tab:neighbor") == ""  # already showing it: nothing changed
    assert game_env.module.dual_action("tab:nowhere") == ""


def test_the_neighbour_column_follows_the_neighbour_round_by_round(game_env):
    _open_neighbor(game_env)
    game_env.elements["dual-toggle-button"].dispatch("click", None)
    before = game_env.elements["dual-body"].innerHTML
    game_env.advance_round()
    assert game_env.elements["dual-body"].innerHTML != before


def test_the_panel_is_a_desktop_window_with_a_menu_entry_and_an_esc_entry(game_env):
    config = json.loads((GAME_DIR / "pc-config.json").read_text(encoding="utf-8"))
    assert ["dual-panel", "dual-toggle-button", "Side by side"] in config["windows"]
    records = [g for g in config["toolbar"]["menu"] if g["heading"] == "Records"][0]
    assert "dual-toggle-button" in records["ids"]
    assert '{ toggle: "dual-toggle-button", panel: "dual-panel" }' in (GAME_DIR / "shortcuts.js").read_text(encoding="utf-8")


def test_every_measure_has_a_linked_highlight_rule_and_phones_get_tabs():
    css = game_css()
    for metric in ("funds", "capacity", "housing", "services", "infrastructure", "strain", "integrated", "wellbeing"):
        assert f'.dual-grid:has(.dual-row[data-metric="{metric}"]:hover) .dual-row[data-metric="{metric}"]' in css
        assert f'.dual-grid:has(.dual-row[data-metric="{metric}"]:focus) .dual-row[data-metric="{metric}"]' in css
    assert "grid-template-columns: 1fr 1fr" in css
    assert '.dual-grid[data-dual-tab="region"] .dual-col--neighbor' in css
    assert "min-height: 44px" in css[css.index(".dual-tabs { display: flex; }"):]
