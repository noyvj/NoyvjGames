"""The pages the fact cards were read from: (title, publisher, address). All read on DATE_READ and reworded in cards.py."""

DATE_READ = "2026-12-25"
_WIKI = "https://en.wikipedia.org/wiki/"


def _wiki(title, page):
    return (title, "Wikipedia", _WIKI + page)


SOURCES = {
    "fao": ("Water use (AQUASTAT)", "Food and Agriculture Organization of the United Nations", "https://www.fao.org/aquastat/en/overview/methodology/water-use/"),
    "who": ("Drinking-water fact sheet", "World Health Organization", "https://www.who.int/news-room/fact-sheets/detail/drinking-water"),
    "scarcity": _wiki("Water scarcity", "Water_scarcity"),
    "nrw": _wiki("Non-revenue water", "Non-revenue_water"),
    "drip": _wiki("Drip irrigation", "Drip_irrigation"),
    "restriction": _wiki("Water restriction", "Water_restriction"),
    "boil": _wiki("Boil-water advisory", "Boil-water_advisory"),
    "turbidity": _wiki("Turbidity", "Turbidity"),
    "autoclave": _wiki("Autoclave", "Autoclave"),
    "drought": _wiki("Drought", "Drought"),
    "metering": _wiki("Water metering", "Water_metering"),
    "leaks": _wiki("Leak detection", "Leak_detection"),
    "deficit": _wiki("Deficit irrigation", "Deficit_irrigation"),
    "reservoir": _wiki("Reservoir", "Reservoir"),
    "well": _wiki("Well", "Well"),
    "chlorine": _wiki("Water chlorination", "Water_chlorination"),
}
