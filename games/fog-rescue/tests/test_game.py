"""Playing through `handle`: lighting, stepping back, restoring, the free check, the hint ladder, chapters and difficulty."""

import json

import game
import solver
import woods
from helpers import clear, fresh, h, route


def lamps(view):
    return view["wood"]["lanterns"]


def test_a_fresh_game_opens_on_the_first_wood_and_saves_nothing():
    view = fresh()
    assert view["wood"]["id"] == "c1w1" and view["wood"]["used"] == 0 and view["totals"]["cleared"] == 0
    assert sum(1 for lamp in lamps(view) if lamp["flame"]) == 1
    assert [c["open"] for c in view["chapters"]] == [True, False, False, False, False]
    assert game.get_state() == {}


def test_lighting_moves_the_flame_and_refusals_say_why():
    view = fresh()
    flame = next(lamp["n"] for lamp in lamps(view) if lamp["flame"])
    out = h("light", n=flame)
    assert not out["ok"] and "already" in out["message"]
    assert not h("light", n=99)["ok"] and not h("light", n="1")["ok"] and not h("light", n=True)["ok"]
    target = next(lamp["n"] for lamp in lamps(view) if lamp["reach"])
    out = h("light", n=target)
    assert out["ok"] and out["wood"]["used"] == 1 and out["totals"]["lit"] == 1
    assert lamps(out)[target]["flame"] and out["message"].startswith("Lantern %d lit." % (target + 1))


def test_clearing_records_the_wood_the_card_the_cast_and_a_flame_mark():
    fresh()
    out = clear("c1w2")
    assert out["wood"]["home"] and out["wood"]["cleared"] and out["wood"]["tag"]
    assert "Everyone is home" in out["message"] and "Flame mark" in out["message"]
    assert [c["id"] for c in out["cards"]] == ["c1w2"]
    assert out["cards"][0]["home"] == [{"kind": "traveller", "name": "Bryn"}]
    assert out["totals"]["travellers"] == 1 and out["totals"]["creatures"] == 0
    assert [p["name"] for p in out["cast"]["travellers"] if p["met"]] == ["Bryn"]
    assert not h("light", n=0)["ok"] and not h("hint")["ok"]
    assert not any(lamp["reach"] for lamp in out["wood"]["lanterns"])


def test_step_back_and_restore_are_free_and_a_cleared_wood_stays_cleared():
    fresh()
    clear("c1w1")
    out = h("back")
    assert out["wood"]["used"] == 2 and not out["wood"]["home"] and out["wood"]["cleared"]
    out = h("restore")
    assert out["wood"]["used"] == 0 and out["totals"] == dict(out["totals"], backs=1, restores=1, cleared=1)
    assert not h("back")["ok"] and not h("restore")["ok"]


def test_each_wood_keeps_its_own_walk():
    view = fresh()
    h("light", n=next(lamp["n"] for lamp in lamps(view) if lamp["reach"]))
    h("wood", id="c1w2")
    assert h("open")["wood"]["used"] == 0
    assert h("wood", id="c1w1")["wood"]["used"] == 1


def test_chapters_open_at_five_of_eight():
    fresh()
    out = h("wood", id="c2w1")
    assert not out["ok"] and "5 woods of The Edge" in out["message"]
    for n in range(1, 5):
        clear("c1w%d" % n)
    assert not h("wood", id="c2w1")["ok"]
    out = clear("c1w7")
    assert "The Orchard" in out["message"] and h("wood", id="c2w1")["ok"]
    assert not h("wood", id="c3w1")["ok"]


def test_step_and_next_only_visit_open_woods():
    fresh()
    assert h("step", by=-1)["wood"]["id"] == "c1w8"
    assert h("step", by=1)["wood"]["id"] == "c1w1"
    clear("c1w1")
    assert h("next")["wood"]["id"] == "c1w2"
    assert not h("step", by=2)["ok"]


