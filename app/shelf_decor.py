"""Decorations for the movie shelf's custom shelves (planning/shelf-plan.md). Data only: what each is called
and what earns it. The drawings are in shelf/shelf-decor.js, under the same keys (a test keeps them in step).

`count` names a number shelf_custom.counts() works out from the stored data, and `goal` is how many of it
unlock the decoration. No `count`: available from the start. Keys are stored on shelves, so never rename one.
"""


def _start(key: str, name: str) -> dict:
    return {"key": key, "name": name, "count": None, "goal": 0, "how": ""}


def _earned(key: str, name: str, count: str, goal: int, how: str) -> dict:
    return {"key": key, "name": name, "count": count, "goal": goal, "how": how}


DECORATIONS = (
    _start("bookend-left", "Left bookend"),
    _start("bookend-right", "Right bookend"),
    _start("plant", "Potted plant"),
    _start("lamp", "Reading lamp"),
    _start("popcorn", "Popcorn"),
    _earned("clapperboard", "Clapperboard", "seen", 10, "See 10 films"),
    _earned("ticket", "Ticket stub", "rated", 10, "Give stars to 10 films"),
    _earned("reel", "Film reel", "seen", 50, "See 50 films"),
    _earned("globe", "Globe", "decades", 5, "See films from 5 different decades"),
    _earned("pumpkin", "Pumpkin", "horror", 10, "See 10 horror films"),
    _earned("rocket", "Rocket", "scifi", 10, "See 10 science fiction films"),
    _earned("trophy", "Trophy cup", "sets", 1, "Finish a collection"),
    _earned("star", "Gold star", "five", 10, "Give 5 stars to 10 films"),
    _earned("camera", "Film camera", "directors", 50, "See films by 50 different directors"),
    _earned("projector", "Projector", "seen", 100, "See 100 films"),
    _earned("crystal", "Crystal", "sets", 5, "Finish 5 collections"),
    _earned("neon", "Neon sign", "seen", 500, "See 500 films"),
)
BY_KEY = {d["key"]: d for d in DECORATIONS}
