"""Write rooms_1.py, rooms_2.py and rooms_3.py from the PLAN below. The solver finds each glitch's shortest route; a room whose reachable
glitches differ from the notes listed for it here stops the run. Never edit the rooms_*.py files by hand.

    python3 tools/make_rooms.py           write all three files
    python3 tools/make_rooms.py r12 r18   only report those rooms (nothing is written)

Map: # wall . floor @ you E exit k key D door b box B box on a plate p plate G gate > < ^ v belts c coin - coin slot T toll gate."""

import sys
from pathlib import Path

GAME = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(GAME), str(GAME / "tools")]

import rules  # noqa: E402
import solver  # noqa: E402

# (id, name, "rows/joined/by/slash", "quirk flags", {event: the tester's note}, extra)
PLAN = (
    ("r01", "Spare Key", "######/#@.k.#/#....#/#.##D#/#E...#/######", "sticky_door",
     {"key_spare": "The door ate nothing. I watched it not eat the key twice."}, {}),
    ("r02", "Return Tray", "#######/#@....#/#.###.#/#.#k..#/#...#D#/#E....#/#######", "sticky_drop",
     {"item_copy": "Put it down. Still had it. Filed a request for one less key."}, {}),
    ("r03", "Two Hooks", "#######/#@..#k#/#.#.#.#/#k#...#/#...#E#/#######", "sticky_swap",
     {"carry_two": "Policy says one item. Policy was not told."}, {}),
    ("r04", "East Corridor", "#######/#@..#.#/###.#.#/#k..D.#/#.#####/#..E###/#######", "offby_east",
     {"in_wall": "I am in the wall. The wall is polite about it."}, {}),
    ("r05", "Late Reader", "#######/#@....#/#.##..#/#.D.#.#/#.#..k#/#...E.#/#######", "samestep_hand",
     {"door_no_key": "The door checks the hands I had. I no longer had them."}, {}),
    ("r06", "Low Floor", "#######/#@.#k.#/#..#..#/##...D#/#.##..#/#E....#/#######", "offby_south",
     {"in_wall": "Somebody counted the rows and stopped one late."}, {}),
    ("r07", "Stock Room", "#######/#@..#.#/#.#.b.#/#...#.#/#.#...#/#...#E#/#######", "samestep_push",
     {"share_tile": "The box said no. I had already arrived."}, {}),
    ("r08", "Twice Pushed", "#######/#@....#/#.b...#/#..##.#/#....E#/#######", "stale_box",
     {"box_copy": "Boxes remember where they were. Rude."}, {}),
    ("r09", "Quiet Depot", "#######/#@.#..#/#.b.b.#/#.#k#.#/#.D...#/#...#E#/#######", "", {}, {}),
    ("r10", "Loose Crate", "#######/#@....#/#.##..#/#.b...#/#.##..#/#....E#/#######", "double_push",
     {"box_leap": "One shove, two squares. I did not shove that hard.",
      "box_in_wall": "It is in the plaster now. Not my crate any more."}, {}),
    ("r11", "Basement Stacks", "######/#@.b.#/#.##.#/#....#/#.#b##/#...E#/######", "offby_south",
     {"in_wall": "Below the floor it is very quiet.", "box_in_wall": "The crate has left the inventory, downwards."}, {}),
    ("r12", "Pallet Line", "#######/#@....#/##b.b##/#.....#/#E#...#/#######", "double_push",
     {"box_leap": "It skipped a square like it had somewhere to be.",
      "box_in_wall": "Filed under: inside the wall.",
      "box_stack": "Two crates, one square. Saves space. Do not tell accounts."}, {}),
    ("r13", "First Belt", "########/#@.....#/#.##.#.#/#..>...#/#.##.#.#/#E.....#/########", "double_belt",
     {"belt_leap": "The belt is enthusiastic. Twice as enthusiastic."}, {}),
    ("r14", "Sorting Arm", "#######/#@....#/#..b..#/#..v..#/#.#.#.#/#.#.#E#/#######", "double_belt",
     {"belt_leap": "The belt delivers further than it promises.",
      "share_tile": "I was posted into my own parcel."}, {}),
    ("r15", "Fast Lane", "########/#@...#k#/#.#.##.#/#..>.D.#/#.#.####/#E.....#/########", "double_belt",
     {"belt_leap": "Checked the next square. Did not check the one after.",
      "door_no_key": "Delivered through a locked door. Signature not required."}, {}),
    ("r16", "Open Ends", "#######/#@....#/#.###.#/..#..../#.###.#/#....E#/#######", "wrap_edge",
     {"wrapped": "Left by the west. Came back from the east. Unbilled travel."}, {}),
    ("r17", "Ring Line", "#######/#@....#/#.###.#/..b>.../#.###.#/#....E#/#######", "wrap_edge",
     {"wrapped": "The map is a tube. Nobody updated the card.",
      "box_wrapped": "The crate went round the world in one push."}, {}),
    ("r18", "Loading Ramp", "###^###/#@....#/#.#.#.#/#.....#/#.#.#.#/#....E#/###.###", "wrap_edge",
     {"wrapped": "The ramp goes up. It arrives at the bottom."}, {}),
    ("r19", "Token Booth", "#######/#@.#..#/#..#c.#/##...##/#T##..#/#...#E#/#######", "double_coin",
     {"double_coin": "Paid once, credited twice. I will not be reporting this."}, {"price": 2}),
    ("r20", "Meter Room", "#######/#@...c#/#.###.#/#.-...#/#.##T##/#....E#/#######", "wrap_meter",
     {"meter_wrap": "Owed one coin. Now rich. Economics is solved."}, {"price": 2}),
    ("r21", "Honest Till", "#######/#@.c..#/#.#-#.#/#c..T.#/#.###.#/#..c.E#/#######", "", {}, {"price": 2, "meter": 1}),
    ("r22", "Short Change", "#######/#@....#/#.##.##/#c.T..#/#.##.##/#..-.E#/#######", "offby_toll double_coin",
     {"double_coin": "The same coin, counted with feeling.",
      "short_toll": "The toll is two. It accepted one and looked away."}, {"price": 2}),
    ("r23", "Arcade Change", "#######/#@.c..#/#.##.##/#..T.-#/#.##.##/#c...E#/#######", "wrap_meter offby_toll",
     {"short_toll": "Underpaid and waved through.", "meter_wrap": "Spent nothing I had. Received 255."}, {"price": 2}),
    ("r24", "Cash Office", "#######/#@.-..#/#.#.#.#/#.cTc.#/#.###.#/#....E#/#######", "double_coin wrap_meter",
     {"meter_wrap": "Below zero is apparently very high.",
      "double_coin": "Two for the price of one, where the price is nothing."}, {"price": 3}),
    ("r25", "Plate One", "#######/#@....#/#.#p#.#/#..G..#/#.###.#/#....E#/#######", "samestep_gate",
     {"gate_closed": "Stepped off. The gate had not heard yet."}, {}),
    ("r26", "Echo Plate", "#######/#@....#/#..B..#/##.G.##/#.....#/#....E#/#######", "stale_plate",
     {"gate_closed": "The plate still thinks the crate is there. Loyal."}, {}),
    ("r27", "Sealed Test", "#######/#@....#/#.bp#.#/#..G..#/#.#.b.#/#..p.E#/#######", "", {}, {}),
    ("r28", "Double Gate", "#######/#@....#/#..G..#/#.pbG.#/#.....#/#....E#/#######", "samestep_gate",
     {"box_in_gate": "Parked a crate in a shut gate. It does not mind."}, {}),
    ("r29", "Night Desk", "#######/#@.k..#/#.###.#/#..D..#/#.#.#.#/#...#E#/#######", "samestep_hand offby_east",
     {"in_wall": "The east wall is more of a suggestion.",
      "door_no_key": "Set the key down, walked through anyway. Manners."}, {}),
    ("r30", "Weights", "#######/#@....#/#.b#..#/#..B..#/##.G.##/#....E#/#######", "stale_plate samestep_push",
     {"share_tile": "Me and the crate, in the same square. We do not speak of it.",
      "gate_closed": "Ghost weight. The gate believes in ghosts."}, {}),
    ("r31", "Mail Sort", "########/#@.....#/#.#.#..#/#k.>...#/#.#.##D#/#E...#.#/########", "sticky_door double_belt",
     {"belt_leap": "Express service, unrequested.", "key_spare": "Key used. Key not used. Both true."}, {}),
    ("r32", "Copy Room", "#######/#@.k..#/##...##/##.b.##/##D#.##/##..E##/#######", "stale_box samestep_hand",
     {"box_copy": "The copy room has started copying furniture.",
      "door_no_key": "The door remembers the key fondly."}, {}),
    ("r33", "Petty Cash", "#######/#@...k#/#.###.#/#.-.D.#/#.###D#/#E....#/#######", "wrap_meter sticky_door",
     {"meter_wrap": "Took a coin from an empty meter. Got a fortune.",
      "key_spare": "Master key, achieved by accident."}, {}),
    ("r34", "Round Trip", "###.###/#@....#/#.#.#.#/#..c..#/#.#.#.#/#E....#/###.###", "wrap_edge double_coin",
     {"wrapped": "Up and out, up and in.", "double_coin": "The coin has a very good echo."}, {}),
    ("r35", "Checkpoint", "#######/#@.c..#/#.#.#T#/#..Bc.#/#.#G#.#/#E....#/#######", "offby_toll stale_plate",
     {"gate_closed": "Gate open for a crate that left.", "short_toll": "Two of three coins. Close enough, it said."},
     {"price": 3}),
    ("r36", "The Original Build", "###.###/#@k...#/###BGD#/#E....#/###c###/###.###",
     "sticky_door offby_east wrap_edge double_coin stale_plate samestep_push",
     {"wrapped": "The first build had no edges. We added a picture of edges.",
      "gate_closed": "This is where the echo began.",
      "double_coin": "Every coin in the company was counted like this.",
      "share_tile": "The original sin: move first, check later.",
      "in_wall": "One column. All those years. One column.",
      "box_wrapped": "The crate has seen the other side.",
      "key_spare": "Nobody ever took the key back. Nobody."}, {}),
)


