"""The data guard: the game's numbers are exactly what the dated sheet of source cells says, and every one is stamped."""

import copy
import json
from datetime import date
from pathlib import Path

import build_materials
import materials
import sheet

GAME_DIR = Path(__file__).resolve().parent.parent
SHEET = json.loads((GAME_DIR / "tools" / "sources_sheet.json").read_text(encoding="utf-8"))
DATA = json.loads((GAME_DIR / "materials.json").read_text(encoding="utf-8"))


def test_materials_json_is_exactly_what_the_sheet_of_source_cells_makes():
    assert build_materials.build_data(SHEET) == DATA


def test_thirty_materials_in_six_families_with_unique_names():
    assert materials.TOTAL == 30 == len({m["name"] for m in materials.ALL})
    assert {m["family"] for m in materials.ALL} == set(materials.FAMILY_IDS)


def test_every_number_has_a_source_a_date_the_raw_text_and_a_sane_range():
    for m in materials.ALL:
        assert m["values"], m["id"]
        for prop, v in m["values"].items():
            assert prop in materials.PROPS
            assert v["src"] in materials.SOURCES and v["raw"] and date.fromisoformat(v["read"])
            assert 0 < v["lo"] <= v["hi"], (m["id"], prop)
        for f in m["flags"].values():
            assert f["src"] in materials.SOURCES and date.fromisoformat(f["read"])
        assert m["fact_src"] in materials.SOURCES and len(m["fact"]) > 30
        assert m["price"] in materials.PRICE_WORDS


def test_every_source_is_an_https_page_of_a_named_publisher():
    for s in materials.SOURCES.values():
        assert s["url"].startswith("https://") and s["publisher"] in ("Engineering ToolBox", "Wikipedia") and s["title"]


def test_no_property_is_in_a_unit_the_others_are_not():
    """A slip in scale (g/cm3 left as it was, say) would show as an absurd figure."""
    bounds = {"density": (100, 23000), "stiffness": (0.001, 500), "strength": (1, 4000), "crush": (10, 300),
              "hardness": (1, 10), "heat": (50, 4000), "thermal": (0.02, 450), "conductivity": (0.5, 70)}
    for m in materials.ALL:
        for prop, v in m["values"].items():
            low, high = bounds[prop]
            assert low <= v["lo"] and v["hi"] <= high, (m["id"], prop, v)


def test_insulators_never_also_have_a_conductivity_figure():
    for m in materials.ALL:
        assert not (m["flags"].get("insulator") and "conductivity" in m["values"]), m["id"]


def test_the_refresh_check_flags_a_value_that_moved_more_than_ten_percent():
    newer = copy.deepcopy(SHEET)
    assert build_materials.moved(SHEET, newer) == []
    first = next(r for r in newer["values"] if r["raw"] == "2712")
    first["raw"] = "3200"
    assert build_materials.moved(SHEET, newer) == ["aluminium density: 2712 -> 3200"]
    first["raw"] = "2750"
    assert build_materials.moved(SHEET, newer) == []


def test_the_sheet_covers_every_value_the_tool_is_told_to_read():
    want = {(m, p) for m, props in sheet.NUMBERS.items() for p in props}
    assert {(r["material"], r["property"]) for r in SHEET["values"]} == want


def test_the_parser_reads_ranges_commas_and_resistivities():
    assert build_materials.numbers("2.6 - 2.8") == (2.6, 2.8)
    assert build_materials.numbers("2,920-3,000^") == (2920.0, 3000.0)
    assert build_materials.numbers("1215–1260") == (1215.0, 1260.0)
    assert build_materials.parsed({"raw": "2.65×10^-8", "kind": "resistivity"}) == (37.74, 37.74)
    assert build_materials.parsed({"raw": "2.2", "scale": 1000}) == (2200, 2200)
