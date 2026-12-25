"""The five endings. Each is one `send`: it is known from a file, and needs what that file says. Reaching one closes the run; a rewind opens it
again, and the ending's page is kept."""

ENDINGS = {
    "logbook": {"title": "Relief Crew", "know": "log/handover-page.log",
                "needs": (("fork", "logbook", "open"),),
                "text": ("The logbook goes across to the relief crew, every page of it, in order.",
                         "Someone at Tamber reads it at a table with seven chairs. It takes them two evenings. They do not skip.")},
    "burn": {"title": "The Long Return", "know": "nav/return-solution.dat",
             "needs": (("fork", "restore-power", "bridge"), ("fork", "coolant", "patch"), ("ran", "nav-recal"), ("door", "drive")),
             "text": ("The drive lights, a small steady blue. The Anselm turns her back on Hollin and starts for home.",
                      "It will take her a long while. She does not mind. Pim asked that somebody wave, and somebody does.")},
    "captain": {"title": "Last Message", "know": "tmp/recovered-draft.eml",
                "needs": (("fork", "captain-draft", "forward"), ("fork", "beacon", "long")),
                "text": ("The beacon carries the letter, slowly, a word at a time, to Lene Brask.",
                         "Days later a short reply comes back. \"Thank you for telling me all of it. He would have argued with you.\"")},
    "standing-order": {"title": "Kept Safe", "know": "archive/standing-order.txt",
                       "needs": (("fork", "garden", "water"), ("fork", "tendd-notice", "keep"), ("door", "core")),
                       "text": ("tendd reads the order back, line by line, and finds it all done.",
                                "The tray is green. The letters are whole. The watch goes on, and now somebody knows it does.")},
    "seal": {"title": "Quiet Archive", "know": "archive/sealing-procedure.txt",
             "needs": (("door", "core"),),
             "text": ("The archive closes over the voyage. Nothing is destroyed and nothing is shown.",
                      "When the people in it ask, or their families, it will open. Until then it is very quiet.")},
}

ENDING_IDS = tuple(ENDINGS)

# One line each, added under an ending, for the choices made on the way there.
ECHOES = {
    ("purge-copies", "delete"): "Noor's copies are gone. Only she knows what was in them.",
    ("purge-copies", "return"): "Each letter went home with a line on top. Noor answered every question they asked her.",
    ("nav-recal", "hand"): "The last position used came from Teodor's own hand.",
    ("nav-recal", "tracker"): "The tracker he re-seated still reads true.",
    ("incident", "person"): "The record begins with his name, and goes on to what he did.",
    ("incident", "fault"): "The record begins with a loose tracker head and a rule that needs fixing.",
    ("heat", "cabins"): "The cabins are warm, though nobody is in them.",
    ("heat", "archive"): "The departure photograph has thawed: seven people, six chairs.",
    ("survey-data", "publish"): "Cotter's frost is on a thousand screens, credited to all seven.",
    ("survey-data", "credit"): "Ruta's first line under the Cotter images is about a navigator.",
    ("garden", "water"): "The basil has a second new leaf.",
    ("garden", "rest"): "The seeds wait in their envelope.",
}


def echoes(runs):
    return [ECHOES[(s, c)] for s, c in runs.items() if (s, c) in ECHOES]
