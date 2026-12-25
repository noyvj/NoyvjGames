"""What runs after a build, retire or round and before the redraw: the newer features' bookkeeping in one place.
Part of the split of the old single-file game.py: see "File map" in games/grid/CLAUDE.md.
"""

from grid_campaign_ui import bank_campaign
from grid_challenge_ui import bank_challenge
from grid_ribbon import note_clean_share


HOOKS = []  # functions() added by later modules (work orders, badges, bests ...): they record, then render() shows


def on_after_action(function):
    HOOKS.append(function)
    return function


def after_action():
    """Call after a build, retire or round (and before render()): ribbon marks, banking a won challenge ..."""
    note_clean_share()
    bank_challenge()
    bank_campaign()
    for hook in HOOKS:
        hook()
