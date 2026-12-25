"""/tmp and /crew."""

from fs import f

f("tmp/boarding-note.txt", """
BOARDING NOTE, left on the console by the relief crew
The boat from the Anselm reached Tamber relay. Six people came home.
We could not spare time to read her computer then. You are reading it now.
Her name is ORRERY-7. Her battery is low, but it is holding, and it will not
run out while you read. Take what time you like.
Start anywhere. /crew says who was aboard. /bin says what the computer can do.
""", "tamber boat battery")

f("crew/roster.txt", """
ANSELM, survey voyage to Hollin. Seven aboard.
  Ilse Varga      captain
  Teodor Brask    navigator
  Noor Haddad     medic
  Pim Okonjo      engineer
  Ruta Lindqvist  survey scientist
  Cal Ferro       systems
  Benedek Sall    cook and stores
Also aboard: tendd, a small watchkeeping program. Not crew, Cal says.
Noor says it is crew.
""", "crew tendd")

f("crew/varga.txt", """
ILSE VARGA, captain. Third command.
Own words from the voyage form: "I like a plan with a margin in it, and I like
to be the one who decides when to spend the margin."
Beside it, in another hand: she spends it kindly. That is the trouble.
""", "ilse margin")

f("crew/brask.txt", """
TEODOR BRASK, navigator.
Rating: under review after the Ness run, restored before this voyage.
Note to the captain, attached: "I will not get a second review. So there will
be nothing to review." The captain wrote: you are allowed to be wrong, Teo.
""", "teodor review")

f("crew/haddad.txt", """
NOOR HADDAD, medic.
Watches sleep, appetite and tempers. Writes small notes and leaves them where
people will find them. Has been asked, once, to leave fewer.
""", "noor sleep")

f("crew/okonjo.txt", """
PIM OKONJO, engineer.
"Everything on this ship is either fine, or on my list."
The list is in /eng behind the panel. It is long, and honest.
""", "pim list")

f("crew/lindqvist.txt", """
RUTA LINDQVIST, survey scientist.
Has waited eleven years for a close pass of a cold moon. Hollin has three:
Ames, Brede and Cotter. Cotter is the one nobody has seen well.
""", "ruta cotter")

f("crew/ferro.txt", """
CAL FERRO, systems.
Wrote most of /bin. Comments their scripts generously and their mail not at all.
Door codes are not to be written down. Cal has written that down twice.
""", "cal codes")

f("crew/sall.txt", """
BENEDEK SALL, cook and stores.
Keeps the ration count, the birthday list and a tray of green things under a
lamp by the galley. Claims the tray is for flavour.
""", "benedek tray")

f("crew/noor-note.txt", """
A paper note, scanned:
"Whoever needs the medical locker when I am not there: the code is the number
of chairs at the galley table, then the number of us, then tendd's letter.
6-7-T. Yes, six chairs and seven of us. That is the point. Somebody is always
on watch."
""", "noor codes chairs")

f("crew/galley-rota.txt", """
GALLEY ROTA
Mon Benedek. Tue Benedek. Wed Pim (soup, again). Thu Teodor.
Fri Ruta, under protest. Sat Cal. Sun Noor.
Captain washes up. Captain always washes up.
""", "galley chairs")

f("crew/benedek-tray.txt", """
NOTE ON THE LAMP
The tray by the galley: cress, two radish, one stubborn basil.
It will keep if it is watered, and the seeds will keep if it is not.
Either is fine. There is a script for the lamp in /bin (garden.sh).
tendd has been topping it up since we stopped eating there.
""", "benedek tray seeds tendd")

f("crew/tray-sprouts.txt", """
The lamp is on and the line has run.
Under the glass: a row of cress, pale and upright, leaning to the lamp.
The basil has one new leaf. tendd has logged it, with the leaf counted.
""", "tray seeds", made="garden:water")

f("crew/seed-envelope.txt", """
The lamp is off. In the drawer under the tray, a paper envelope in Benedek's
square writing: "For whoever plants next. Cress likes company. So do you."
""", "tray seeds", made="garden:rest")

f("crew/cabin-walkthrough.txt", """
Cabin lights, one by one, on the warm circuit.
Teodor: bunk made, a star chart folded to the Hollin page.
Noor: a jar of paper notes, unused.
Ruta: seven sketches of the same crater.
Every door was left unlocked.
""", "teodor noor ruta", made="heat:cabins")
