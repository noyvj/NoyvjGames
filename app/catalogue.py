"""The fixed list of games the social features accept (QI-47, QI-48, QI-49). A player never sends free text: a game is
one of these slugs or it is refused. Each has the small keepsake that can be given to a friend (QI-48).

Adding a game to the site: add one line here (tests/test_catalogue.py names any that are missing)."""

from fastapi import HTTPException

GAMES: dict = {
    "aftermath": "a weathered lantern",
    "airlock-sorter": "a brass parcel tag",
    "ai-mistakes": "a little Pip badge",
    "anomaly-catalogue": "a survey stamp",
    "binary-bakery": "a warm bun",
    "canopy": "a seedling",
    "champ-de-mots": "a sprig of lavender",
    "chronicle": "a wax seal",
    "circuit-playground": "a spare lamp",
    "constellations": "a paper star",
    "continuum": "a tiny cornerstone",
    "dead-reckoning": "a brass compass",
    "derelict-garden": "a potted fern",
    "drift": "a house key",
    "evidence-hunt": "a pocket notebook",
    "fog-rescue": "a small lantern",
    "food-bank": "a basket of apples",
    "glitch-hunter": "a tidy bug in a jar",
    "grid": "a wind-up turbine",
    "heist-committee": "a paper blueprint",
    "herd": "a cow bell",
    "housing-board": "a painted door",
    "hull-repair": "a hull patch",
    "keep-talking": "a locker key",
    "last-line": "a clipping of hedge",
    "lexis": "a glyph tile",
    "lighthouse": "a drop of lamp oil",
    "loadout-lab": "a packing tag",
    "logic-gates": "a gate chip",
    "loop": "a mended cup",
    "material-match": "a sample block",
    "memory-archivist": "a memory scrap",
    "mirror-lab": "a glass prism",
    "night-cameras": "a tiny night lamp",
    "orbit-maths": "a slide rule",
    "overclock": "a cooling fin",
    "pattern-match": "a tape reel",
    "picture-grid": "a framed picture",
    "pocket-bazaar": "a ribbon",
    "query-the-archive": "an index card",
    "radio-decode": "a radio valve",
    "reaction-bench": "a corked flask",
    "repair-the-ships-code": "a clean bill of code",
    "robot-repair-shop": "a spare cog",
    "robot-script": "a wind-up robot",
    "rule-finder": "a relay coil",
    "saboteur-puzzle": "a crew badge",
    "shared-station": "a window light",
    "signal": "a signal flare",
    "slingshot": "a tiny probe",
    "sol": "a pocket sun",
    "space-museum": "a little brass plinth",
    "station-medic": "a clean plaster",
    "stranded": "a moon pebble",
    "teach-the-machine": "a lesson card",
    "terminal-logs": "a printed log line",
    "thaw": "a snow globe",
    "the-quiet-program": "a folded relay note",
    "three-sides-of-the-story": "a river pebble",
    "tide": "a sea shell",
    "trade-empire": "a trade token",
    "undersleep": "a soft pillow",
    "water-works": "a tin watering can",
    "zero-g-shift": "a floating crate",
}


def require_game(game_id: str) -> str:
    if game_id not in GAMES:
        raise HTTPException(status_code=404, detail="Unknown game")
    return game_id
