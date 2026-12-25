"""R4-PG-27 storm scripts: the panel."""

from grid_book import book_count, book_get, book_set
from grid_deck import btn, panel, para
from grid_script import MAX_RULES, RULES, STORM_COUNT, make_storm, rule_text, run_storm

_play = {"number": 1, "rules": [], "log": [], "verdict": ""}


def _open(number):
    _play.update(number=number, rules=[], log=[], verdict="")


def script_body():
    number = _play["number"]
    out = para(f"A storm is coming. Write the fewest IF-THEN rules that keep the lights on. Turbines run unless you park "
               f"them, and spare power charges the battery. Survived {book_count('script:')} of {STORM_COUNT}.")
    out += "".join(btn("script-open", f"{n}{' ✔' if book_get(f'script:{n}') else ''}", n, pressed=n == number)
                   for n in range(1, STORM_COUNT + 1))
    storm = make_storm(number)
    out += para(f"Storm {number}: battery starts at {storm['charge']}, gas for {storm['gas_hours']} hour(s). Par: "
                f"{storm['par']} rule(s).", "callout")
    out += "<ol>" + "".join(f"<li>{t['wind']} wind, sun {t['sun']}, demand {t['demand']}</li>"
                            for t in storm["ticks"]) + "</ol>"
    out += "<h4>Your script</h4>"
    for index, rule in enumerate(_play["rules"]):
        out += '<div class="deck-row">' + btn("script-drop", f"Remove: {rule_text(RULES[rule])}", index) + "</div>"
    if len(_play["rules"]) < MAX_RULES:
        options = "".join(f'<option value="{i}">{rule_text(r)}</option>' for i, r in enumerate(RULES)
                          if i not in _play["rules"])
        out += ('<select data-field="script-add" aria-label="Add a rule"><option value="">Add a rule...</option>'
                f"{options}</select> ")
    out += btn("script-run", "Run the storm")
    if _play["verdict"]:
        out += para(_play["verdict"], "status-line") + "<ul>" + "".join(f"<li>{line}</li>" for line in _play["log"]) + "</ul>"
    return out


def _add(arg, value):
    if value.isdigit() and int(value) < len(RULES) and int(value) not in _play["rules"] and len(_play["rules"]) < MAX_RULES:
        _play["rules"].append(int(value))
        _play["verdict"] = ""


def _drop(arg, value):
    if 0 <= int(arg) < len(_play["rules"]):
        del _play["rules"][int(arg)]
        _play["verdict"] = ""


def _run(arg, value):
    number = _play["number"]
    storm = make_storm(number)
    survived, log = run_storm(storm, [RULES[i] for i in _play["rules"]])
    _play["log"] = log
    if not survived:
        _play["verdict"] = "The storm got through. Change a rule and try again."
        return True
    used = len(_play["rules"])
    book_set(f"script:{number}", 1)
    book_set(f"min:scriptrules:{number}", used)
    _play["verdict"] = (f"Survived with {used} rule(s): that is par." if used <= storm["par"]
                        else f"Survived with {used} rules. Par is {storm['par']}.")
    return True


panel("script-panel", "deck-play", "Storm scripts", script_body,
      actions={"script-open": lambda arg, value: _open(int(arg)), "field:script-add": _add, "script-drop": _drop,
               "script-run": _run})
