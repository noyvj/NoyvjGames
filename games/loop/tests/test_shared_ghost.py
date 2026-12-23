"""Z-3d1: Loop opts in to the shared ghost (shared/ghost.py). One circular-share number per cycle of the best chain on this
device is kept in localStorage (never in a save), drawn as a faint dashed labelled line on the Past chains graph with the
shared sentence in words and an off switch; an assisted or custom-rules chain neither becomes a ghost nor races one; hostile
stored data is dropped; the save is untouched. (The friend's-run ghost of GH-28 is separate: test_ghost_codes.py.)"""

import json

import ghost

BEST_KEY = "loop-best-ghost-v1"


class Store:
    def __init__(self, initial=None):
        self.data = dict(initial or {})

    def getItem(self, key):
        return self.data.get(key)

    def setItem(self, key, value):
        self.data[key] = value

    def removeItem(self, key):
        self.data.pop(key, None)


class Window:
    def __init__(self, store):
        self.localStorage = store


def _storage(env, monkeypatch, initial=None):
    store = Store(initial)
    monkeypatch.setattr(env.module, "_window", lambda: Window(store))
    return store


def _record(values, result=900.0):
    return {"result": result, "trace": ghost.make_trace(values, label="best chain")}


def _play(env, cycles, funds=3000.0):
    env.chain.funds = funds
    for i in range(cycles):
        env.invest_circularity("recycle")
        if i % 2:
            env.invest_circularity("reuse")
        env.advance_cycle()


def test_nothing_is_recorded_before_four_cycles(game_env, monkeypatch):
    store = _storage(game_env, monkeypatch)
    _play(game_env, 3)
    assert game_env.module.maybe_update_best_ghost() is False
    assert BEST_KEY not in store.data


def test_the_best_chain_is_stored_as_percent_one_number_per_cycle(game_env, monkeypatch):
    m = game_env.module
    store = _storage(game_env, monkeypatch)
    _play(game_env, 6)
    stored = json.loads(store.data[BEST_KEY])
    log = game_env.chain.circular_fraction_log
    assert stored["trace"]["turns"] == len(log) == 6
    assert stored["trace"]["values"] == [round(f * 100, 2) for f in log]
    assert stored["result"] == m.best_ghost["result"] > 0
    assert m.best_ghost_baseline is None        # this session's baseline is fixed at page load, not its own line


def test_a_worse_chain_never_replaces_the_stored_best(game_env, monkeypatch):
    m = game_env.module
    store = _storage(game_env, monkeypatch)
    m.best_ghost = _record([10, 20, 30, 40], result=1e8)
    _play(game_env, 5)
    assert m.maybe_update_best_ghost() is False
    assert BEST_KEY not in store.data


def test_an_old_device_with_no_record_loads_without_a_ghost(game_env, monkeypatch):
    m = game_env.module
    _storage(game_env, monkeypatch)
    assert m.load_best_ghost_record() is None
    assert m.best_ghost_curve() is None and m.best_ghost_sentence() == ""


def test_the_stored_record_round_trips_and_gives_a_curve_for_the_graph(game_env, monkeypatch):
    m = game_env.module
    rec = _record([10, 20, 30, 40, 50])
    _storage(game_env, monkeypatch, {BEST_KEY: json.dumps(rec)})
    assert m.load_best_ghost_record() == rec
    m.best_ghost_baseline = m.load_best_ghost_record()
    assert m.best_ghost_curve() == [0.1, 0.2, 0.3, 0.4, 0.5]


def test_hostile_stored_data_is_dropped(game_env, monkeypatch):
    m = game_env.module
    for bad in ("not json", "[]", '{"result": "x", "trace": 1}', '{"result": 5, "trace": {"values": [1]}}',
                '{"result": 1e30, "trace": {"turns": 4, "values": [1,2,3,4]}}',
                '{"result": 5, "trace": {"turns": 3, "values": [1,2,500]}}', "null"):
        _storage(game_env, monkeypatch, {BEST_KEY: bad})
        assert m.load_best_ghost_record() is None, bad


