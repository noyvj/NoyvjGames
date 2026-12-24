"""Housing Board -- achievements (the hub-wide framework: `achievements.json` plus `achievements_earned` in the save).

All 14 are computed from facts the game already keeps (each round's accepted plans and two counts), never stored on their own. None is timed, hidden,
lucky or losable, and every one can be earned on every difficulty."""

import people
import rounds
import rules
from voices import VOICE_IDS

BOOK = len(people.IDS) + len(VOICE_IDS)

# (id, label, description, fact, need)
ACHIEVEMENTS = (
    ("first_home", "First Home", "Place a household in a home.", "placed", 1),
    ("settlement", "Settlement", "Find a plan that leaves no voice Concerned.", "settled", 1),
    ("ten_rounds", "Ten Rounds", "Settle 10 rounds.", "settled", 10),
    ("twenty_rounds", "Twenty Rounds", "Settle 20 rounds.", "settled", 20),
    ("all_thirty", "All Thirty", "Settle all 30 rounds.", "settled", rounds.TOTAL),
    ("good_fit", "Good Fit", "Earn Good Fit in 10 rounds.", "good", 10),
    ("common_ground", "Common Ground", "Earn Common Ground in 10 rounds.", "common", 10),
    ("small_street", "Small Street Done", "Settle every round of The Small Street.", "ch1", len(rounds.CHAPTERS[0]["rounds"])),
    ("access_done", "Access First Done", "Settle every round of Access First.", "ch3", len(rounds.CHAPTERS[2]["rounds"])),
    ("money_done", "Money Is Tight Done", "Settle every round of Money Is Tight.", "ch4", len(rounds.CHAPTERS[3]["rounds"])),
    ("whole_estate", "The Whole Estate", "Settle every round of The Whole Estate.", "ch5", len(rounds.CHAPTERS[4]["rounds"])),
    ("neighbours", "Neighbours Met", "House 12 different households in accepted plans.", "met", 12),
    ("case_book", "Whole Case Book", "Meet all 24 households and have each of the 5 board members Pleased once.", "book", BOOK),
    ("fair_hearing", "Fair Hearing", "Hear all five voices' rules on a round before you place anyone.", "heard", 1),
)
IDS = tuple(a[0] for a in ACHIEVEMENTS)
TOTAL_ACHIEVEMENTS = len(ACHIEVEMENTS)


def facts(stamps, met, board, tally, fair):
    """`stamps`: round id -> best stamp; `met`: households housed; `board`: voice id -> rounds Pleased."""
    done = [i for i, s in stamps.items() if s >= rules.SETTLED]
    out = {"placed": int(tally > 0), "settled": len(done), "good": sum(1 for s in stamps.values() if s >= rules.GOOD_FIT),
           "common": sum(1 for s in stamps.values() if s >= rules.COMMON), "met": len(met), "heard": int(bool(fair)),
           "book": len(met) + sum(1 for v in board.values() if v)}
    for i, chapter in enumerate(rounds.CHAPTERS):
        out["ch%d" % (i + 1)] = rounds.settled_in(i, done)
    return out


def earned(fact_values):
    return [i for i, _l, _d, fact, need in ACHIEVEMENTS if fact_values.get(fact, 0) >= need]


def view(fact_values):
    out = []
    for i, label, description, fact, need in ACHIEVEMENTS:
        have = min(fact_values.get(fact, 0), need)
        out.append({"id": i, "label": label, "description": description, "earned": have >= need, "have": have, "need": need})
    return out


def summary(fact_values):
    n = len(earned(fact_values))
    return {"earned": n, "total": TOTAL_ACHIEVEMENTS, "text": "%d of %d achievements earned" % (n, TOTAL_ACHIEVEMENTS)}
