"""Last Line -- the "About" page: what the game is, how it works, where its ideas come from and what it will never do.

The game is fiction: the garden and everything in it are invented, and it states no real-world facts."""

FRAMING = ("Last Line is a game, not a simulation. The garden, its hedge and its pests are invented. Tower defence and hedge mazes are old ideas; "
           "the living maze, the gardens and every number here are this game's own.")

INSPIRATION = (
    {"title": "Tower defence games", "note": "The genre of placing defences by a path and holding it against waves. Last Line borrows the genre, not any one game's maps, towers or art."},
    {"title": "Recursive backtracker mazes", "note": "A well-known way of growing a maze with one path between any two places. Some walls are then opened so there is more than one way round."},
)

HOW = (
    "Your tower stands in the middle of a hedge maze. Enemies walk in from the gates along the shortest open way. Towers stand on the stone plinths and never block a path.",
    "The hedge grows and dies back between waves. Before you send a wave, the board marks what will change: a dashed square with a solid middle is budding (hedge will grow there), a crossed hedge square is withering (it will die back). The dots show the way enemies will then walk.",
    "Press Send wave. The wave is decided at once and replayed for you at 1x, 2x or 4x, with pause and skip. Nothing you do, or your computer does, during the replay changes the result.",
    "Gold comes from defeating enemies and from getting through a wave. A tower bought since the last wave sells back for its full price; an older one for most of it.",
    "Easy, Normal and Hard change only how many lives a run or garden starts with. Gold, enemies and the hedge are the same, so a plan that holds on one holds on all.",
    "Endless runs use a garden code: the same code always grows the same hedge and sends the same waves. The campaign has twelve fixed gardens with three stars each.",
)

PLEDGE = (
    "Nothing is timed. Every decision is made between waves, and you can take as long as you like.",
    "No luck is needed for any achievement or star: the campaign gardens have been checked to be holdable without losing a life.",
    "No sound unless you switch it on in the site settings, no ads inside the game, no purchases, no energy. State is always shown in shapes and words as well as colour.",
    "The leaderboard is off until you tick its box. Then only your best wave, the garden code and the difficulty are posted, under an anonymous name unless you choose yours.",
    "Effects can be switched off: the replay itself, shot lines, smooth movement, and the board markers.",
)


def view():
    return {"framing": FRAMING, "how_heading": "How it works", "how": list(HOW), "inspiration": [dict(i) for i in INSPIRATION],
            "pledge_heading": "What this game will never do", "pledge": list(PLEDGE)}
