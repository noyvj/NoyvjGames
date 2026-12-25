"""R4-CLP: the "made for you" features in the engine."""

import json
import letters
import re
from pathlib import Path

import play
import progress
import puzzles
import scraps
import seat
import tree
from core import S
from puzzle import Rng
from setdata import year_of

GAME_DIR = Path(__file__).resolve().parent.parent


def state_json(g):
    return json.loads(json.dumps(g.get_state()))


def reload(g, data):
    g.reset_engine()
    g.load_state(data)


# ---- CLP-27: one steady total ----------------------------------------------------------------------------------------

def test_understood_counts_finds_and_solves_and_only_goes_up(p, g):
    assert p.call("boot")["view"]["understood"]["total"] == 0
    r = p.solve()
    first = r["view"]["understood"]["total"]
    assert first == r["view"]["set"]["found"] > 0
    assert p.call("show_answer")["ok"] is False and p.call("next")["view"]["understood"]["total"] == first
    assert progress.record("logic", "x:0") and not progress.record("logic", "x:0")
    assert progress.record("dig", "d:1")
    u = p.call("boot")["view"]["understood"]
    assert u["total"] == first + 1 and u["words"] == "1 logic grid, 1 dug artefact"


def test_practice_is_saved_merged_and_hostile_values_dropped(p, g):
    assert "practice" not in g.get_state()
    progress.record("case", "a")
    saved = state_json(g)
    assert saved["practice"] == {"case": ["a"]}
    reload(g, saved)
    assert S["practice"] == {"case": {"a"}}
    g.load_state({"practice": {"case": [1, "", "x" * 200, "b"], "nope": ["z"], "logic": "no"}})
    assert S["practice"] == {"case": {"a", "b"}}
    p.call("reset")
    assert S["practice"] == {}


# ---- CLP-2: the 100% checklist ---------------------------------------------------------------------------------------

def checklist(p):
    return p.call("checklist")["checklist"]


def test_the_checklist_lists_everything_missing_with_its_mode_and_gives_nothing_away(p, g, sample):
    c = checklist(p)
    assert c["found"] == 0 and c["total"] == sum(x["total"] for x in c["groups"])
    assert [x["id"] for x in c["groups"]] == ["events", "elsewhere", "people", "places", "links", "claims", "passages", "choices"]
    text = json.dumps(c)
    for a in sample.accounts:
        assert not any(x["author"] in x_text for x in a["passages"] for x_text in [json.dumps(c["groups"][6])])
    assert not any(str(year) in text for year in (1789, 1863, 1969))
    assert all(m["how"] and m["mode"] for x in c["groups"] for m in x["missing"])
    link = c["groups"][4]["missing"][0]["what"]
    r = sample.relations[0]
    assert sample.events[r["from"]]["title"] not in link


def test_the_checklist_shrinks_as_things_are_found(p, g, sample):
    p.solve()
    c = checklist(p)
    assert c["found"] == p.call("boot")["view"]["set"]["found"] > 0
    S["sets"][sample.id]["learned"] |= set(sample.events)
    events = checklist(p)["groups"][:4]
    assert all(x["missing"] == [] for x in events)


# ---- CLP-1: three goals ----------------------------------------------------------------------------------------------

def test_there_are_always_three_goals_and_they_follow_what_is_open(p, g, sample):
    goals = p.call("boot")["view"]["goals"]
    assert [x["id"] for x in goals] == ["moments", "people", "places"] and goals[0]["text"] == "Find 3 more moments"
    S["sets"][sample.id]["learned"] |= set(sample.events)
    goals = p.call("boot")["view"]["goals"]
    assert [x["id"] for x in goals] == ["web", "claims", "sources"]
    prog = S["sets"][sample.id]
    prog["threads"] |= set(sample.web_relation_ids())
    prog["sorted"] |= set(sample.myth_claim_ids())
    prog["judged"] |= set(sample.passage_keys())
    prog["decided"].update({d["id"]: {"picked": d["chosen"]} for d in sample.decisions})
    goals = p.call("boot")["view"]["goals"]
    assert [x["id"] for x in goals] == ["review", "day", "again"]


