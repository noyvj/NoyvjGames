"""The Python side of the shared weekly challenge (TODO Z-6; the loader, schedule and card are shared/weekly.js).

A game that can be the week's pick builds one ``Adapter(game, checks, applies)``, where ``checks`` maps each modifier id the
game implements to a function ``check(ctx) -> (done, progress_text, note)`` that reads only the game's own state, and the
optional ``applies`` maps a modifier id to ``apply(ctx) -> note`` that sets the game up for it (a campaign level, a preset)
once, the moment the player takes the challenge on, and only where the game allows that (before the first move). Its render
function calls ``adapter.sync(ctx)`` once; the rest is here:

  * not that game's week, or a modifier the game does not implement: nothing happens, nothing is shown;
  * the player has not taken the challenge on: the card is shown with its "Take it on" button and no check runs, so an
    ordinary run is never judged;
  * taken on: ``check`` runs each time and the card shows its progress line; the first time it says done, the week is
    recorded on this device (``noyvj-weekly-v1``) and the card says so. Nothing is ever shown as missed or lost.

``adapter.rule_active(modifier)`` is True while the player has taken that modifier on and it is not yet done: a game that
enforces a rule (a blocked build, an unranked run) asks it. Everything crosses to JavaScript as plain strings, numbers
and booleans, and a page without the loader (a test, an old page) simply has no weekly challenge.
"""

import json
import re

MODIFIER_RE = re.compile(r"^[a-z0-9_]{1,60}$")


def _api():
    try:
        import js  # noqa: PLC0415 -- Pyodide-only import, deliberately lazy so the module imports anywhere
    except ImportError:
        return None
    return getattr(js, "NoyvjWeekly", None)


def status(game):
    """{"week", "modifier", "title", "accepted", "done"} for this game's week on this device, or None."""
    api = _api()
    if api is None:
        return None
    try:
        raw = api.statusJson(game)
        data = json.loads(str(raw)) if raw else None
    except Exception:  # noqa: BLE001 -- a missing or half-loaded page is just "no weekly challenge"
        return None
    if not isinstance(data, dict) or not isinstance(data.get("modifier"), str) or not MODIFIER_RE.match(data["modifier"]):
        return None
    return {
        "week": str(data.get("week", "")), "modifier": data["modifier"], "title": str(data.get("title", "")),
        "accepted": data.get("accepted") is True, "done": data.get("done") is True,
    }


def report(game, text, done=False, note=""):
    api = _api()
    if api is None:
        return False
    try:
        return bool(api.report(game, str(text), bool(done), str(note)))
    except Exception:  # noqa: BLE001
        return False


def finish(game):
    api = _api()
    if api is None:
        return False
    try:
        return bool(api.finish(game))
    except Exception:  # noqa: BLE001
        return False


class Adapter:
    """One game's side of the weekly challenge (see the module docstring)."""

    def __init__(self, game, checks, applies=None):
        self.game = game
        self.checks = dict(checks)
        self.applies = dict(applies or {})
        self.last_text = ""
        self.note = ""
        self._applied = None
        self.just_applied = False

    def week(self):
        """The status when it is this game's week and a modifier this game implements, else None."""
        found = status(self.game)
        return found if found is not None and found["modifier"] in self.checks else None

    def rule_active(self, modifier):
        """True while this modifier is the week's, taken on and not yet done."""
        found = self.week()
        return bool(found and found["modifier"] == modifier and found["accepted"] and not found["done"])

    def sync(self, ctx=None):
        """Show the card and, when the challenge is taken on, check it. Returns the status shown (or None). ``just_applied``
        is True after the call that set the game up, so the caller can redraw once."""
        self.just_applied = False
        found = self.week()
        if found is None:
            return None
        key = (found["week"], found["modifier"])
        if found["done"]:
            report(self.game, "", True)
        elif not found["accepted"]:
            self._applied, self.note = None, ""
            report(self.game, "", False)
        else:
            if self._applied != key:
                self._applied = key
                apply = self.applies.get(found["modifier"])
                try:
                    self.note = str(apply(ctx) or "") if apply else ""
                except Exception:  # noqa: BLE001
                    self.note = ""
                self.just_applied = bool(apply)
            try:
                done, text, note = self.checks[found["modifier"]](ctx)
            except Exception:  # noqa: BLE001 -- a check must never break the game it sits in
                done, text, note = False, "", ""
            self.last_text = text
            report(self.game, text, done, note or self.note)
            if done:
                finish(self.game)
                found = dict(found, done=True)
        return found


def listen(callback):
    """Call ``callback()`` whenever the card changes this device's weekly record (taking it on, stepping back, finishing), so
    the game redraws and re-checks at once. False where there is no page (tests)."""
    try:
        import js  # noqa: PLC0415
        from pyodide.ffi import create_proxy  # noqa: PLC0415

        js.document.addEventListener("noyvj-weekly-change", create_proxy(lambda event=None: callback()))
        return True
    except Exception:  # noqa: BLE001
        return False
