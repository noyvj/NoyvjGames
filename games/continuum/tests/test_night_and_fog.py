"""R4-PO-3: the Night and fog light choice (the drawing itself is checked in a browser)."""
from .pagefiles import game_css, page_text, render3d_source


def test_the_light_picker_offers_night_and_fog_on_both_pages():
    for page in ("index.html", "pc.html"):
        assert '<option value="lantern">Night and fog</option>' in page_text(page), page


def test_the_look_adds_lanterns_mist_and_fog_only_when_chosen():
    source = render3d_source()
    assert "lantern: { wave: 0.0" in source
    assert "function addNightLook" in source
    assert "scene.fog = on ? new THREE.Fog" in source
    assert ".look-lantern" in game_css()
