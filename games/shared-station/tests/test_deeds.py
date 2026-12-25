"""The deed table against the repo: every game, achievement id and name exists, so every room can be lit."""

import json
from pathlib import Path

import deeds
import reader
import station

ROOT = Path(__file__).resolve().parents[3]
MANIFEST = json.loads((ROOT / "game-manifest.json").read_text(encoding="utf-8"))["achievements"]


def catalogue(slug):
    data = json.loads((ROOT / "games" / slug / "achievements.json").read_text(encoding="utf-8"))
    return {a["id"]: a for a in (data.get("achievements", data) if isinstance(data, dict) else data)}


def full_facts():
    return {slug: set(catalogue(slug)) for slug in deeds.DEED_GAMES}


def test_sixty_rooms_in_six_rings_of_ten_with_unique_names():
    assert deeds.ROOMS == 60 and len(deeds.RINGS) == 6 and deeds.ORDER == tuple("r%02d" % i for i in range(1, 61))
    assert len({d["room"] for d in deeds.DEEDS}) == 60
    for d in deeds.DEEDS:
        assert d["type"] in deeds.TYPES and d["room"] and d["plaque"].endswith(".") and d["place"].endswith(".")
    assert len({(d["game"], d.get("achievement"), d.get("n")) for d in deeds.DEEDS}) == 60


def test_every_deed_names_a_real_game_and_a_real_achievement():
    for d in deeds.DEEDS:
        assert d["game"] in MANIFEST and d["game"] != "shared-station", d["id"]
        have = catalogue(d["game"])
        if d["type"] == "achievement_id":
            assert d["achievement"] in have, d["id"]
            assert d["description"] == have[d["achievement"]]["description"], d["id"]
            assert d["label"] == have[d["achievement"]].get("label", have[d["achievement"]].get("name")), d["id"]
        else:
            assert 1 <= d["n"] <= len(have), d["id"]
    assert set(deeds.DEED_GAMES) == set(deeds.GAMES) and len(deeds.DEED_GAMES) >= 50


def test_game_names_match_the_lobby():
    hub = (ROOT / "index.html").read_text(encoding="utf-8").replace("&#39;", "'").replace("&rsquo;", "'")
    for slug, name in deeds.GAMES.items():
        assert '<h3 class="title-card-name">%s</h3>' % name in hub, slug


def test_every_game_outside_the_account_list_keeps_a_local_save_this_page_can_read():
    for slug in deeds.DEED_GAMES:
        js = "".join(p.read_text(encoding="utf-8") for p in (ROOT / "games" / slug).glob("*.js"))
        local = '"%s:state"' % slug in js or "'%s:state'" % slug in js
        assert local != (slug in deeds.ACCOUNT_GAMES), slug


def test_everything_earned_lights_all_sixty_and_nothing_earned_lights_none():
    assert station.lit_from({}) == set()
    assert station.lit_from(full_facts()) == set(deeds.ORDER)
    assert station.rings_complete(set(deeds.ORDER)) == 6 and station.percent(set(deeds.ORDER)) == 100


def test_each_room_can_be_lit_on_its_own_game_alone():
    for d in deeds.DEEDS:
        facts = {d["game"]: set(catalogue(d["game"]))}
        assert d["id"] in station.lit_from(facts)


def test_lit_rooms_never_go_dark_and_the_set_is_a_pure_function():
    lit, new = station.remember(set(), {"canopy": {"first_clear"}})
    assert lit == {"r01"} and new == ["r01"]
    again, new = station.remember(lit, {})
    assert again == lit and new == []
    facts = full_facts()
    assert station.lit_from(facts) == station.lit_from(facts)
    grown = set()
    for slug in deeds.DEED_GAMES:
        before = set(grown)
        grown, _ = station.remember(grown, {slug: facts[slug]})
        assert grown >= before
    assert grown == set(deeds.ORDER)


def test_the_reader_takes_the_union_and_ignores_rubbish():
    facts = reader.facts_from([
        {"game": "canopy", "data": {"achievements_earned": ["first_clear", 5, "<b>", None]}},
        {"game": "canopy", "data": {"achievements_earned": ["first_replant"]}},
        {"game": "nope", "data": {"achievements_earned": ["x"]}},
        {"game": "grid", "data": {"achievements_earned": "first_watt"}},
        {"game": "tide", "data": None}, "junk", None,
    ])
    assert facts == {"canopy": {"first_clear", "first_replant"}}
    assert reader.facts_from(None) == {} and reader.facts_from({"a": 1}) == {}


def test_the_nearest_list_puts_part_done_deeds_first():
    facts = {"hull-repair": {"first_spark"}, "grid": {"a", "b"}}
    order = station.nearest(set(), facts)
    assert order[0] == "r02" and len(order) == 60      # grid needs 3 and has 2
    assert "r02" not in station.nearest({"r02"}, facts, 3)
    assert station.nearest(set(deeds.ORDER), facts) == []
