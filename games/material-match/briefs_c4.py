"""Chapter 4: Clothes and Cloth."""

from brief_kit import brief, part, view
from rules import CLEAR, at_least, at_most, family

CHAPTER_ID = "clothes"
NAME = "Clothes and Cloth"
BLURB = "Winter is coming to the valley, and everyone wants something mended or made."

BRIEFS = (
    brief("c1", "A warm hat lining", "Old Tobin's ears are cold. The lining should let as little heat through as cloth can.",
          [part("lining", "Lining", [family("cloth"), at_most("thermal", 0.055)], art="cloth")],
          {"lining": "wool"}, "Cloth and hide only; low thermal conductivity keeps warmth in.",
          views=[view("The fire warden", "Wool does not melt or drip in a fire; it forms a char that puts itself out.", "wp_wool"),
                 view("The weaver", "A cotton fibre is almost pure cellulose, grown in a field and soft on a forehead.", "wp_cotton")]),
    brief("c2", "A tough boot upper", "Boots for the woodcutter. Something from the cloth shelf that lets a damp foot's heat away.",
          [part("upper", "Upper", [family("cloth"), at_least("thermal", 0.1)], art="shoe")],
          {"upper": "leather"}, "The opposite of a lining: here heat should pass through more readily.",
          views=[view("The campaigner", "Leather is tanned animal skin, and critics say careless tanneries harm people and places nearby. Ask where it was tanned.", "wp_leather")]),
    brief("c3", "Safety glasses", "Clear lenses that will not go soft when a hot chip lands on them.",
          [part("lens", "Lens", [CLEAR, family("plastic"), at_least("heat", 118)], art="pane")],
          {"lens": "polycarbonate"}, "Clear plastics only, then check when each one softens."),
    brief("c4", "A rain boot sole", "A sole that bends with every step and does not tear on a sharp stone.",
          [part("sole", "Sole", [family("plastic"), at_most("stiffness", 0.2), at_least("strength", 8)], art="shoe")],
          {"sole": "rubber"}, "Bendy means low stiffness. It also needs some pulling strength.",
          views=[view("The grower", "Natural rubber starts as latex tapped from the Amazonian rubber tree.", "wp_rubber")]),
    brief("c5", "A cut-proof glove", "The glass cutter needs a glove: very strong, yet not so stiff that the hand cannot close.",
          [part("glove", "Glove", [family("fibre", "cloth"), at_least("strength", 600), at_most("stiffness", 130)], art="cloth")],
          {"glove": "kevlar"}, "Strong, but with an upper limit on stiffness as well.",
          views=[view("The historian", "Kevlar was developed by Stephanie Kwolek at DuPont in 1965.", "wp_kevlar")]),
    brief("c6", "A climbing rope", "A rope for the cliff path that can take the heat of sliding through a metal ring.",
          [part("rope", "Rope", [family("plastic"), at_least("heat", 220), at_least("strength", 30)], art="wire")],
          {"rope": "nylon"}, "Heat and strength together: few plastics have both.",
          views=[view("The historian", "Nylon was the first synthetic thermoplastic polymer to succeed commercially.", "wp_nylon")]),
    brief("c7", "A coat button", "A heavy little button that hangs a flap flat, and can still be stamped with the settlement's mark.",
          [part("button", "Button", [family("metal"), at_least("density", 7000), at_least("hardness", 2), at_most("hardness", 3.5)], art="drop")],
          {"button": "brass"}, "Heavy, not too soft, not too hard. More than one metal will do.",
          views=[view("The bandmaster", "Brass is copper and zinc, long used for musical instruments. A button that rings a little.", "wp_brass")]),
    brief("c8", "A storm jacket", "An outer shell that is strong and shrugs off a warm iron, over a lining that holds the warmth in.",
          [part("shell", "Shell", [family("plastic"), at_least("strength", 30), at_least("heat", 220)], art="cloth"),
           part("lining", "Lining", [family("cloth"), at_most("thermal", 0.055)], art="sheet")],
          {"shell": "nylon", "lining": "cotton"}, "Take the two parts one at a time; they ask for quite different things.",
          views=[view("The weaver", "Cotton or wool will both do inside. Wool does not melt or drip if a spark finds it.", "wp_wool")]),
)