def test_the_check_says_how_far_home_and_admits_a_dead_end():
    fresh()
    out = h("check")
    assert "at the fewest" in out["message"] and "3 lanterns" in out["message"]
    fresh("hard")
    assert h("check")["message"] == "Yes, everyone can still get home from here."
    fresh()
    for n in range(1, 6):
        clear("c1w%d" % n)
    wd = game.wood_of("c2w2")
    dead = set(solver.dead_states(wd))
    walk = _walk_into(wd, dead)
    h("wood", id="c2w2")
    for n in walk:
        h("light", n=n)
    assert h("check")["message"].startswith("No.")
    out = h("hint")
    assert "nobody can bring everyone home" in out["wood"]["hint"]["nudge"]
    out = h("restore")
    assert out["totals"]["restores"] >= 1 and game.game.waited
    assert [a for a in out["achievements"] if a["id"] == "waiting"][0]["earned"]


def _walk_into(wd, dead):
    paths = {wd.first_state(): []}
    todo = [wd.first_state()]
    while todo:
        state = todo.pop(0)
        for n in wd.links[state[0]]:
            after = wd.light(state, n)[0]
            if after not in paths:
                paths[after] = paths[state] + [n]
                if after in dead:
                    return paths[after]
                if not wd.home(after):
                    todo.append(after)
    raise AssertionError("no dead end")


def test_the_hint_ladder_opens_one_rung_at_a_time_and_follows_the_walk():
    fresh()
    assert not h("route")["ok"]
    out = h("hint")
    assert out["wood"]["hint"]["nudge"] and not out["wood"]["hint"]["hint"] and "Fawn" in out["wood"]["hint"]["nudge"]
    out = h("hint")
    assert out["wood"]["hint"]["hint"] == "Light lantern %d next." % (route("c1w1")[0] + 1)
    assert not h("route")["ok"]
    out = h("hint")
    assert out["wood"]["hint"]["route"] == route("c1w1")
    assert not h("hint")["ok"]
    out = h("light", n=route("c1w1")[0])
    assert out["wood"]["hint"]["route"] == solver.solve(game.wood_of("c1w1"), game.game.state()), "worked from where you are"


def test_light_them_for_me_clears_the_wood_and_gives_the_trails():
    fresh()
    for _ in range(3):
        h("hint")
    out = h("route")
    assert out["wood"]["home"] and out["wood"]["cleared"]
    assert out["wood"]["creatures"][0]["trail"]
    assert h("open")["wood"]["creatures"][0]["trail"] == [], "trails are only for the action that walked them"


def test_difficulty_changes_help_and_the_mark_bar_never_the_rules():
    words = {}
    for level in ("easy", "normal", "hard"):
        fresh(level)
        view = h("wood", id="c1w3")
        reachable = [lamp for lamp in lamps(view) if lamp["reach"]]
        words[level] = [lamp["preview"] for lamp in reachable]
        ghosts = any(lamp["ghosts"] for lamp in reachable)
        assert ghosts == (level == "easy")
    assert all(w == "" for w in words["hard"])
    assert any("would move" in w for w in words["normal"]) and not any("Would walk" in w for w in words["normal"])
    assert any("Would walk" in w for w in words["easy"])
    assert not h("difficulty", level="silly")["ok"]


def test_the_easy_bar_allows_two_extra_lanterns_for_a_mark():
    for level in ("easy", "normal", "hard"):
        fresh(level)
        wd = game.wood_of("c1w1")
        walk = _longer_route(wd, woods.BY_ID["c1w1"]["par"] + 2)
        for n in walk:
            out = h("light", n=n)
        assert out["wood"]["home"] and out["wood"]["tag"] == (level == "easy"), (level, walk)


def _longer_route(wd, length):
    todo = [(wd.first_state(), [])]
    while todo:
        state, walk = todo.pop(0)
        for n in wd.links[state[0]]:
            after = wd.light(state, n)[0]
            if wd.home(after):
                if len(walk) + 1 == length:
                    return walk + [n]
            elif len(walk) + 1 < length:
                todo.append((after, walk + [n]))
    raise AssertionError("no walk of that length")


def test_reset_keeps_the_difficulty():
    fresh("easy")
    clear("c1w1")
    out = h("reset")
    assert out["difficulty"] == "easy" and out["totals"]["cleared"] == 0 and game.get_state() == {}


def test_bad_requests_are_answered_not_crashed():
    assert json.loads(game.handle("nonsense"))["error"] == "bad request"
    assert json.loads(game.handle("[1]"))["error"] == "bad request"
    assert "error" in h("fly")
    assert not h("wood", id=["c1w1"])["ok"] and not h("wood", id="zz")["ok"]
