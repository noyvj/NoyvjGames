"""Custom scenario builder (C-9): choose your own start (funds, demand, how fast demand grows, which plants are already
standing, weather variability), save it by name in this browser and share it as a short code anyone can paste.
Part of the split of the old single-file game.py: see "File map" in games/grid/CLAUDE.md.

A custom start only changes where a run BEGINS: the rules, the costs and the scoring are the normal ones (the grade compares
emissions with the real-world benchmark, not with the start), so no start is easier to "win" than it looks. It can only be
applied before the first build, like the scenario button, and it is saved with the run (`custom_scenario`, only when one is
in use). The code looks like GRIDSC1.500.100.10.0.2.0.0.0.AB: the nine numbers are funds, demand, growth, weather (0 or 1)
and the standing coal, gas, solar and wind plants, then a 2-letter check that catches typing mistakes. A code is data to read:
every number is range-checked and nothing in it is ever run.
No page code here (see grid_custom_ui.py).
"""

import re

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
