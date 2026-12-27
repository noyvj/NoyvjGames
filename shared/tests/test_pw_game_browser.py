"""TODO-NEXT section PW inside a game: the entries under Tools and the quiet cards."""

from pw_game_support import open_game, open_tools


def test_suggestion_answers_only_when_asked_and_skips_secrets(chromium):
    h = open_game(chromium)
    assert h.page.query_selector(".noyvj-suggestion") is None
    open_tools(h)
    h.page.click("#noyvj-tool-suggest")
    seen = [h.page.inner_text(".noyvj-suggestion")]
    for _ in range(4):
        h.page.click(".noyvj-suggestion-another")
        seen.append(h.page.inner_text(".noyvj-suggestion"))
    assert seen[0] == 'Try for "Ten Trees". Grow 10 trees. 3 of 10'
    assert not any("???" in s or "First Drop" in s for s in seen)
    assert not h.errors
    h.close()


def test_checklist_lists_everything_and_keeps_secrets_until_asked(chromium):
    h = open_game(chromium)
    open_tools(h)
    h.page.click("#noyvj-tool-checklist")
    h.page.wait_for_selector("[data-checklist-id=far]")
    assert "100% is all 4 of these. You have 1." in h.page.inner_text("dialog.noyvj-dialog")
    assert "Water once." in h.page.inner_text("[data-checklist-id=first]")
    hidden = h.page.is_hidden("[data-checklist-id=hush] [data-secret]")
    assert hidden
    h.page.click(".noyvj-reveal")
    assert h.page.is_visible("text=Plant at night.")
    h.close()


def test_a_note_for_tomorrow_greets_the_next_visit_only(chromium):
    h = open_game(chromium)
    open_tools(h)
    h.page.click("#noyvj-tool-note")
    h.page.fill("#noyvj-tomorrow", "Try the   river map next")
    h.page.click("#noyvj-tomorrow-save")
    assert h.page.query_selector("[data-notice=tomorrow]") is None
    h.page.reload()
    h.page.wait_for_selector("[data-notice=tomorrow]")
    assert "Try the river map next" in h.page.inner_text("[data-notice=tomorrow]")
    h.page.click("[data-notice=tomorrow] >> text=Got it")
    h.page.reload()
    h.page.wait_for_function("window.NoyvjSession")
    assert h.page.query_selector("[data-notice=tomorrow]") is None
    assert not h.errors
    h.close()


def test_your_own_goal_is_noticed_when_reached(chromium):
    h = open_game(chromium)
    open_tools(h)
    h.page.click("#noyvj-tool-goal")
    h.page.select_option("#noyvj-goal-kind", "actions")
    assert h.page.input_value("#noyvj-goal-target") == "40"
    h.page.select_option("#noyvj-goal-length", "night")
    assert h.page.input_value("#noyvj-goal-target") == "400"
    h.page.fill("#noyvj-goal-target", "3")
    h.page.click("#noyvj-goal-set")
    for _ in range(2):
        h.page.click("#play-button")
    assert h.page.query_selector("[data-notice=goal-done]") is None
    h.page.click("#play-button")
    h.page.wait_for_selector("[data-notice=goal-done]")
    assert "3 actions" in h.page.inner_text("[data-notice=goal-done]")
    assert h.page.evaluate("JSON.parse(localStorage.getItem('noyvj-ledger')).games.demo.actions") == 3
    assert not h.errors
    h.close()


def test_the_goal_question_is_only_asked_if_you_turned_it_on(chromium):
    h = open_game(chromium)
    assert h.page.query_selector("[data-notice=goal-ask]") is None
    open_tools(h)
    h.page.check("#noyvj-toggle-goal-ask")
    h.page.reload()
    h.page.wait_for_selector("[data-notice=goal-ask]")
    h.page.click("[data-notice=goal-ask] button:has-text('Quick')")
    assert h.page.evaluate("NoyvjSession.goal().target") == 1
    h.close()


def test_a_new_achievement_counts_but_a_loaded_save_does_not(chromium):
    h = open_game(chromium)
    h.page.click("#play-button")
    h.page.evaluate("""NoyvjSession.take([1,2,3,4,5].map(i => ({id: 'loaded' + i, earned: true})))""")
    assert h.page.evaluate("NoyvjSession.visit.earned.size") == 0
    h.page.evaluate("""NoyvjSession.take([{id: 'fresh', earned: true}])""")
    assert h.page.evaluate("NoyvjSession.visit.earned.size") == 1
    h.close()