# ---- CLP-13: welcome back --------------------------------------------------------------------------------------------

def test_the_view_says_where_you_are_in_each_mode_without_dates(p, g, sample):
    assert p.call("boot")["view"]["where"] == "Timeline, \u201cFounding years\u201d, in American presidents (sample)"
    S["sets"][sample.id]["learned"] |= set(sample.events)
    for mode, start in (("web", None), ("myth", None), ("account", None), ("decision", None), ("review", None)):
        where = p.call("mode", mode=mode)["view"]["where"]
        assert where.endswith("American presidents (sample)") and "186" not in where and "18" + "03" not in where


# ---- CLP-21: the same year in every set ------------------------------------------------------------------------------

def test_years_lists_only_what_has_been_found(p, g, sample):
    assert p.call("years")["years"] == []
    S["sets"][sample.id]["learned"] |= {"e-washington-oath", "c-bastille", "e-kennedy"}
    assert p.call("years")["years"] == [{"year": 1789, "label": "1789", "count": 2}, {"year": 1963, "label": "1963", "count": 1}]
    got = p.call("year", year=1789)["year"]["entries"]
    assert {e["id"] for e in got} == {"e-washington-oath", "c-bastille"}


# ---- CLP-23: the puzzle shelf ----------------------------------------------------------------------------------------

def test_a_kept_puzzle_is_saved_loaded_and_played_again(p, g, sample):
    p.call("boot")
    p.call("start", section="s1", round=2)
    assert p.call("bookmark", name="Favourite")["view"]["shelf"][0]["about"].startswith("Timeline: Founding years, puzzle 3")
    tray = p.call("boot")["view"]["puzzle"]["tray"]
    saved = state_json(g)
    reload(g, saved)
    p.call("start", section="s1", round=0)
    v = p.call("bookmark_play", name="Favourite")["view"]
    assert v["puzzle"]["tray"] == tray and v["mode"] == "timeline"


def test_other_boards_can_be_kept_and_hostile_shelf_entries_are_dropped(p, g, sample):
    S["sets"][sample.id]["learned"] |= set(sample.events)
    p.call("mode", mode="web")
    assert p.call("bookmark", name="Threads")["ok"]
    assert S["bookmarks"][0]["mode"] == "web"
    p.call("mode", mode="timeline")
    assert p.call("bookmark_play", name="Threads")["view"]["mode"] == "web"
    p.call("mode", mode="review")
    assert p.call("bookmark", name="No")["ok"] is False
    good = {"name": "A", "set": sample.id, "section": "s1", "round": 0}
    g.reset_engine()
    g.load_state({"bookmarks": [good, dict(good, name=""), dict(good, name="B", section="zz"), dict(good, name="C", round=-1),
                                dict(good, name="D", mode="dig"), 7]})
    assert S["bookmarks"] == [good]
    g.load_state({"bookmarks": [good]})
    assert len(S["bookmarks"]) == 1


# ---- CLP-14: restore points ------------------------------------------------------------------------------------------

def test_a_restore_point_rewinds_the_board_and_keeps_what_was_found(p, g, sample):
    p.call("boot")
    tray = p.call("boot")["view"]["puzzle"]["tray"]
    p.call("place", event=tray[0], slot=0)
    assert p.call("restore_save", name="one down")["view"]["restores"][0]["name"] == "one down"
    p.solve()
    learned = set(S["sets"][sample.id]["learned"])
    v = p.call("restore_load", name="one down")["view"]
    assert v["puzzle"]["status"] == "playing" and v["puzzle"]["slots"][0]["card"] == tray[0]
    assert S["sets"][sample.id]["learned"] == learned
    saved = state_json(g)
    reload(g, saved)
    assert [r["name"] for r in S["restores"]] == ["one down"]
    g.reset_engine()
    g.load_state({"restores": [{"name": "x", "mode": "timeline", "data": {"set": "zz"}}, {"name": "y", "mode": "dig"}, 3]})
    assert S["restores"] == []


