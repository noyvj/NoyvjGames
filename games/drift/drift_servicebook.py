"""R4-PD-1: the service book. One page per kind of service the region builds, each with a short sourced note about the
real thing (all read 2026-12-26). Institutions, not individuals: no households, names or stories. A page is filled after
the round in which the service was built and stays in this browser's collection (and travels in a save). No number in
the game changes."""

import drift_runstate as runstate
from drift_collection import AFTER_ROUND_HOOKS, COLLECTION_EXTRA_HTML, _store_collection, collection
from drift_model_region import region
from drift_rules import SERVICE_PAGE_IDS

_WIKI = "https://en.wikipedia.org/wiki/"
# id: (name, how to fill it, test(region), note, Wikipedia article)
SERVICE_PAGES = {
    "homes": ("Homes", "Build Housing once.", lambda r: r.spend_by_type["housing"] > 0,
              "Public or social housing is subsidised, affordable housing, often owned by a government body or a "
              "non-profit, and usually rationed by means-testing.", "Public_housing"),
    "language_class": ("Language class", "Fund Integration Services once.", lambda r: r.spend_by_type["services"] > 0,
                       "English as a second language is taught to people whose first language is not English, "
                       "including recent immigrants to English-speaking countries.",
                       "English_as_a_second_or_foreign_language"),
    "school": ("School", "Put 80 funds or more into Integration Services.", lambda r: r.spend_by_type["services"] >= 80,
               "A primary school teaches children who are usually about 3 to 11 years old, before secondary school.",
               "Primary_school"),
    "clinic": ("Clinic", "Build Infrastructure once.", lambda r: r.spend_by_type["infrastructure"] > 0,
               "A clinic mainly cares for outpatients, people who do not stay overnight. Hospitals are larger and admit "
               "people for overnight stays.", "Clinic"),
    "bus_line": ("Bus line", "Put 100 funds or more into Infrastructure.",
                 lambda r: r.spend_by_type["infrastructure"] >= 100,
                 "Scheduled bus services often run to a published public transport timetable with a set route.", "Bus"),
    "interpreters": ("Interpreter desk", "Fund Language-Access once.", lambda r: r.policy_level["language_access"] > 0,
                     "Community interpreting covers settings such as law, health and government, and also social, "
                     "housing and welfare services.", "Language_interpretation"),
    "credentials": ("Qualification office", "Fund Streamlined Credentialing once.",
                    lambda r: r.policy_level["credentialing"] > 0,
                    "A credential evaluation compares degrees earned in one country with those of another, which can "
                    "help immigrants have schooling from abroad recognised.", "Credential_evaluation"),
    "sponsors": ("Sponsorship circle", "Fund Community Sponsorship once.", lambda r: r.policy_level["sponsorship"] > 0,
                 "Canada's Private Sponsorship of Refugees Program, established in 1978, lets private groups support "
                 "and fund refugees' resettlement.", "Private_Sponsorship_of_Refugees_Program"),
}


def fill_pages(completed_round=None):
    """After a round: file a page for every service this region has now built, and say so in the collection note."""
    have = collection.get("services", [])
    new = [pid for pid in SERVICE_PAGE_IDS if pid not in have and SERVICE_PAGES[pid][2](region)]
    if not new:
        return None
    collection["services"] = [pid for pid in SERVICE_PAGE_IDS if pid in have or pid in new]
    _store_collection()
    # Added to the collection note only: returning it would replace the milestone toast of the same round.
    sentence = "Service book: " + ", ".join(SERVICE_PAGES[pid][0] for pid in new) + "."
    runstate.collection_note = f"{runstate.collection_note} {sentence}".strip()
    return None


def service_book_html():
    have = collection.get("services", [])
    items = []
    for pid in SERVICE_PAGE_IDS:
        name, hint, _test, text, article = SERVICE_PAGES[pid]
        if pid in have:
            items.append(
                f'<li class="collection-found"><strong>\u2713 {name}</strong>: <span data-real>{text} '
                f'<a href="{_WIKI}{article}" target="_blank" rel="noopener">Source: Wikipedia</a></span></li>')
        else:
            items.append(f'<li class="collection-locked"><strong>\U0001F512 {name}</strong>: not yet filled. {hint}</li>')
    return (f'<p class="meter-label" id="service-book-heading">Service book ({len(have)}/{len(SERVICE_PAGE_IDS)} pages)</p>'
            f'<ul class="collection-list" id="service-book">{"".join(items)}</ul>')


AFTER_ROUND_HOOKS.append(fill_pages)
COLLECTION_EXTRA_HTML.append(service_book_html)