def test_session_panel_is_off_until_chosen_and_counts_this_visit(chromium):
    h = open_game(chromium, size=(360, 700))
    assert h.page.query_selector("[data-notice=overlay]") is None
    open_tools(h)
    h.page.check("#noyvj-toggle-overlay")
    h.page.click("dialog.noyvj-dialog .noyvj-close")
    h.page.click("#play-button")
    panel = h.page.inner_text("[data-notice=overlay]")
    assert "Actions taken: 1" in panel and "Closest: Ten Trees, 3 of 10" in panel
    assert h.page.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth") <= 0
    h.page.reload()
    h.page.wait_for_selector("[data-notice=overlay]")
    h.page.click("[data-notice=overlay] .noyvj-pw-close")
    h.page.reload()
    h.page.wait_for_function("window.NoyvjSession")
    assert h.page.query_selector("[data-notice=overlay]") is None
    assert not h.errors
    h.close()


def test_a_finished_level_offers_a_stopping_point_that_can_be_switched_off(chromium):
    h = open_game(chromium)
    h.page.evaluate("for (let i = 0; i < 25; i++) NoyvjSession.act()")
    h.page.evaluate("document.dispatchEvent(new CustomEvent('noyvj-level-cue'))")
    h.page.click("[data-notice=stopping] button:has-text('Do not show these')")
    h.page.evaluate("for (let i = 0; i < 25; i++) NoyvjSession.act(); document.dispatchEvent(new CustomEvent('noyvj-level-cue'))")
    assert h.page.query_selector("[data-notice=stopping]") is None
    h.close()


def test_stuck_help_is_offered_once_and_never_by_the_clock(chromium):
    h = open_game(chromium)
    h.page.evaluate("for (let i = 0; i < NoyvjSession.STUCK_AFTER - 1; i++) NoyvjSession.act()")
    assert h.page.query_selector("[data-notice=stuck]") is None
    h.page.evaluate("NoyvjSession.act()")
    text = h.page.inner_text("[data-notice=stuck]")
    assert "A nudge" in text and "Park it with a note" in text and "Easier setting" in text
    h.page.click("[data-notice=stuck] button:has-text('A nudge')")
    assert h.page.is_visible(".noyvj-suggestion")
    h.page.click("dialog.noyvj-dialog .noyvj-close")
    h.page.evaluate("for (let i = 0; i < NoyvjSession.STUCK_AFTER + 5; i++) NoyvjSession.act()")
    assert h.page.query_selector("[data-notice=stuck]") is None
    h.close()


def test_every_game_gets_three_goals_from_its_achievements(chromium):
    h = open_game(chromium)
    h.page.wait_for_selector(".noyvj-pw-goals .noyvj-goals-item")
    goals = h.page.eval_on_selector_all(".noyvj-pw-goals .noyvj-goals-text", "els => els.map(e => e.textContent)")
    assert goals == ["Ten Trees (Grow 10 trees): 3 of 10", "Fifty Trees (Grow 50 trees): 1 of 50"]   # no secrets
    assert h.page.eval_on_selector(".noyvj-pw-goals", "e => e.open")
    open_tools(h)
    h.page.uncheck("#noyvj-toggle-goals3")
    assert h.page.query_selector(".noyvj-pw-goals") is None
    h.page.reload()
    h.page.wait_for_function("window.NoyvjPWGoals")
    assert h.page.query_selector(".noyvj-pw-goals") is None
    assert not h.errors
    h.close()


def test_the_goals_box_starts_folded_on_a_phone(chromium):
    h = open_game(chromium, size=(360, 700))
    h.page.wait_for_selector(".noyvj-pw-goals summary")
    assert not h.page.eval_on_selector(".noyvj-pw-goals", "e => e.open")
    assert h.page.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth") <= 0
    h.close()


