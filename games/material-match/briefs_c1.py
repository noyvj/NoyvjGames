"""Chapter 1: Tools."""

from brief_kit import brief, part, view
from rules import INSULATOR, at_least, at_most, family

CHAPTER_ID = "tools"
NAME = "Tools"
BLURB = "The bench at Rook Workshop needs its tools back."

BRIEFS = (
    brief("t1", "A hammer head", "Maren's hammer lost its head somewhere near the airlock. The blow comes from weight, and it must not dent.",
          [part("head", "Hammer head", [at_least("density", 5500), at_least("hardness", 3.5)], art="hammer")],
          {"head": "steel"}, "Hardness is the fussy one here: few heavy materials are listed hard enough.",
          views=[view("The quartermaster", "Steel is cheap on our shelf, and it is one of the most recycled materials in the world. Take it.", "wp_steel"),
                 view("The toolmaker", "Tungsten is listed harder than steel, 7.5 on the Mohs scale against 4 to 4.5. A dear head that will not mark.", "wp_tungsten")]),
    brief("t2", "A boring bar that must not flex", "The lathe chatters because the old bar bends. This one has to stay straight.",
          [part("bar", "Boring bar", [at_least("stiffness", 225)], art="rod")],
          {"bar": "tungsten"}, "Stiffness is the only limit. Sort the shelf by it and look at the top."),
    brief("t3", "A chisel that keeps its edge", "Kofi wants a metal chisel that stays sharp and does not tire the wrist.",
          [part("blade", "Chisel blade", [family("metal"), at_least("hardness", 5)], best=("density", "low"), art="blade")],
          {"blade": "titanium"}, "Find the hard metals first, then ask which of them weighs less.",
          views=[view("The medic", "Titanium is one of the metals the body tolerates best, if this chisel ever goes near surgery.", "wp_titanium"),
                 view("The toolmaker", "Tungsten is harder still, 7.5 against 6, if you do not mind a chisel over four times as heavy.", "wp_tungsten")]),
    brief("t4", "A soldering iron tip", "Heat has to get from the element to the joint before your arm gets tired.",
          [part("tip", "Iron tip", [at_least("thermal", 300)], art="rod")],
          {"tip": "copper"}, "Only one thing matters: how readily heat passes through it.",
          views=[view("The recycler", "Copper can be recycled without losing quality, so an old tip is never wasted.", "wp_copper")]),
    brief("t5", "A file handle", "A wooden handle, as light as it can be while still taking a firm grip without snapping.",
          [part("handle", "Handle", [family("wood"), at_least("strength", 30), at_most("thermal", 0.33)], best=("density", "low"), art="rod")],
          {"handle": "pine"}, "Stay in the wood family, then look for the lightest one with every figure listed."),
    brief("t6", "A drill body", "A metal casing that keeps its shape, and weighs as little as a metal can.",
          [part("body", "Casing", [family("metal"), at_least("stiffness", 30)], best=("density", "low"), art="block")],
          {"body": "magnesium"}, "Among the metals that are stiff enough, density decides it.",
          views=[view("The recycler", "Aluminium is about half as heavy again, but recycling it takes about 5% of the energy of making it new.", "wp_alurec")]),
    brief("t7", "A plumb bob", "To hang a true vertical line: very dense, and soft enough to reshape if it gets knocked.",
          [part("bob", "Weight", [at_least("density", 10000), at_most("hardness", 2)], art="drop")],
          {"bob": "lead"}, "Very dense AND soft: two limits pull in different directions, and one material sits in both.",
          views=[view("The health officer", "Lead is poisonous and has been phased out of many uses. A bob nobody handles much is one thing; a toy is another.", "wp_lead")]),
    brief("t8", "A wrench with a safe grip", "A jaw that will not break, and a grip that keeps a live wire from your hand.",
          [part("jaw", "Jaw", [family("metal"), at_least("strength", 600)], art="blade"),
           part("grip", "Grip", [INSULATOR, family("plastic")], art="rod")],
          {"jaw": "stainless", "grip": "rubber"}, "The jaw is about pulling strength; the grip about being an insulator.",
          pair=[("differ", "stiffness", 5)],
          views=[view("The metalworker", "Stainless steel's chromium film heals itself where oxygen reaches it, so a jaw left damp survives.", "wp_stainless"),
                 view("The grower", "Natural rubber starts as latex tapped from a living tree.", "wp_rubber")]),
)