def room_data(rid, name, rows, flags, notes, extra):
    data = {"id": rid, "name": name, "map": tuple(rows.split("/")), "quirks": tuple(flags.split())}
    data.update(extra)
    return data


def build(entry):
    rid, name, rows, flags, notes, extra = entry
    data = room_data(*entry)
    out = solver.explore(rules.Room(data))
    found = out["glitches"]
    problems = []
    if set(found) != set(notes):
        problems.append("%s reaches %s" % (rid, {e: found[e] for e in found}))
    if out["clean_exit"] is None:
        problems.append("%s has no clean way out" % rid)
    order = sorted(found, key=lambda e: (len(found[e]), e))
    data["exit_route"] = out["clean_exit"]
    causes = {f: solver.explore(rules.Room(data), without=f)["glitches"] for f in data["quirks"]}
    glitches = []
    for event in order:
        flags = [f for f in data["quirks"] if event not in causes[f]]
        if not flags:
            problems.append("%s: %s happens with no quirk to blame" % (rid, event))
        glitches.append({"id": event, "flag": flags[0] if flags else "", "route": found[event], "note": notes.get(event, "")})
    data["glitches"] = tuple(glitches)
    return data, problems, out["states"]


def write(path, rooms):
    lines = ['"""Test rooms %s to %s. GENERATED by tools/make_rooms.py from its PLAN: do not edit by hand."""' % (rooms[0]["id"], rooms[-1]["id"]),
             "", "ROOMS = ("]
    for room in rooms:
        lines.append("    {")
        for key, value in room.items():
            if key != "glitches":
                lines.append("        %r: %r," % (key, value))
        if room["glitches"]:
            lines.append("        'glitches': (")
            lines += ["            %r," % (g,) for g in room["glitches"]]
            lines.append("        ),")
        else:
            lines.append("        'glitches': (),")
        lines.append("    },")
    lines.append(")")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main(wanted):
    built, bad = [], []
    for entry in PLAN:
        if wanted and entry[0] not in wanted:
            continue
        data, problems, states = build(entry)
        bad += problems
        built.append(data)
        print(entry[0], states, "states", [(g["id"], len(g["route"])) for g in data["glitches"]])
    print("glitches:", sum(len(r["glitches"]) for r in built))
    if bad:
        print("\n".join(bad))
        return 1
    if not wanted:
        for n, (first, last) in enumerate(((0, 12), (12, 24), (24, 36)), 1):
            write(GAME / ("rooms_%d.py" % n), built[first:last])
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