# ---- CLP-25: the class review ----------------------------------------------------------------------------------------

def test_a_class_review_is_five_cards_saved_after_every_answer(p, g, sample):
    assert p.call("class_start")["ok"] is False
    S["sets"][sample.id]["learned"] |= set(sample.events)
    card = p.call("class_start")["view"]["classrun"]["card"]
    assert card["total"] == 5 and card["answered"] is False and "message" not in card and "claim" not in card
    v = p.call("class_answer", choice=card["options"][0]["id"])["view"]["classrun"]["card"]
    assert v["answered"] and v["claim"]["sources"]
    assert len(S["sets"][sample.id]["srs"]) == 1
    saved = state_json(g)
    reload(g, saved)                      # closed half way: the place is kept
    assert p.call("boot")["view"]["classrun"]["card"]["answered"] is True
    for n in range(2, 6):
        card = p.call("class_next")["view"]["classrun"]["card"]
        assert card["n"] == n
        p.call("class_answer", choice=card["options"][0]["id"])
    done = p.call("class_next")["view"]
    assert done["classrun"]["finished"]["total"] == 5 and done["classrun"]["count"] == 1
    assert done["understood"]["practice"] == 1 and "classrun" not in g.get_state()
    g.reset_engine()
    g.load_state({"classrun": {"set": sample.id, "at": 9, "cards": []}})
    g.load_state({"classrun": {"set": sample.id, "at": 0, "cards": [{"key": "ev:zz", "asked": 0, "right": None}]}})
    assert S["classrun"] is None


# ---- CLP-20: dry footnotes -------------------------------------------------------------------------------------------

def test_footnotes_joke_about_paperwork_and_never_about_suffering():
    text = (GAME_DIR / "app-26-calm.js").read_text(encoding="utf-8")
    block = text.split("var FOOTNOTES = [")[1].split("];")[0]
    assert block.count('",') >= 10
    assert not re.search(r"\b(war|dead|death|died|kill\w*|shot|slave\w*|massacre|battle|president|lincoln|washington)\b", block, re.I)


# ---- CLP-17: the glitch hunt -----------------------------------------------------------------------------------------

def test_the_glitch_hunt_changes_exactly_one_year_and_counts_a_catch(p, g, sample):
    assert p.call("drill_start")["ok"] is False
    S["sets"][sample.id]["learned"] |= set(sample.events)
    seen = set()
    for turn in range(12):
        d = p.call("drill_start")["view"]["drill"]
        assert len(d["lines"]) == 4 and "answer" not in d
        true = [sample.date_claim(e)["text"] for e in S["boards"]["drill"]["lines"]]
        wrong = [i for i, line in enumerate(d["lines"]) if line["text"] != true[i]]
        assert len(wrong) == 1
        assert all(len(line["sources"]) >= 3 for line in d["lines"])
        other = next(i for i in range(4) if i != wrong[0])
        d = p.call("drill_pick", line=other)["view"]["drill"]
        assert d["lines"][other]["checked"] and d["status"] == "playing"
        r = p.call("drill_pick", line=wrong[0])["view"]
        assert r["drill"]["status"] == "solved" and r["drill"]["answer"]["n"] == wrong[0]
        seen.add(tuple(S["boards"]["drill"]["lines"]))
    assert len(seen) > 6 and r["drill"]["count"] == 12 and r["understood"]["practice"] == 12
    assert S["sets"][sample.id]["learned"] == set(sample.events)


# ---- CLP-10: the logic grid ------------------------------------------------------------------------------------------

