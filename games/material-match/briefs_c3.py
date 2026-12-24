"""Chapter 3: Station Parts."""

from brief_kit import brief, part, view
from rules import CLEAR, INSULATOR, at_least, at_most, family

CHAPTER_ID = "station"
NAME = "Station Parts"
BLURB = "The relay station overhead has a list of worn parts, and it is picky."

BRIEFS = (
    brief("s1", "A hull plate", "A patch for the outer skin: strong enough to hold pressure, light enough to lift into orbit.",
          [part("plate", "Plate", [family("metal"), at_least("strength", 310), at_most("density", 5500)], art="sheet")],
          {"plate": "titanium"}, "Strong AND light. Most of the strong metals are far too heavy.",
          views=[view("The launch clerk", "Aluminium is lighter still, and recycling it takes about 5% of the energy of new metal. It is just not strong enough for this one.", "wp_alurec")]),
    brief("s2", "A power cable that is not too heavy", "A long run of wire to the far module. It has to carry current well and not drag the boom down.",
          [part("wire", "Wire", [at_least("conductivity", 30), at_most("density", 3500)], art="wire")],
          {"wire": "aluminium"}, "Sort by electrical conductivity, then cross off the heavy ones.",
          views=[view("The electrician", "Copper carries current better, and can be recycled without losing quality. It is also more than three times as heavy.", "wp_copper")]),
    brief("s3", "A furnace viewport", "A window into the station furnace. You must see through it, and it must not soften.",
          [part("port", "Window", [CLEAR, at_least("heat", 740)], art="pane")],
          {"port": "borosilicate"}, "See-through things only, then look at when each one melts or softens.",
          views=[view("The lab technician", "Borosilicate glass copes with sudden changes of temperature, which is why it is used for lab glass and cookware.", "wp_boro")]),
    brief("s4", "A warm-side gasket", "A ring between a hot pipe and its bracket: it must slow the heat and survive it, the hotter the better.",
          [part("ring", "Gasket", [at_most("thermal", 0.33), at_least("heat", 220)], best=("heat", "high"), art="wheel")],
          {"ring": "ptfe"}, "Keep the poor conductors of heat, then pick the one that takes the most heat.",
          views=[view("The environment officer", "PTFE belongs to the PFAS family, chemicals that stay in the environment for a very long time. Use it where it is truly needed.", "wp_ptfe")]),
    brief("s5", "A tether", "A line that holds a suited worker to the hull. It only has to do one thing: not snap.",
          [part("line", "Tether", [at_least("strength", 2000)], art="wire")],
          {"line": "kevlar"}, "Sort by pulling strength and look at the very top."),
    brief("s6", "A boom strut", "A strut for the solar boom: very strong, light, and as stiff as can be so the panels do not wave about.",
          [part("strut", "Strut", [at_least("strength", 1000), at_most("density", 3500)], best=("stiffness", "high"), art="rod")],
          {"strut": "cfrp"}, "Strong and light leaves two. Stiffness decides between them.",
          views=[view("The accountant", "Carbon fibre composite costs more to make. That is why it goes where stiffness for little weight matters.", "wp_cfrp")]),
    brief("s7", "A switch contact and its sleeve", "A contact that passes current freely, in a sleeve that keeps it away from everything else.",
          [part("contact", "Contact", [at_least("conductivity", 48)], art="wire"),
           part("sleeve", "Sleeve", [INSULATOR, family("plastic"), at_least("heat", 118)], art="pipe")],
          {"contact": "copper", "sleeve": "polycarbonate"}, "One part is all about conductivity, the other must be a named insulator that copes with warmth.",
          pair=[("one_conductor",)],
          views=[view("The electrician", "Copper can be recycled without losing quality, so keep the old contacts in the tin.", "wp_copper")]),
    brief("s8", "An airlock seal", "A soft seal that squashes into every gap and lets no stray current across the door.",
          [part("seal", "Seal", [INSULATOR, at_most("stiffness", 0.2)], art="wheel")],
          {"seal": "rubber"}, "Very low stiffness means soft. It also has to be a named insulator.",
          views=[view("The grower", "Natural rubber starts as latex tapped from a living tree.", "wp_rubber")]),
)
