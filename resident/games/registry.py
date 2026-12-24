"""Which games (and modes) the resident has a door into. A game with no entry here cannot be played, whatever anyone
approves or wishes: adding one is writing its adapter and listing it. The catalogue and the wishes read this."""

from resident.games.signal_adapter import MODES, SignalGame

ADAPTERS = {
    "signal": {"modes": list(MODES), "factory": SignalGame},
}


def has_game(slug):
    return slug in ADAPTERS


def has_mode(slug, mode):
    return mode in ADAPTERS.get(slug, {}).get("modes", ())
