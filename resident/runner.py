"""Plays one whole game with a player under the caps and keeps a readable transcript.

    /usr/bin/python3 -m resident.runner --mode daily_easy --date 2026-12-23 --seed 1

prints the transcript of a whole game with the fake player. Nothing is saved and nothing leaves the machine.
"""

import argparse
import sys

from resident.caps import MAX_MOVES_PER_GAME, CallBudget
from resident.games.signal_adapter import MODES, SignalGame
from resident.players import FakePlayer


class Transcript:
    def __init__(self):
        self.lines = []

    def add(self, text=""):
        self.lines.extend(text.split("\n"))

    def render(self):
        return "\n".join(self.lines) + "\n"


def _status_line(game):
    o = game.observation()
    return "pings left %d, markers %d of %d" % (o["pings_left"], len(o["marks"]), o["k"])


def play_game(game, player, max_moves=MAX_MOVES_PER_GAME, budget=None, transcript=None):
    """Play ``game`` to its end with ``player``. Every pick the player makes (legal or not) is one move and one model
    call. At ``max_moves`` picks, or when the call ``budget`` is spent, the puzzle is ended as lost and the reason is
    recorded. Returns (transcript, info) where info = {"moves", "calls", "capped"}."""
    if transcript is None:
        transcript = Transcript()
    budget = budget if budget is not None else CallBudget(max_moves + 1)
    transcript.add(game.text_view())
    transcript.add()
    moves = 0
    calls = 0
    capped = None
    while not game.is_finished():
        if moves >= max_moves:
            capped = "move cap (%d moves)" % max_moves
            break
        if not budget.spend():
            capped = "model-call cap (%d calls)" % budget.max_calls
            break
        move = player.choose(game)
        calls += 1
        moves += 1
        result = game.apply(move)
        if result.applied:
            transcript.add("move %d: %s" % (moves, result.move))
            transcript.add("    %s (%s)" % (result.message, _status_line(game)))
        else:
            transcript.add("move %d: %s  REJECTED: %s" % (moves, move, result.error))
    if capped:
        game.end_game(capped)
        transcript.add("The game was ended as lost: %s." % capped)
    transcript.add()
    transcript.add(game.text_view())
    out = game.outcome()
    transcript.add("RESULT: %s, %d pings used (par %d, budget %d), %d moves, %d model calls%s." % (
        "won" if out["won"] else "lost", out["pings_used"], out["par"], out["budget"], moves, calls,
        ", " + capped if capped else ""))
    return transcript, {"moves": moves, "calls": calls, "capped": capped}


def main(argv=None):
    parser = argparse.ArgumentParser(description="Play one whole Signal game with the fake player and print the transcript.")
    parser.add_argument("--mode", default="daily_easy", choices=MODES)
    parser.add_argument("--date", default="2026-12-23", help="fixed UTC date YYYY-MM-DD (the puzzle of that day)")
    parser.add_argument("--code", default=None, help="practice code (practice mode)")
    parser.add_argument("--preset", default="easy", choices=("easy", "hard", "wide", "bigsky"))
    parser.add_argument("--seed", type=int, default=1)
    parser.add_argument("--sloppiness", type=float, default=0.15)
    args = parser.parse_args(argv)
    game = SignalGame(args.mode, date=args.date, code=args.code, seed=args.seed, preset=args.preset)
    transcript, _ = play_game(game, FakePlayer(seed=args.seed, sloppiness=args.sloppiness))
    sys.stdout.write(transcript.render())
    return 0


if __name__ == "__main__":
    sys.exit(main())