def test_the_sentence_is_the_shared_wording_in_cycles_and_points(game_env, monkeypatch):
    m = game_env.module
    _storage(game_env, monkeypatch)
    m.best_ghost_baseline = _record([50, 60, 70, 80])
    game_env.chain.circular_fraction_log = [0.55, 0.62]
    assert m.best_ghost_sentence() == "Ghost: you are 2 points ahead of your best chain at cycle 2."
    game_env.chain.circular_fraction_log = [0.55, 0.60]
    assert m.best_ghost_sentence() == "Ghost: level with your best chain at cycle 2."
    game_env.chain.circular_fraction_log = [0.50, 0.51]
    assert m.best_ghost_sentence() == "Ghost: your best chain was 9 points ahead at cycle 2."
    game_env.chain.circular_fraction_log = [0.5, 0.6, 0.7, 0.8, 0.9]
    assert m.best_ghost_sentence() == "Ghost: your best chain ended before cycle 5."


def test_the_graph_draws_a_dashed_labelled_line_behind_the_others(game_env, monkeypatch):
    m = game_env.module
    _storage(game_env, monkeypatch)
    m.best_ghost_baseline = _record([10, 20, 30, 40, 50])
    _play(game_env, 2)
    svg = m.past_chains_svg()
    assert 'data-testid="ghost-line"' in svg and "past-line--best" in svg
    assert "Ghost: best chain" in svg and "<title>Ghost: " in svg
    assert svg.index("past-line--best") < svg.index("past-line--now")


def test_with_no_ghost_the_graph_is_unchanged(game_env, monkeypatch):
    _storage(game_env, monkeypatch)
    _play(game_env, 2)
    assert "ghost-line" not in game_env.module.past_chains_svg()


def test_a_ghost_is_drawn_on_the_live_page_and_the_switch_hides_it(game_env, monkeypatch):
    m = game_env.module
    store = _storage(game_env, monkeypatch, {BEST_KEY: json.dumps(_record([10, 20, 30, 40, 50]))})
    m.best_ghost_baseline = m.load_best_ghost_record()
    _play(game_env, 3)
    el = game_env.elements
    assert "past-line--best" in el["past-chains-chart"].innerHTML
    assert el["best-ghost-toggle-wrap"].hidden is False and el["best-ghost-toggle"].checked is True
    assert el["best-ghost-note"].innerText.startswith("Ghost: ") and el["best-ghost-note"].hidden is False
    el["best-ghost-toggle"].checked = False
    el["best-ghost-toggle"].dispatch("change", None)
    assert store.data["loop-best-ghost-on"] == "0"
    assert "past-line--best" not in el["past-chains-chart"].innerHTML
    assert el["best-ghost-note"].innerText == "" and el["best-ghost-note"].hidden is True
    assert el["best-ghost-toggle-wrap"].hidden is False          # the switch stays so it can be turned back on
    el["best-ghost-toggle"].checked = True
    el["best-ghost-toggle"].dispatch("change", None)
    assert "past-line--best" in el["past-chains-chart"].innerHTML


def test_the_controls_are_built_from_python_with_a_real_checkbox_and_label(game_env):
    el = game_env.elements
    assert el["best-ghost-toggle"].attributes["type"] == "checkbox"
    assert el["best-ghost-toggle-wrap"].children[0] is el["best-ghost-toggle"]
    assert el["best-ghost-toggle-wrap"].children[1].innerText == "Show the ghost of my best chain"
    assert el["past-chains-chart"].after_nodes == [el["best-ghost-note"], el["best-ghost-toggle-wrap"]]
    assert el["best-ghost-toggle-wrap"].hidden is True and el["best-ghost-note"].hidden is True


def test_an_assisted_or_custom_chain_is_never_a_ghost_or_raced(game_env, monkeypatch):
    m = game_env.module
    store = _storage(game_env, monkeypatch)
    m.best_ghost_baseline = _record([10, 20, 30, 40, 50])
    game_env.chain.assist_used = True
    _play(game_env, 5)
    assert BEST_KEY not in store.data
    assert m.best_ghost_curve() is None and m.best_ghost_sentence() == ""
    assert "assisted or custom" in m.best_ghost_note_text()
    assert "past-line--best" not in game_env.elements["past-chains-chart"].innerHTML
    game_env.chain.assist_used = False
    game_env.chain.tuning = {"anything": 1}
    assert m.best_ghost_eligible() is False and m.maybe_update_best_ghost() is False


def test_the_save_is_untouched(game_env, monkeypatch):
    m = game_env.module
    _storage(game_env, monkeypatch)
    _play(game_env, 5)
    assert "best_ghost" not in json.dumps(m.get_state()).lower() and "best-ghost" not in json.dumps(m.get_state()).lower()
