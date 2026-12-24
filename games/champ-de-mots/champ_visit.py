"""Classmate farm visits (L-12). Sharing is opt-in: it sends a small picture of your farm (plot counts by week and stage,
your decor, your skin and the day number; no name, no text you typed, no save) and gives you a code. Anyone with the
code can look. A signed-in visitor may leave a 'care package' of up to five tough words; the owner can practise them.
The network lives in farm-visit.js; if the server cannot be reached the panel says so and nothing else changes.
Part of the split of the old single-file game.py: see "File map" in games/champ-de-mots/CLAUDE.md.
"""

import json
import random
import re

from js import document
from pyodide.ffi import create_proxy

from champ_extras import is_open, register_extra, ui_button, ui_text
from champ_grading import check_question_answer
from champ_layout import FREE_KEYS, farm_card_svg, farm_layout, week_stages
from champ_leech import is_leech
from champ_model import state
from champ_points import record_practice
from champ_questions import generate_question
from champ_quiz import render_question
from champ_util import _element
from champ_watering import DECOR_IDS, coins_state, water_plot


# render() is defined in champ_renderer, which comes later in the module list; champ_renderer puts it here when it
# loads (see the end of champ_renderer.py). Calls below find it at run time.
render = None

PACKAGE_WORDS = 5
CANDIDATES = 12
CODE_PATTERN = re.compile(r"[2-9A-HJ-NP-TV-Z]{8}")
UNREACHABLE = "The farm visit service cannot be reached right now. Your farm and your score are not affected."
VISIT_RNG = random.Random()
share = {"loaded": False, "code": None, "packages": [], "message": "", "busy": False}
visit = {"code": "", "farm": None, "message": "", "picked": [], "sent": False, "busy": False}
quiz = {"words": [], "index": 0, "question": None, "right": 0, "note": "", "done": False}


def _hook(name):
    try:
        from js import window  # noqa: PLC0415 -- Pyodide-only
    except ImportError:
        return None
    return getattr(window, name, None)


def signed_in():
    hook = _hook("champSignedIn")
    return bool(hook()) if hook is not None else False


def call_api(method, path, body, done):
    """Ask farm-visit.js; done(ok, status, data) runs when the answer arrives. False when there is no page to ask."""
    hook = _hook("champFarmApi")
    if hook is None:
        done(False, 0, None)
        return False

    proxy = None

    def on_reply(text):
        try:
            reply = json.loads(str(text))
            done(bool(reply.get("ok")), int(reply.get("status") or 0), reply.get("data"))
        except (ValueError, TypeError, AttributeError):
            done(False, 0, None)
        render()
        destroy = getattr(proxy, "destroy", None)
        if destroy is not None:
            destroy()

    proxy = create_proxy(on_reply)
    hook(method, path, "" if body is None else json.dumps(body)).then(proxy)
    return True


def _problem(status, data):
    if status == 0:
        return UNREACHABLE
    if status == 401:
        return "Sign in on the hub (All games) first."
    if status == 429:
        return "That is a lot of requests: try again in a while."
    detail = data.get("detail") if isinstance(data, dict) else None
    return detail if isinstance(detail, str) else UNREACHABLE


# --- your own farm ----------------------------------------------------------


def farm_snapshot():
    """Exactly what Share sends, and nothing else."""
    return {"day": min(state.current_day, 100_000), "weeks": week_stages(), "layout": dict(farm_layout),
            "skin": coins_state["equipped"]}


def _take_share(data):
    data = data if isinstance(data, dict) else {}
    share["code"] = data.get("code") if data.get("shared") else None
    packages = data.get("packages")
    share["packages"] = packages if isinstance(packages, list) else []


def refresh_share():
    if share["busy"] or not signed_in():
        return
    share["busy"] = True

    def done(ok, status, data):
        share["busy"], share["loaded"] = False, True
        if ok:
            _take_share(data)
        else:
            share["message"] = _problem(status, data)

    call_api("GET", "/users/me/farm-share", None, done)


def share_farm():
    share["busy"] = True

    def done(ok, status, data):
        share["busy"], share["loaded"] = False, True
        if ok:
            _take_share(data)
            share["message"] = "Shared. Give a classmate your code."
        else:
            share["message"] = _problem(status, data)

    call_api("PUT", "/users/me/farm-share", {"farm": farm_snapshot()}, done)


def stop_sharing():
    def done(ok, status, data):
        if ok or status == 404:
            share.update({"code": None, "packages": [], "message": "Your farm is no longer shared."})
        else:
            share["message"] = _problem(status, data)

    call_api("DELETE", "/users/me/farm-share", None, done)


