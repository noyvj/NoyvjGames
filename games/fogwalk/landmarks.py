"""Fogwalk -- the forty-eight landmarks of the catalogue, all invented. Each row: (id, rule, family, hue, name, field note).

`family` picks the drawing in art.py. The order is the catalogue's order: four to a valley."""

ROWS = (
    # valley 1
    ("gatewarden_stone", "plain", "stone", 210, "Gatewarden Stone", "A waist-high stone worn smooth where travellers rested a hand on it."),
    ("kettle_well", "plain", "well", 24, "Kettle Well", "The rope is new. Someone still comes here for water."),
    ("three_board_sign", "plain", "sign", 40, "Three-Board Sign", "All three boards point the same way, to a village nobody has found."),
    ("lark_tower", "tall", "tower", 268, "Lark Tower", "Its upper window is only clear when the light comes from two sides."),
    # valley 2
    ("cold_hearth", "plain", "hearth", 12, "Cold Hearth", "A ring of stones and one bent spoon. The ash is years old."),
    ("tipped_cart", "plain", "cart", 32, "Tipped Cart", "One wheel still turns if the wind is right."),
    ("old_yew", "tall", "tree", 140, "Old Yew", "Hollow, and wide enough to sit in. The bark is warm."),
    ("bellpost", "tall", "bell", 48, "Bell Post", "The bell has no clapper. Moths gather inside it."),
    # valley 3
    ("flat_boat", "plain", "boat", 196, "Flat Boat", "Hauled up a long way from any water."),
    ("hill_door", "plain", "door", 20, "Hill Door", "A painted door set in a bank. It does not open and does not need to."),
    ("watchers_post", "tall", "statue", 220, "The Watcher", "A carved figure shading its eyes, looking back toward the gate."),
    ("sheepfold", "wide", "ruin", 34, "Round Sheepfold", "You only see that it is a circle when all of it is lit at once."),
    # valley 4
    ("toadstool_table", "plain", "mushroom", 8, "Toadstool Table", "One cap broad enough to set a cup on. There is a ring where a cup was."),
    ("high_hive", "tall", "hive", 45, "High Hive", "Quiet for the night. It hums if you stand very still."),
    ("weathercock", "tall", "pole", 52, "Weathercock Pole", "The bird faces north whatever the wind does."),
    ("still_pool", "wide", "pool", 204, "Still Pool", "Flat as a plate. The lanterns in it look further away than they are."),
    # valley 5
    ("mile_stone", "plain", "stone", 30, "Ninth Mile Stone", "There are no other mile stones."),
    ("kite_tower", "tall", "tower", 190, "Kite Tower", "Scraps of red cloth are tied to the top rail."),
    ("stepping_ring", "wide", "ring", 280, "Stepping Ring", "Twelve low stones. Walking round them takes exactly one quiet minute."),
    ("sunk_garden", "wide", "garden", 120, "Sunk Garden", "Beds in rows below the grass, still weeded by someone patient."),
    # valley 6
    ("reed_shrine", "plain", "shrine", 90, "Reed Shrine", "A roof the size of a hat, with a button left under it."),
    ("iron_heron", "tall", "statue", 180, "Iron Heron", "Rust has given it a rust-coloured breast."),
    ("threshing_floor", "wide", "ring", 38, "Threshing Floor", "Swept clean. The broom leans at the edge."),
    ("sister_cairns", "twin", "cairn", 215, "Sister Cairns", "Built to the same height, stone for stone. One means nothing without the other."),
    # valley 7
    ("shepherds_crook", "plain", "sign", 16, "Left Crook", "A crook driven upright into the turf, waiting for its owner."),
    ("moon_mast", "tall", "pole", 232, "Moon Mast", "A tall pole with a silver disc. It throws a small second moon on the grass."),
    ("fallen_abbey", "wide", "ruin", 250, "Small Abbey", "Three arches and a floor of clover."),
    ("gate_pillars", "twin", "pillar", 26, "Orphan Gateposts", "A gate with no wall. People walk round it, or through it, out of manners."),
    # valley 8
    ("rain_barrel", "plain", "well", 205, "Rain Barrel", "Full to the brim. A wooden duck floats in it."),
    ("tall_rowan", "tall", "tree", 4, "Red Rowan", "Berries bright as buttons, even now."),
    ("twin_bells", "twin", "bell", 172, "Answering Bells", "One rings very faintly when the other is warmed by light."),
    ("two_boats", "twin", "boat", 350, "Pair of Skiffs", "Painted with the same name, misspelled once."),
    # valley 9
    ("star_tower", "tall", "tower", 225, "Star Tower", "The roof is open. The floor is chalked with circles."),
    ("lily_mere", "wide", "pool", 160, "Lily Mere", "The flowers close as the light reaches them, then open again."),
    ("mirror_stones", "twin", "stone", 300, "Mirror Stones", "Each has a notch where the other has a bump."),
    ("glowcaps", "faint", "mushroom", 150, "Glowcaps", "They give their own green light, so any lantern on them drowns it."),
    # valley 10
    ("broad_oak", "tall", "tree", 100, "Broad Oak", "A swing hangs from it, still."),
    ("lantern_twins", "twin", "shrine", 46, "Two Little Shrines", "One holds a thimble, the other a marble."),
    ("wisp_jar", "faint", "jar", 185, "Wisp Jar", "A stoppered jar with something slow and blue in it."),
    ("night_blooms", "faint", "flower", 290, "Night Blooms", "Open in the dark, shut in the light, unbothered either way."),
    # valley 11
    ("great_wheel", "wide", "wheel", 28, "Sleeping Wheel", "A mill wheel lying flat, grown through with thyme."),
    ("horned_pillars", "twin", "pillar", 265, "Horned Pillars", "Seen together they frame one bright star."),
    ("fox_eyes", "faint", "flower", 18, "Foxfire Stump", "Two small points of light in an old stump. Only rot, and very pretty."),
    ("pale_stone", "faint", "stone", 175, "Pale Stone", "It holds the day's light and gives it back slowly."),
    # valley 12
    ("paired_graves", "twin", "cairn", 330, "The Two Walkers", "Cairns for two who walked this valley first. Their lanterns are long out."),
    ("sleeping_hive", "faint", "hive", 70, "Glow Hive", "The comb shines faintly. The bees do not mind the dark."),
    ("sunken_bell", "faint", "bell", 200, "Drowsing Bell", "Half in the turf, and lit from inside by nothing you can find."),
    ("last_lamp", "faint", "jar", 55, "The First Lantern", "Still burning, very low, where the first walker set it down."),
)
BY_ID = {r[0]: {"id": r[0], "rule": r[1], "family": r[2], "hue": r[3], "name": r[4], "note": r[5]} for r in ROWS}
IDS = tuple(r[0] for r in ROWS)
TOTAL = len(ROWS)
PER_VALLEY = 4

RULE_WORD = {"plain": "Plain", "tall": "Tall", "wide": "Wide", "twin": "Twin", "faint": "Faint"}
RULE_GLYPH = {"plain": "●", "tall": "▲", "wide": "◎", "twin": "⁑", "faint": "◌"}
RULE_TEXT = {
    "plain": "Light its square.",
    "tall": "Have two lights on it at once. The gate counts as one.",
    "wide": "Have the whole 3 by 3 around it lit at the same time.",
    "twin": "Two squares: have both lit at the same time.",
    "faint": "Keep its own square dark, with the squares on two opposite sides of it lit.",
}


def count(rule):
    return sum(1 for r in ROWS if r[1] == rule)
