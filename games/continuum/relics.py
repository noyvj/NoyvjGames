"""R4-PO-2: the relic hunt. Eight invented keepsakes per era (64), found by tapping a glowing object while looking back
at that era. Pure data and functions, no DOM. Every relic belongs to this settlement and makes no real-world claim."""

# era: ((id, glyph, name, one sentence), ...)
RELICS = {
    "tribal": (
        ("seed_jar", "\U0001F3FA", "Clay seed jar", "A squat jar with a thumb print in the rim, still holding a few grey seeds."),
        ("bone_whistle", "\U0001F3B6", "Bone whistle", "It plays two notes, and the second one always brought the children home."),
        ("ember_horn", "\U0001F525", "Ember horn", "A hollow horn for carrying a live coal from one hearth to the next."),
        ("knot_cord", "\U0001F9F6", "Counting cord", "Every knot is a basket of berries, except one that nobody can explain."),
        ("red_stone", "\U0001FAA8", "Red hearth stone", "It was the first stone laid, and people touched it for luck on the way out."),
        ("reed_mat", "\U0001F9FA", "Woven mat", "Mended so often that none of the first reeds are left in it."),
        ("shell_string", "\U0001F41A", "String of shells", "Passed to whoever kept watch, and passed back at dawn."),
        ("small_boots", "\U0001F462", "Small boots", "Stitched from scraps for a child who grew out of them in one winter."),
    ),
    "agrarian": (
        ("plough_tip", "\U0001F527", "Worn plough tip", "Ground to half its length by one family's fields."),
        ("field_marker", "\U0001FAA7", "Boundary peg", "Notched by two neighbours so that neither could move it unnoticed."),
        ("grain_scoop", "\U0001F944", "Grain scoop", "The granary keeper's scoop, smoothed where the hand sat."),
        ("harvest_doll", "\U0001F33E", "Straw figure", "Made from the last sheaf and set on the granary sill until spring."),
        ("scarecrow_button", "\U0001F518", "Scarecrow's button", "The only part of the old scarecrow the crows did not take."),
        ("water_ladle", "\U0001F4A7", "Ditch ladle", "Used to share out the water, one full ladle each."),
        ("loaf_stamp", "\U0001F35E", "Loaf stamp", "It pressed a little sun into every loaf from the common oven."),
        ("first_tally", "\U0001F4CF", "Harvest tally", "A stick cut with one mark for every good year."),
    ),
    "classical": (
        ("canal_key", "\U0001F511", "Sluice key", "A heavy key that only the water warden was allowed to turn."),
        ("vote_shard", "\U0001F5F3\uFE0F", "Voting shard", "A potsherd scratched with a name and then thought better of."),
        ("street_bell", "\U0001F514", "Market bell", "One ring opened the stalls and two sent everyone home."),
        ("wax_tablet", "\U0001F4DD", "Wax tablet", "A clerk's list of repairs, with the bridge underlined twice."),
        ("mosaic_tile", "\U0001F7E6", "Loose tile", "A blue square from the square's floor, kept by the one who tripped on it."),
        ("lamp_bowl", "\U0001FA94", "Corner lamp", "It burned at the one crossing where people used to lose their way."),
        ("measure_rod", "\U0001F4D0", "Builder's rod", "Every doorway on the old street is exactly as wide as this."),
        ("theatre_token", "\U0001F3AD", "Seat token", "Good for one seat in the open air, rain permitting."),
    ),
    "medieval": (
        ("guild_seal", "\U0001F396\uFE0F", "Guild seal", "Pressed on work that the guild was willing to stand behind."),
        ("well_bucket", "\U0001FAA3", "Iron bucket hoop", "All that is left of the bucket at the public well."),
        ("apprentice_spoon", "\U0001F962", "Apprentice's spoon", "Carved in the first week, badly, and never thrown away."),
        ("night_lantern", "\U0001F3EE", "Watch lantern", "Its holder walked the lanes and called that all was quiet."),
        ("toll_coin", "\U0001FA99", "Bridge toll coin", "Kept by a ferry family who never once had to pay it."),
        ("herb_pouch", "\U0001F33F", "Herb pouch", "Still smells faintly of whatever cured the baker's cough."),
        ("chalk_slate", "\U0001F4CB", "Rota slate", "Who sweeps which lane, rubbed out and rewritten for years."),
        ("tower_weight", "\u2696\uFE0F", "Clock weight", "It drove the tower bell, a little late but faithfully."),
    ),
    "industrial": (
        ("shift_whistle", "\U0001F4EF", "Shift whistle", "The whole street woke to it, and missed it when it stopped."),
        ("brass_gauge", "\U0001F9ED", "Brass gauge", "Its needle is stuck just short of the red mark."),
        ("lunch_tin", "\U0001F96B", "Lunch tin", "Dented on one side, with a name scratched under the lid."),
        ("drain_cover", "\U0001F573\uFE0F", "First drain cover", "The street smelled better the week this went down."),
        ("smoke_glass", "\U0001F453", "Smoked spectacles", "Worn by someone who looked into the furnace for a living."),
        ("union_banner", "\U0001F3F3\uFE0F", "Banner corner", "A stitched scrap from the day the workers asked for a park."),
        ("coal_fern", "\U0001FAB4", "Potted fern", "It survived on a sooty windowsill against all advice."),
        ("tram_ticket", "\U0001F3AB", "Tram ticket", "Punched once and saved as a bookmark."),
    ),
    "digital": (
        ("old_handset", "\U0001F4F1", "Cracked handset", "The last message on it asks who has the spare key."),
        ("transit_pass", "\U0001F4B3", "Transit pass", "Its corner is bent from years of the same morning ride."),
        ("planner_map", "\U0001F5FA\uFE0F", "Marked-up map", "Someone circled an empty lot and wrote the word trees."),
        ("street_sensor", "\U0001F4E1", "Street sensor", "It counted bicycles all night and was rarely thanked."),
        ("reuse_cup", "\U0001F964", "Returnable cup", "Refilled at the same stall often enough to earn a nickname."),
        ("seed_packet", "\U0001F331", "Rooftop seed packet", "Half used, with the planting date written on the back."),
        ("bike_bell", "\U0001F6B2", "Bicycle bell", "Rung twice at the corner where the school gate is."),
        ("data_drive", "\U0001F4BE", "Archive drive", "It holds every photograph from one very long street party."),
    ),
    "space": (
        ("signal_lamp", "\U0001F526", "Signal lamp", "It flashed good night across the gap between two rings."),
        ("mag_boot", "\U0001F97E", "Grip boot", "One boot only, because the other is surely floating somewhere."),
        ("garden_pod", "\U0001F966", "Seed pod", "Sprouted on the first habitat ring and was carried round to every neighbour."),
        ("air_token", "\U0001FAE7", "Air round token", "Whoever held it checked the filters that week."),
        ("window_cloth", "\U0001FA9F", "Window cloth", "Used to wipe the view so that newcomers got a clear first look."),
        ("paper_book", "\U0001F4D6", "One paper book", "Everyone on the ring borrowed it at least once."),
        ("tether_clip", "\U0001F517", "Tether clip", "Polished bright by a child who liked to snap it shut."),
        ("home_soil", "\U0001F9EA", "Vial of soil", "Scooped from beside the old hearth and never opened."),
    ),
    "relay": (
        ("route_bead", "\U0001F52E", "Route bead", "Each holding added one bead, and the string keeps getting longer."),
        ("supply_tag", "\U0001F3F7\uFE0F", "Crate tag", "It says: the far post likes the dried plums."),
        ("relay_bell", "\U0001F6CE\uFE0F", "Arrival bell", "Struck once for every crate that came in whole."),
        ("letter_tube", "\U0001F4EE", "Letter tube", "Drawings from the core's children, rolled up for the outer posts."),
        ("patch_kit", "\U0001F9F0", "Shared patch kit", "Lent out so often that nobody remembers who owned it."),
        ("twin_cup", "\U0001F375", "Paired cup", "Its twin stays at the other end of the line."),
        ("star_chart", "\U0001F30C", "Hand-drawn chart", "The holdings are joined in coloured pencil, with room left for more."),
        ("homeward_key", "\U0001F5DD\uFE0F", "Spare house key", "Sent outward so that anyone coming home could let themselves in."),
    ),
}
ALL_IDS = tuple(f"{era}.{row[0]}" for era, rows in RELICS.items() for row in rows)
_KNOWN = frozenset(ALL_IDS)


def clean(raw):
    """The known relic ids from anything, in the table's order."""
    if not isinstance(raw, list):
        return []
    have = {item for item in raw if isinstance(item, str) and item in _KNOWN}
    return [item for item in ALL_IDS if item in have]


def merge(*lists):
    return clean([item for raw in lists for item in clean(raw)])


def unfound(found, era):
    return [row for row in RELICS.get(era, ()) if f"{era}.{row[0]}" not in found]


def left(found, era):
    return len(unfound(found, era))