def remove_package(package_id):
    if not re.fullmatch(r"[0-9a-f-]{8,64}", str(package_id)):
        return

    def done(ok, status, data):
        if ok or status == 404:
            share["packages"] = [p for p in share["packages"] if p.get("id") != package_id]
        else:
            share["message"] = _problem(status, data)

    call_api("DELETE", f"/users/me/farm-share/packages/{package_id}", None, done)


# --- visiting ---------------------------------------------------------------


def clean_code(text):
    """The eight characters of a farm code, or None. Dashes, spaces, case and the FARM prefix do not matter."""
    raw = re.sub(r"[\s-]", "", str(text)).upper()
    raw = raw[4:] if raw.startswith("FARM") else raw
    return raw if CODE_PATTERN.fullmatch(raw) else None


def valid_farm(farm):
    """A visited farm is drawn only when every part has the expected shape; anything else is refused."""
    if not isinstance(farm, dict):
        return None
    day, weeks, layout = farm.get("day"), farm.get("weeks"), farm.get("layout")
    number = lambda n: isinstance(n, int) and not isinstance(n, bool) and 0 <= n <= 100_000  # noqa: E731
    if not number(day) or not isinstance(weeks, list) or len(weeks) != len(state.rows) or not isinstance(layout, dict):
        return None
    if not all(isinstance(w, list) and len(w) == 5 and all(number(n) for n in w) for w in weeks):
        return None
    if not all(k in FREE_KEYS and v in DECOR_IDS for k, v in layout.items()):
        return None
    return {"day": day, "weeks": weeks, "layout": layout}


def look_up(text):
    code = clean_code(text)
    visit.update({"farm": None, "picked": [], "sent": False, "message": ""})
    if code is None:
        visit["message"] = "A farm code looks like FARM-AB23-CD45."
        return False
    visit.update({"code": code, "busy": True})

    def done(ok, status, data):
        visit["busy"] = False
        farm = valid_farm(data) if ok else None
        if farm is None:
            visit["message"] = _problem(status, data)
            return
        visit["farm"] = farm
        visit["picked"] = [p.plot_id for p in tough_plots()[:PACKAGE_WORDS]]

    call_api("GET", f"/farm-visits/{code}", None, done)
    return True


def tough_plots():
    """Your own toughest words first (stubborn, mix-ups, last missed, lowest ease), then the latest words, to offer."""
    def hardness(plot):
        return (not is_leech(plot), not plot.in_weeds, not (plot.last_reviewed is not None and plot.correct_streak == 0),
                plot.last_reviewed is None, plot.ease_factor, -plot.sequence, plot.plot_id)

    words = [p for p in state.plots if p.topic_type in ("vocab", "phrase") and state.is_row_unlocked(p.sequence)]
    return sorted(words, key=hardness)[:CANDIDATES]


def toggle_word(plot_id):
    if plot_id in visit["picked"]:
        visit["picked"].remove(plot_id)
    elif plot_id in state.plots_by_id and len(visit["picked"]) < PACKAGE_WORDS:
        visit["picked"].append(plot_id)


def leave_package():
    if not visit["picked"] or visit["sent"] or visit["farm"] is None:
        return False

    def done(ok, status, data):
        if ok:
            visit["sent"] = True
            visit["message"] = "Care package left. Thank you."
        else:
            visit["message"] = _problem(status, data)

    call_api("POST", f"/farm-visits/{visit['code']}/care-package", {"words": list(visit["picked"])}, done)
    return True


# --- practising a package ---------------------------------------------------


def package_plots(package):
    words = package.get("words") if isinstance(package, dict) else None
    words = words if isinstance(words, list) else []
    return [state.plots_by_id[w] for w in words[:PACKAGE_WORDS] if isinstance(w, str) and w in state.plots_by_id]


def _ask():
    plot = state.plots_by_id[quiz["words"][quiz["index"]]]
    quiz["question"] = generate_question(plot, VISIT_RNG)


def practise_package(package):
    words = [p.plot_id for p in package_plots(package)]
    if not words:
        return False
    quiz.update({"words": words, "index": 0, "right": 0, "note": "", "done": False})
    _ask()
    return True


def answer_package(given):
    if quiz["question"] is None:
        return None
    correct = bool(check_question_answer(quiz["question"], given))
    record_practice("carepackage", correct)
    if correct:
        water_plot(state.plots_by_id[quiz["words"][quiz["index"]]])
        quiz["right"] += 1
    quiz["note"] = "Right." if correct else f"It was: {quiz['question']['answer']}."
    quiz["index"] += 1
    if quiz["index"] >= len(quiz["words"]):
        quiz.update({"question": None, "done": True})
    else:
        _ask()
    return correct


def close_quiz():
    quiz.update({"words": [], "question": None, "done": False, "note": ""})


# --- the panel ---------------------------------------------------------------