def test_every_logic_grid_has_exactly_one_order_and_no_spare_clue(sample):
    pool = list(sample.events)
    for seed in range(40):
        answer, clues = play.make_logic(sample, pool, Rng("t%d" % seed))
        years = {e: year_of(sample.events[e]) for e in answer}
        assert play.solutions(clues, answer, years) == [answer]
        for i in range(len(clues)):
            assert len(play.solutions(clues[:i] + clues[i + 1:], answer, years)) > 1
        assert not any(re.search(r"\b1[789]\d\d\b", play._clue(sample, *c)) for c in clues)


def test_the_logic_grid_is_checked_and_counted(p, g, sample):
    assert p.call("logic_start")["ok"] is False
    S["sets"][sample.id]["learned"] |= set(sample.events)
    v = p.call("logic_start")["view"]["logic"]
    assert len(v["events"]) == 5 and v["clues"] and "answer" not in v
    answer = S["boards"]["logic"]["answer"]
    assert p.call("logic_check", order=["", "", "", "", ""])["ok"] is False
    wrong = [answer[1], answer[0]] + answer[2:]
    assert "3 of 5" in p.call("logic_check", order=wrong)["view"]["logic"]["message"]
    r = p.call("logic_check", order=answer)["view"]
    assert r["logic"]["status"] == "solved" and r["logic"]["count"] == 1 and len(r["logic"]["answer"]) == 5


# ---- CLP-19: the shortest chain --------------------------------------------------------------------------------------

def test_a_chain_uses_only_confirmed_cause_links_and_gives_a_medal(p, g, sample):
    assert p.call("chain_start")["ok"] is False
    S["sets"][sample.id]["learned"] |= set(sample.events)
    r = sample.relations[0]
    assert not any("cause" in w for w in puzzles.links(sample, [], r["from"], r["to"]))
    assert "led to" in puzzles.links(sample, [r["id"]], r["from"], r["to"])[0]
    v = p.call("chain_start")["view"]["chain"]
    board = S["boards"]["chain"]
    start, goal, best = board["path"][0], board["goal"], board["best"]
    assert best >= 2 and v["path"][0]["id"] == start
    far = puzzles.distances(sample, [], list(sample.events), start)
    path = [goal]
    while path[0] != start:
        path.insert(0, next(e for e in sample.events if far.get(e) == far[path[0]] - 1 and puzzles.links(sample, [], e, path[0])))
    unreachable = next(e for e in sample.events if e != start and not puzzles.links(sample, [], start, e))
    assert "No step" in p.call("chain_step", event=unreachable)["view"]["chain"]["message"]
    for e in path[1:]:
        r = p.call("chain_step", event=e)["view"]["chain"]
    assert r["status"] == "solved" and r["medal"] == "gold" and r["count"] == 1
    assert puzzles.medal(3, 2) == "silver" and puzzles.medal(5, 2) == "bronze"


# ---- CLP-16: the case file -------------------------------------------------------------------------------------------

