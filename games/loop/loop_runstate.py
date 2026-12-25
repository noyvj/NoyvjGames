"""The live state of the running game: the module variables that get REPLACED (rebound) while it runs.

THE RULE: a variable that some function reassigns (`chain = ChainState()`, `info_page_open = not info_page_open`)
lives only here, and every other module reads and writes it as `runstate.<name>` (each module starts with
`import loop_runstate as runstate`). Never `from loop_runstate import chain`: that copies the name once and goes
stale the moment the chain is replaced. Lists, dicts and sets that are only changed in place (past_chains,
career_counts, plan, narrator_history, ...) can stay in the module that owns them.

LIVE_NAMES at the bottom lists every such variable. game.py forwards `game.<name>` reads and writes to this module
for exactly those names (tests use game.chain, game.buy_multiple = 5 and so on). Add a new rebound variable here AND
to LIVE_NAMES.
"""

from contextlib import contextmanager

from loop_model import ChainState
from loop_rules import ALL_GOODS, DEFAULT_GOODS_CATEGORY, GOODS_CATEGORIES

chain = ChainState()  # the chain in play: Start New Chain and load_state() replace it
parked_chain = None  # GH-6: the player's own chain while a puzzle is being played (else None)
# QI-56: watch mode (loop_watch.py) plays a copy; the player's own chain waits in parked_chain.
watch_active = False
watch_previous = None  # (chain, parked_chain, narrator history) from before watching
watch_started_cycle = 1


@contextmanager
def real_chain():
    """Inside this block `chain` is the player's own chain, not a puzzle's: saves and achievements read it here."""
    global chain
    if parked_chain is None:
        yield
        return
    playing, chain = chain, parked_chain
    try:
        yield
    finally:
        chain = playing

# Module-level state that deliberately survives a "Start New Chain" reset
# (H7) -- these two counters exist specifically to measure something
# *across* resets/chains, so resetting `chain` must never touch them.
# Both ride get_state()/load_state() as top-level (not chain-scoped) keys.
chains_completed_count = 0
goods_categories_tried = {DEFAULT_GOODS_CATEGORY}
# H28: one-time Regional Partner hint; survives reset like the counters
# above (a player who has seen the explanation does not need it again).
regional_hint_seen = False
# H20: per-session random offset for which vignette variant a bucket
# starts on. 0 (deterministic) outside a real browser -- setup() sets it.
vignette_session_offset = 0

# Z-3d1: the ghost of your best chain (loop_best_ghost.py): the record kept on this device, and the one raced this session.
best_ghost = None
best_ghost_baseline = None

juggle = None  # GH-27: the two-chain mode's state (loop_juggle.py sets it; "Start over" and a load replace it)

ghost = None  # GH-28 / H-7: a loaded friend's run (see load_ghost), session and browser only, never in a save

ledger_sort = "newest"

info_page_open = False

achievements_open = False

# Unlock toast (site-wide "roll achievements out everywhere" requirement,
# on top of the base per-game rollout). A snapshot of which ids were
# already earned as of the last seed point, so a fresh load or a loaded
# save doesn't flood the player with toasts for achievements it already
# satisfies.
_achievements_seen_ids = set()

changelog_open = False

# H-14: the x1 / x5 / x10 chips (a browser-session choice, not saved).
buy_multiple = 1

planner_horizon = 3  # how many cycles ahead the preview looks (3, 4 or 5)
planner_slot = 0  # which cycle the "add" buttons put a purchase into

planner_message = ""

active_slot = 0  # H-5: which of the three chain slots the chain in play belongs to (the table is in loop_slots.py)

# Every variable above that gets reassigned. game.py forwards game.<name> to these.
LIVE_NAMES = (
    "chain",
    "parked_chain",
    "watch_active",
    "watch_previous",
    "watch_started_cycle",
    "chains_completed_count",
    "goods_categories_tried",
    "regional_hint_seen",
    "vignette_session_offset",
    "ghost",
    "juggle",
    "best_ghost",
    "best_ghost_baseline",
    "ledger_sort",
    "info_page_open",
    "achievements_open",
    "_achievements_seen_ids",
    "changelog_open",
    "buy_multiple",
    "planner_horizon",
    "planner_slot",
    "planner_message",
    "active_slot",
)


def current_goods_label():
    spec = ALL_GOODS.get(chain.goods_category, GOODS_CATEGORIES[DEFAULT_GOODS_CATEGORY])
    return spec["label"]


def current_vignette_item():
    spec = ALL_GOODS.get(chain.goods_category, GOODS_CATEGORIES[DEFAULT_GOODS_CATEGORY])
    return spec["vignette_item"]
