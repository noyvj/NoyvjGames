"""Derelict Garden -- the 20 ship rarities. All of them are made up: nothing here is a real plant or a real claim.

Each row: (id, name, needs, shape, colour, note)."""

ROWS = (
    ("verdigris_bell", "Verdigris Bell", "L W A", "bell", "#5fd0b5", "Rings once, very softly, when the deck power comes back."),
    ("hull_moss", "Hull Moss", "W D", "moss", "#6c9a55", "Crept along the seams while nobody was looking."),
    ("lamp_lily", "Lamp Lily", "L W", "lily", "#ffd98a", "Keeps a little light in its cup after the lamp goes off."),
    ("rivet_clover", "Rivet Clover", "S A", "rounds", "#8fc7a1", "Three leaves and a bolt-shaped bud."),
    ("drift_fern", "Drift Fern", "W D", "fern", "#4fb58a", "Its fronds lean toward the stern, whatever you do."),
    ("porthole_poppy", "Porthole Poppy", "L A", "cup", "#f26d5b", "Round as a window and just as curious about outside."),
    ("coil_vine", "Coil Vine", "L S N:hull_moss", "coil", "#a9d65c", "Winds itself around anything that will hold still."),
    ("static_thistle", "Static Thistle", "S A Y:lamp_lily", "spike", "#9aa4f2", "Its tips crackle if a bright flower crowds it."),
    ("ballast_bulb", "Ballast Bulb", "S D", "root", "#b98d5f", "Heavy, patient, and very sure of where down is."),
    ("airlock_orchid", "Airlock Orchid", "W A D", "orchid", "#e3a1f0", "Opens only when the air has been still for a while."),
    ("copper_cress", "Copper Cress", "W S", "rosette", "#d98a4e", "Tastes of pennies, according to the last groundskeeper."),
    ("gyro_daisy", "Gyro Daisy", "L A", "daisy", "#9fd8ff", "Turns a quarter turn every time you look away."),
    ("bulkhead_ivy", "Bulkhead Ivy", "D N:drift_fern", "coil", "#5c8f6a", "Likes company, so long as the company is a fern."),
    ("signal_reed", "Signal Reed", "W A", "blades", "#c4e07a", "Taps out a slow pattern that no one has decoded."),
    ("tidewater_cap", "Tidewater Cap", "W D", "cap", "#7fb3d9", "A cap that stays damp on the driest deck."),
    ("quiet_tulip", "Quiet Tulip", "S D", "cup", "#f2a7c0", "Closes if anyone talks too loudly. Moss is safe."),
    ("gasket_rose", "Gasket Rose", "L W S", "pompom", "#e0556e", "Sealed tight as a bud, then suddenly all petals."),
    ("nebula_nettle", "Nebula Nettle", "A Y:gasket_rose", "spike", "#c08bff", "Glows faintly, and prefers its own corner."),
    ("keel_blossom", "Keel Blossom", "L S A", "star", "#ff9e7a", "Grows right over the ship's keel and nowhere else."),
    ("moss_lantern", "Moss's Lantern", "L N:gasket_rose", "bell", "#ffe27a", "Moss stops and tilts its lamp at this one. Every time."),
)
