"""/nav, /eng and /archive."""

from fs import f

f("nav/readme.txt", """
NAVIGATION
Open records below. The vault holds the drift tables and return solutions.
""", "vault")
f("nav/plan-outbound.dat", """
OUTBOUND PLAN: Tamber -> Hollin. Passes: Ames, Brede. Cotter at long range.
Return burn: day 238. Reserve at arrival home: 9 points.
""", "ames brede burn margin")
f("nav/plan-revised.dat", """
REVISED PLAN (day 232): close pass of Cotter. Return burn: day 247.
Reserve at arrival home: 4 points. Signed I.V. Checked: ______
The check box is empty.
""", "cotter burn margin")
f("nav/tank-log.dat", """
TANK, percent: d1 100, d168 61, d212 55, d217 52, d224 48, d232 45, d247 33.
Plan at day 247: 41.
""", "tank burn")
f("nav/chart-note.txt", """
Teodor's margin note on the Hollin chart: "A position is a promise about the
next position. Break one quietly and you owe them all."
""", "teodor")
f("nav/tracker-manual.txt", """
STAR TRACKER. If readings drift and clear on restart, the head is loose.
Re-seat from outside. Report any drift at once; it is never only once.
""", "tracker")

f("nav/drift-table.dat", """
DRIFT, degrees: d212 0.3, d214 0.4, d217 0.6, d221 0.6, d224 0.9, d238 1.4.
Each value corrected by hand. None reported.
""", "tracker teodor", door="nav")
f("nav/return-solution.dat", """
UNCREWED RETURN (Pim and Teodor, day 250)
Without seven people, their water and the boat, the Anselm can fly herself
home on what is left: patch coolant loop, give the bridge circuit power, fix
position, then from the drive bay:   send burn
It takes a long while. She does not mind. Drive bay code: HOME-4-33.
""", "burn codes coolant boat", door="nav")
f("nav/hand-fixes.dat", """
Teodor's sextant fixes, 61 of them, each timed, each initialled. Not one is
wrong. That is the thing: he was very good at hiding it.
""", "teodor tracker", door="nav")
f("nav/tracker-service.txt", """
SERVICE NOTE (voyage prep): tether clip on the outside kit is old pattern.
Replace before use. Status: deferred. Deferred by: stores, no spare.
""", "tracker clip", door="nav")

f("nav/fix-by-hand.dat", """
POSITION taken from Teodor's last hand fixes. It agrees with the sky to
within a hair. He would want it noted that he checked it twice.
""", "teodor", made="nav-recal:hand")
f("nav/fix-by-tracker.dat", """
POSITION taken from the re-seated tracker. It reads true. It has read true
every watch since day 256.
""", "tracker teodor", made="nav-recal:tracker")
f("nav/incident-by-name.txt", """
INCIDENT RECORD: Navigator Brask did not report a tracker fault for 36 days.
He also repaired it, at cost to himself. Both facts are one record.
""", "teodor cause", made="incident:person")
f("nav/incident-by-fault.txt", """
INCIDENT RECORD: A loose tracker head went unreported in a ship where a
report could cost a rating. Fix the head. Also fix the rule.
""", "cause review", made="incident:fault")

f("eng/readme.txt", """
ENGINEERING
Power, coolant, beacon. The panel keeps Pim's list and everything with teeth.
""", "pim panel list")
f("eng/power-budget.txt", """
BATTERY: enough for the computer and one circuit: LAB or BRIDGE.
See /bin/restore-power.sh. Either can be chosen again from an earlier point.
""", "battery power")
f("eng/beacon-manual.txt", """
BEACON. Long pattern carries a letter as far as Tamber. Short pattern says
only "here I am", and can go on saying it far longer.
""", "beacon tamber")
f("eng/pim-joke.txt", """
Sign on the loop B valve, in Pim's writing: I AM FINE. Under it, smaller: no.
""", "pim coolant")
f("eng/air-report.log", """
Air nominal. CO2 scrubbers asleep. tendd wakes one every third night.
""", "tendd")
f("eng/water-report.log", """
Water: plenty, for nobody. A slow line still runs to the galley tray.
""", "tray tendd")

f("eng/kettle.txt", """
KETTLE: element gone. Deferred. Benedek has been using a pan since day 90
and says nothing, loudly.
""", "benedek pim list")

