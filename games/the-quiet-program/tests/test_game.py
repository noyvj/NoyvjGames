"""The actions the page sends: advice, beats, taking back, checking, suggestions, results, difficulty, map, fragments, Quiet Hours and endings."""

import evenings
from helpers import beats, deliver, deliver_all, fresh, h, play


def test_a_fresh_game_opens_on_the_first_evening_with_everything_open():
    out = fresh()
    ev = out["evening"]
    assert ev["id"] == "c1e1" and ev["beat"] == 1 and not ev["over"] and ev["result"] is None
    assert out["totals"]["kept"] == 0 and len(out["chapters"]) == 5 and len(out["goals"]) == 3
    assert h("evening", id="c5e6")["ok"], "every Evening is open from the start"
    assert not h("evening", id="c9e9")["ok"] and not h("evening", id=4)["ok"]


def test_advice_is_added_taken_back_and_sent():
    fresh()
    out = h("say", token="s:A:hm>sd")
    assert out["ok"] and [p["token"] for p in out["evening"]["pending"]] == ["s:A:hm>sd"] and out["evening"]["used"] == 1
    assert not h("say", token="s:A:hm>ct")["ok"], "Wick holds one line tonight"
    out = h("unsay", index=0)
    assert out["ok"] and out["evening"]["pending"] == []
    assert not h("unsay", index=0)["ok"] and not h("say", token=None)["ok"]
    h("say", token="s:A:hm>sd")
    out = h("send")
    assert out["evening"]["beat"] == 2 and "went from Harrow Mast to Sedge" in out["message"]
    assert out["evening"]["history"][0]["beat"] == 1


def test_delivering_keeps_the_evening_a_fragment_and_a_mark():
    fresh()
    out = deliver("c1e1")
    result = out["evening"]["result"]
    assert result["grade"] == "delivered" and result["fragment"]["id"] == "f01" and result["short"]
    assert result["reply"] == evenings.BY_ID["c1e1"]["thanks"]
    assert out["totals"]["kept"] == out["totals"]["delivered"] == out["totals"]["fragments"] == out["totals"]["lit"] == 1
    assert out["evening"]["mood"]["words"] == "Bright"
    assert not h("send")["ok"] and not h("say", token="s:A:yw>sd")["ok"]
    assert h("restore")["ok"] and h("open")["totals"]["kept"] == 1, "a kept Evening stays kept"


def test_a_partial_evening_is_kept_too_but_an_empty_one_is_not():
    fresh()
    out = play("c1e1", [[], [], []])
    assert out["evening"]["over"] and out["totals"]["kept"] == 0
    out = play("c1e1", [["s:A:hm>sd"], [], []])
    assert out["evening"]["result"]["grade"] == "quiet" and out["totals"]["kept"] == 1 and out["totals"]["fragments"] == 0
    out = play("c1e3", [["s:A:ct>sd"], ["s:A:sd>yw"], [], []])
    assert out["evening"]["result"]["grade"] == "mostly"
    out = deliver("c1e3")
    assert [e for e in out["chapters"][0]["evenings"] if e["id"] == "c1e3"][0]["grade"] == "delivered"
    play("c1e3", [["s:A:ct>sd"], [], [], []])
    assert h("open")["chapters"][0]["delivered"] == 1, "a worse replay never takes a grade away"


def test_taking_back_and_restoring_cost_nothing():
    fresh()
    assert not h("back")["ok"] and not h("restore")["ok"]
    h("say", token="s:A:hm>sd")
    assert h("back")["ok"] and h("open")["evening"]["pending"] == []
    play("c1e1", [["s:A:hm>sd"]])
    out = h("back")
    assert out["ok"] and out["evening"]["beat"] == 1 and out["totals"]["backs"] == 1


def test_check_says_whether_everything_can_still_arrive():
    fresh()
    assert "at the fewest" in h("check")["message"]
    play("c1e1", [[], []])
    assert h("check")["message"].startswith("No.")
    h("difficulty", level="hard")
    h("restore")
    assert h("check")["message"] == "Yes, everything can still be delivered."


