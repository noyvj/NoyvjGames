"""Water Works -- the About page and the chapter facts.

The valleys, their people and every number on the map are invented. The facts below were read from the named pages on the date given and are reworded here,
never copied. When About is opened the page also tries to read Wikipedia summaries live (app-4-kit.js) and names the day it did; if that fails these notes
stand, with their own date."""

DATE_READ = "2026-12-24"
WIKI = "https://en.wikipedia.org/wiki/"
API = "https://en.wikipedia.org/api/rest_v1/page/summary/"


def _source(title, publisher, url):
    return {"title": title, "publisher": publisher, "url": url, "date_read": DATE_READ}


JMP = _source("1 in 4 people globally still lack access to safe drinking water (26 August 2025)", "WHO and UNICEF Joint Monitoring Programme",
              "https://www.who.int/news/item/26-08-2025-1-in-4-people-globally-still-lack-access-to-safe-drinking-water---who--unicef")
WASH = _source("WHO/UNICEF JMP front page, figures for schools in 2025", "washdata.org", "https://washdata.org/")
FAO = _source("AQUASTAT: water use", "Food and Agriculture Organization of the United Nations",
              "https://www.fao.org/aquastat/en/overview/methodology/water-use/index.html")
GROUND = _source("Groundwater: What is Groundwater?", "USGS Water Science School",
                 "https://www.usgs.gov/special-topics/water-science-school/science/groundwater-what-groundwater")
EARTH = _source("How Much Water is There on Earth?", "USGS Water Science School",
                "https://www.usgs.gov/special-topics/water-science-school/science/how-much-water-there-earth")

# Two or three per chapter, in chapter order.
CHAPTER_FACTS = (
    ({"fact": "In 2024 about 2.1 billion people, roughly 1 in 4, did not have safely managed drinking water.", "source": JMP},
     {"fact": "About 106 million of them drank untreated water straight from rivers, ponds and other surface sources.", "source": JMP},
     {"fact": "In 2025, 429 million school-age children had no basic drinking water service at their school.", "source": WASH}),
    ({"fact": "Of all the water taken from rivers, lakes and the ground worldwide, about 69 percent goes to farming.", "source": FAO},
     {"fact": "Towns and homes take about 12 percent of it, and industry about 19 percent.", "source": FAO}),
    ({"fact": "There is about a hundred times more fresh water in the ground than in all the world's rivers and freshwater lakes.", "source": GROUND},
     {"fact": "Water moving through the ground helps keep rivers full, and it is also what wells draw on.", "source": GROUND}),
    ({"fact": "The split differs a great deal by region: farming takes about 91 percent of withdrawals in South Asia, while industry takes about "
              "73 percent in Western Europe.", "source": FAO},
     {"fact": "A significant amount of the water flowing in rivers has seeped back into them from the ground.", "source": GROUND}),
    ({"fact": "Over 96 percent of the water on Earth is salt water in the oceans.", "source": EARTH},
     {"fact": "More than 68 percent of the planet's fresh water is locked up in ice and glaciers.", "source": EARTH},
     {"fact": "Where surface water is scarce, as in deserts, people depend on ground water.", "source": GROUND}),
)

FRAMING = ("Water Works is a story: the valleys, the people and every number on the map are invented, and no real plan would be this simple. The facts "
           "at the top of each chapter are real and name their source.")

LIVE_SOURCES = (
    {"title": "Water resources", "publisher": "Wikipedia", "url": WIKI + "Water_resources", "api": API + "Water_resources"},
    {"title": "Wetland", "publisher": "Wikipedia", "url": WIKI + "Wetland", "api": API + "Wetland"},
)

HOW = (
    "Water runs from the spring down the river. Buy a channel and set its share: it takes that part of the water at its start, up to what it holds. "
    "What no channel takes flows on.",
    "A filter works cleans the river water for the town. A well adds steady water but draws some away from the marsh. A reservoir holds water back in a "
    "normal year and releases it in a dry one.",
    "Every voice judges the plan in a normal year and in a dry year, and says why. Tap a voice's rule to read exactly what it counts.",
    "Settled: nobody is Troubled. Common ground: everyone at least Wary in both years. Fair share: everyone Content in a normal year and nobody "
    "Troubled in a dry one.",
    "A chapter opens when five valleys of the one before are settled. Inside a chapter, any order.",
    "Easy opens two suggestion steps at once; Hard stops at the hint, with no answer. The valleys and rules are the same on all three.",
)

PLEDGE = (
    "Nothing is timed. A valley waits as long as you like, and there is no streak, energy or daily anything.",
    "Nothing is lost. Every purchase can be undone or removed with its money back, and a stamp once earned stays.",
    "No luck: the water flows the same way every time, and every valley has been tried plan by plan by a program to have a Fair share plan.",
    "Suggestions are free and only come when you ask.",
    "No sound unless you switch it on in Settings, no ads inside the game, no purchases and no leaderboards. Every verdict is also written in words.",
)

NOTE_MADE_UP = "The valleys are invented. The numbers on the map are made up to make a fair puzzle; only the chapter facts are real."


def view():
    return {"framing": FRAMING, "date_read": DATE_READ, "how_heading": "How it works", "how": list(HOW), "facts_heading": "Real facts, by chapter",
            "facts": [[dict(f) for f in chapter] for chapter in CHAPTER_FACTS], "live": [dict(s) for s in LIVE_SOURCES],
            "made_up": NOTE_MADE_UP, "pledge_heading": "What this game will never do", "pledge": list(PLEDGE)}
