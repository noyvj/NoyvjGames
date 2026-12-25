"""R4-PG-16 Spark, a small droid that never speaks: it shows how the grid is doing with its lights. It has a text
label for screen readers, and it can be switched off in the Looks panel."""

import grid_runstate as runstate
from grid_deck import notice

# mood: (label, light colour, which of the three lights are on)
MOODS = {
    "worried": ("Spark flashes red: something just went wrong.", "#e0605a", (True, False, True)),
    "straining": ("Spark glows amber: there is not enough power.", "#e0a53c", (True, True, False)),
    "delighted": ("Spark shines all green: clean power for everyone.", "#5fd38a", (True, True, True)),
    "content": ("Spark glows a steady blue.", "#6fb3ff", (False, True, False)),
}


def spark_mood(state):
    if state.round_number > 1 and state.last_event:
        return "worried"
    if state.total_capacity() < state.demand:
        return "straining"
    if state.fossil_share() <= 0.2:
        return "delighted"
    return "content"


def spark_svg(mood):
    label, colour, lit = MOODS[mood]
    lights = "".join(f'<circle class="spark-light" cx="{16 + 9 * i}" cy="33" r="3" fill="{colour if on else "#3a3f52"}"/>'
                     for i, on in enumerate(lit))
    eyes = "".join(f'<circle cx="{x}" cy="17" r="3.2" fill="{colour}"/>' for x in (19, 31))
    return (f'<svg class="spark spark--{mood}" viewBox="0 0 50 46" width="50" height="46" role="img" '
            f'aria-label="{label}"><title>{label}</title><line x1="25" y1="2" x2="25" y2="8" stroke="#8a90a6" '
            f'stroke-width="2"/><circle cx="25" cy="3" r="2.4" fill="{colour}"/><rect x="10" y="8" width="30" height="18" '
            f'rx="8" fill="#22273a" stroke="#8a90a6"/>{eyes}<rect x="8" y="28" width="34" height="11" rx="5" '
            f'fill="#22273a" stroke="#8a90a6"/>{lights}</svg>')


@notice
def spark_notice():
    if runstate.prefs.get("spark") is False:
        return ""
    return spark_svg(spark_mood(runstate.state))
