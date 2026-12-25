"""R4-PI-15: the harbour cross-section, a cutaway in layers: seabed, pilings, pipes and fish, drawn from the live town."""

from tide_keep import button, hget, note, section

LAYERS = (("seabed", "Seabed"), ("pilings", "Pilings and wall"), ("pipes", "Pipes"), ("fish", "Fish"))
_hidden = set()
_FISH_SPOTS = ((60, 190), (150, 225), (95, 250), (230, 195), (200, 260), (300, 235), (40, 270), (270, 275), (120, 170), (330, 185))


def water_line(state):
    """Height of the sea in the drawing: it rises as the sea level does, and stays inside the picture."""
    return round(150 - min(80.0, state.sea_level) * 1.0)


def cutaway_fish(state):
    return max(1, round(state.fish_yield_multiplier() * len(_FISH_SPOTS)))


def wall_height(state):
    return 10 + round(state.current_tier()["dampening"] * 90)


def _fish(x, y, flip):
    turn = -1 if flip else 1
    return (f'<path d="M{x} {y}q{14 * turn} -10 {28 * turn} 0q{-14 * turn} 10 {-28 * turn} 0z'
            f'M{x} {y}l{-9 * turn} -6v12z" class="cut-fish"/>')


def _seabed(state):
    parts = ['<path d="M0 290Q90 278 180 292T380 285L380 250L600 250V320H0Z" class="cut-bed"/>',
             '<path d="M0 305Q150 295 300 308T600 300V320H0Z" class="cut-rock"/>']
    parts += [f'<path d="M{20 + i * 26} 290q-9 -22 0 -40q9 -18 0 -34" class="cut-weed"/>' for i in range(hget(state, "seaweed"))]
    live = sum(1 for tile in state.reef if tile > 0)
    parts += [f'<circle cx="{185 + i * 13}" cy="{286 - (i % 2) * 6}" r="7" class="cut-coral"/>' for i in range(live)]
    parts += [f'<rect x="{322 + i * 20}" y="262" width="16" height="22" rx="4" class="cut-tank"/>' for i in range(hget(state, "hatchery"))]
    for i in range(hget(state, "turbines")):
        x = 70 + i * 60
        parts.append(f'<path d="M{x} 295V258M{x} 258l0 -18M{x} 258l16 9M{x} 258l-16 9" class="cut-turbine"/>')
    return "".join(parts)


def _pilings(state):
    posts = "".join(f'<rect x="{x}" y="112" width="10" height="175" class="cut-post"/>' for x in (290, 320, 350))
    deck = '<rect x="280" y="104" width="100" height="10" class="cut-post"/>'
    tall = wall_height(state)
    return posts + deck + f'<rect x="380" y="{150 - tall}" width="20" height="{100 + tall}" class="cut-wall"/>'


def _pipes(state):
    parts = ['<path d="M520 120V210H380" class="cut-pipe"/>']
    parts += [f'<path d="M{430 + i * 28} 120V{232 + i * 14}H380" class="cut-pipe cut-pipe--drain"/>' for i in range(hget(state, "drains"))]
    parts += [f'<circle cx="{545 + i * 18}" cy="215" r="8" class="cut-pump"/>' for i in range(hget(state, "pumps"))]
    return "".join(parts)


def section_words(state):
    """The same picture in words, one sentence for each layer that is showing."""
    words = [f"The sea is at level {state.sea_level:.0f}, with acidity {state.acidity:.1f}."]
    if "seabed" not in _hidden:
        live = sum(1 for tile in state.reef if tile > 0)
        words.append(f"On the seabed: {hget(state, 'seaweed')} seaweed lines, {live} coral patches, "
                     f"{hget(state, 'hatchery')} hatchery tanks and {hget(state, 'turbines')} turbines.")
    if "pilings" not in _hidden:
        words.append(f"Three pilings hold the pier. The wall behind it is: {state.current_tier()['name'].lower()}.")
    if "pipes" not in _hidden:
        words.append(f"Under the town: the old outfall pipe, {hget(state, 'drains')} storm drains and {hget(state, 'pumps')} pumps.")
    if "fish" not in _hidden:
        words.append(f"Fish: {cutaway_fish(state)} of {len(_FISH_SPOTS)} shown, matching a fishing yield of {state.fish_yield_multiplier() * 100:.0f}%.")
    return " ".join(words)


def section_svg(state):
    top = water_line(state)
    murk = min(0.6, state.acidity / 60)
    parts = [f'<rect x="0" y="0" width="600" height="320" class="cut-sky"/>',
             '<path d="M380 150H430L450 120H600V320H380Z" class="cut-land"/>',
             '<path d="M455 120V92l18 -14l18 14v28zM515 120V84l22 -16l22 16v36z" class="cut-house"/>',
             f'<rect x="0" y="{top}" width="380" height="{320 - top}" class="cut-water"/>',
             f'<rect x="0" y="{top}" width="380" height="{320 - top}" fill="#6b7a3a" fill-opacity="{murk:.2f}"/>',
             f'<path d="M0 {top}q19 -6 38 0t38 0t38 0t38 0t38 0t38 0t38 0t38 0t38 0t38 0" class="cut-wave"/>']
    drawers = {"seabed": _seabed, "pilings": _pilings, "pipes": _pipes,
               "fish": lambda s: "".join(_fish(x, y, i % 3 == 0) for i, (x, y) in enumerate(_FISH_SPOTS[: cutaway_fish(s)]))}
    parts += [f'<g class="cut-layer--{key}">{drawers[key](state)}</g>' for key, _label in LAYERS if key not in _hidden]
    return f'<svg viewBox="0 0 600 320" class="cutaway" role="img" aria-label="{section_words(state)}">{"".join(parts)}</svg>'


def cutaway_body(state):
    toggles = "".join(button("cutaway", "layer", label, arg=key, pressed=key not in _hidden) for key, label in LAYERS)
    return (section_svg(state) + f'<div class="hb-row" role="group" aria-label="Layers to show">{toggles}</div>'
            + note(section_words(state)))


def cutaway_act(state, name, arg):
    labels = dict(LAYERS)
    if name != "layer" or arg not in labels:
        return ""
    _hidden.symmetric_difference_update({arg})
    return f"{labels[arg]} {'hidden' if arg in _hidden else 'shown'}."


section("cutaway", "views", "Harbour cross-section", "A cutaway of the harbour as it is now, in layers you can show or hide.", cutaway_body, cutaway_act)
