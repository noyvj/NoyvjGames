"""Every section is proved by the placement solver (tools/place.py): it has at least one and at most twelve full-bloom layouts, the stored layout is one
of them, and growth is never lost however the pieces are moved."""

import json
import random
import re
from pathlib import Path

import pytest

import plants
import rules
import sections
from place import NEEDS_OF, solve

GAME_DIR = Path(__file__).resolve().parent.parent


@pytest.mark.parametrize("board", sections.ALL, ids=[b["id"] for b in sections.ALL])
def test_each_section_is_solvable_with_at_most_twelve_layouts(board):
    found = solve(board, limit=13)
    assert 1 <= len(found) <= 12, len(found)
    assert board["answer"] in found
    assert len({tuple(sorted(f.items())) for f in found}) == len(found)
    for layout in found:
        assert rules.is_full_bloom(rules.judge(board, layout, NEEDS_OF))
        assert sorted(layout.values()) == sorted(i for i, n in rules.stock(board).items() for _ in range(n))
        for cell, item in layout.items():
            assert rules.accepts(board, cell, item)


def brute(board):
    """A second, slow count with no pruning, to check the solver on the smallest boards."""
    items = sorted(i for i, n in rules.stock(board).items() for _ in range(n))
    out = set()

    def go(k, placed):
        if k == len(items):
            if rules.is_full_bloom(rules.judge(board, placed, NEEDS_OF)):
                out.add(tuple(sorted(placed.items())))
            return
        for cell in range(board["size"] ** 2):
            if cell not in placed and rules.accepts(board, cell, items[k]):
                placed[cell] = items[k]
                go(k + 1, placed)
                del placed[cell]

    go(0, {})
    return out


@pytest.mark.parametrize("sid", ["s1", "s2"])
def test_the_solver_agrees_with_brute_force(sid):
    board = sections.BY_ID[sid]
    assert {tuple(sorted(f.items())) for f in solve(board, limit=1000)} == brute(board)


def test_board_shapes_and_content_size():
    assert sections.TOTAL == 12
    assert [b["number"] for b in sections.ALL] == list(range(1, 13))
    assert len(sections.ALL[0]["plants"]) == 4 and len(sections.ALL[-1]["plants"]) == 12
    assert [b["size"] for b in sections.ALL] == sorted(b["size"] for b in sections.ALL)
    assert sections.ALL[0]["size"] == 4 and sections.ALL[-1]["size"] == 7
    for b in sections.ALL:
        assert len(b["plants"]) == len(b["beds"]) + len(b["pots"])
        assert len(b["plots"]) >= len(b["pots"])
        assert all(plants.is_pot(p) for p in b["pots"]) and not any(plants.is_pot(p) for p in b["beds"].values())
        for pid in b["plants"]:
            for need in plants.BY_ID[pid]["needs"]:
                if need.startswith("N:"):
                    assert need[2:] in b["plants"], (b["id"], pid, need)
    early = {n for b in sections.ALL[:3] for p in b["plants"] for n in plants.BY_ID[p]["needs"]}
    assert early == {"L", "W", "S", "A"}


def test_sixty_plants_forty_real_and_all_of_them_grow_somewhere():
    assert plants.TOTAL == 60 and sum(1 for p in plants.ALL if p["real"]) == 40 and len(plants.of_shelf("rarity")) == 20
    assert len({p["id"] for p in plants.ALL}) == 60 and len({p["latin"] for p in plants.ALL if p["real"]}) == 40
    grown = {pid for b in sections.ALL for pid in b["plants"]}
    assert grown == {p["id"] for p in plants.ALL}
    for p in plants.ALL:
        assert 1 <= len(p["needs"]) <= 3 and not ("L" in p["needs"] and "D" in p["needs"])


@pytest.mark.parametrize("seed", range(6))
def test_growth_never_goes_down_whatever_is_moved(seed):
    import game
    rng = random.Random(seed)
    game.game.__init__()
    for board in sections.ALL:
        game.handle(json.dumps({"action": "section", "id": board["id"]}))
        answer = list(board["answer"].items())
        best = game.game.state.best_of(board["id"])
        for _step in range(150):
            placed = game.game.state.layout()
            roll = rng.random()
            if roll < 0.35:
                cell, item = rng.choice(answer)
                request = {"action": "place", "item": item, "cell": cell}
            elif roll < 0.55:
                request = {"action": "place", "item": rng.choice(list(rules.stock(board))), "cell": rng.randrange(board["size"] ** 2)}
            elif roll < 0.75 and placed:
                request = {"action": "move", "from": rng.choice(list(placed)), "to": rng.randrange(board["size"] ** 2)}
            elif roll < 0.95 and placed:
                request = {"action": "take", "cell": rng.choice(list(placed))}
            else:
                request = {"action": "clear"}
            game.handle(json.dumps(request))
            now = game.game.state.best_of(board["id"])
            assert all(b >= a for a, b in zip(best, now)), request
            best = now
            left = rules.left_in_tray(board, game.game.state.layout())
            assert all(n >= 0 for n in left.values())


def test_no_clock_no_random_no_energy_in_the_game_code():
    banned = re.compile(r"^\s*(import|from)\s+(random|time|datetime)\b|Math\.random|Date\.now|\benergy\s*=", re.M)
    for path in list(GAME_DIR.glob("*.py")) + list(GAME_DIR.glob("app*.js")):
        assert not banned.search(path.read_text(encoding="utf-8")), path.name
