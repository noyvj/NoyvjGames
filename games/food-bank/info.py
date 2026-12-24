"""Food Bank -- the About page and the season facts.

The pantry, its households, volunteers, prices and weeks are invented. The facts below were read from the named pages on the date given and are
reworded here, never copied. When About is opened the page also tries to read Wikipedia summaries live (app-4-kit.js) and names the day it did; if
that fails these notes stand, with their own date."""

DATE_READ = "2026-12-24"
WIKI = "https://en.wikipedia.org/wiki/"
API = "https://en.wikipedia.org/api/rest_v1/page/summary/"


def _source(title, publisher, url):
    return {"title": title, "publisher": publisher, "url": url, "date_read": DATE_READ}


SOFI = _source("Global hunger levels ease for third consecutive year as regional disparities persist (21 July 2026)",
               "Food and Agriculture Organization of the United Nations",
               "https://www.fao.org/newsroom/detail/un-report--global-hunger-levels-ease-for-third-consecutive-year-as-regional-disparities-persist/en")
FRAC = _source("USDA Food Security Report Reveals 47.9 Million Americans Facing Hunger (31 December 2025)", "Food Research & Action Center",
               "https://frac.org/news/usdafoodsecurityreportdec2025")
OWID = _source("Hunger and Undernourishment", "Our World in Data", "https://ourworldindata.org/hunger-and-undernourishment")

# Two or three per season, in season order.
SEASON_FACTS = (
    ({"fact": "About 645 million people, 7.8 percent of the world's population, faced hunger in 2025.", "source": SOFI},
     {"fact": "That share was 8.1 percent in 2024, and 2025 was the third year in a row that it eased.", "source": SOFI}),
    ({"fact": "In 2024, 47.9 million people in the United States lived in households that were food insecure.", "source": FRAC},
     {"fact": "That was 13.7 percent of households, about 1 in 7, in the US Department of Agriculture's yearly survey.", "source": FRAC}),
    ({"fact": "14.1 million children in the United States lived in households that experienced food insecurity in 2024.", "source": FRAC},
     {"fact": "Among US households headed by a single mother the rate was 36.8 percent.", "source": FRAC}),
    ({"fact": "About 2.1 billion people, 25.8 percent of the world, were moderately or severely food insecure in 2025.", "source": SOFI},
     {"fact": "The average cost of a healthy diet rose to 4.28 international dollars a person a day in 2025.", "source": SOFI}),
    ({"fact": "Nearly one in ten people still do not get enough food to eat.", "source": OWID},
     {"fact": "The usual measure of undernourishment counts only calories, not how varied or nutritious a diet is.", "source": OWID}),
    ({"fact": "Africa is now home to about 309 million hungry people, compared with 292 million in Asia.", "source": SOFI},
     {"fact": "In 2024, US food insecurity was higher in cities (16.0 percent) and rural areas (15.9) than in suburbs (11.9).", "source": FRAC}),
)

FRAMING = ("Food Bank is a story: Larch Street Pantry, everyone in it, the prices and the weeks are invented, and running a real food bank is far "
           "more than packing boxes. The facts at the top of each season are real and name their source.")

LIVE_SOURCES = (
    {"title": "Food bank", "publisher": "Wikipedia", "url": WIKI + "Food_bank", "api": API + "Food_bank"},
    {"title": "Food security", "publisher": "Wikipedia", "url": WIKI + "Food_security", "api": API + "Food_security"},
)

HOW = (
    "Each household needs staples, protein, and fruit and veg for the week, and may wish for something more. Pick a household, then add food to "
    "their box.",
    "Donated food is free but has a last good day: it is used if your delivery is on a day it is still good. Everything else is bought from the "
    "corner shop.",
    "Money arrives on set days and what you do not spend carries over. You can never spend money that has not arrived.",
    "Every household can be reached only on some days, by the van or by collecting. The van takes a set number of boxes a day.",
    "Met: every need and wish. Mostly: every core need, a wish missing. Short: a core need missing. Covered means nobody is Short; a Full week means "
    "everybody is Met, and at par means it cost as little as it can.",
    "A season opens when four weeks of the one before are covered. Inside a season, any order.",
    "Easy opens two suggestion steps at once; Hard stops at the hint, with no answer. The weeks and rules are the same on all three.",
)

VIEWS = (
    {"who": "A volunteer", "say": "The hardest part is not the packing. It is making sure nothing goes off while the right person is out."},
    {"who": "A person who donates", "say": "I used to give whatever was at the back of my cupboard. Now I ask what is short."},
    {"who": "A mum collecting a box", "say": "I need things my kids will eat, not only things that are cheap. And I do not want to explain why I came."},
    {"who": "The corner shopkeeper", "say": "I sell it to the pantry at cost. I would rather it was eaten than marked down and binned."},
)

PLEDGE = (
    "Nothing is timed. A week waits as long as you like, and there is no streak, energy or daily anything.",
    "Nothing is lost. Every box can be changed, moved or cleared, every week can be started again, and a stamp once earned stays.",
    "No luck: the same choices always give the same week, and every week has been checked by a program to have a Full week plan within its money.",
    "Food a household cannot eat is never packed: the game stops you and says why, with no penalty.",
    "Suggestions are free and only come when you ask.",
    "No sound unless you switch it on in Settings, no ads inside the game, no purchases and no leaderboards. Marks are shapes and words.",
)

NOTE_MADE_UP = ("Larch Street Pantry is invented. The diet labels are real kinds of diet, kept very simple here: real kitchens read every label, and "
                "needs differ from person to person.")


def view():
    return {"framing": FRAMING, "date_read": DATE_READ, "how_heading": "How it works", "how": list(HOW), "facts_heading": "Real facts, by season",
            "facts": [[dict(f) for f in season] for season in SEASON_FACTS], "live": [dict(s) for s in LIVE_SOURCES], "made_up": NOTE_MADE_UP,
            "views_heading": "Four ways of seeing it (invented voices)", "views": [dict(v) for v in VIEWS],
            "pledge_heading": "What this game will never do", "pledge": list(PLEDGE)}
