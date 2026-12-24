"""The About page: what the game is, what it will never do, and the real ideas behind Pip.

Pip, the lab and every case are invented, and so is all the data. The methods are real but very small. The facts below were read from the
named pages on the date given and are reworded here, never copied. About also reads one Wikipedia summary live when it is opened (app.js
asks Wikipedia's summary service) and names the day it was read; if that fails the notes stand with their own read date.
"""

DATE_READ = "2026-12-24"
LIVE_SOURCE = {"title": "Clever Hans", "publisher": "Wikipedia", "url": "https://en.wikipedia.org/wiki/Clever_Hans",
               "api": "https://en.wikipedia.org/api/rest_v1/page/summary/Clever_Hans"}

FRAMING = ("AI Mistakes is set in the invented Tallow Street Lab with Pip, a very small machine in a desk lamp. Every case and every example "
           "is made up. The ways Pip thinks are real but tiny: copying the closest example, one rule, counting and matching words. Larger "
           "systems use other methods too, and this game does not claim to show how any real product works.")

PLEDGE = (
    "Nothing is timed. There is no clock, no energy and no streak: a case takes as long as you like.",
    "Nothing is lost. A wrong pick only means look again, the best mark is kept, and every case can be checked again.",
    "No luck. Pip's answer is worked out from the examples you can see, the same every time. A program proves every case: each mistake "
    "has one change that shows its cause, and only one kind of mistake fits.",
    "No sound unless you switch it on in the site settings, no pictures from anywhere else, no purchases, no leaderboards and no ads inside a case.",
)

HOW = (
    "Each case shows the examples Pip learned from, a new thing, and Pip's answer with how sure it says it is. Open \u2018Show Pip's "
    "working\u2019 to see exactly how it got there.",
    "Say Fine or Mistake. Mistake means the answer is wrong, or Pip got there for a bad reason. For a mistake, pick the kind.",
    "The Fix step lets you remove, relabel or add one example and watch Pip answer again. It is free and never changes your mark.",
    "Clean: verdict and kind right first time. Steady: verdict right first time. Rough: found on a second look. Every mark counts as "
    "checked, and checking a case again can only raise it.",
    "Six chapters of six cases, all open from the start. Each kind of mistake you spot opens its three pages in the Field Guide.",
    "Stuck? The suggestion button gives a nudge, then a hint that marks examples, then (after a question) the answer, one press at a time.",
)

FACTS = (
    {"id": "nearest", "heading": "Copying the closest example",
     "fact": "In the nearest-neighbour method, a new item is given the answer of the examples most like it. With a single neighbour, it simply "
             "takes that one example's answer. More neighbours reduce the effect of noise.",
     "tie_in": "Pip's 'closest examples' and 'copy the closest one' cases are this method with a very small pile.",
     "source": {"title": "k-nearest neighbors algorithm", "publisher": "Wikipedia",
                "url": "https://en.wikipedia.org/wiki/K-nearest_neighbors_algorithm"}},
    {"id": "count", "heading": "Counting",
     "fact": "A naive Bayes classifier counts how often each detail goes with each answer and treats the details as independent of one "
             "another, which is often untrue. Its stated certainty can be far too high.",
     "tie_in": "Pip's counting cases do this, with a small addition so that an unseen detail does not count as impossible.",
     "source": {"title": "Naive Bayes classifier", "publisher": "Wikipedia", "url": "https://en.wikipedia.org/wiki/Naive_Bayes_classifier"}},
    {"id": "words", "heading": "Bags of words",
     "fact": "A bag-of-words model keeps which words appear and how often, and throws away their order.",
     "tie_in": "Pip's word counting goes further and skips little words, which is why 'not' can slip past it.",
     "source": {"title": "Bag-of-words model", "publisher": "Wikipedia", "url": "https://en.wikipedia.org/wiki/Bag-of-words_model"}},
    {"id": "incidents", "heading": "Where real mistakes are collected",
     "fact": "The AI Incident Database, run by the Responsible AI Collaborative, collects reports of AI systems failing in the real world so "
             "that others can learn from them.",
     "tie_in": "The game stays in toy domains on purpose. Real incidents are there for reading, not for playing.",
     "source": {"title": "About the AI Incident Database", "publisher": "Responsible AI Collaborative",
                "url": "https://incidentdatabase.ai/about/"}},
)


def view():
    return {"framing": FRAMING, "date_read": DATE_READ, "pledge_heading": "What this game will never do", "pledge": list(PLEDGE),
            "how_heading": "How it works", "how": list(HOW), "facts_heading": "The real ideas",
            "facts": [dict(f, source=dict(f["source"], date_read=DATE_READ)) for f in FACTS], "live": dict(LIVE_SOURCE)}
