"""Harbour works panels (R4-TI): the quota dial and its neighbours. Each registers a panel; the rules are in
tide_model_coast.py."""

from tide_keep import button, hget, note, section
from tide_model_coast import QUOTA_LEVELS, STOCK_FULL_CATCH


def meter(value, label):
    """A bar plus its number in words, so it never rests on colour or size alone."""
    return (f'<div class="hb-meter" role="img" aria-label="{label}"><span style="width:{max(0.0, min(100.0, value)):.0f}%"></span></div>'
            + note(label))


def locked(state):
    return note("Harbour works are off in Harbor Trials and the Daily Tide.") if not state.extras_ok() else ""


# ---- R4-TI-1 fishing quota -------------------------------------------------
def quota_body(state):
    if locked(state):
        return locked(state)
    level = hget(state, "quota")
    stock = hget(state, "stock")
    buttons = "".join(
        button("quota", "set", f"{n} {name}", arg=n, pressed=n == level) for n, (name, _s, _c) in QUOTA_LEVELS.items()
    )
    name, share, change = QUOTA_LEVELS[level]
    trend = "holds steady" if change == 0 else (f"recovers by {change}" if change > 0 else f"falls by {-change}")
    thin = "" if stock >= STOCK_FULL_CATCH else note(f"Stock is below {STOCK_FULL_CATCH:.0f}: catches are cut to {state.stock_factor() * 100:.0f}%.", "reef-warning")
    return (f'<div class="hb-row" role="group" aria-label="Fishing quota">{buttons}</div>'
            + note(f"{name}: fishing income x{share:g}; the stock {trend} each season. Acidity harms the fish separately.")
            + meter(stock, f"Fish stock {stock:.0f} of 100") + thin)


def quota_act(state, name, arg):
    if name != "set" or not arg.isdigit() or not state.set_quota(int(arg)):
        return "The quota cannot be changed now."
    return f"Quota set to {QUOTA_LEVELS[int(arg)][0]}."


section("quota", "works", "Fishing quota", "How much the boats take each season, against the fish stock. Balanced is the standard game.", quota_body, quota_act)
