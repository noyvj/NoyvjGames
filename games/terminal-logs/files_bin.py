"""/bin (what the computer can do, told by Cal) and the three files the two plain scripts write into /tmp."""

from fs import f

f("bin/readme.txt", """
# ORRERY-7 commands, by Cal
#   list <dir>        what is in a directory
#   read <file>       open a file
#   search <word>     every file that mentions a word you have met
#   run <script>      scripts live here. Read one before you run it.
#   unlock <door>     works once you have read that door's code
#   send <message>    only when a file has told you what it does
# Nothing here can erase the story. Every choice can be rewound.
""", "cal")
f("bin/outbox.txt", """
# outbox: the five things that can leave this terminal, once you have found
# why you would send them: seal, logbook, burn, standing-order, captain.
# Each closes this run. Rewind whenever you like and send another.
""", "cal send")


def script(name, text, tags="cal"):
    f("bin/%s.sh" % name, "#!/bin/orrery\n" + text.strip("\n"), tags)


script("diag", "# Full self check. Changes nothing. Writes /tmp/diag-report.txt.", "cal battery")
script("recover-spool", """
# Rebuilds deleted mail from the spool's spare blocks.
# Writes what it finds to /tmp. Read the mail index first, it is polite.
""", "cal spool mail")
script("restore-power", """
# The battery can feed ONE circuit: lab or bridge.
#   run restore-power lab      the sample fridge wakes
#   run restore-power bridge   the bridge recorder wakes
""", "cal battery power")
script("purge-copies", """
# The copied letters in the medical locker. Pick:
#   delete   remove the copies for good from the medical account
#   return   send each back to its owner, saying who read it
# Needs the medical locker open.
""", "cal noor copies")
script("nav-recal", """
# Fix the ship's position again, from one source:
#   hand     Teodor's hand fixes
#   tracker  the re-seated star tracker
# Needs the navigation vault open.
""", "cal tracker vault")
script("coolant", """
# Loop B. patch (drive can burn) or bypass (quiet and warm).
# Needs the engineering panel open.
""", "cal coolant panel")
script("garden", "# The galley lamp and drip line. water, or rest (lamp off, seeds saved).", "cal tray seeds")
script("heat", """
# A little spare warmth, one place only: cabins or archive.
# Needs a circuit restored first (restore-power).
""", "cal power")
script("logbook", """
# The voyage logbook on this terminal: open it to the relief crew, or hold it.
# Needs the captain's desk open.
""", "cal logbook relief")
script("incident", """
# Writes the incident record. It must have a first line. Choose:
#   person   who did not report, and what they did after
#   fault    what failed, and why it was hard to report
# Needs the navigation vault open.
""", "cal cause")
script("captain-draft", """
# The captain's recovered letter. forward (queue for the beacon) or hold.
# Needs recover-spool to have run, and the captain's desk open.
""", "cal lene spool")
script("survey-data", """
# Ruta's Cotter images. publish (open to all now) or credit (Ruta first).
# Read the day the seam was seen before you decide anything (day 231).
""", "cal cotter")
script("beacon", """
# Beacon pattern. long (can carry a letter) or short (lasts).
# Run diag first: the beacon is checked there.
""", "cal beacon")
script("tendd-notice", """
# Say something to tendd. keep (stay on watch) or release (the watch is over).
# Needs the archive core open: that is where tendd listens.
""", "cal tendd watch core")

f("tmp/diag-report.txt", """
DIAG: computer well. Battery low and steady. Beacon sound. Drive limited.
Coolant B open at a seal. tendd running. Last human login: day 258.
""", "beacon coolant tendd", made="diag")
f("tmp/recovered-list.txt", """
RECOVERED: 1 letter (captain to L. Brask, unsent, complete)
           14 shopping notes (Benedek)
""", "spool lene", made="recover-spool")
f("tmp/recovered-draft.eml", """
From: Ilse Varga  To: Lene Brask   (recovered draft)
Your brother made sure we could find home. He did it with a fault he had
hidden and I had not asked about hard enough, and with a clip that should
have been replaced. I moved the burn. He was allowed to be wrong and I never
showed him that it was safe to be. He was very dear to us. We kept his chair.
To send it: the desk open, queue it (captain-draft forward), set the beacon
long, then   send captain
""", "lene ilse teodor beacon", made="recover-spool")