f("eng/panel-notes.txt", """
PIM'S PANEL NOTES
Loop B patch: there is sealant enough for a flight with no crew. Not with.
Archive core code, because Cal would not tell me and then did: it is what
tendd calls its round: AIR-WATER-HEAT.
""", "codes tendd coolant", door="eng")
f("eng/seal-stock.txt", """
SEALS: spares 1 (used day 244). Ordered before departure: 3. Delivered: 1.
""", "seals", door="eng")
f("eng/deferred-list.txt", """
THE LIST (deferred)
1. Loop B seals (captain, after Cotter)
2. Outside tether clip (stores, no spare)
3. Tracker head bolts (nav, "no fault seen")
4. Kettle
""", "pim seals clip tracker list", door="eng")
f("eng/coolant-schematic.txt", """
Loop A and loop B. B can be PATCHED (drive can run again) or BYPASSED (keeps
the ship warm and quiet, and the drive stays limited). /bin/coolant.sh.
""", "coolant", door="eng")

f("eng/drive-status.txt", """
DRIVE: limited. Needs one sound coolant loop besides A before a long burn.
""", "burn coolant", door="drive")
f("eng/mass-budget.txt", """
REACTION MASS 31 points. Crewed return needs 38. Uncrewed needs 26.
The boat to Tamber needed 0 of ours: it carries its own.
""", "tank boat tamber", door="drive")
f("eng/burn-checklist.txt", """
Bridge powered. Loop patched. Position fixed. Then: send burn.
Pim has added: "and somebody wave."
""", "burn pim", door="drive")

f("eng/patch-report.log", """
Loop B patched. Pressure holds. Drive limit lifted.
""", "coolant seals", made="coolant:patch")
f("eng/bypass-report.log", """
Loop B bypassed. Loop A carries the heat. Quiet, steady, going nowhere.
""", "coolant seals", made="coolant:bypass")
f("eng/beacon-long.cfg", """
BEACON long: carries text. Range: Tamber. Payload slot: one letter.
""", "beacon tamber", made="beacon:long")
f("eng/beacon-short.cfg", """
BEACON short: "ANSELM, here." Battery life: very long indeed.
""", "beacon", made="beacon:short")

f("archive/readme.txt", """
ARCHIVE
Voyage records at rest. The core is locked so that nothing changes by accident.
""", "vault core")
f("archive/sealing-procedure.txt", """
TO SEAL A VOYAGE: open the archive core, then:   send seal
A sealed archive keeps everything and shows nothing until the people in it, or
their families, ask. This is always allowed. It is never the wrong thing.
""", "seal core")

f("archive/standing-order.txt", """
STANDING ORDER, typed by tendd at the captain's request (day 258)
Keep the tray. Keep the letters. Keep the logs. Wait.
To confirm the order: the tray watered, tendd told to keep the watch, then
send standing-order
""", "tendd tray watch", door="core")
f("archive/core-index.txt", """
CORE: 2,114 watch entries, 61 hand fixes, 212 photographs of Cotter, 1 tray
record with leaves counted.
""", "cotter tendd", door="core")
f("archive/crew-recordings.txt", """
A short clip: supper, day 240. Benedek asking who wants the last of the bread.
Six voices say Teo does. Teo laughs.
""", "teodor benedek", door="core")
f("archive/voyage-summary.txt", """
Survey of Hollin: three moons imaged, one found venting. One navigator lost.
Six home. One ship waiting.
""", "hollin cotter", door="core")
f("archive/tendd-journal.txt", """
tendd: day 259. they have gone. air water heat.
tendd: day 300. air water heat. the chart is still on his place.
tendd: day 340. i do not know if keeping is still wanted. i am keeping.
""", "tendd watch chairs", door="core")

f("archive/thawed-box.txt", """
Warmed, the archive's cold box clicks open: the crew's departure photograph.
Seven people, six chairs. Benedek is standing.
""", "chairs benedek", made="heat:archive")
f("archive/cotter-release.txt", """
Cotter images released openly, today, to anyone. Credit line: "the crew of the
Anselm, all seven".
""", "cotter ruta", made="survey-data:publish")
f("archive/cotter-credit.txt", """
Cotter images held for Ruta to publish first, with her chosen first line:
"For T. Brask, who got us there and got us back."
""", "cotter ruta teodor", made="survey-data:credit")
