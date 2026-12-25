"""R4-GR-13: the game's solar cost beside the real price curve."""
from .deck_helpers import body
from .pagefiles import page_text


def test_csv_reading_keeps_only_full_world_rows(game_env):
    m = game_env.module
    text = ("Entity,Code,Year,Solar PV module cost,Cumulative installed solar PV capacity\n"
            "World,W,2000,5,100\nPeru,P,2000,5,1\nWorld,W,2001,,200\n")
    assert m.parse_solar_csv(text) == [{"year": 2000, "price": 5.0, "capacity_mw": 100.0}]
    assert m.parse_solar_csv("garbage") == []


def test_the_snapshot_drives_the_table_and_chart(game_env):
    m = game_env.module
    rows, origin, date = m.load_solar_curve()
    assert origin == "snapshot" and date and len(rows) > 20
    table = m.learning_curve_rows(rows)
    assert table[0][:4] == (0, 1, 100.0, 100.0)
    assert all(a[2] >= b[2] for a, b in zip(table, table[1:]))
    assert table[3][3] == round(100 * 0.95 ** 7, 1)
    assert m.learning_curve_svg(table).count("<polyline") == 2
    m.render()
    text = body(game_env, "curve-panel")
    assert "Our World in Data" in text and "dated snapshot" in text


def test_the_page_reads_the_source_live():
    assert "solar-pv-prices-vs-cumulative-capacity.csv" in page_text("index.html")
