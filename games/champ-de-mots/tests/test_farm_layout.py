"""L-11: the farm layout sandbox and farm card."""

import xml.dom.minidom


def _layout(env):
    import champ_layout

    return champ_layout


def _own(env, *pieces):
    env.module.coins_state["earned"] = 500
    for piece in pieces:
        env.module.buy_decor(piece)


def test_only_owned_pieces_go_around_the_farm(game_env):
    lay = _layout(game_env)
    lay.pick_tool("fountain")
    assert lay.editor["tool"] == "" and lay.place(0, 0) is False
    _own(game_env, "fountain")
    lay.pick_tool("fountain")
    assert lay.place(0, 0) is True and lay.place(7, 6) is True
    assert lay.place(3, 3) is False and lay.place(9, 9) is False  # the farm itself, and off the grid
    lay.pick_tool("")
    assert lay.place(0, 0) is True and lay.farm_layout == {"7,6": "fountain"}


def test_the_layout_is_saved_only_when_something_stands(game_env):
    lay, module = _layout(game_env), game_env.module
    assert "farm_layout" not in module.get_state()
    _own(game_env, "fence")
    lay.pick_tool("fence")
    lay.place(0, 1)
    saved = module.get_state()
    assert saved["farm_layout"] == {"0,1": "fence"}
    module.load_state({"version": 1, "current_day": 0, "plots": {}})
    assert lay.farm_layout == {}
    module.load_state(saved)
    assert lay.farm_layout == {"0,1": "fence"}


def test_a_damaged_or_unowned_layout_is_dropped(game_env):
    lay, module = _layout(game_env), game_env.module
    module.load_state({"version": 1, "current_day": 0, "plots": {}, "coins": {"earned": 9, "decor": ["fence"]},
                       "farm_layout": {"0,0": "fence", "3,3": "fence", "0,1": "fountain", "x": "fence", "0,2": 7}})
    assert lay.farm_layout == {"0,0": "fence"}
    module.load_state({"version": 1, "current_day": 0, "plots": {}, "farm_layout": ["fence"]})
    assert lay.farm_layout == {}


def test_the_card_is_a_well_formed_self_contained_picture(game_env):
    lay = _layout(game_env)
    _own(game_env, "scarecrow")
    lay.pick_tool("scarecrow")
    lay.place(1, 1)
    svg = lay.farm_card_svg()
    document = xml.dom.minidom.parseString(svg)
    assert document.documentElement.tagName == "svg"
    assert ">Day 1<" in svg and "1 pieces of decor" in svg and "http" not in svg.replace("http://www.w3.org/2000/svg", "")


def test_the_panel_places_by_click(game_env):
    lay = _layout(game_env)
    _own(game_env, "tree")
    game_env.elements["layout-toggle-button"].dispatch("click", None)
    assert game_env.elements["layout-panel"].hidden is False
    game_env.elements["layout-tool-tree-button"].dispatch("click", None)
    game_env.elements["layout-cell-0-0"].dispatch("click", None)
    assert lay.farm_layout == {"0,0": "tree"}
    assert "Apple tree" in game_env.elements["layout-cell-0-0"].getAttribute("aria-label")
    game_env.elements["layout-card-button"].dispatch("click", None)
    assert "<svg" in game_env.elements["layout-card"].innerHTML
