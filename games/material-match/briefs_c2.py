"""Chapter 2: Buildings."""

from brief_kit import brief, part, view
from rules import CLEAR, at_least, at_most, family

CHAPTER_ID = "buildings"
NAME = "Buildings"
BLURB = "The settlement down the valley is putting up new houses and has sent its list."

BRIEFS = (
    brief("b1", "A footing stone", "The new hall stands on four footings, and everything above presses straight down on them.",
          [part("footing", "Footing", [at_least("crush", 100)], art="block")],
          {"footing": "granite"}, "Crushing is the limit here, not pulling. Few materials on the shelf list a crushing figure.",
          views=[view("The geologist", "Granite is rock that cooled slowly underground, mostly quartz, feldspar and mica. It has been carrying weight for a very long time already.", "wp_granite")]),
    brief("b2", "A wall block", "Walls carry less than footings, but each block still has a roof and a storey on it.",
          [part("block", "Wall block", [family("stone"), at_least("crush", 65)], art="block")],
          {"block": "brick"}, "Stone and glass only, then read the crushing figures.",
          views=[view("The builder", "Fired bricks are among the longest-lasting building materials people make. Lay them once.", "wp_brick"),
                 view("The planner", "Whatever you choose, go easy on poured concrete: its cement makes about 8% of the world's carbon dioxide each year.", "wp_concrete")]),
    brief("b3", "A floor joist", "The upstairs floor bounces. The carpenter wants the stiffest timber on the shelf under it.",
          [part("joist", "Joist", [family("wood")], best=("stiffness", "high"), art="rod")],
          {"joist": "oak"}, "Sort by stiffness and look only at the wood family.",
          views=[view("The forester", "Pine is one of the most widely used kinds of timber, if you would rather keep the oak for something else.", "wp_pine")]),
    brief("b4", "A window pane", "The kitchen wants daylight, in a pane that will not sag or wobble in the wind.",
          [part("pane", "Pane", [CLEAR, at_least("stiffness", 30)], art="pane")],
          {"pane": "glass"}, "Several things on the shelf are see-through. Only one of them is stiff enough.",
          views=[view("The recycler", "Glass packaging is readily recycled, reused and refilled. Keep your offcuts.", "wp_glass"),
                 view("The school caretaker", "Polycarbonate is chosen where a clear, tough part is wanted. For a window near a ball game, think about it.", "wp_pc")]),
    brief("b5", "Loft insulation", "Warmth keeps leaving through the roof. The filling must hold it in without weighing the ceiling down.",
          [part("fill", "Filling", [at_most("thermal", 0.1), at_most("density", 450)], art="sheet")],
          {"fill": "cork"}, "Low thermal conductivity AND low density, and both figures have to be listed.",
          views=[view("The forester", "Cork is stripped from the bark of the cork oak, and the tree is not cut down.", "wp_cork")]),
    brief("b6", "A light roof sheet", "The old timbers cannot take much weight. The new roof sheets must be light metal and as stiff as light metal comes.",
          [part("sheet", "Roof sheet", [family("metal"), at_most("density", 3500)], best=("stiffness", "high"), art="sheet")],
          {"sheet": "aluminium"}, "First find the light metals, then compare how stiff they are.",
          views=[view("The recycler", "Recycling scrap aluminium takes about 5% of the energy of making new metal from ore. Ask for recycled sheet.", "wp_alurec")]),
    brief("b7", "A drain pipe", "A pipe that gives a little when the ground moves, without flopping flat in the trench.",
          [part("pipe", "Pipe", [family("plastic"), at_least("stiffness", 0.6), at_most("stiffness", 2.2)], art="pipe")],
          {"pipe": "hdpe"}, "Two limits on the same figure: not too stiff, not too soft.",
          views=[view("The plumber", "HDPE is used for pipes and for sturdy bottles that resist oils. It is what I would reach for.", "wp_hdpe")]),
    brief("b8", "A floor that takes a load", "A slab is strong under weight but cracks when stretched, so bars go inside it to take the pull.",
          [part("slab", "Slab", [family("stone"), at_least("crush", 25), at_most("strength", 2)], art="block"),
           part("bar", "Bar", [family("metal"), at_least("strength", 300), at_least("stiffness", 150)], art="rod")],
          {"slab": "concrete", "bar": "steel"}, "The slab is the one that is weak when pulled. The bar must be strong and stiff.",
          pair=[("differ", "strength", 100)],
          views=[view("The planner", "The cement in concrete makes about 8% of the world's carbon dioxide each year. Pour what is needed and no more.", "wp_concrete"),
                 view("The quartermaster", "Steel is one of the most recycled materials in the world, and cheap on our shelf.", "wp_steel")]),
)