def test_the_suggestion_ladder_ends_in_a_plan_that_delivers():
    fresh()
    h("evening", id="c5e6")
    assert not h("route")["ok"]
    out = h("hint")
    assert out["evening"]["hint"]["nudge"] and not out["evening"]["hint"]["hint"]
    out = h("hint")
    assert out["evening"]["hint"]["hint"].startswith("This beat:") and out["evening"]["hint"]["lines"]
    out = h("hint")
    assert out["evening"]["hint"]["answer"].startswith("Beat 1:") and out["evening"]["hint"]["can_send"]
    assert not h("hint")["ok"]
    out = h("route")
    assert out["evening"]["result"]["grade"] == "delivered"


def test_a_suggestion_from_a_spoiled_spot_says_so():
    fresh()
    play("c1e1", [[], []])
    out = h("hint")
    assert "Restore" in out["evening"]["hint"]["nudge"]


def test_difficulty_changes_help_and_the_mark_never_the_rules():
    fresh("easy")
    h("evening", id="c4e1")
    token = [t for t in beats("c4e1")[0] if t != "r"][0]
    out = h("say", token=token)
    assert out["evening"]["pending"][0]["tag"] == "Wick would lose this" and out["evening"]["preview"].startswith("If you send")
    h("difficulty", level="normal")
    out = h("open")
    assert out["evening"]["pending"][0]["tag"] and not out["evening"]["preview"]
    h("difficulty", level="hard")
    assert not h("open")["evening"]["pending"][0]["tag"]
    assert not h("difficulty", level="silly")["ok"]


def test_the_short_way_mark_needs_the_fewest_lines_except_on_easy():
    long_way = [["s:A:hm>ct"], ["s:A:ct>sd"], ["s:A:sd>yw"]]
    fresh("normal")
    assert not play("c1e1", long_way)["evening"]["result"]["short"]
    fresh("easy")
    assert play("c1e1", long_way)["evening"]["result"]["short"]


def test_next_and_step_move_between_evenings():
    fresh()
    assert h("step", by=-1)["evening"]["id"] == "c5e6" and h("step", by=1)["evening"]["id"] == "c1e1"
    deliver("c1e2")
    h("evening", id="c1e1")
    assert h("next")["evening"]["id"] == "c1e3"
    assert not h("step", by=0)["ok"]


def test_the_map_the_fragments_the_quiet_hours_and_the_endings():
    out = fresh()
    assert out["harrow"]["lit"] == 0 and all(not s["lit"] for s in out["harrow"]["stations"])
    assert out["archive"]["kept"] == 0 and "Deliver everything" in out["archive"]["items"][0]["need"]
    assert not out["quiet"]["open"] and not h("ending", id="archived")["ok"]
    out = h("hour", n=1)
    assert out["quiet"]["hours"][0]["heard"] and out["totals"]["fragments"] == 1
    assert not h("hour", n=4)["ok"]
    out = deliver("c5e6")
    assert out["quiet"]["open"] and not any(e["text"] for e in out["quiet"]["endings"])
    out = h("ending", id="left_running")
    assert [e["seen"] for e in out["quiet"]["endings"]] == [False, False, True] and out["quiet"]["endings"][2]["text"]
    assert not h("ending", id="boom")["ok"]


def test_everything_delivered_lights_the_whole_net_and_keeps_thirty_seven_fragments():
    fresh()
    out = deliver_all()
    assert out["totals"]["kept"] == out["totals"]["delivered"] == 30 and out["totals"]["lit"] == 14
    assert out["totals"]["fragments"] == 37
    for n in (1, 2, 3):
        out = h("hour", n=n)
    assert out["totals"]["fragments"] == out["totals"]["fragments_total"] == 40
    assert not h("next")["ok"]


def test_bad_requests_are_refused_quietly():
    import game
    assert "error" in game.handle("nonsense") and "error" in game.handle("[1]") and "error" in game.handle('{"action":"launch"}')


def test_the_resume_note_names_the_evening_once_something_is_done():
    import game
    fresh()
    assert game.resume_note() == ""
    deliver("c1e1")
    assert game.resume_note() == "Good evening; 1 of 30 Evenings kept"
