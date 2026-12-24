"""Zero-G Shift -- the "About" page: what the game is, how it works, where its ideas come from and what it will never do.

The game is fiction: the freight hauler Marrow and its loadmaster are invented, and there are no real-world facts to source. The genres it draws on are
named as inspiration only (see sources.json), and the page says plainly that the rules and every bay are this game's own."""

FRAMING = ("Zero-G Shift is a game, not a simulation. The hauler Marrow and her loadmaster are invented, and the physics is a simplification: you and the "
           "crates glide in straight lines until something stops you, and nothing recoils. The idea of pushing crates onto pads comes from the old crate-pushing "
           "puzzles, and the idea of gliding until something stops you from ice-sliding puzzles. The rules and the forty-eight bays are this game's own.")

INSPIRATION = (
    {"title": "Sokoban", "kind": "game", "by": "Hiroyuki Imabayashi (Thinking Rabbit)",
     "note": "The classic crate-pushing puzzle that put the idea of moving boxes onto marked squares into puzzle games. Zero-G Shift borrows only that idea."},
    {"title": "Ice-sliding puzzles", "kind": "other", "by": "",
     "note": "A genre of puzzle rooms where you keep sliding until you hit something. Here the same glide is what makes every move a plan."},
)

PLEDGE = (
    "There is no timer, no energy and no waiting: a bay takes as long as you like and never changes while you think.",
    "Nothing is lost. Step back and Restart are free and unlimited, a delivered bay stays delivered, and a bay can be tried again for fewer moves.",
    "No randomness anywhere: every bay has been checked by a solver to have a way to clear it, and the same thrusts always give the same result.",
    "Hints are free and only come when you ask. The answer is one press away, and the bay still counts.",
    "No audio files and no sound unless you turn it on (the few soft chimes are made in your browser and are off by default). No ads inside the game, no purchases, and no leaderboards. Every state is also written in words, never colour alone.",
)

HOW = (
    "Thrust up, down, left or right (swipe the bay, use the arrow keys or WASD, or press the thrust buttons). You glide until the next cell is blocked.",
    "If a loose crate is in your way you stop beside it and it glides on until something blocks it. A crate never pushes another crate. A pad catches a crate of its own shape and letter, and a docked crate never moves again.",
    "Posts and walls block you and the crates. A hatch lets a crate through but not you. A bumper stops you and lets crates roll over. An airlock door stays shut until every pad with its letter holds a crate.",
    "Every deck and every bay is open from the start. Par is the fewest moves a bay takes; Par + 3 and Done are the other medals.",
    "If a bay can no longer be cleared, Step back undoes moves one at a time, and Can I still win? tells you which move broke it.",
)


def view():
    return {"framing": FRAMING, "date_read": "", "facts": [], "inspiration": [dict(i) for i in INSPIRATION],
            "pledge_heading": "What this game will never do", "pledge": list(PLEDGE), "how_heading": "How it works", "how": list(HOW)}
