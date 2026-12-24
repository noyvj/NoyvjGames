"""The commands, as rules over a World. Pure: the same commands always give the same world. A world is replayed from its command list on load.

Commands (words): list <dir> | read <path> | search <word> | unlock <door> | run <script> [choice] | send <ending> | help.
Only a command that changes the world (first read, unlock, run, send) is kept in the history; the rest can be repeated freely."""

import allfiles
import endings
import scripts
from fs import DIRS, DIR_IDS, DOORS

FILES = allfiles.FILES
VERBS = ("list", "read", "search", "unlock", "run", "send", "help")


def line(text, kind=""):
    return [kind, text]


def reflow(text):
    """Files are wrapped by hand near 75 characters; join those wraps so a narrow screen wraps them once, not twice."""
    out, joinable = [], False
    for row in text.split("\n"):
        if joinable and row and not row[0].isspace() and not row.startswith(("#", "tendd:", "VARGA:", "BRASK:", "To ")):
            out[-1] += " " + row
        else:
            out.append(row)
        joinable = len(row) >= 60
    return out


class World:
    def __init__(self):
        self.read = set()       # paths read in this run of history
        self.doors = set()
        self.runs = {}          # script -> choice ("" for a plain script)
        self.ending = ""

    # ---- what exists -----------------------------------------------------------------------------------------------------------
    def exists(self, path):
        record = FILES.get(path)
        if record is None:
            return False
        made = record["made"]
        if not made:
            return True
        name, _, choice = made.partition(":")
        return name in self.runs and (not choice or self.runs[name] == choice)

    def locked(self, path):
        door = FILES[path]["door"]
        return bool(door) and door not in self.doors

    def files_in(self, folder):
        return [p for p, r in FILES.items() if r["dir"] == folder and self.exists(p)]

    def readable(self, path):
        return self.exists(path) and not self.locked(path)

    def holds(self, term):
        kind = term[0]
        if kind == "read":
            return term[1] in self.read
        if kind == "door":
            return term[1] in self.doors
        if kind == "ran":
            return term[1] in self.runs
        return self.runs.get(term[1]) == term[2]

    def missing(self, terms):
        return [t for t in terms if not self.holds(t)]

    def words(self):
        """The words `search` accepts: every tag of a file read so far."""
        out = set()
        for path in self.read:
            out.update(FILES[path]["tags"])
        return sorted(out)

    def known_endings(self):
        return [e for e in endings.ENDING_IDS if endings.ENDINGS[e]["know"] in self.read]

    # ---- what can be done ------------------------------------------------------------------------------------------------------
    def can_run(self, name):
        return (name in scripts.SCRIPTS and not self.ending and name not in self.runs and not self.missing(scripts.needs(name)))

    def can_send(self, end):
        return (end in endings.ENDINGS and not self.ending and endings.ENDINGS[end]["know"] in self.read
                and not self.missing(endings.ENDINGS[end]["needs"]))

    def can_unlock(self, door):
        return door in DOORS and door not in self.doors and DOORS[door][1] in self.read

    def moves(self):
        """Every command that would change the world now."""
        out = ["read " + p for p in FILES if p not in self.read and self.readable(p)]
        out += ["unlock " + d for d in DOORS if self.can_unlock(d)]
        for name in scripts.SCRIPT_IDS:
            if self.can_run(name):
                choices = scripts.SCRIPTS[name]["choices"]
                out += ["run %s %s" % (name, c) for c in choices] if choices else ["run " + name]
        out += ["send " + e for e in endings.ENDING_IDS if self.can_send(e)]
        return out

    # ---- doing it ----------------------------------------------------------------------------------------------------------------
    def execute(self, command):
        """(ok, changed, lines). `command` is a normalised string from `parse`."""
        words = command.split(" ")
        verb, args = words[0], words[1:]
        handler = getattr(self, "_" + verb, None) if verb in VERBS else None
        if handler is None:
            return False, False, [line("Unknown command. Try: help", "warn")]
        return handler(args)

    def _help(self, args):
        return True, False, [line(t) for t in FILES["bin/readme.txt"]["text"].split("\n")]

    def _list(self, args):
        folder = args[0].strip("/") if len(args) == 1 else ""
        if folder not in DIR_IDS:
            return False, False, [line("No such directory. Directories: " + " ".join("/" + d for d in DIR_IDS), "warn")]
        out = [line("/%s  (%s)" % (folder, dict(DIRS)[folder]), "head")]
        for path in self.files_in(folder):
            mark = "[locked]" if self.locked(path) else "[read]" if path in self.read else "[new]"
            out.append(line("  %-28s %s" % (FILES[path]["name"], mark)))
        if len(out) == 1:
            out.append(line("  (empty)"))
        return True, False, out

    def _read(self, args):
        path = args[0].strip("/") if len(args) == 1 else ""
        if not self.exists(path):
            return False, False, [line("No such file: " + (path or "(none)"), "warn")]
        if self.locked(path):
            door = FILES[path]["door"]
            return False, False, [line("%s is locked: %s. needs: a code you have not used yet." % (path, DOORS[door][0]), "warn")]
        changed = path not in self.read
        self.read.add(path)
        return True, changed, [line("--- %s ---" % path, "head")] + [line(t) for t in reflow(FILES[path]["text"])]

    def _search(self, args):
        word = args[0].lower() if len(args) == 1 else ""
        if word not in self.words():
            return False, False, [line("search takes a word you have met in a file.", "warn")]
        found = [p for p, r in FILES.items() if self.exists(p) and (word in r["tags"] or word in r["text"].lower())]
        out = [line("%d files mention \"%s\":" % (len(found), word), "head")]
        out += [line("  %s%s" % (p, " [locked]" if self.locked(p) else " [read]" if p in self.read else "")) for p in found]
        return True, False, out

    def _unlock(self, args):
        door = args[0] if len(args) == 1 else ""
        if door not in DOORS:
            return False, False, [line("No such door. Doors: " + " ".join(DOORS), "warn")]
        if door in self.doors:
            return False, False, [line("That door is already open.", "warn")]
        if not self.can_unlock(door):
            return False, False, [line("%s: needs a code you have not read yet." % DOORS[door][0].capitalize(), "warn")]
        self.doors.add(door)
        return True, True, [line("Code accepted: %s is open." % DOORS[door][0], "ok")]

    def _run(self, args):
        name = args[0].replace(".sh", "") if args else ""
        if name not in scripts.SCRIPTS:
            return False, False, [line("No such script. Try: list /bin", "warn")]
        spec = scripts.SCRIPTS[name]
        if self.ending:
            return False, False, [line("This run has ended. Rewind to choose differently.", "warn")]
        if name in self.runs:
            return False, False, [line("%s has already run. Rewind to choose differently." % name, "warn")]
        if scripts.script_file(name) not in self.read:
            return False, False, [line("Read bin/%s.sh before you run it." % name, "warn")]
        if self.missing(spec["needs"]):
            return False, False, [line("%s cannot run yet: it needs %s." % (name, ", ".join(need_words(t) for t in self.missing(spec["needs"]))), "warn")]
        if spec["choices"]:
            choice = args[1] if len(args) > 1 else ""
            if choice not in spec["choices"]:
                return False, False, [line("Choose: run %s %s" % (name, " | ".join(spec["choices"])), "warn")]
            self.runs[name] = choice
            return True, True, [line(spec["choices"][choice][1], "ok")]
        self.runs[name] = ""
        return True, True, [line(spec["line"], "ok")]

    def _send(self, args):
        end = args[0] if len(args) == 1 else ""
        if self.ending:
            return False, False, [line("This run has ended. Rewind to send something else.", "warn")]
        if end not in endings.ENDINGS or endings.ENDINGS[end]["know"] not in self.read:
            return False, False, [line("Nothing by that name is ready. A file will tell you what can be sent.", "warn")]
        spec = endings.ENDINGS[end]
        missing = self.missing(spec["needs"])
        if missing:
            return False, False, [line("Not yet. It needs %s." % ", ".join(need_words(t) for t in missing), "warn")]
        self.ending = end
        out = [line("=== %s ===" % spec["title"], "head")]
        out += [line(t) for t in spec["text"]]
        out += [line(t, "echo") for t in endings.echoes(self.runs)]
        return True, True, out


