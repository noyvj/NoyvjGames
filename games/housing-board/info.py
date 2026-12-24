"""Housing Board -- the About page and the chapter facts.

The town, its homes, households and board members are invented. The facts below were read from the named pages on the date given and are reworded here,
never copied. One Eurostat figure is also read live (app-4-kit.js) and named with the day it was read; if that fails these notes stand."""

DATE_READ = "2026-12-24"
WIKI = "https://en.wikipedia.org/wiki/"
API = "https://en.wikipedia.org/api/rest_v1/page/summary/"
EUROSTAT_API = ("https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/%s?geo=EU27_2020&age=TOTAL&sex=T&rskpovth=TOTAL&unit=PC"
                "&lastTimePeriod=1")


def _source(title, publisher, url):
    return {"title": title, "publisher": publisher, "url": url, "date_read": DATE_READ}


ENGLAND = _source("Statutory homelessness in England: financial year 2024-25", "UK Government (MHCLG), released 27 November 2025",
                  "https://www.gov.uk/government/statistics/statutory-homelessness-in-england-financial-year-2024-25/"
                  "statutory-homelessness-in-england-financial-year-2024-25")
SURVEY = _source("English Housing Survey 2018-19: accessibility of English homes", "UK Government (MHCLG)",
                 "https://assets.publishing.service.gov.uk/media/5f044f27e90e075c53dfcf01/2018-19_EHS_Adaptations_and_Accessability_Fact_Sheet.pdf")
EUROSTAT_COST = _source("Housing cost overburden rate (table ilc_lvho07a)", "Eurostat",
                        "https://ec.europa.eu/eurostat/databrowser/view/ilc_lvho07a/default/table")
EUROSTAT_CROWD = _source("Overcrowding rate (table ilc_lvho05a)", "Eurostat",
                         "https://ec.europa.eu/eurostat/databrowser/view/ilc_lvho05a/default/table")
EUROSTAT_LIVING = _source("Living conditions in Europe: housing", "Eurostat, Statistics Explained",
                          "https://ec.europa.eu/eurostat/statistics-explained/index.php?title=Living_conditions_in_Europe_-_housing")
HUD = _source("HUD releases January 2024 point-in-time count (press release 24-327)", "US Department of Housing and Urban Development",
              "https://archives.hud.gov/news/2024/pr24-327.cfm")


def _live(table, template):
    return {"api": EUROSTAT_API % table, "template": template}


COST_LIVE = _live("ilc_lvho07a", "In {year}, {value}% of people in the EU lived in households spending 40% or more of disposable income on housing.")
CROWD_LIVE = _live("ilc_lvho05a", "In {year}, {value}% of people in the EU lived in overcrowded households.")

# Two or three per chapter, in chapter order.
CHAPTER_FACTS = (
    ({"fact": "On 31 March 2025, 130,890 households in England were living in temporary accommodation, 11.5% more than a year before.",
      "source": ENGLAND},
     {"fact": "82,990 of those households had children.", "source": ENGLAND}),
    ({"fact": "English councils made first assessments for 360,050 households asking for help with homelessness in 2024-25.", "source": ENGLAND},
     {"fact": "182,540 households were found to be homeless and owed help to find a home, and 147,870 were found to be at risk and owed help to "
              "keep one.", "source": ENGLAND}),
    ({"fact": "In 2018 only 9% of homes in England had all four features that let most people, including wheelchair users, visit: a level way in, a "
              "flush doorstep, wide doorways and a toilet on the entrance floor.", "source": SURVEY},
     {"fact": "In the same year, 19% of homes had step-free access from the gate or pavement to the front door.", "source": SURVEY}),
    ({"fact": "In 2025, 7.6% of people in the EU lived in households spending 40% or more of disposable income on housing.",
      "source": EUROSTAT_COST, "live": COST_LIVE},
     {"fact": "In 2024, 9.2% of people in the EU lived in households that could not afford to keep their home warm enough.",
      "source": EUROSTAT_LIVING}),
    ({"fact": "On one night in January 2024, more than 770,000 people in the United States were counted as homeless, 18% more than in 2023.",
      "source": HUD},
     {"fact": "In the same count, homelessness among veterans fell from 35,574 to 32,882.", "source": HUD},
     {"fact": "In 2025, 16.8% of people in the EU lived in overcrowded households.", "source": EUROSTAT_CROWD, "live": CROWD_LIVE}),
)

FRAMING = ("Housing Board is a story: Linden Reach, its homes, households and board members are all invented, and no real allocation is this simple. "
           "Real people wait on real lists; the facts at the top of each chapter are about them and name their source.")

LIVE_SOURCES = (
    {"title": "Public housing", "publisher": "Wikipedia", "url": WIKI + "Public_housing", "api": API + "Public_housing"},
    {"title": "Accessibility", "publisher": "Wikipedia", "url": WIKI + "Accessibility", "api": API + "Accessibility"},
)

HOW = (
    "Choose a household, then a home (or drag one onto the other). Each household gets at most one home, and you can take anyone out again.",
    "Five members of the board judge the plan and say why, in words. Open a voice's rule to read exactly what it counts.",
    "Settlement: no voice is Concerned. Good Fit: at least three are Pleased. Common Ground: all five are Pleased.",
    "A chapter opens when four of the six rounds before it are settled. Inside a chapter, any order.",
    "Easy opens two suggestion steps at once; Hard stops at the hint, with no answer. The rounds and rules are the same on all three.",
)

VOICES = (
    "The five voices stand for things people really argue about when homes are shared out: need, access, cost, fair waiting and belonging.",
    "Each rule protects something. The game does not say which one matters most; that is for you to weigh.",
)

PLEDGE = (
    "Nothing is timed. A round waits as long as you like, and there is no streak, energy or daily anything.",
    "Nothing is lost. Anyone can be taken out again, any round can be emptied, and a stamp or note once earned stays.",
    "No luck: the board judges the same plan the same way every time, and every round has been tried every way by a program to have an accepted plan.",
    "Nobody is told to be grateful or blamed. Households are written with dignity and no one here is a villain.",
    "No sound unless you switch it on in Settings, no ads inside the game, no purchases and no leaderboards.",
)

NOTE_MADE_UP = "The town and everyone in it are invented. Only the dated facts are real."


def view():
    return {"framing": FRAMING, "date_read": DATE_READ, "how_heading": "How it works", "how": list(HOW), "voices_heading": "The five voices",
            "voices": list(VOICES), "facts_heading": "Real facts, by chapter", "facts": [[dict(f) for f in chapter] for chapter in CHAPTER_FACTS],
            "live": [dict(s) for s in LIVE_SOURCES], "made_up": NOTE_MADE_UP, "pledge_heading": "What this game will never do",
            "pledge": list(PLEDGE)}