def _code_text(code):
    return f"FARM-{code[:4]}-{code[4:]}"


def _render_share(body):
    body.appendChild(ui_text("h3", "Your farm", "recap-title"))
    if not signed_in():
        body.appendChild(ui_text("p", "Sign in on the hub (All games) to share your farm or leave a care package. Looking at a "
                                 "farm by its code needs no account.", "practice-note"))
        return
    body.appendChild(ui_text("p", "Sharing sends your plot counts by week and stage, your decor, your plot skin and the day "
                             "number. No name, no text and no save are sent. Press Update to refresh it, or Stop to remove it "
                             "and its care packages.", "practice-note"))
    if share["message"]:
        body.appendChild(ui_text("p", share["message"], "status-line"))
    if share["code"]:
        line = ui_text("p", f"Your farm code: {_code_text(share['code'])}", "status-line")
        line.id = "visit-my-code"
        body.appendChild(line)
        body.appendChild(ui_button("Update my shared farm", share_farm, "visit-share-button", disabled=share["busy"]))
        body.appendChild(ui_button("Stop sharing", stop_sharing, "visit-stop-button"))
    else:
        body.appendChild(ui_button("Share my farm", share_farm, "visit-share-button", "primary", disabled=share["busy"]))
    if quiz["words"]:
        _render_quiz(body)
    for index, package in enumerate(share["packages"]):
        plots = package_plots(package)
        if not plots:
            continue
        body.appendChild(ui_text("p", "Care package: " + ", ".join(p.items[0].get("fr", p.label) for p in plots),
                                 "dashboard-practice-row"))
        body.appendChild(ui_button("Practise these", lambda p=package: practise_package(p), f"visit-practise-{index}-button"))
        body.appendChild(ui_button("Remove", lambda i=package.get("id"): remove_package(i), f"visit-remove-{index}-button"))


def _render_quiz(body):
    if quiz["note"]:
        body.appendChild(ui_text("p", quiz["note"], "status-line"))
    if quiz["done"]:
        body.appendChild(ui_text("p", f"Care package done: {quiz['right']} of {len(quiz['words'])} right.", "status-line"))
    else:
        body.appendChild(ui_text("p", f"Word {quiz['index'] + 1} of {len(quiz['words'])}", "practice-context"))
        render_question(body, quiz["question"], "visit-quiz", answer_package)
    body.appendChild(ui_button("Close practice", close_quiz, "visit-quiz-close-button"))


def _render_visit(body):
    body.appendChild(ui_text("h3", "Visit a classmate's farm", "recap-title"))
    label = ui_text("label", "Their farm code ", "settings-label")
    field = document.createElement("input")
    field.id = "visit-code-input"
    field.setAttribute("type", "text")
    field.setAttribute("autocomplete", "off")
    field.value = _code_text(visit["code"]) if visit["code"] else ""
    label.appendChild(field)
    body.appendChild(label)
    body.appendChild(ui_button("Visit", lambda: look_up(_element("visit-code-input").value), "visit-look-button",
                               disabled=visit["busy"]))
    if visit["message"]:
        message = ui_text("p", visit["message"], "status-line")
        message.id = "visit-message"
        message.setAttribute("role", "status")
        body.appendChild(message)
    farm = visit["farm"]
    if farm is None:
        return
    card = document.createElement("div")
    card.className = "layout-card"
    card.id = "visit-card"
    card.innerHTML = farm_card_svg(farm["day"], farm["weeks"], farm["layout"], "A classmate's farm")
    body.appendChild(card)
    if not signed_in() or visit["sent"]:
        return
    body.appendChild(ui_text("p", f"Leave a care package: up to {PACKAGE_WORDS} words you find tough, for them to practise. "
                             f"Chosen: {len(visit['picked'])}.", "practice-note"))
    for plot in tough_plots():
        chosen = plot.plot_id in visit["picked"]
        item = plot.items[0]
        button = ui_button(f"{item.get('fr', plot.label)} ({item.get('en', '')})", lambda i=plot.plot_id: toggle_word(i),
                           f"visit-word-{plot.plot_id}")
        button.setAttribute("aria-pressed", "true" if chosen else "false")
        body.appendChild(button)
    body.appendChild(ui_button("Leave care package", leave_package, "visit-send-button", "primary",
                               disabled=not visit["picked"]))


def _render_body(body):
    _render_share(body)
    _render_visit(body)


def on_open():
    share["message"] = ""
    refresh_share()


def on_close():
    close_quiz()


def visit_open():
    return is_open("visit")


register_extra("visit", "Farm visits", "🚜", _render_body, on_open=on_open, on_close=on_close,
               growth_note="Grows plots only when you practise a care package (a right answer waters that plot once a day).")
