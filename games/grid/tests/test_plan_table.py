from .pagefiles import page_text


def test_plan_table_markup():
    html = page_text()
    assert 'id="plan-table"' in html
    assert 'id="plan-body"' in html
    for k in ("plant", "cost", "output", "emissions", "payback"):
        assert f'id="plan-sort-{k}"' in html


def _rows(m):
    return {r["type"]: r for r in m.plan_rows()}


def test_plan_rows_numbers(game_env):
    rows = _rows(game_env.module)
    assert rows["coal"]["cost"] == 50 and rows["coal"]["output"] == 20
    assert rows["coal"]["emissions"] == 60.0
    assert round(rows["coal"]["payback"], 2) == 1.25
    assert rows["nuclear"]["payback"] == 1.0
    assert rows["solar"]["payback"] == 4.0
    assert rows["battery"]["payback"] is None


def test_plan_sort_puts_rows_with_no_payback_last_either_way(game_env):
    m = game_env.module
    ascending = [r["type"] for r in m.sort_plan_rows(m.plan_rows(), "payback", False)]
    descending = [r["type"] for r in m.sort_plan_rows(m.plan_rows(), "payback", True)]
    assert ascending[:2] == ["nuclear", "coal"] and ascending[-1] == "battery"
    assert descending[0] == "solar" and descending[-1] == "battery"


def test_plan_rows_affordable_follows_funds(game_env):
    m = game_env.module
    m.state.funds = 60
    assert {t for t, r in _rows(m).items() if r["affordable"]} == {"coal", "gas"}


def test_set_plan_sort_flips_the_same_column_and_rejects_unknown_ones(game_env):
    m = game_env.module
    assert m.set_plan_sort("cost") is True and m.plan_sort_key == "cost" and m.plan_sort_reverse is False
    assert m.set_plan_sort("cost") is True and m.plan_sort_reverse is True
    assert m.set_plan_sort("bogus") is False and m.plan_sort_key == "cost"


def test_render_draws_seven_rows_with_a_build_button_each(game_env):
    game_env.module.render()
    body = game_env.elements["plan-body"].innerHTML
    assert body.count("<tr>") == 7
    assert 'data-plant="coal"' in body
    game_env.module.state.funds = 0
    game_env.module.render()
    assert game_env.elements["plan-body"].innerHTML.count(" disabled ") == 7


def test_render_marks_the_sorted_column(game_env):
    game_env.module.set_plan_sort("cost")
    game_env.module.render()
    assert game_env.elements["plan-sort-cost"].innerText == "Cost ▲"
    assert game_env.elements["plan-sort-payback"].innerText == "Payback (rounds)"


class _Target:
    def __init__(self, plant):
        self.plant = plant

    def getAttribute(self, name):
        return self.plant if name == "data-plant" else None


class _Event:
    def __init__(self, target):
        self.target = target


def test_clicking_a_build_button_builds_that_plant(game_env):
    m = game_env.module
    before = m.state.plant_counts["coal"]
    game_env.elements["plan-body"].dispatch("click", _Event(_Target("coal")))
    assert m.state.plant_counts["coal"] == before + 1


def test_clicks_that_are_not_on_a_build_button_do_nothing(game_env):
    m = game_env.module
    counts = dict(m.state.plant_counts)
    game_env.elements["plan-body"].dispatch("click", _Event(_Target(None)))
    game_env.elements["plan-body"].dispatch("click", _Event(_Target("fusion")))
    game_env.elements["plan-body"].dispatch("click", None)
    assert m.state.plant_counts == counts


def test_clicking_a_sort_heading_sorts_and_redraws(game_env):
    game_env.elements["plan-sort-cost"].dispatch("click", None)
    assert game_env.module.plan_sort_key == "cost"
    assert game_env.elements["plan-sort-cost"].innerText == "Cost ▲"
