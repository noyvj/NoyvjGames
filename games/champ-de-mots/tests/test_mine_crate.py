"""R4-PN-26, unpack the crate (champ_mine_crate.py)."""


def test_every_item_links_to_a_real_word_and_every_room_can_be_unpacked(game_env):
    module, state = game_env.module, game_env.state
    module.show_tool("crate")
    for room, (_name, _wall, _floor, items) in module.ROOMS.items():
        module.choose_room(room)
        assert all(module.plot_for_fr(item[3]) is not None for item in items)
        while module.next_item(room) is not None:
            index = module.next_item(room)
            choices = module.choices_for(room, index)
            assert len(set(choices)) == 4 and items[index][1] in choices
            assert module.label(items[index][2]) is False
            module.render()
            assert module.label(items[index][1]) is True
            assert module.plot_for_fr(items[index][3]).last_watered == state.current_day
    module.render()
    assert module.crate["rooms_done"] == ["bedroom", "bathroom", "kitchen"]
    assert module.practice_ledger["crate"]["total"] == 50
    saved = module.get_state()
    module.load_state({"version": 1, "current_day": 0, "plots": {}})
    assert module.crate["placed"] == {}
    module.load_state(saved)
    assert len(module.crate["rooms_done"]) == 3 and module.next_item("kitchen") is None
