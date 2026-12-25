"""The fourteen scripts in /bin. Twelve are forks (two choices, each writing its own file); two are plain. A script can be run once it has been
read (its /bin file says what it does) and its needs are met; to choose differently, rewind.

A "term" is one thing the world can require: ("read", path), ("door", id), ("ran", script) or ("fork", script, choice)."""


def _fork(label, a, b, needs=()):
    """Each choice: (word, what the button says, the line tendd or the computer prints)."""
    return {"label": label, "needs": tuple(needs), "choices": {a[0]: (a[1], a[2]), b[0]: (b[1], b[2])}}


SCRIPTS = {
    "diag": {"label": "Self check", "needs": (), "choices": None, "line": "Self check complete. A report is in /tmp."},
    "recover-spool": {"label": "Recover deleted mail", "needs": (), "choices": None,
                      "line": "Spool rebuilt. Fifteen items came back. They are in /tmp."},
    "restore-power": _fork("Power one circuit", ("lab", "Power the lab", "The sample fridge hums. /med has a new log."),
                           ("bridge", "Power the bridge", "The bridge recorder wakes. /log has a new entry.")),
    "purge-copies": _fork("The copied letters", ("delete", "Delete the copies", "41 items removed. A record is in /med."),
                          ("return", "Return them to their owners", "41 items sent home, each with one line on top."),
                          (("door", "med"),)),
    "nav-recal": _fork("Fix the position", ("hand", "Use the hand fixes", "Position taken from the hand fixes."),
                       ("tracker", "Use the repaired tracker", "Position taken from the tracker."), (("door", "nav"),)),
    "coolant": _fork("Coolant loop B", ("patch", "Patch it (the drive can burn)", "Sealant laid. Pressure holds."),
                     ("bypass", "Bypass it (warm and quiet)", "Valve turned. Loop A carries the heat."), (("door", "eng"),)),
    "garden": _fork("The galley tray", ("water", "Water it", "The lamp comes on over the tray."),
                    ("rest", "Let it rest and keep the seeds", "The lamp goes off. The seeds are dry and safe."),
                    (("read", "crew/benedek-tray.txt"),)),
    "heat": _fork("Spare warmth", ("cabins", "Warm the cabins", "The cabin circuit warms. Doors unlock."),
                  ("archive", "Warm the archive", "The archive's cold box begins to thaw."), (("ran", "restore-power"),)),
    "logbook": _fork("The logbook", ("open", "Open it to the relief crew", "The logbook is marked open."),
                     ("hold", "Hold it for now", "The logbook is marked held."), (("door", "desk"),)),
    "incident": _fork("The incident record", ("person", "Begin with who", "Record written."),
                      ("fault", "Begin with what failed", "Record written."), (("door", "nav"),)),
    "captain-draft": _fork("The captain's letter", ("forward", "Queue it for the beacon", "Letter queued."),
                           ("hold", "Hold it for the captain", "Letter kept."), (("ran", "recover-spool"), ("door", "desk"))),
    "survey-data": _fork("The Cotter images", ("publish", "Publish them now", "The images are released."),
                         ("credit", "Hold them for Ruta to publish first", "The images are held for her."),
                         (("read", "log/day-231.log"),)),
    "beacon": _fork("Beacon pattern", ("long", "Long (can carry a letter)", "Beacon set long."),
                    ("short", "Short (lasts longer)", "Beacon set short."), (("ran", "diag"),)),
    "tendd-notice": _fork("A word to tendd", ("keep", "Ask it to keep the watch", "tendd acknowledges."),
                          ("release", "Tell it the watch is over", "tendd acknowledges."), (("door", "core"),)),
}

SCRIPT_IDS = tuple(SCRIPTS)
FORK_IDS = tuple(s for s in SCRIPTS if SCRIPTS[s]["choices"])


def script_file(name):
    return "bin/%s.sh" % name


def needs(name):
    """Everything a run requires, the script's own file first."""
    return (("read", script_file(name)),) + SCRIPTS[name]["needs"]


def makes(name, choice):
    return name if not SCRIPTS[name]["choices"] else "%s:%s" % (name, choice)
