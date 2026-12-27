"""Chronicle -- letters from a witness: Samuel Pepys and the Fire of London, September 1666.

Five short letters INVENTED for the game (they are not Pepys's words). In each you choose what he should do; your
choice gets its own reply and then you see what his diary says he did, with three sources. Every factual statement in a
letter is covered by the claim it reveals. Nothing is scored against you and there is no wrong path."""

import progress
from actions import _Bad
from core import S

ACTIONS = {}
READERS = {}
_READ = "2026-12-26"


def _source(title, institution, url):
    return {"title": title, "institution": institution, "url": url, "read": _READ}


SOURCES = {
    "gutenberg": _source("Diary of Samuel Pepys, August and September 1666 (Wheatley edition)", "Project Gutenberg",
                         "https://www.gutenberg.org/cache/epub/4167/pg4167.txt"),
    "standard": _source("The Diary of Samuel Pepys, September 1666", "Standard Ebooks",
                        "https://standardebooks.org/ebooks/samuel-pepys/the-diary/text/chapter-81"),
    "rmg": _source("London's burning: Samuel Pepys and the Great Fire of London", "Royal Museums Greenwich",
                   "https://www.rmg.co.uk/stories/royal-history/curatorial/londons-burning-samuel-pepys-great-fire-london"),
    "brigade": _source("The Great Fire of London", "London Fire Brigade Museum",
                       "https://www.london-fire.gov.uk/museum/history-and-stories/the-great-fire-of-london"),
    "gresham": _source("London's Great Fire and its aftermath (lecture by Dr Stephen Porter)", "Gresham College",
                       "https://www.gresham.ac.uk/node/13135"),
    "leicester": _source("Who discovered the Great Fire?", "University of Leicester",
                         "https://pepyshistory.le.ac.uk/who-discovered-the-great-fire"),
    "gazette": _source("This month in history: Great Fire of London", "The Gazette, official public record",
                       "https://www.thegazette.co.uk/all-notices/content/103806"),
    "rcp": _source("A miserable and calamitous spectacle: witnessing the Great Fire of London",
                   "Royal College of Physicians",
                   "https://history.rcp.ac.uk/blog/miserable-calamitous-speectacle-witnessing-great-fire-london"),
}

CLAIMS = {
    "start": ("The fire began in the early hours of Sunday 2 September 1666, at Thomas Farriner's bakery in Pudding Lane.",
              ("brigade", "leicester", "gazette", "gresham")),
    "woken": ("His maid Jane woke him at about three in the morning. He looked out, judged the fire far enough off, and "
              "went back to bed.", ("gutenberg", "gresham", "rmg")),
    "king": ("He went to the King and said that houses should be pulled down to stop the fire.",
             ("gutenberg", "rmg", "brigade")),
    "cart": ("At about four in the morning a cart came, and he rode in it in his nightgown, taking his money, plate and "
             "best things to Sir W. Rider's house at Bethnal Green.", ("gutenberg", "standard", "brigade")),
    "cheese": ("He dug a pit in the garden with Sir W. Pen and put wine in it, and his Parmesan cheese.",
               ("gutenberg", "brigade", "rcp", "standard")),
    "woolwich": ("He took his wife and his clerk away to Woolwich with what he still had.",
                 ("rmg", "gutenberg", "standard")),
}

