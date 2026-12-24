"""GH-22 / FY-36: material cards (24 Wikipedia-backed cards, unlocked by the best circular share per goods)."""
import json
from pathlib import Path

from .pagefiles import page_text

DATA = json.loads((Path(__file__).resolve().parent.parent / "data" / "materials.json").read_text(encoding="utf-8"))


def test_best_circular_is_remembered_per_category(game_env):
    m = game_env.module
    game_env.invest_circularity("repair")
    game_env.advance_cycle()
    expected = round(100 * max(game_env.chain.circular_fraction_log), 1)
    assert m.career_best[game_env.chain.picked_category]["best_circular"] == expected


def test_best_circular_survives_a_save_and_a_worse_chain(game_env):
    m = game_env.module
    m.career_best["electronics"] = {"best_circular": 45.0}
    game_env.advance_cycle()  # a 0% cycle never lowers the record
    assert m.career_best["electronics"]["best_circular"] == 45.0
    saved = json.loads(json.dumps(m.get_state()))
    m.career_best.clear()
    m.load_state(saved)
    assert m.career_best["electronics"]["best_circular"] == 45.0
    game_env.reset_chain()
    game_env.advance_cycle()
    assert m.career_best["electronics"]["best_circular"] == 45.0


def test_a_bad_best_circular_loads_without_the_field(game_env):
    m = game_env.module
    saved = json.loads(json.dumps(m.get_state()))
    saved["career"] = {"best": {"electronics": {"best_circular": "abc", "best_streak": 2}}}
    m.load_state(saved)
    assert "best_circular" not in m.career_best["electronics"]
    assert m.career_best["electronics"]["best_streak"] == 2


def test_card_data_has_six_cards_per_goods_in_file_order(game_env):
    m = game_env.module
    data = m.load_materials()
    assert data is not None
    for category in m.ALL_GOODS:
        cards = m.material_cards(data, category)
        assert len(cards) == 6
        assert [c["threshold"] for c in cards] == sorted(c["threshold"] for c in cards)
        assert cards[-1]["rarity"] == "legendary"
    wanted = [x["material"] for x in DATA["materials"] if x["category"] == "electronics"]
    assert [c["material"] for c in m.material_cards(data, "electronics")] == wanted


def test_cards_unlock_by_best_circular_percent(game_env):
    m = game_env.module
    data = m.load_materials()
    assert m.card_progress(data) == (0, 24)
    m.career_best["electronics"] = {"best_circular": 45.0}
    assert m.card_progress(data) == (3, 24)
    unlocked = [m.card_unlocked("electronics", c) for c in m.material_cards(data, "electronics")]
    assert unlocked == [True, True, True, False, False, False]


def test_the_chain_in_play_counts_for_the_cards(game_env):
    m = game_env.module
    game_env.chain.funds = 5000.0
    for _ in range(4):
        game_env.invest_circularity("recycle")
    game_env.advance_cycle()
    pct = round(100 * max(game_env.chain.circular_fraction_log), 1)
    assert m.best_circular_percent(game_env.chain.picked_category) >= pct > 0


def test_markup_and_source_text(game_env):
    html = page_text()
    for token in ('id="cards-panel"', 'id="cards-summary"', 'id="cards-list"', 'id="cards-source"',
                  "data/materials.json", "MATERIALS_LIVE"):
        assert token in html


def test_render_cards_draws_locked_and_unlocked_lines(game_env):
    m = game_env.module
    m.render_cards()
    assert len(game_env.elements["cards-list"].children) == 24
    assert game_env.elements["cards-summary"].innerText.startswith("🃏 Material cards (0 of 24)")
    assert any("???" in c.innerText for c in game_env.elements["cards-list"].children)
    assert "dated snapshot" in game_env.elements["cards-source"].innerText
    m.career_best["clothing"] = {"best_circular": 100.0}
    m.render()
    texts = [c.innerText for c in game_env.elements["cards-list"].children]
    assert len(texts) == 24
    clothing = [t for t in texts if "(clothing," in t]
    assert len(clothing) == 6 and not any("???" in t for t in clothing)
    assert game_env.elements["cards-summary"].innerText.startswith("🃏 Material cards (6 of 24)")


def test_an_open_card_links_its_wikipedia_article_and_a_locked_one_does_not(game_env):
    m = game_env.module
    m.career_best["clothing"] = {"best_circular": 100.0}
    m.render_cards()
    cards = game_env.elements["cards-list"].children
    opened = [c for c in cards if "(clothing," in c.innerText]
    assert all(c.children[0].href.startswith("https://en.wikipedia.org/wiki/") for c in opened)
    assert all("material-card--locked" in c.className and not c.children for c in cards if "???" in c.innerText)


def test_a_partly_failed_live_read_is_not_called_all_live(game_env, monkeypatch):
    m = game_env.module
    live = {"date": "2026-12-24", "facts": {"Copper": "x"}}
    monkeypatch.setitem(m.render_cards.__globals__, "live_material_facts", lambda: live)
    m.render_cards()
    text = game_env.elements["cards-source"].innerText
    assert "1 of 24 read live on 2026-12-24" in text and "snapshot" in text
    live["facts"] = {x["material"]: "x" for x in DATA["materials"]}
    m.render_cards()
    assert "read live on 2026-12-24." in game_env.elements["cards-source"].innerText