def test_help_given_is_counted_and_never_twice(chromium):
    script = """window.NoyvjRuns_state = {served: {w1: {a: {}, b: {}}, w2: {a: {}}}};"""
    h = open_game(chromium, slug="food-bank", script=script)
    h.page.wait_for_function("window.NoyvjCare && NoyvjCare.look && window.NoyvjRuns")
    h.page.evaluate("NoyvjRuns.state = () => window.NoyvjRuns_state; NoyvjCare.look()")
    care = "JSON.parse(localStorage.getItem('noyvj-ledger')).games['food-bank'].care.served"
    assert h.page.evaluate(care) == 3
    h.page.evaluate("window.NoyvjRuns_state = {served: {w1: {a: {}}}}; NoyvjCare.look()")     # an older save
    assert h.page.evaluate(care) == 3
    h.close()


def test_only_the_owner_gets_the_note_button_and_it_keeps_earlier_notes(chromium):
    h = open_game(chromium)
    open_tools(h)
    assert h.page.query_selector("#noyvj-tool-owner-note") is None and not [c for c in h.api_calls if c[1] == "/users/me"]
    h.close()
    signed_in = "localStorage.setItem('hub_bearer_token','t'); localStorage.setItem('hub_account_username','noyvj')"
    old = {"version": 1, "notes": {"nold": {"g": "site", "k": "bug", "m": "earlier", "c": 1, "u": 1}}}
    h = open_game(chromium, init_scripts=[signed_in], responses={
        ("GET", "/users/me"): (200, {"username": "noyvj"}),
        ("GET", "/owner/notes/game-notes"): (200, {"value": old}),
        ("PUT", "/owner/notes/game-notes"): (200, {"key": "game-notes"})})
    h.page.wait_for_function("window.NoyvjOwnerNote")
    h.page.wait_for_timeout(200)
    open_tools(h)
    h.page.click("#noyvj-tool-owner-note")
    h.page.fill("#noyvj-note-text", "the door sticks")
    h.page.click("#noyvj-note-save")
    h.page.wait_for_function("document.getElementById('noyvj-note-status').textContent === 'Saved to your account.'")
    put = [c for c in h.api_calls if c[0] == "PUT" and c[1] == "/owner/notes/game-notes"][0]
    assert "earlier" in put[2] and "the door sticks" in put[2] and '"g":"demo"' in put[2]
    h.close()


def test_played_together_checks_in_once_and_only_when_switched_on(chromium):
    on = "localStorage.setItem('hub_bearer_token','t'); localStorage.setItem('noyvj-extras:pw-kind', '{\"play_together\": true}')"
    h = open_game(chromium, slug="signal", init_scripts=[on],
                  responses={("POST", "/users/me/kind/played"): (200, {"together": True})})
    h.page.wait_for_function("window.NoyvjSession")
    h.page.click("#play-button")
    h.page.click("#play-button")
    h.page.wait_for_selector("[data-notice=together]")
    assert len([c for c in h.api_calls if c[1] == "/users/me/kind/played"]) == 1
    h.close()
    h = open_game(chromium, slug="signal", init_scripts=["localStorage.setItem('hub_bearer_token','t')"])
    h.page.wait_for_function("window.NoyvjSession")
    h.page.click("#play-button")
    h.page.wait_for_timeout(200)
    assert not [c for c in h.api_calls if c[1] == "/users/me/kind/played"]
    h.close()


def test_a_new_find_is_announced_once_and_listed(chromium):
    h = open_game(chromium, slug="loop")
    h.page.wait_for_function("window.NoyvjFinds && NoyvjFinds.look && window.NoyvjRuns")
    assert h.page.evaluate("NoyvjFinds.check('loop', {first_loop_closed_cycle: null})") == []
    h.page.evaluate("NoyvjRuns.state = () => ({first_loop_closed_cycle: 6, circularity_investment: {repair: 2}}); NoyvjFinds.look()")
    assert "Local loop, One lever" in h.page.inner_text("[data-notice=find]")
    h.page.evaluate("NoyvjPW.clear('find'); NoyvjFinds.look()")
    assert h.page.query_selector("[data-notice=find]") is None
    open_tools(h)
    h.page.click("#noyvj-tool-finds")
    assert "Local loop: Closed the loop" in h.page.inner_text("[data-find=local-loop]")
    assert "Not found yet" in h.page.inner_text("[data-find=open-hand]")
    h.close()