# (heading, the invented letter, ((choice, its reply), ...), claim id, the choice closest to what he did)
LETTERS = (
    ("Sunday 2 September, before dawn",
     "Friend, forgive the hour. Jane has woken us to say there is a fire in the City. From the window it seems a fair "
     "way off. What would you have me do?",
     (("Get dressed and go to look", "You counsel curiosity. My slippers disagree, but politely."),
      ("Wake the whole street", "You counsel noise. The neighbours will remember you."),
      ("Go back to bed", "You counsel sleep. I find your advice unusually easy to follow.")), "woken", 2),
    ("Sunday 2 September, by daylight",
     "It has not gone out. I find I know people at court. Is this a day for a quiet Sunday, or for knocking on a "
     "very grand door?",
     (("Stay home and pack", "You keep me among my boxes. They are pleased to see me."),
      ("Tell the King what you have seen", "You send me to the King. I shall try to look like a man with a plan."),
      ("Have your dinner first", "You put dinner first. I cannot call it unwise, only early.")), "king", 1),
    ("Monday 3 September",
     "It is about four in the morning and Lady Batten has sent a cart. I have money, plate and my best things, and "
     "I am not yet dressed. What now?",
     (("Ride with the cart, nightgown and all", "You say go as you are. London has seen stranger this week."),
      ("Dress properly, then go", "You say dignity first. The cart will wait, I hope."),
      ("Guard your things at home", "You say stay. I shall sit on the plate.")), "cart", 0),
    ("Tuesday 4 September",
     "There is wine I cannot carry, and a Parmesan cheese of which I am fond. The garden has earth in it. "
     "Your thoughts?",
     (("Eat the cheese now", "You say eat it. A generous plan, and a heavy one."),
      ("Leave them to chance", "You say let them be. The cheese gives you a long look."),
      ("Bury them both", "You say dig. I have never been so careful with a cheese.")), "cheese", 2),
    ("The fifth letter",
     "My wife is here, the fire is not finished, and there is a river. I ask you one last time.",
     (("Stay and watch over the house", "You say stay. She has a view on that."),
      ("Take her somewhere safe down the river", "You say go. I am already looking for my hat."),
      ("Walk to the fields together", "You say walk. It is a long way with luggage.")), "woolwich", 1),
)


def claim(ident):
    text, sources = CLAIMS[ident]
    return {"text": text, "sources": [SOURCES[s] for s in sources]}


def _act_letters_start(_req):
    S["boards"]["letters"] = {"at": 0, "picks": []}
    return True


def _board():
    board = S["boards"].get("letters")
    if not board or board["at"] >= len(LETTERS):
        raise _Bad("Open the first letter.")
    return board


def _act_letters_choose(req):
    board, choice = _board(), req.get("choice")
    if len(board["picks"]) > board["at"] or type(choice) is not int or not 0 <= choice < len(LETTERS[board["at"]][2]):
        raise _Bad("This letter has had its answer.")
    board["picks"].append(choice)
    return True


def _act_letters_next(_req):
    board = _board()
    if len(board["picks"]) <= board["at"]:
        raise _Bad("Answer this letter first.")
    board["at"] += 1
    if board["at"] == len(LETTERS):
        progress.record("letters", "pepys")
    return True


def view(_cset):
    board = S["boards"].get("letters")
    out = {"done": progress.count("letters") > 0, "letter": None, "ending": None, "of": len(LETTERS)}
    if board and board["at"] < len(LETTERS):
        n = board["at"]
        heading, text, choices, ident, _his = LETTERS[n]
        answered = len(board["picks"]) > n
        out["letter"] = {"n": n, "heading": heading, "text": text, "choices": [c for c, _r in choices],
                         "after": LETTERS[n - 1][2][board["picks"][n - 1]][1] if n else None,
                         "chosen": board["picks"][n] if answered else None,
                         "reply": choices[board["picks"][n]][1] if answered else None,
                         "did": claim(ident) if answered else None}
    elif board:
        same = sum(1 for pick, letter in zip(board["picks"], LETTERS) if pick == letter[4])
        out["ending"] = {
            "same": same,
            "line": ("You and Pepys would have got on: you went his way every time." if same == len(LETTERS) else
                     "You and Pepys agreed on %d of the five choices. He would have argued about the rest over supper." % same),
            "path": [{"heading": letter[0], "yours": letter[2][pick][0], "did": claim(letter[3])}
                     for pick, letter in zip(board["picks"], LETTERS)],
            "start": claim("start")}
    return {"letters": out}


ACTIONS.update({"letters_start": _act_letters_start, "letters_choose": _act_letters_choose,
                "letters_next": _act_letters_next})


def saved():
    return {}


def merge(_data):
    pass
