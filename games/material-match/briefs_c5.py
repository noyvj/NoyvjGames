"""Chapter 5: Everyday Things. Mostly two parts at once."""

from brief_kit import brief, part, view
from rules import CLEAR, INSULATOR, at_least, at_most, family

CHAPTER_ID = "everyday"
NAME = "Everyday Things"
BLURB = "Small orders from neighbours. Most of them are two things at once."

BRIEFS = (
    brief("e1", "A griddle like Gran's", "Gran's was poured in one piece, not rolled. It should pass heat at a steady pace, stand a fierce fire, and nobody will ever pull on it.",
          [part("pan", "Griddle", [family("metal"), at_least("heat", 1000), at_least("thermal", 40), at_most("thermal", 75), at_most("strength", 200)], art="pot")],
          {"pan": "cast_iron"}, "Two metals pass heat at about that pace. Only one of them is weak enough when pulled.",
          views=[view("The smith", "Cast iron is brittle: drop it on stone and it may crack where steel would only dent.", "wp_castiron")]),
    brief("e2", "A kitchen sink", "A metal basin that does not snatch the warmth out of the washing-up water.",
          [part("basin", "Basin", [family("metal"), at_most("thermal", 18)], art="pot")],
          {"basin": "stainless"}, "Among the metals, look for the poorest at passing heat.",
          views=[view("The plumber", "The chromium in stainless steel makes a film that heals itself where oxygen reaches it. A wet basin suits it.", "wp_stainless")]),
    brief("e3", "A pair of chopsticks", "Thin, strong sticks of something that grows, that will not snap on a heavy dumpling.",
          [part("sticks", "Chopsticks", [family("wood"), at_least("strength", 300)], art="rod")],
          {"sticks": "bamboo"}, "Sort the wood and plant family by pulling strength.",
          views=[view("The gardener", "Bamboos include some of the fastest-growing plants in the world. Cut one and it is soon replaced.", "wp_bamboo")]),
    brief("e4", "A cold frame for seedlings", "A wooden frame that keeps the warmth in, under a clear plastic lid that stays as flat as a plastic lid can.",
          [part("frame", "Frame", [family("wood"), at_least("strength", 30), at_most("thermal", 0.33)], art="block"),
           part("lid", "Lid", [CLEAR, family("plastic")], best=("stiffness", "high"), art="pane")],
          {"frame": "pine", "lid": "acrylic"}, "Any wood with every figure listed will frame it. The lid wants the stiffest clear plastic.",
          views=[view("The historian", "Acrylic made the clear nose of the B-17 bomber possible. It can surely manage a lettuce.", "wp_pmma")]),
    brief("e5", "A kettle", "A body that hands the fire's heat to the water, and a handle that does not hand it to you.",
          [part("body", "Body", [family("metal"), at_least("thermal", 200)], art="pot"),
           part("handle", "Handle", [INSULATOR, at_least("heat", 118), at_most("thermal", 0.15)], art="rod")],
          {"body": "copper", "handle": "rubber"}, "The two parts want opposite things from the same column of figures.",
          pair=[("differ", "thermal", 1000)],
          views=[view("The recycler", "Copper can be recycled without losing quality, so a worn-out kettle is worth keeping.", "wp_copper")]),
    brief("e6", "A reading lamp", "A base heavy enough not to tip, under a stiff clear shade.",
          [part("base", "Base", [family("metal"), at_least("density", 5500)], art="lamp"),
           part("shade", "Shade", [CLEAR, family("stone"), at_least("stiffness", 30)], art="pane")],
          {"base": "brass", "shade": "glass"}, "Plenty of metals are heavy enough. The shade has to be stiff and see-through.",
          views=[view("The bandmaster", "Brass is copper and zinc, long used for musical instruments. It looks well on a desk.", "wp_brass")]),
    brief("e7", "A bicycle", "A frame that is very strong, very light and does not bow under a rider, on tyres that squash over every stone.",
          [part("frame", "Frame", [at_least("strength", 1000), at_most("density", 3500), at_least("stiffness", 130)], art="rod"),
           part("tyre", "Tyre", [family("plastic"), at_most("stiffness", 0.2)], art="wheel")],
          {"frame": "cfrp", "tyre": "rubber"}, "Three limits on the frame leave one material. The tyre only has to be very soft.",
          views=[view("The accountant", "Carbon fibre composite costs more to make. Steel rides fine, if you can put up with the weight.", "wp_cfrp")]),
    brief("e8", "A non-stick pan", "A light metal pan that spreads heat quickly, lined with a plastic that will not soften over the flame.",
          [part("body", "Pan", [family("metal"), at_least("thermal", 200)], art="pot"),
           part("lining", "Lining", [INSULATOR, family("plastic"), at_least("heat", 290)], art="sheet")],
          {"body": "aluminium", "lining": "ptfe"}, "Very few plastics stay solid at the heat asked for.",
          views=[view("The environment officer", "PTFE belongs to the PFAS family, which stays in the environment for a very long time. A bare iron pan is the other road.", "wp_ptfe"),
                 view("The recycler", "Recycled aluminium takes about 5% of the energy of new metal, if you can get it.", "wp_alurec")]),
)
