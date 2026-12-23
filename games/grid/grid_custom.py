"""Custom scenario builder (C-9): choose your own start (funds, demand, how fast demand grows, which plants are already
standing, weather variability), save it by name in this browser and share it as a short code anyone can paste.
Part of the split of the old single-file game.py: see "File map" in games/grid/CLAUDE.md.

A custom start only changes where a run BEGINS: the rules, the costs and the scoring are the normal ones (the grade compares
emissions with the real-world benchmark, not with the start), so no start is easier to "win" than it looks. It can only be
applied before the first build, like the scenario button, and it is saved with the run (`custom_scenario`, only when one is
in use). The share code (FY-25) is the site's shared run code (shared/run_code.py): RUN-GRID-...-CCC with mode "scen" and the eight
settings packed into one whole number. The first codes looked like GRIDSC1.500.100.10.0.2.0.0.0.AB (the settings written out,
then a 2-letter check); those still load. A code is data to read: every number is range-checked and nothing in it is ever run.
No page code here (see grid_custom_ui.py).
"""

import re

import run_code

from grid_state_features import feature_field

CUSTOM_FIELDS = ("funds", "demand", "growth", "weather", "coal", "gas", "solar", "wind")
CUSTOM_LIMITS = {
    "funds": (100, 1000, 50), "demand": (60, 300, 10), "growth": (5, 20, 1), "weather": (0, 1, 1),
    "coal": (0, 8, 1), "gas": (0, 8, 1), "solar": (0, 8, 1), "wind": (0, 8, 1),
}
CUSTOM_DEFAULT = {"funds": 500, "demand": 100, "growth": 10, "weather": 0, "coal": 0, "gas": 0, "solar": 0, "wind": 0}
CUSTOM_PLANT_AGE = 2.0
CUSTOM_LIBRARY_MAX = 8
CUSTOM_NAME_MAX = 24
SCENARIO_MODE = "scen"
_CODE = re.compile(r"^GRIDSC1\.(\d{1,4})\.(\d{1,3})\.(\d{1,2})\.([01])\.(\d)\.(\d)\.(\d)\.(\d)\.([A-Z]{2})$")


def clean_custom_spec(raw):
    """A checked spec dict with exactly the CUSTOM_FIELDS, or None when raw is not a full valid spec."""
    if not isinstance(raw, dict):
        return None
    out = {}
    for key in CUSTOM_FIELDS:
        value = raw.get(key)
        low, high, step = CUSTOM_LIMITS[key]
        if isinstance(value, bool) or not isinstance(value, int) or not low <= value <= high or (value - low) % step:
            return None
        out[key] = value
    return out


def _check_letters(numbers):
    total = sum((i + 1) * n for i, n in enumerate(numbers))
    return chr(65 + total % 26) + chr(65 + (total // 26) % 26)


def custom_code(spec):
    """The shareable code for a valid spec."""
    numbers = [spec[key] for key in CUSTOM_FIELDS]
    return "GRIDSC1." + ".".join(str(n) for n in numbers) + "." + _check_letters(numbers)


def parse_custom_code(text):
    """(spec, "") for a good code, else (None, a plain reason). Spaces around it and lower case are forgiven."""
    if not isinstance(text, str) or not text.strip():
        return None, "Paste a scenario code first."
    if len(text) > 80:
        return None, "That is too long to be a scenario code."
    match = _CODE.match(text.strip().upper())
    if not match:
        return None, "That does not look like a Grid scenario code (GRIDSC1.500.100.10.0.2.0.0.0.AB)."
    numbers = [int(g) for g in match.groups()[:-1]]
    if _check_letters(numbers) != match.group(len(CUSTOM_FIELDS) + 1):
        return None, "That code has a typing mistake: its check letters do not match."
    spec = clean_custom_spec(dict(zip(CUSTOM_FIELDS, numbers)))
    if spec is None:
        return None, "That code has a number outside the allowed range."
    return spec, ""


def _choices(key):
    low, high, step = CUSTOM_LIMITS[key]
    return (high - low) // step + 1


def pack_custom(spec):
    """A valid spec as one whole number (mixed radix over CUSTOM_FIELDS, far below the run code's limit)."""
    number = 0
    for key in CUSTOM_FIELDS:
        low, _high, step = CUSTOM_LIMITS[key]
        number = number * _choices(key) + (spec[key] - low) // step
    return number


def unpack_custom(number):
    """The spec a packed number stands for, or None when the number is out of range."""
    spec = {}
    for key in reversed(CUSTOM_FIELDS):
        low, _high, step = CUSTOM_LIMITS[key]
        number, index = divmod(number, _choices(key))
        spec[key] = low + index * step
    return clean_custom_spec(spec) if number == 0 else None


def custom_share_code(spec):
    """FY-25: the code a player shares, in the site's shared run-code format."""
    return run_code.encode({"game": "grid", "mode": SCENARIO_MODE, "score": pack_custom(spec)})


def read_share_code(text):
    """(spec, "") for a good scenario code of either kind, else (None, a plain reason)."""
    if not isinstance(text, str) or not text.strip() or not text.strip().upper().startswith(run_code.HEADER):
        return parse_custom_code(text)
    result = run_code.decode(text, game="grid")
    if not result["ok"]:
        return None, result["message"]
    if result["mode"] != SCENARIO_MODE or result["score"] is None:
        return None, "That run code is not a Grid scenario."
    spec = unpack_custom(result["score"])
    if spec is None:
        return None, "That code has a number outside the allowed range."
    return spec, ""


def _clean_in_use(raw):
    return clean_custom_spec(raw)


feature_field("custom_scenario", lambda: None, _clean_in_use)


class GridStateCustom:
    """Custom scenario methods for GridState (mixed in by grid_state.py)."""

    def apply_custom_scenario(self, spec):
        """Begin this run from a custom start. Only before the first build and outside a campaign level."""
        spec = clean_custom_spec(spec)
        if spec is None or not self.unstarted() or self.campaign_level:
            return False
        self.apply_scenario("standard")
        self.funds = spec["funds"]
        self.demand = spec["demand"]
        self.base_demand_growth = spec["growth"]
        self.weather_variability_enabled = bool(spec["weather"])
        for plant_type in ("coal", "gas", "solar", "wind"):
            self.plant_counts[plant_type] = spec[plant_type]
            if spec[plant_type]:
                self.plant_age[plant_type] = CUSTOM_PLANT_AGE
        self.custom_scenario = spec
        return True

    def clear_custom_scenario(self):
        """Back to the standard start (before the first build only)."""
        if not self.unstarted():
            return False
        self.custom_scenario = None
        self.__dict__.pop("base_demand_growth", None)  # the class value (the normal growth) shows again
        self.weather_variability_enabled = False
        return self.apply_scenario("standard")

    def sync_custom_growth(self):
        """After a load: a run begun from a custom start grows demand at its own rate."""
        if self.custom_scenario:
            self.base_demand_growth = self.custom_scenario["growth"]
        else:
            self.__dict__.pop("base_demand_growth", None)
