# Slingshot: build status and long history

CLAUDE.md holds what a change must not break. This file is the long history: what each milestone built, how, and what was decided. Read only the section you need.

## Milestones 1 to 3 (2026-10-12, a background agent)
Physics core with chapter 1 (7 Moon missions), the playable planner, chapters 2 and 3 (15 more missions, Mars and its moons, Venus assists), the mission picker and the Moon Atlas. 256 tests. See CLAUDE.md "The model" and "How fairness is PROVED".

## Milestone 4: chapters 4 and 5, suggestions, goals, live reads (built by Claude, the local AI being offline)
- 14 missions (36 in all). Heliocentric trips to Jupiter, Saturn and Uranus use `far_sun_scene` (one-day steps, `unit` "d1"; a Uranus trip is about 6,100 steps and flies in a few milliseconds natively). The moon missions use `system_scene`: a circular orbit round Jupiter (1.5 million km), Saturn (1.6 million km) or Neptune (700,000 km) and the planet's big moons on circles; the moon's start angle is set (`tools/solve_far.py phases <id>`) so a one-burn transfer launched at step 120 meets it, which keeps the launch window inside the first few days. Triton is `retrograde_bodies`; Wren starts clockwise for the cheap flyby and anticlockwise for the head-on capture.
- Reference plans: `python3 tools/solve_far.py <id> --save` (departure scan, aim by the first burn's strength, a course correction when the band is narrow, closest-approach burn in closed form), then `python3 tools/solve.py --assemble`. These missions have one window in the flight, so none has an `alt` plan; the "region not needle" test still holds for every one.
- Gating removed (owner rule: every level open from the start). `missions.mission_open` is always true; `chapter_open` (five finished missions in a chapter) is kept and shown as `suggested`. Old saves load whole.
- Suggestion ladder, difficulty, goals: see CLAUDE.md "Engine and page notes". `tests/test_hints_goals.py` presses through the ladder alone on EVERY mission and flies the result.
- Live reads: JPL and NASA pages send no CORS header, so a web page cannot read them. About tries the JPL pages and, when that fails, says so and names the dated bundled copy (read 2026-10-12). Each atlas card reads the Wikipedia summary of its destination when opened (Wikipedia allows it), dated on screen, with a stated fallback.
- app.js was cut into `app-1-core.js`, `app-2-chart.js`, `app-3-panels.js` and `app.js` sharing `window.SlingshotApp` (the Constellations pattern; `tests/test_script_parts.py`).
