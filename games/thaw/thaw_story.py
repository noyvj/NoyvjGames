"""GG-11: story mode "The Station Crew": three crew members comment on their region as the run goes, and the spread
of outcomes across Regions A-C picks one of three endings. Pure presentation: derived from the live regions, nothing
saved, nothing changes a number. The page's shared story toggle hides it (`#station-crew` is in its selector list)."""

from js import document

import thaw_runstate as runstate
from thaw_bridge import _escape
from thaw_model import deg, region, region_b, region_c

CREW = (  # (label, name, role, region object)
    ("A", "Imani Okoro", "field ecologist", region),
    ("B", "Tavi Lindqvist", "sensor technician", region_b),
    ("C", "Dr. Ren Aldous", "climate modeller", region_c),
)

# Two lines per mood, picked by round number so a long run does not repeat itself every round. Every mood ends on
# the same note: what the player does still matters.
CREW_LINES = {
    "A": {
        "calm": (
            "The ground up here is still hard as stone. Let's keep it that way.",
            "Cores look good this week. There is plenty of time if we use it.",
        ),
        "melting": (
            "First slumping on the ridge. It has started, but it isn't decided.",
            "Methane readings are up. Every unit we protect now counts double later.",
        ),
        "critical": (
            "It's compounding. Stay with me: the next round of protection still bends the curve.",
            "I won't pretend this is easy, but I've seen a slope flatten when people kept at it.",
        ),
        "steady": (
            "The curve is flattening. I'm writing that down so we remember it can be done.",
            "Fewer slumps this season. Whatever you're doing, keep doing it.",
        ),
    },
    "B": {
        "calm": (
            "Sensors are all green along the coast. Boring is the goal.",
            "Storm swell is up, but the cliffs are holding.",
        ),
        "melting": (
            "The coastline is thawing early. The sensors caught it, which is what they are for.",
            "Early warning is working: we saw this one coming.",
        ),
        "critical": (
            "Alarms everywhere. Send what you can; each sensor we add gives a clearer picture.",
            "It's loud over here, but loud means we can see it. Let's use that.",
        ),
        "steady": (
            "Quiet again on the monitor board. I almost miss the beeping. Almost.",
            "The numbers are settling. Coffee's on me.",
        ),
    },
    "C": {
        "calm": (
            "Run 40 looks fine: deep permafrost, slow response. Slow isn't the same as safe, though.",
            "The model says there is still room to choose.",
        ),
        "melting": (
            "The interior is turning. My model says the first few units of protection matter most.",
            "Past the threshold now. The loop is real, and so is the lever.",
        ),
        "critical": (
            "The runaway case, as in the paper. The paper also said it can be slowed.",
            "I've re-run it ten times: more protection, flatter curve, every time.",
        ),
        "steady": (
            "The curve bent. I re-ran it twice because I didn't believe it. It's real.",
            "Restoration is starting to pull warming back. Small, but the right direction.",
        ),
    },
}

STORY_SPREAD_EVEN = 2.0  # degrees between the warmest and coolest of Regions A-C that still counts as "even"
STORY_ENDING_FROM_ROUND = 4  # before this the crew has too little to go on to call an ending

ENDINGS = {
    "holds": (
        "The Network Holds",
        "No region went critical and the three stations kept pace with each other. The shared data became the joint "
        "paper, and the station's last log line reads: we did this together.",
    ),
    "uneven": (
        "Uneven Ground",
        "Some regions thrived and some lagged. The crew drew up a plan to carry what worked in one place over to the "
        "others, and the next season starts with that plan.",
    ),
    "thin": (
        "Thin Ice",
        "Two or more regions went critical. It was a hard season, but your records are the clearest account of the "
        "loop anyone has, and the crew starts earlier next time.",
    ),
}


def region_mood(r):
    """'critical' (the loop is running away), 'steady' (restoration or a rescue is holding it), 'melting' or 'calm'."""
    if r.is_critical():
        return "critical"
    if r.restoration_active() or r.rescue_active():
        return "steady"
    if r.is_melting():
        return "melting"
    return "calm"


def crew_line(label, r, round_number=None):
    lines = CREW_LINES[label][region_mood(r)]
    n = region.round_number if round_number is None else round_number
    return lines[n % len(lines)]


def ending_key():
    """The ending the spread of outcomes points to: two or more critical regions is Thin Ice; none critical and the
    three within STORY_SPREAD_EVEN degrees of each other is The Network Holds; anything else is Uneven Ground."""
    rs = (region, region_b, region_c)
    if sum(1 for r in rs if r.is_critical()) >= 2:
        return "thin"
    temps = [r.temperature for r in rs]
    if not any(r.is_critical() for r in rs) and max(temps) - min(temps) <= STORY_SPREAD_EVEN:
        return "holds"
    return "uneven"


def ending_line():
    """('Ending so far' or 'Ending', title, text) once the crew can call it, else a waiting line."""
    if region.round_number < STORY_ENDING_FROM_ROUND and not runstate.run_over:
        return "The crew is settling in", "", "Too early to say how this season ends."
    title, text = ENDINGS[ending_key()]
    return ("Ending" if runstate.run_over else "Ending so far"), title, text


def story_html():
    rows = "".join(
        f'<li><strong>{_escape(name)}</strong> <span class="crew-role">({_escape(role)}, Region {label})</span>: '
        f'“{_escape(crew_line(label, r))}”</li>'
        for label, name, role, r in CREW
    )
    head, title, text = ending_line()
    spread = max(r.temperature for _l, _n, _r, r in CREW) - min(r.temperature for _l, _n, _r, r in CREW)
    ending = (
        f'<p class="crew-ending"><strong>{_escape(head)}{": " + _escape(title) if title else ""}.</strong> {_escape(text)}'
        + (f' <span class="crew-spread">(Spread between regions: {_escape(deg(spread))}.)</span>' if title else "")
        + "</p>"
    )
    return f'<p class="meter-label">The Station Crew</p><ul class="crew-list">{rows}</ul>{ending}'


def render_station_crew():
    element = document.getElementById("station-crew")
    html = story_html()
    if element.innerHTML != html:  # unchanged markup is left alone
        element.innerHTML = html
    element.hidden = False
