"""Material Match -- the shelf: the order the cards come in, which ones the filters leave showing, and the bar beside each
figure. Looking is all this does; it never judges a pick."""

import math

import materials

SORTS = ("name",) + materials.PROP_IDS
NO_FILTER = {"family": "", "clear": False, "insulator": False, "prop": "", "op": "min", "limit": 0}
MAX_LIMIT = 10 ** 6


def clean_filter(raw):
    """A filter from the page or a save, field by field; anything odd falls back to off."""
    raw = raw if isinstance(raw, dict) else {}
    out = dict(NO_FILTER)
    if isinstance(raw.get("family"), str) and raw["family"] in materials.FAMILIES:
        out["family"] = raw["family"]
    out["clear"] = raw.get("clear") is True
    out["insulator"] = raw.get("insulator") is True
    limit = raw.get("limit")
    if isinstance(raw.get("prop"), str) and raw["prop"] in materials.PROPS and isinstance(limit, (int, float)) and not isinstance(limit, bool) and 0 <= limit <= MAX_LIMIT:
        out["prop"], out["limit"] = raw["prop"], limit
        out["op"] = "max" if raw.get("op") == "max" else "min"
    return out


def active(filt):
    return bool(filt["family"] or filt["clear"] or filt["insulator"] or filt["prop"])


def shows(mid, filt):
    m = materials.BY_ID[mid]
    if filt["family"] and m["family"] != filt["family"]:
        return False
    if filt["clear"] and not materials.flag(mid, "clear"):
        return False
    if filt["insulator"] and not materials.flag(mid, "insulator"):
        return False
    if filt["prop"]:
        pair = materials.value(mid, filt["prop"])
        if pair is None:
            return False
        return pair[0] >= filt["limit"] if filt["op"] == "min" else pair[1] <= filt["limit"]
    return True


def ordered(by, descending, filt):
    """The ids to show. Materials with no figure for the sort go last either way round."""
    shown = [m for m in materials.IDS if shows(m, filt)]
    if by == "name":
        return sorted(shown, key=materials.name, reverse=descending)
    listed = [m for m in shown if materials.value(m, by)]
    listed.sort(key=lambda m: (sum(materials.value(m, by)), materials.name(m)), reverse=descending)
    return listed + sorted((m for m in shown if not materials.value(m, by)), key=materials.name)


def _range(prop):
    values = [v for m in materials.IDS for v in (materials.value(m, prop) or ())]
    return min(values), max(values)


RANGES = {p: _range(p) for p in materials.PROP_IDS}


def fraction(mid, prop):
    """0.04 to 1 on a logarithmic scale (the figures span thousands of times), or 0 when nothing is listed."""
    pair = materials.value(mid, prop)
    if pair is None:
        return 0
    low, high = RANGES[prop]
    middle = (pair[0] + pair[1]) / 2.0
    return round(0.04 + 0.96 * (math.log(middle) - math.log(low)) / (math.log(high) - math.log(low)), 3)
