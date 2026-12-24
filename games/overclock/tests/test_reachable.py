"""Every achievement can be earned by playing, through the same requests the page sends. No luck anywhere."""

from helpers import fresh, play_plan, send, set_ring

from content import CONTENT
from search import suggest
import game


def feats():
    return set(game.GAME.progress.feats)


def test_every_achievement_can_be_earned_by_play():
    fresh()
    for sector in CONTENT.sector_rows:                        # medals, sectors, enemies, cores
        for kind in ("quick", "cool"):
            play_plan(sector["id"], kind)
            send("chart")
    play_plan("s01", "no_overclock")                          # Cold Reactor
    send("chart")
    for node in CONTENT.tree["nodes"]:                        # Engineer, Fully Rigged
        send("buy", node=node["id"])
    for ship in ("skiff", "heron"):                           # Fleet: a simple one-turn-ahead player is enough
        send("ship", ship=ship)
        view = send("start", sector="s01")
        while view["phase"] != "cleared":
            view = send("engage")
            for _turn in range(60):
                if view["phase"] != "fight":
                    break
                swaps, overclock = suggest(game.GAME.run.fight, depth=1)
                for i in swaps:
                    send("swap", slot=i)
                view = send("fire", overclock=overclock)
            assert view["phase"] != "lost"
        send("chart")
    send("ship", ship="heron")                                # Every Module: eight at a time on the big ship, against the Warden
    for chunk in (["laser", "shield", "coolant", "repair", "amplifier", "missile", "capacitor", "lance"],
                  ["scanner", "mirror", "radiator", "decoy", "shield", "shield", "repair", "repair"]):
        send("start", sector="s12")
        set_ring(chunk)
        send("engage")
        for _ in range(8):
            send("fire")
        send("leave")
    send("ship", ship="wren")                                 # Meltdown Survivor: run hot on purpose, then win
    send("start", sector="s01")
    send("engage")
    game.GAME.run.fight.heat = 0
    while game.GAME.run.fight and game.GAME.run.fight.meltdowns == 0:
        send("fire", overclock=not game.GAME.run.fight.ring[0][2])
    view = send("open")
    while view["phase"] == "fight":
        swaps, overclock = suggest(game.GAME.run.fight, depth=2)
        for i in swaps:
            send("swap", slot=i)
        view = send("fire", overclock=overclock)
    send("leave")
    send("start", sector="s12")                               # One Big Bang: the Lance behind an Amp, run hot
    set_ring(["coolant", "laser", "shield", "shield", "amplifier", "lance"])
    send("engage")
    for _ in range(6):                                        # heat climbs to 7, then the boosted Lance fires twice
        send("fire", overclock=True)
    view = send("open")
    missing = [a["label"] for a in view["achievements"] if not a["earned"]]
    assert missing == [], (missing, view["stats"]["best_hit"], feats())
    assert view["collection"]["percent"] == 100
