"""/log: the captain's and the watch log, by ship day."""

from fs import f


def day(number, text, tags="", **more):
    f("log/day-%03d.log" % number, "DAY %d\n%s" % (number, text.strip("\n")), tags, **more)


day(1, """
Departure from Tamber relay. Seven aboard, stores full, tank at 100.
Benedek counted the chairs and said there are six. Nobody minded.
""", "tamber chairs")
day(30, """
Settled. Watches in pairs. tendd started on the night rounds: air, water,
heat, and a line in its own journal saying all three are where we left them.
""", "tendd")
day(77, """
Ruta lectured on Cotter at supper. Twenty minutes. Teodor asked one question
and the answer was another twenty minutes.
""", "ruta cotter")
day(140, """
Hollin is a disc now. Banded, and very quiet. Captain: all plans hold.
Return burn window pencilled for day 238.
""", "hollin burn")
day(168, """
Ames pass. Good images. Tank at 61, two points under plan.
Pim says two points is nothing. Teodor says it is two points.
""", "ames tank")
day(183, """
Brede pass. Ruta did not sleep. Noor put a note on her screen: eat.
""", "brede noor")
day(196, """
Pim flagged the seals on coolant loop B: worn, not leaking. Spares for one
repair aboard. Captain: log it, do it after Cotter.
""", "seals coolant pim")
day(203, """
Quiet day. Cal rewrote the mail filter. Benedek made bread that stayed up.
""", "cal mail")
day(212, """
Star tracker reading 0.3 degrees off at the watch change. Cleared on restart.
Nothing further. (T.B.)
""", "tracker teodor")
day(214, """
Small trim burn to hold the line. Routine. (T.B.)
""", "tracker burn")
day(217, """
Second trim. Tank at 52. Routine. (T.B.)
""", "tank burn")
day(219, """
Cal changed the navigation vault code after Benedek used it to hide a cake.
The new code is the day we left, the relay's lamp colour and the tracker's
part number ending: 001-AMBER-44. Cal asks that this not be written here.
""", "codes cal vault")
day(224, """
Third trim. Captain asked about the tank. Navigator: geometry of the approach,
expected. (Entered by I.V. from what she was told.)
""", "tank teodor ilse")
day(229, """
Noor spoke to the captain about Teodor's hours. He is at the chart table past
two most nights. Captain: let him work, he is careful.
""", "noor teodor sleep")
day(231, """
Cotter seen at long range: a bright seam across the ice, perhaps venting.
Ruta asks for a close pass. It moves the return burn from day 238 to day 247.
""", "cotter ruta burn")
day(232, """
Captain's decision: yes to Cotter. "The tank has the margin for it."
Pim: does it? Captain: navigator says yes. Teodor did not say no.
""", "cotter margin ilse")
day(240, """
Cotter pass. The seam is real and it breathes: a plume of fine frost, lit
from the side. The whole crew at the windows. Nobody spoke for a minute.
""", "cotter ruta")
day(244, """
Coolant loop B opened at the seal. Contained. Drive limited until repaired.
Repair used the one spare. Loop A now running alone.
""", "coolant seals")
day(247, """
Burn window passed with the drive still limited. New window computed.
The tank will not reach it. Captain asked for the true figures. All of them.
""", "burn tank ilse")
day(248, """
Teodor gave the figures: tracker drift since day 212, hand fixes, three trims
he called routine. He did not look up once. The captain heard him out and
then said: and I moved the burn nine days. Both go in the log.
""", "teodor ilse tracker")
day(250, """
Pim and Teodor at the chart table all night. Pim: she can fly herself home
if nobody is in her. Teodor wrote it up and checked it, then checked it again.
""", "pim teodor burn")
day(251, """
The ship cannot get all of us home. The boat can: it is light. It needs one
true fix from the tracker to aim for Tamber. Pim is building the plan.
""", "boat tamber tracker")
day(256, """
Teodor went out to re-seat the tracker head. He seated it. The fix is true.
He did not come back in. The tether had parted at the old clip.
We stayed at the windows a long time.
""", "teodor tracker boat")
day(257, """
We packed. Noor set his place at the table. Ruta put the Hollin chart on it.
""", "noor ruta teodor")
day(258, """
Boat away with six. Ship left in low power. tendd told to keep what it can.
ORRERY-7, if someone reads this: we were not careless. We were several small
things, each of us. Be kind about it.
I. Varga
""", "boat tendd ilse")

f("log/bridge-recorder.log", """
BRIDGE RECORDER, woken by the restored circuit (day 232, transcript)
VARGA: Teo. Honestly. Is the margin there?
BRASK: (a long pause) On the figures, yes.
VARGA: Then that is a yes.
BRASK: On the figures.
""", "margin teodor ilse", made="restore-power:bridge")

f("log/handover-page.log", """
HANDOVER PAGE, added to the log by you
To the relief crew and whoever follows: the logbook is open. Nothing has been
cut. Read the whole of it before you read any one line of it.
To hand it over:   send logbook
""", "logbook relief", made="logbook:open")

f("log/held-page.log", """
HELD PAGE
The logbook stays closed on this terminal for now. Nothing is erased. Some
things can wait until the people in them have been asked.
""", "logbook relief", made="logbook:hold")

f("log/tendd-watch.log", """
tendd: you asked me to keep the watch.
tendd: air is where they left it. water is where they left it.
tendd: heat is a little under. i am minding it.
""", "tendd watch", made="tendd-notice:keep")

f("log/tendd-rest.log", """
tendd: you told me the watch is over.
tendd: i have written one last line for each room.
tendd: thank you for telling me. nobody had yet.
""", "tendd watch", made="tendd-notice:release")