def test_case_clues_are_true_of_the_hidden_moment_and_closing_counts(p, g, sample):
    assert p.call("case_start")["ok"] is False
    S["sets"][sample.id]["learned"] |= set(sample.events)
    for _turn in range(10):
        v = p.call("case_start")["view"]["case"]
        assert len(v["suspects"]) == 8 and all(c["text"] is None for c in v["clues"])
        hidden = S["boards"]["case"]["hidden"]
        year = year_of(sample.events[hidden])
        clues = p.call("case_open", clue=0)["view"]["case"]["clues"]
        assert str(year // 100) in clues[0]["text"] and clues[1]["text"] is None
        for _head, text in puzzles.case_clues(sample, hidden, S["boards"]["case"]["suspects"]):
            assert sample.events[hidden]["title"] not in text
        wrong = next(s["id"] for s in v["suspects"] if s["id"] != hidden)
        assert p.call("case_name", event=wrong)["view"]["case"]["status"] == "playing"
        assert p.call("case_name", event=wrong)["ok"] is False
        r = p.call("case_name", event=hidden)["view"]["case"]
        assert r["status"] == "solved" and r["stars"] == 2 and r["answer"]["sources"]
    assert 1 <= r["count"] <= 10


# ---- CLP-26: a timeline for two --------------------------------------------------------------------------------------

def place_mine(p, sample):
    board = S["boards"]["pair"]
    cards, answer = puzzles.pair_cards(sample, board["seed"])
    for n, card in enumerate(cards):
        if n % 2 == board["seat"] - 1 and n not in board["slots"]:
            assert p.call("pair_place", card=n, slot=answer.index(card))["ok"]


def test_two_players_solve_by_passing_a_code_and_each_only_moves_their_own(p, g, sample):
    p.call("pair_new")
    assert p.call("pair_place", card=1, slot=0)["ok"] is False        # player 2's card
    place_mine(p, sample)
    code = p.call("boot")["view"]["pair"]["code"]
    g.reset_engine()                                                   # the friend's phone
    v = p.call("pair_join", code=code)["view"]["pair"]
    assert v["seat"] == 2 and sum(s["card"] is not None for s in v["slots"]) == 3
    assert p.call("pair_take", slot=next(s["n"] for s in v["slots"] if s["card"] is not None))["ok"] is False
    place_mine(p, sample)
    r = p.call("pair_check")["view"]
    assert r["pair"]["solved"] and r["pair"]["count"] == 1 and r["set"]["found"] == 0
    assert r["understood"]["practice"] == 1
    saved = state_json(g)
    reload(g, saved)
    assert p.call("boot")["view"]["pair"]["solved"] is True


def test_a_code_that_was_changed_or_forged_does_not_read(p, g, sample):
    p.call("pair_new")
    code = p.call("boot")["view"]["pair"]["code"]
    assert puzzles.read_code(code)
    forged = dict(puzzles.read_code(code), locked=[True] * 6)
    for bad in (code[:-1], code.replace("CH2", "CH3"), puzzles.pair_code(forged), "", None, "CH2.zz.1.------.000000.0000"):
        assert puzzles.read_code(bad) is None, bad
    assert p.call("pair_join", code="nonsense")["ok"] is False


# ---- CLP-24: the dig site --------------------------------------------------------------------------------------------

def dig_all(p, layer):
    for tile in range(len(layer["tiles"])):
        r = p.call("dig", century=layer["century"], tile=tile)
        assert r["ok"]
    return r["view"]


def test_digging_opens_older_layers_and_labels_only_what_was_found(p, g, sample):
    S["sets"][sample.id]["learned"].add("e-kennedy")
    d = p.call("boot")["view"]["dig"]
    assert [x["century"] for x in d["layers"]] == [1900, 1800, 1700] and d["total"] == len(sample.events)
    assert [x["open"] for x in d["layers"]] == [True, False, False] and d["layers"][1]["tiles"] == []
    assert p.call("dig", century=1700, tile=0)["ok"] is False
    view = dig_all(p, d["layers"][0])
    top = view["dig"]["layers"][0]
    assert top["found"] == top["total"] and view["dig"]["layers"][1]["open"]
    titles = [t["artefact"]["title"] for t in top["tiles"] if t["artefact"]]
    assert titles.count(None) == len(titles) - 1 and "President Kennedy is shot in Dallas" in titles
    assert view["understood"]["total"] == view["set"]["found"] and view["understood"]["counts"]["dig"] == top["total"]
    assert view["set"]["found"] == 3          # digging adds nothing to the archive (Kennedy, a moment, a person, a place)
    saved = state_json(g)
    reload(g, saved)
    assert p.call("boot")["view"]["dig"]["layers"][0]["found"] == top["total"]
    g.reset_engine()
    g.load_state({"dug": ["presidents-sample:1900:0", "presidents-sample:1900:999", "x:1:1", 5, "a"]})
    assert S["dug"] == {"presidents-sample:1900:0"}


# ---- CLP-18: the Historian's Tree ------------------------------------------------------------------------------------

def use_every_mode(sample):
    prog = S["sets"][sample.id]
    prog["learned"] |= set(sample.events)
    prog["threads"] |= set(sample.web_relation_ids())
    prog["sorted"] |= set(sample.myth_claim_ids())
    prog["judged"] |= {"%s/%s" % (a["id"], x["id"]) for a in sample.accounts for x in a["passages"]}
    prog["decided"].update({d["id"]: {"picked": d["options"][0]["id"]} for d in sample.decisions})
    progress.record("class", "one")
    progress.record("logic", "two")


def test_the_tree_needs_the_mode_the_parent_and_points(p, g, sample):
    t = p.call("boot")["view"]["tree"]
    assert t["points"] == 0 and t["rank"] == "Visitor" and t["open"] == 0
    assert p.call("tree_unlock", node="gaps")["ok"] is False and p.call("lens", node="gaps")["ok"] is False
    use_every_mode(sample)
    assert "first" in p.call("tree_unlock", node="decades")["error"]
    r = p.call("tree_unlock", node="gaps")["view"]["tree"]
    assert r["points"] == progress.understood()["total"] - 2 and r["rank"] == "Historian"


def test_every_node_can_be_opened_in_one_set_and_shows_only_found_things(p, g, sample):
    use_every_mode(sample)
    for node in tree.NODES:
        assert p.call("tree_unlock", node=node)["ok"], (node, tree.blocked(node))
        lens = p.call("lens", node=node)["lens"]
        assert lens["rows"], node
    assert p.call("boot")["view"]["tree"]["open"] == len(tree.NODES)
    saved = state_json(g)
    reload(g, saved)
    assert p.call("boot")["view"]["tree"]["open"] == len(tree.NODES)
    S["sets"][sample.id]["learned"].clear()
    assert p.call("lens", node="gaps")["lens"]["rows"] == []


def test_a_saved_tree_with_unknown_or_orphan_nodes_is_cleaned(g):
    g.reset_engine()
    g.load_state({"tree": ["decades", "nonsense", 4, "strength"]})
    assert S["tree"] == {"strength"}


# ---- CLP-8: the world mosaic -----------------------------------------------------------------------------------------

def test_every_solved_puzzle_lays_one_tile(p, g, sample):
    assert p.call("boot")["view"]["solves"] == 0
    use_every_mode(sample)
    prog = S["sets"][sample.id]
    prog["solved"]["s:1"] = {"checks": 1}
    progress.record("dig", "not-a-puzzle")
    assert p.call("boot")["view"]["solves"] == 1 + len(sample.decisions) + 2
    page = (GAME_DIR / "app-31-mosaic.js").read_text()
    land = re.findall(r'^    "([.#]{24})",$', page, re.M)
    assert len(land) == 11 and 50 <= sum(row.count("#") for row in land) <= 130


# ---- CLP-3: the archivist's shelves ----------------------------------------------------------------------------------

def mend(p, sample):
    board = S["boards"]["scraps"]
    pieces = scraps.tear(sample.date_claim(board["event"])["text"])
    for slot in range(5):
        have = p.call("boot")["view"]["scraps"]["open"]["scraps"]
        n = next(s["n"] for s in have if s["text"] == pieces[slot])
        r = p.call("scraps_place", scrap=n, slot=slot)
    return r["view"]


def test_every_record_tears_into_five_scraps_that_join_back(sample):
    for event_id in sample.event_ids("event"):
        text = sample.date_claim(event_id)["text"]
        pieces = scraps.tear(text)
        assert len(pieces) == 5 and all(pieces) and " ".join(pieces) == " ".join(text.split())


def test_a_shelf_opens_only_for_a_found_moment_and_is_mended_once(p, g, sample):
    v = p.call("boot")["view"]["scraps"]
    assert [s["state"] for s in v["shelves"]] == ["waiting"] * 3
    assert p.call("scraps_open", shelf="s1")["ok"] is False
    S["sets"][sample.id]["learned"].add("e-louisiana")
    v = p.call("scraps_open", shelf="s1")["view"]["scraps"]["open"]
    assert v["placed"] == 0 and v["record"] is None and len(v["scraps"]) == 5 and S["boards"]["scraps"]["event"] == "e-louisiana"
    wrong = next(s["n"] for s in v["scraps"] if s["text"] != scraps.tear(sample.date_claim("e-louisiana")["text"])[0])
    r = p.call("scraps_place", scrap=wrong, slot=0)["view"]["scraps"]["open"]
    assert "slides back" in r["message"] and r["placed"] == 0 and len(r["scraps"]) == 5
    view = mend(p, sample)
    assert view["scraps"]["open"]["record"]["sources"] and view["scraps"]["restored"] == 1
    assert view["understood"]["counts"]["scraps"] == 1 and view["solves"] == 1
    S["sets"][sample.id]["learned"].add("e-washington-oath")          # an earlier moment does not undo the mending
    saved = state_json(g)
    reload(g, saved)
    v = p.call("scraps_open", shelf="s1")["view"]["scraps"]
    assert v["shelves"][0]["state"] == "restored" and v["open"]["placed"] == 5 and v["restored"] == 1
    assert S["boards"]["scraps"]["event"] == "e-louisiana"


# ---- CLP-22 and CLP-12: sourced stories ------------------------------------------------------------------------------

def check_sourced(module):
    for ident, (text, sources) in module.CLAIMS.items():
        assert len(sources) >= 3 and len(set(sources)) == len(sources), ident
        held = [module.SOURCES[s] for s in sources]
        assert len({s["institution"] for s in held}) >= 2 and "\u2014" not in text
    for s in module.SOURCES.values():
        assert s["title"] and s["institution"] and s["url"].startswith("https://") and re.fullmatch(r"2026-\d\d-\d\d", s["read"])


def test_the_treaty_is_sourced_and_shown_only_after_both_seats(p, g):
    check_sourced(seat)
    assert p.call("seat_next")["ok"] is False
    v = p.call("seat_start")["view"]["seat"]["step"]
    assert v["heading"] == "Castile's seat" and "370" not in json.dumps(v)
    v = p.call("seat_next")["view"]["seat"]["step"]
    assert v["heading"] == "Portugal's seat" and "370" not in json.dumps(v)
    p.call("seat_next")
    assert p.call("seat_next")["ok"] is False                     # say what you would push for first
    p.call("seat_choose", choice=2)
    r = p.call("seat_next")["view"]
    assert r["seat"]["step"]["last"] and "370 leagues" in json.dumps(r["seat"]) and r["seat"]["done"]
    assert r["understood"]["counts"]["seat"] == 1 and r["solves"] == 1


def test_every_letter_has_a_sourced_reveal_and_the_paths_differ(p, g):
    check_sourced(letters)
    assert len(letters.LETTERS) == 5 and p.call("letters_next")["ok"] is False
    p.call("letters_start")
    replies = []
    for n in range(5):
        v = p.call("boot")["view"]["letters"]["letter"]
        assert v["n"] == n and v["did"] is None and p.call("letters_next")["ok"] is False
        v = p.call("letters_choose", choice=n % 2)["view"]["letters"]["letter"]
        assert v["did"]["sources"] and v["reply"] == letters.LETTERS[n][2][n % 2][1]
        assert p.call("letters_choose", choice=0)["ok"] is False
        replies.append(v["reply"])
        r = p.call("letters_next")["view"]
        if n < 4:
            assert r["letters"]["letter"]["after"] == replies[-1]
    end = r["letters"]["ending"]
    assert end["same"] == 2 and len(end["path"]) == 5 and "Pudding Lane" in end["start"]["text"]
    assert r["understood"]["counts"]["letters"] == 1
