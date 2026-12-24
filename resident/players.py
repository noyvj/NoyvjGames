"""Players: something that looks at a game and returns one move id. The fake player costs nothing and is seeded.

A player gets the game object but may only use what a person at the page could use: ``observation()``,
``legal_moves()`` and ``public_candidates()`` (deduction from the readings already seen). It never sees the answer.
"""

import random

from resident import prompts
from resident.model import Request


class FakePlayer:
    """A seeded, plain Signal player: pings the middle first, then the tile that best splits the transmitter layouts
    still consistent with the readings, marks the one layout left and commits. ``sloppiness`` (0..1) is the chance,
    each turn, of a careless ping at a random tile (sometimes on the outer ring) or of committing to a guess early;
    it makes runs differ so the style-fit code has something to measure. Deterministic for a given seed."""

    def __init__(self, seed=0, sloppiness=0.15):
        self._rng = random.Random(int(seed))
        self.sloppiness = float(sloppiness)
        self._target = None  # the layout it has decided to mark, as a list of (r, c)

    def _roll(self):
        return self._rng.random()

    def choose(self, game):
        obs = game.observation()
        legal = game.legal_moves()
        if not legal:
            return "giveup"
        # 1. Already answering: finish placing the chosen layout.
        if self._target is not None:
            move = self._answer_step(obs, legal)
            if move:
                return move
        n = obs["n"]
        sets, complete = game.public_candidates(limit=24)
        sure = complete and len(sets) == 1
        out_of_pings = obs["pings_left"] <= 0
        gamble = (not sure) and sets and len(sets) <= 3 and obs["pings"] and self._roll() < self.sloppiness * 0.5
        if sure or out_of_pings or gamble:
            self._target = list(sets[0]) if sets else None
            if self._target is None:
                return "giveup"
            move = self._answer_step(obs, legal)
            if move:
                return move
        pings = [m for m in legal if m.startswith("ping:")]
        wary = getattr(game, "wary_rows", ())
        pings = [m for m in pings if int(m.split(":")[1][1:]) not in wary] or pings
        if not pings:
            return "giveup" if "giveup" in legal else legal[0]
        # 2. Pick a ping.
        tried = set((p["r"], p["c"]) for p in obs["pings"])
        if not tried:
            centre = "ping:%s%d" % (chr(ord("A") + n // 2), n // 2 + 1)
            if centre in pings:
                return centre
        if self._roll() < self.sloppiness:
            return pings[int(self._roll() * len(pings))]
        return self._best_split(obs, sets, pings)

    def _best_split(self, obs, sets, pings):
        radius = obs["radius"]
        best, best_key = pings[0], None
        for move in pings:
            tile = move.split(":")[1]
            r, c = int(tile[1:]) - 1, ord(tile[0]) - ord("A")
            groups = {}
            for layout in sets:
                reading = sum(max(0, radius - (abs(r - tr) + abs(c - tc))) for tr, tc in layout)
                groups[reading] = groups.get(reading, 0) + 1
            # more distinct readings is better; then the smaller biggest group; then the tile nearest the middle
            centre = abs(r - obs["n"] // 2) + abs(c - obs["n"] // 2)
            key = (len(groups), -max(groups.values()), -centre)
            if best_key is None or key > best_key:
                best, best_key = move, key
        return best

    def _answer_step(self, obs, legal):
        want = set("%s%d" % (chr(ord("A") + c), r + 1) for r, c in self._target)
        have = set(obs["marks"])
        for tile in sorted(have - want):
            if "unmark:" + tile in legal:
                return "unmark:" + tile
        for tile in sorted(want - have):
            if "mark:" + tile in legal:
                return "mark:" + tile
        if "commit" in legal:
            return "commit"
        return None


class ModelPlayer:
    """Asks a model (through model.Calls) for one move. The answer is only a suggestion: the adapter checks it against
    the legal list, and a rejected pick is mentioned in the next prompt."""

    def __init__(self, calls, state):
        self._calls = calls
        self._state = state
        self._note = None

    def choose(self, game):
        real = self._calls.model.name != "fake"   # building the text view is only needed for a real model
        system, prompt = prompts.play_request(self._state, game.text_view(), self._note) if real else ("", "")
        text = self._calls.run(Request("play", system, prompt, {"game": game}, max_tokens=60))
        move = prompts.parse_move(text)
        self._note = None if move in game.legal_moves() else "Your last answer %r was not a legal move." % move[:40]
        return move
