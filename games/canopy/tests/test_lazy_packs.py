"""LZ-4: the Activities panel is a lazy pack (modules.json). The game boots without it, what happens before it arrives
is not lost, a save never depends on it, and loading twice is harmless."""
import importlib.util
import json
import sys
import types
from pathlib import Path

GAME_DIR = Path(__file__).resolve().parent.parent
PACKS = {p["id"]: p for p in json.loads((GAME_DIR / "modules.json").read_text(encoding="utf-8"))["packs"]}
BOOT = (GAME_DIR / "boot.js").read_text(encoding="utf-8")
PACKED = tuple(p["url"][:-3] for p in PACKS.values() if p["kind"] == "python")


def test_no_packed_file_is_loaded_at_boot():
    for page in ("index.html", "pc.html"):
        html = (GAME_DIR / page).read_text(encoding="utf-8")
        assert 'data-manifest="modules.json"' in html, page
        assert html.index("shared/lazy-packs.js") < html.index('<script src="boot.js">'), page
        assert 'src="grove' not in html, page
    for pack in PACKS.values():
        assert f'fetch("{pack["url"]}")' not in BOOT
        assert f'"{pack["id"]}"' in BOOT, pack["id"]
    for name in PACKED:
        assert f'"{name}.py"' not in BOOT


def test_sizes_are_honest():
    for pack in PACKS.values():
        real = (GAME_DIR / pack["url"]).stat().st_size
        assert pack["bytes"] * 0.8 <= real <= pack["bytes"] * 1.25, pack["id"]


def _boot_without_the_pack(game_env, monkeypatch):
    """Runs game.py the way the page does: the packed files are not there yet."""
    for name in PACKED:
        monkeypatch.delitem(sys.modules, name, raising=False)
    for name in [n for n in sys.modules if n.startswith("canopy_")]:
        monkeypatch.delitem(sys.modules, name)
    real = importlib.util.find_spec
    monkeypatch.setattr(importlib.util, "find_spec", lambda name, *a: None if name in PACKED else real(name, *a))
    spec = importlib.util.spec_from_file_location("game_without_pack", GAME_DIR / "game.py")
    module = importlib.util.module_from_spec(spec)
    monkeypatch.setitem(sys.modules, spec.name, module)
    spec.loader.exec_module(module)
    module.setup()
    return module


def test_the_game_plays_and_saves_without_the_pack_and_gets_the_missed_events(game_env, monkeypatch):
    module = _boot_without_the_pack(game_env, monkeypatch)
    assert not module.activities_ready() and not any(name in sys.modules for name in PACKED)
    module.select_plot(0)
    module.tick()
    module.on_clear()
    module.on_replant()
    saved = module.get_state()
    assert module.load_state(saved) is True
    assert module.load_activities() is True
    assert module.activities_ready()
    assert {"clear", "replant"} <= module.explored("act")
    assert "replant" in module.visit_done
    listeners = len(module.event_listeners)
    assert module.load_activities() is True  # twice is harmless: no listener is added again
    assert len(module.event_listeners) == listeners
    assert module.get_state()["plots"] == saved["plots"]


def test_achievements_held_by_a_save_stay_while_the_pack_is_missing(game_env, monkeypatch):
    module = _boot_without_the_pack(game_env, monkeypatch)
    state = module.get_state()
    state["achievements_earned"] = ["explorer_hands"]
    assert module.load_state(state) is True
    assert "explorer_hands" in module.get_state()["achievements_earned"]