def need_words(term):
    kind = term[0]
    if kind == "read":
        return "you to read " + term[1]
    if kind == "door":
        return DOORS[term[1]][0] + " open"
    if kind == "ran":
        return "%s to have run" % term[1]
    return "%s run with '%s'" % (term[1], term[2])


def parse(text):
    """A typed or pressed command as one normalised string, or "" if it is not one."""
    if not isinstance(text, str):
        return ""
    words = text.strip().lower().split()
    if not words or len(words) > 3 or len(text) > 80:
        return ""
    aliases = {"ls": "list", "cat": "read", "open": "read", "grep": "search", "man": "help"}
    words[0] = aliases.get(words[0], words[0])
    if words[0] not in VERBS:
        return ""
    if words[0] == "read" and len(words) > 1:
        words[1] = words[1].lstrip("/")
    if words[0] == "list" and len(words) > 1:
        words[1] = words[1].strip("/")
    if words[0] == "run" and len(words) > 1:
        words[1] = words[1].replace("bin/", "").lstrip("/")
        if words[1].endswith(".sh"):
            words[1] = words[1][:-3]
    return " ".join(words)


def replay(history):
    """A world from a list of commands. A command that no longer applies, or changes nothing, is dropped."""
    world, kept = World(), []
    for command in history:
        command = parse(command)
        if command and world.execute(command)[1]:
            kept.append(command)
    return world, kept
