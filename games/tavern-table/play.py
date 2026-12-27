"""The table game, with no DOM. A state is a tuple of rows. Coaster rows are counts; skittle rows are tuples of 1 (standing) and 0 (knocked). A move is
(at, n): take `n` coasters from row `at`, or knock `n` side-by-side skittles starting at skittle `at` (counted across all rows). The keeper always plays
the same way: a winning move if there is one, otherwise the one that keeps the game going longest. Nothing here is random."""

from functools import lru_cache


def start_state(level):
    if level["kind"] == "pins":
        return tuple((1,) * n for n in level["rows"])
    return tuple(level["rows"])


def takes(level):
    return tuple(level["takes"]) if level.get("takes") else None


def legal(level, state):
    """Every move from this state, in a fixed order."""
    out = []
    if level["kind"] == "pins":
        offset = 0
        for row in state:
            for i, pin in enumerate(row):
                if pin:
                    out.append((offset + i, 1))
                    if i + 1 < len(row) and row[i + 1]:
                        out.append((offset + i, 2))
            offset += len(row)
        return out
    allowed = takes(level)
    for r, left in enumerate(state):
        out += [(r, n) for n in (allowed or range(1, left + 1)) if n <= left]
    return out


def apply(level, state, move):
    at, n = move
    if level["kind"] != "pins":
        return tuple(left - n if r == at else left for r, left in enumerate(state))
    rows, offset = [], 0
    for row in state:
        rows.append(tuple(0 if at <= offset + i < at + n else pin for i, pin in enumerate(row)))
        offset += len(row)
    return tuple(rows)


def over(state):
    return not any(any(row) if isinstance(row, tuple) else row for row in state)


class Solver:
    """Perfect play for one level."""

    def __init__(self, level):
        self.level = level
        self.sour = bool(level.get("sour"))
        self.wins = lru_cache(maxsize=None)(self._wins)
        self.turns = lru_cache(maxsize=None)(self._turns)
        self.reply = lru_cache(maxsize=None)(self._reply)

    def _wins(self, state):
        """Can the side about to move force a win?"""
        if over(state):
            return self.sour                     # the other side took the last one
        return any(not self.wins(apply(self.level, state, m)) for m in legal(self.level, state))

    def _turns(self, state):
        """For the side to move: the fewest of its own turns that win against the keeper, or None."""
        if not self.wins(state) or over(state):
            return None
        best = None
        for move in legal(self.level, state):
            after = apply(self.level, state, move)
            if self.wins(after):
                continue
            if over(after):
                return 1
            answered = apply(self.level, after, self.reply(after))
            more = 0 if over(answered) else self.turns(answered)
            if more is not None and (best is None or 1 + more < best):
                best = 1 + more
        return best

    def _reply(self, state):
        """The keeper's move from a state that is not over."""
        moves = legal(self.level, state)
        for move in moves:
            if not self.wins(apply(self.level, state, move)):
                return move
        best, longest = moves[0], -1
        for move in moves:
            after = apply(self.level, state, move)
            length = 0 if over(after) else (self.turns(after) or 0)
            if length > longest:
                best, longest = move, length
        return best

    def best_move(self, state):
        """A winning move that keeps the fewest turns, or None."""
        want = self.turns(state)
        if want is None:
            return None
        for move in legal(self.level, state):
            after = apply(self.level, state, move)
            if self.wins(after):
                continue
            if over(after):
                if want == 1:
                    return move
                continue
            answered = apply(self.level, after, self.reply(after))
            if (0 if over(answered) else self.turns(answered)) == want - 1:
                return move
        return None

    def winning_line(self):
        state, line = start_state(self.level), []
        while not over(state):
            move = self.best_move(state)
            line.append(move)
            state = apply(self.level, state, move)
            if not over(state):
                state = apply(self.level, state, self.reply(state))
        return line

    def replay(self, yours):
        """Play your moves with the keeper answering each. Returns (state, log, result) where log holds (who, move) and result is
        "yours" (your turn), "won" or "lost"; None if a move is not legal."""
        state, log, result = start_state(self.level), [], "yours"
        for move in yours:
            move = tuple(move)
            if result != "yours" or move not in legal(self.level, state):
                return None
            state = apply(self.level, state, move)
            log.append(("you", move))
            if over(state):
                result = "lost" if self.sour else "won"
                continue
            answer = self.reply(state)
            state = apply(self.level, state, answer)
            log.append(("keeper", answer))
            if over(state):
                result = "won" if self.sour else "lost"
        return state, log, result
