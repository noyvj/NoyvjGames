"""The ship's small virtual file system: nine directories, six locked doors and the file records. The files themselves are written in
files_crew.py, files_log.py, files_mail.py and files_tech.py; each calls `f()` once per file. Nothing here reads a clock or a random source."""

DIRS = (
    ("bin", "Scripts"), ("tmp", "Recovered"), ("crew", "Crew"), ("log", "Ship log"), ("mail", "Mail"),
    ("nav", "Navigation"), ("med", "Medical"), ("eng", "Engineering"), ("archive", "Archive"),
)
DIR_IDS = tuple(d[0] for d in DIRS)

# door id -> (what it is called, the file that holds its code)
DOORS = {
    "med": ("the medical locker", "crew/noor-note.txt"),
    "eng": ("the engineering panel", "mail/pim-to-cal.eml"),
    "nav": ("the navigation vault", "log/day-219.log"),
    "desk": ("the captain's desk", "med/locker-inventory.txt"),
    "drive": ("the drive bay", "nav/return-solution.dat"),
    "core": ("the archive core", "eng/panel-notes.txt"),
}

FILES = {}      # path -> record, in the order written


def f(path, text, tags="", door="", made=""):
    """`made` is "" for a file that is there from the start, "script" or "script:choice" for one a script writes."""
    if path in FILES:
        raise ValueError("two files called " + path)
    folder = path.split("/")[0]
    if folder not in DIR_IDS:
        raise ValueError("no such directory: " + path)
    if door and door not in DOORS:
        raise ValueError("no such door: " + door)
    FILES[path] = {"path": path, "dir": folder, "name": path.split("/", 1)[1], "text": text.strip("\n"), "tags": tuple(tags.split()),
                   "door": door, "made": made}
