"""R4-CA-14: fact cards with IUCN status for the species in the wildlife log."""
from .pagefiles import page_text


def test_every_log_and_region_species_has_a_card(game_env):
    m = game_env.module
    data = m.load_wildlife_status()
    for _icon, name in m.WILDLIFE_SPECIES:
        assert m.species_card(data, name)
    for spec in m.BIOMES.values():
        for name, _code in spec["wildlife"]:
            assert m.species_card(data, name), name
    assert m.species_card(data, "unicorn") is None


def test_status_prefers_the_live_code(game_env):
    m = game_env.module
    data = m.load_wildlife_status()
    card = m.species_card(data, "owl")
    assert "Least Concern (LC)" in m.status_words(data, card)
    assert "Endangered (EN)" in m.status_words(data, card, {str(card["gbif_key"]): "EN"})
    line = m.wildlife_fact_line(data, "o", "owl", card)
    assert card["scientific_name"] in line and "Red List status" in line


def test_the_log_shows_cards_for_species_seen(game_env):
    m = game_env.module
    m.render_forest_log_panels()
    assert "appear here" in game_env.elements["wildlife-facts-list"].innerText
    m.plots_with_wildlife_ever.add(0)
    m.render_forest_log_panels()
    assert "Least Concern" in game_env.elements["wildlife-facts-list"].innerText
    assert "dated snapshot" in game_env.elements["wildlife-facts-source"].innerText


def test_the_page_loads_the_file_and_reads_gbif_live():
    text = page_text("index.html")
    assert "data/wildlife_status.json" in text and "iucnRedListCategory" in text and 'id="wildlife-facts-list"' in text
