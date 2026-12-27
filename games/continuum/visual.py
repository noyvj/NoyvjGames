"""Continuum — the state -> visual data contract, pure Python with no DOM.

visual_state(state, effects) is the ONE seam between the simulation and the Three.js layer (render3d.js):
it reduces the settlement to a small, plain, JSON-safe dict. Keep it small and stable. It mutates nothing,
so it is safe at any time, including during a Look Back.
"""

import sim
import sustainability


def visual_state(state, effects):
    """One plain dict describing the settlement for the Three.js layer.

      - era / era_index / era_label: which scene to draw.
      - season, population, housing_capacity: scale.
      - buildings: counts for every building of this era or earlier, by sim's building ids.
      - land_health, pollution, sprawl: 0..1 (pollution and sprawl are 0.0 before their era).
      - habitat_layout_ratio / public_works_coverage_ratio: None before their era, to tell "not yet" from zero.
      - holdings_residents / holdings_served_ratio: Relay Age holdings (ratio None without any).
      - score / score_label / weakest_component: the sustainability headline (score_label follows hard mode).
      - scenario / hard_mode: the starting condition and difficulty.
    """
    reading = sustainability.evaluate(state, effects)
    score_value = reading["score"]

    building_ids = sim.buildings_for_era(state.era)
    building_counts = {building: state.buildings[building] for building in building_ids}

    era_at_least = lambda era: sim.era_index(state.era) >= sim.era_index(era)  # noqa: E731

    habitat_layout_ratio = None
    if era_at_least("space") and state.population > 0:
        habitat_layout_ratio = min(1.0, state.habitat_capacity(effects) / state.population)

    holdings_served_ratio = None
    if era_at_least("relay") and state.holdings_residents() > 0:
        holdings_served_ratio = state.outlying_served

    public_works_coverage_ratio = None
    if era_at_least("medieval") and state.population > 0:
        public_works_coverage_ratio = min(
            1.0, state.public_works_coverage(effects) / state.population
        )

    return {
        "era": state.era,
        "era_index": sim.era_index(state.era),
        "era_label": sim.ERA_LABEL[state.era],
        "season": state.season,
        "population": state.population,
        "housing_capacity": state.housing_capacity(effects),
        "buildings": building_counts,
        "land_health": state.land_health,
        "pollution": state.pollution,
        "sprawl": state.sprawl,
        "habitat_layout_ratio": habitat_layout_ratio,
        "public_works_coverage_ratio": public_works_coverage_ratio,
        "holdings_residents": state.holdings_residents(),
        "holdings_served_ratio": holdings_served_ratio,
        "score": score_value,
        "score_label": sustainability.score_label(score_value, sustainability.is_hard_mode(state)),
        "weakest_component": sustainability.weakest_component(state, effects),
        "scenario": getattr(state, "scenario", sim.DEFAULT_SCENARIO),
        "hard_mode": sustainability.is_hard_mode(state),
    }
