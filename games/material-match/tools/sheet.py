"""Material Match -- where every number on the shelf comes from. One line per value: the page, the row (or a pattern for
a value given in a sentence) and the column. tools/build_materials.py reads the pages and writes tools/sources_sheet.json
(the raw text of each value, dated) and materials.json (what the game loads). No number is typed here."""

ET = "https://www.engineeringtoolbox.com/"
WP = "https://en.wikipedia.org/wiki/"

# source id -> (publisher, page title as shown to the player, address)
PAGES = {
    "et_young": ("Engineering ToolBox", "Young's Modulus of Elasticity", ET + "young-modulus-d_417.html"),
    "et_melt": ("Engineering ToolBox", "Melting Temperatures of Metals", ET + "melting-temperature-metals-d_860.html"),
    "et_metals": ("Engineering ToolBox", "Metals and Alloys: Densities", ET + "metal-alloys-densities-d_50.html"),
    "et_solids": ("Engineering ToolBox", "Densities of Solids", ET + "density-solids-d_1265.html"),
    "et_wood": ("Engineering ToolBox", "Density of Wood Species", ET + "wood-density-d_40.html"),
    "et_cond": ("Engineering ToolBox", "Thermal Conductivity of Common Materials", ET + "thermal-conductivity-d_429.html"),
    "et_condm": ("Engineering ToolBox", "Thermal Conductivity of Metals and Alloys", ET + "thermal-conductivity-metals-d_858.html"),
    "et_res": ("Engineering ToolBox", "Resistivity and Conductivity", ET + "resistivity-conductivity-d_418.html"),
    "et_crush": ("Engineering ToolBox", "Compression and Tension Strength", ET + "compression-tension-strength-d_1352.html"),
    "et_poly": ("Engineering ToolBox", "Polymers: Physical Properties", ET + "polymer-properties-d_1222.html"),
    "wp_young": ("Wikipedia", "Young's modulus", WP + "Young%27s_modulus"),
    "wp_uts": ("Wikipedia", "Ultimate tensile strength", WP + "Ultimate_tensile_strength"),
    "wp_specific": ("Wikipedia", "Specific strength", WP + "Specific_strength"),
    "wp_conductivities": ("Wikipedia", "List of thermal conductivities", WP + "List_of_thermal_conductivities"),
    "wp_resistivity": ("Wikipedia", "Electrical resistivity and conductivity", WP + "Electrical_resistivity_and_conductivity"),
    "wp_insulator": ("Wikipedia", "Insulator (electricity)", WP + "Insulator_(electricity)"),
    "wp_mohs": ("Wikipedia", "Mohs scale", WP + "Mohs_scale"),
    "wp_fibre": ("Wikipedia", "Natural fiber", WP + "Natural_fiber"),
    "wp_aluminium": ("Wikipedia", "Aluminium", WP + "Aluminium"),
    "wp_alurec": ("Wikipedia", "Aluminium recycling", WP + "Aluminium_recycling"),
    "wp_titanium": ("Wikipedia", "Titanium", WP + "Titanium"),
    "wp_magnesium": ("Wikipedia", "Magnesium", WP + "Magnesium"),
    "wp_copper": ("Wikipedia", "Copper", WP + "Copper"),
    "wp_brass": ("Wikipedia", "Brass", WP + "Brass"),
    "wp_steel": ("Wikipedia", "Steel", WP + "Steel"),
    "wp_stainless": ("Wikipedia", "Stainless steel", WP + "Stainless_steel"),
    "wp_castiron": ("Wikipedia", "Cast iron", WP + "Cast_iron"),
    "wp_lead": ("Wikipedia", "Lead", WP + "Lead"),
    "wp_tungsten": ("Wikipedia", "Tungsten", WP + "Tungsten"),
    "wp_granite": ("Wikipedia", "Granite", WP + "Granite"),
    "wp_concrete": ("Wikipedia", "Concrete", WP + "Concrete"),
    "wp_brick": ("Wikipedia", "Brick", WP + "Brick"),
    "wp_sodalime": ("Wikipedia", "Soda-lime glass", WP + "Soda%E2%80%93lime_glass"),
    "wp_boro": ("Wikipedia", "Borosilicate glass", WP + "Borosilicate_glass"),
    "wp_glass": ("Wikipedia", "Glass", WP + "Glass"),
    "wp_oak": ("Wikipedia", "Oak", WP + "Oak"),
    "wp_pine": ("Wikipedia", "Pine", WP + "Pine"),
    "wp_cork": ("Wikipedia", "Cork (material)", WP + "Cork_(material)"),
    "wp_bamboo": ("Wikipedia", "Bamboo", WP + "Bamboo"),
    "wp_pmma": ("Wikipedia", "Poly(methyl methacrylate)", WP + "Poly(methyl_methacrylate)"),
    "wp_pc": ("Wikipedia", "Polycarbonate", WP + "Polycarbonate"),
    "wp_nylon": ("Wikipedia", "Nylon", WP + "Nylon"),
    "wp_nylon66": ("Wikipedia", "Nylon 66", WP + "Nylon_66"),
    "wp_hdpe": ("Wikipedia", "High-density polyethylene", WP + "High-density_polyethylene"),
    "wp_ptfe": ("Wikipedia", "Polytetrafluoroethylene", WP + "Polytetrafluoroethylene"),
    "wp_rubber": ("Wikipedia", "Natural rubber", WP + "Natural_rubber"),
    "wp_cotton": ("Wikipedia", "Cotton", WP + "Cotton"),
    "wp_wool": ("Wikipedia", "Wool", WP + "Wool"),
    "wp_leather": ("Wikipedia", "Leather", WP + "Leather"),
    "wp_kevlar": ("Wikipedia", "Kevlar", WP + "Kevlar"),
    "wp_cfrp": ("Wikipedia", "Carbon-fiber reinforced polymer", WP + "Carbon-fiber_reinforced_polymer"),
}


def c(page, row, col=1, scale=1.0, note="", key=0):
    """A table cell: the first row of `page` whose cell `key` is exactly `row` and whose cell `col` holds a number."""
    return {"page": page, "row": row, "col": col, "key": key, "scale": scale, "note": note}


def s(page, pattern, scale=1.0, note=""):
    """A value given in a sentence or a box: `pattern` is searched in the page's text; group 1 is the value."""
    return {"page": page, "pattern": pattern, "scale": scale, "note": note}


def ohm(page, row, col=1, note="worked out from the source's resistivity"):
    """An electrical conductivity in million siemens per metre, from a resistivity written like 2.65x10^-8."""
    return {"page": page, "row": row, "col": col, "key": 0, "scale": 1.0, "note": note, "resistivity": True}


def mohs(row, note=""):
    return c("wp_mohs", row, col=0, key=1, note=note)


PLASTIC = mohs("Plastic", "the source gives one figure for plastics in general")
OVEN = "for oven-dry wood; damp wood conducts a little"

# material id -> {property: spec}. density kg/m3, stiffness GPa, strength (tensile) MPa, crush (compression) MPa,
# hardness Mohs, heat (melts or softens) C, thermal W/m.K, conductivity MS/m.
NUMBERS = {
    "aluminium": {"density": c("et_metals", "Aluminum"), "stiffness": c("et_young", "Aluminum"), "strength": c("et_young", "Aluminum", 2),
                  "hardness": s("wp_aluminium", r"Mohs hardness \| ([\d.]+)"), "heat": c("et_melt", "Aluminum"),
                  "thermal": c("wp_conductivities", "Aluminium"), "conductivity": ohm("et_res", "Aluminum")},
    "titanium": {"density": c("et_metals", "Titanium"), "stiffness": c("wp_young", "Titanium (22Ti)"), "strength": c("wp_specific", "Titanium"),
                 "hardness": s("wp_titanium", r"Mohs hardness \| ([\d.]+)"), "heat": c("et_melt", "Titanium"),
                 "thermal": s("wp_titanium", r"Thermal conductivity \| ([\d.]+) W"), "conductivity": ohm("et_res", "Titanium")},
    "magnesium": {"density": c("et_metals", "Magnesium alloy AZ31B"), "stiffness": c("wp_young", "Magnesium alloy"),
                  "strength": c("wp_specific", "Magnesium alloy"), "heat": c("et_melt", "Magnesium Alloy"),
                  "thermal": c("et_condm", "Magnesium alloy AZ31B", 2), "conductivity": ohm("et_res", "Magnesium alloy AZ31B")},
    "copper": {"density": c("et_metals", "Copper"), "stiffness": c("et_young", "Copper"), "strength": c("et_young", "Copper", 2),
               "hardness": s("wp_copper", r"Mohs hardness \| ([\d.]+)"), "heat": c("et_melt", "Copper"),
               "thermal": c("wp_conductivities", "Copper"), "conductivity": ohm("et_res", "Copper")},
    "brass": {"density": c("et_metals", "Brass - rolled and drawn"), "stiffness": c("et_young", "Brass"), "strength": c("et_young", "Brass", 2),
              "hardness": mohs("Brass"), "heat": c("et_melt", "Yellow Brass"),
              "thermal": c("et_condm", "Copper - Brass (Yellow Brass) (70% Cu, 30% Zn)", 2), "conductivity": ohm("et_res", "Brass - 63% Cu")},
    "steel": {"density": c("et_metals", "Steel"), "stiffness": c("et_young", "Steel, Structural ASTM-A36"),
              "strength": c("et_young", "Steel, Structural ASTM-A36", 2), "hardness": mohs("Ordinary steel"), "heat": c("et_melt", "Steel, Carbon"),
              "thermal": c("et_condm", "Steel - Carbon, 0.5% C", 2), "conductivity": ohm("et_res", "Mild steel")},
    "stainless": {"density": c("et_metals", "Stainless Steel"), "stiffness": c("et_young", "Steel, stainless AISI 302"),
                  "strength": c("et_young", "Steel, stainless AISI 302", 2), "heat": c("et_melt", "Steel, Stainless"),
                  "thermal": c("et_condm", "Steel - Stainless, Type 304", 2),
                  "conductivity": s("et_res", r"Stainless steel \|  \|  \| (10\^6)", 1.0, "the source gives about a million S/m")},
    "cast_iron": {"density": c("et_metals", "Cast iron"), "stiffness": c("et_young", "Grey Cast Iron"),
                  "strength": c("et_young", "Cast Iron 4.5% C, ASTM A-48", 2), "heat": c("et_melt", "Iron, Gray Cast"),
                  "thermal": c("et_condm", "Iron - Cast", 2), "conductivity": ohm("et_res", "Cast iron")},
    "lead": {"density": c("et_metals", "Lead"), "stiffness": c("et_young", "Lead"), "strength": c("wp_uts", "Lead", 3),
             "hardness": s("wp_lead", r"Mohs hardness \| ([\d.]+)"), "heat": c("et_melt", "Lead"),
             "thermal": s("wp_lead", r"Thermal conductivity \| ([\d.]+) W"), "conductivity": ohm("et_res", "Lead")},
    "tungsten": {"density": c("et_metals", "Tungsten"), "stiffness": c("et_young", "Tungsten (W)"), "strength": c("wp_uts", "Tungsten", 2),
                 "hardness": s("wp_tungsten", r"Mohs hardness \| ([\d.]+)"), "heat": c("et_melt", "Tungsten"),
                 "thermal": s("wp_tungsten", r"Thermal conductivity \| ([\d.]+) W"), "conductivity": ohm("et_res", "Tungsten")},
    "granite": {"density": c("et_solids", "Granite", scale=1000), "stiffness": c("et_young", "Granite"),
                "strength": c("et_crush", "Granite", 4), "crush": c("et_crush", "Granite", 2),
                "heat": s("wp_granite", r"melting temperature of dry granite at ambient pressure is (\d+.\d+)"),
                "thermal": c("et_cond", "Granite")},
    "concrete": {"density": c("et_solids", "Concrete, dense", scale=1000), "stiffness": c("et_young", "Concrete"),
                 "strength": c("et_crush", "Portland Concrete, 28 days old", 4), "crush": c("et_crush", "Portland Concrete, 28 days old", 2),
                 "thermal": c("et_cond", "Concrete, dense")},
    "brick": {"density": c("et_solids", "Brick", scale=1000), "strength": c("et_crush", "Bricks, hard", 4),
              "crush": c("et_crush", "Bricks, hard", 2), "thermal": c("et_cond", "Brickwork, common (Building Brick)")},
    "glass": {"density": c("et_solids", "Glass, common", scale=1000), "stiffness": c("et_young", "Glass"), "strength": c("wp_uts", "Glass, annealed", 2),
              "crush": c("et_young", "Glass", 2), "hardness": mohs("Glass"),
              "heat": s("wp_sodalime", r"Glass transition temperature, Tg \| (\d+)"), "thermal": c("et_cond", "Glass, window")},
    "borosilicate": {"density": c("et_solids", "Glass, Pyrex", scale=1000),
                     "heat": s("wp_boro", r"softening point [^.]*?of type 7740 Pyrex is (\d+)"), "thermal": c("et_cond", "Pyrex glass")},
    "oak": {"density": c("et_wood", "Oak"), "stiffness": c("et_young", "Oak Wood (along grain)"), "strength": c("wp_specific", "Oak"),
            "hardness": mohs("Hardwood", "the source gives one figure for hardwood"), "thermal": c("et_cond", "Timber, oak")},
    "pine": {"density": c("et_wood", "Pine, Scots"), "stiffness": c("et_young", "Pine Wood (along grain)"),
             "strength": c("et_young", "Pine Wood (along grain)", 2), "thermal": c("et_cond", "Timber, red pine")},
    "cork": {"density": c("et_solids", "Cork", scale=1000), "thermal": c("et_cond", "Cork")},
    "bamboo": {"density": c("et_wood", "Bamboo"), "strength": c("wp_uts", "Bamboo fiber", 2, note="the figure is for bamboo fibre")},
    "acrylic": {"density": c("et_solids", "Acrylic", scale=1000), "stiffness": c("et_young", "Acrylic"), "strength": c("et_young", "Acrylic", 2),
                "hardness": PLASTIC, "heat": s("wp_pmma", r"glass transition temperature \(Tg\) of atactic PMMA is (\d+)"),
                "thermal": c("et_cond", "Acrylic")},
    "polycarbonate": {"density": c("et_solids", "PC - poly carbonate", scale=1000), "stiffness": c("et_young", "Polycarbonates"),
                      "strength": c("et_young", "Polycarbonates", 2), "hardness": PLASTIC,
                      "heat": s("wp_pc", r"Glass transition temperature \(Tg\) \| (\d+)"), "thermal": c("et_cond", "Polycarbonate")},
    "nylon": {"density": c("et_solids", "Nylon 6,6", scale=1000), "stiffness": c("wp_young", "Nylon 66"), "strength": c("et_young", "Nylon-66", 2),
              "hardness": PLASTIC, "heat": s("wp_nylon66", r"Melting point \| (\d+)"), "thermal": c("et_cond", "Nylon 6, Nylon 6/6")},
    "hdpe": {"density": c("et_solids", "HDPE - (PEH) - high density poly ethylene", scale=1000),
             "stiffness": c("et_young", "Polyethylene HDPE (high density)"), "strength": c("et_young", "Polyethylene HDPE (high density)", 2),
             "hardness": PLASTIC, "heat": s("wp_hdpe", r"Melting point \| ([\d.]+)"), "thermal": c("et_cond", "Polyethylene high density, PEH")},
    "ptfe": {"density": c("et_solids", "PTFE - poly tetra fluoro ethylene, Teflon", scale=1000),
             "stiffness": c("et_young", "Polytetrafluoroethylene (PTFE)"), "strength": c("et_poly", "PTFE (fluoropolymer)", 2),
             "heat": s("wp_ptfe", r"Melting point \| (\d+)"), "thermal": c("et_cond", "Polytetrafluoroethylene (PTFE)")},
    "rubber": {"density": c("et_solids", "Rubber, pure gum", scale=1000), "stiffness": c("et_young", "Rubber, small strain"),
               "strength": c("wp_specific", "Rubber"), "heat": s("wp_rubber", r"Rubber begins to melt at approximately (\d+)"),
               "thermal": c("et_cond", "Rubber, natural")},
    "cotton": {"density": s("wp_cotton", r"Density \| ([\d.]+.[\d.]+) g/cm", 1000, "of the fibre itself, not of woven cloth"),
               "strength": c("et_young", "Cellulose, cotton, wood pulp and regenerated", 2), "thermal": c("et_cond", "Cotton")},
    "wool": {"stiffness": c("wp_fibre", "Wool", 2, note="of the fibre"), "strength": c("wp_fibre", "Wool", 3, note="of the fibre"),
             "thermal": c("et_cond", "Sheep wool")},
    "leather": {"density": c("et_solids", "Leather, dry", scale=1000), "thermal": c("et_cond", "Leather, dry")},
    "kevlar": {"density": c("wp_specific", "Kevlar", 2, 1000), "stiffness": c("et_young", "Aramid"),
               "strength": c("wp_uts", "Aramid fibers (Kevlar or Twaron)", 2, note="of the fibre")},
    "cfrp": {"density": c("wp_specific", "Carbon–epoxy composite", 2, 1000), "stiffness": c("et_young", "Carbon Fiber Reinforced Plastic"),
             "strength": c("wp_specific", "Carbon–epoxy composite")},
}

# material id -> {flag: (page, pattern, note)}. A flag is set only when a source says so; its absence claims nothing.
FLAGS = {
    "insulator": {
        "glass": ("wp_insulator", r"materials such as glass, paper and PTFE, which have high resistivity", ""),
        "borosilicate": ("wp_insulator", r"materials such as glass, paper and PTFE, which have high resistivity", "it is a glass"),
        "ptfe": ("wp_insulator", r"materials such as glass, paper and PTFE, which have high resistivity", ""),
        "acrylic": ("wp_conductivities", r"Acrylic glass \(Plexiglas V045i\) \|[^\n]*7\.143E-15", ""),
        "polycarbonate": ("wp_pc", r"A good electrical insulator", ""),
        "rubber": ("wp_rubber", r"soft rubber goods are used as insulation", ""),
        "oak": ("wp_resistivity", r"Wood \(oven dry\) \| 10\^14 to 10\^16", OVEN),
        "pine": ("wp_resistivity", r"Wood \(oven dry\) \| 10\^14 to 10\^16", OVEN),
    },
    "clear": {
        "glass": ("wp_sodalime", r"transparent glass used for windowpanes", ""),
        "borosilicate": ("wp_boro", r"higher clarity \(transparency\)", ""),
        "acrylic": ("wp_pmma", r"It is a transparent thermoplastic", ""),
        "polycarbonate": ("wp_pc", r"highly transparent to visible light", ""),
    },
}

# material id -> (name, family, price word, shape of fact page, fact, pattern that must be on that page).
# The price word is Rook Workshop's own shelf tag, invented for the game: it is not a market price.
MATERIALS = {
    "aluminium": ("Aluminium", "metal", "fair", "wp_alurec", "Recycling scrap aluminium takes about 5% of the energy of making new metal from ore.", r"only 5% of the energy"),
    "titanium": ("Titanium", "metal", "dear", "wp_titanium", "Titanium is one of the metals the body tolerates best, so it is used for joint and dental implants.", r"most biocompatible metals"),
    "magnesium": ("Magnesium alloy", "metal", "fair", "wp_magnesium", "Magnesium is the third most plentiful element dissolved in seawater, after sodium and chlorine.", r"third-most-abundant element dissolved in seawater"),
    "copper": ("Copper", "metal", "fair", "wp_copper", "Copper can be recycled without losing quality, whether it comes from scrap or from old products.", r"recyclable without any loss of quality"),
    "brass": ("Brass", "metal", "fair", "wp_brass", "Brass is an alloy of copper and zinc, long used for musical instruments.", r"Use in musical instruments"),
    "steel": ("Steel (structural)", "metal", "cheap", "wp_steel", "Steel is one of the most recycled materials in the world.", r"most-recycled materials"),
    "stainless": ("Stainless steel", "metal", "fair", "wp_stainless", "The chromium in stainless steel makes a thin film that can heal itself when it meets oxygen.", r"can self-heal when exposed to oxygen"),
    "cast_iron": ("Cast iron", "metal", "cheap", "wp_castiron", "Most cast iron is brittle: it cracks where a softer metal would bend.", r"Cast iron tends to be brittle"),
    "lead": ("Lead", "metal", "cheap", "wp_lead", "Lead is poisonous, which is why it has been phased out of many everyday uses.", r"phasing out for some uses"),
    "tungsten": ("Tungsten", "metal", "dear", "wp_tungsten", "Tungsten has the highest melting point of all the known elements.", r"highest melting point of all known elements"),
    "granite": ("Granite", "stone", "fair", "wp_granite", "Granite is rock that cooled slowly underground, mostly quartz, feldspar and mica.", r"intrusive igneous rock composed mostly of quartz"),
    "concrete": ("Concrete (dense)", "stone", "cheap", "wp_concrete", "The cement in concrete accounts for about 8% of the world's carbon dioxide emissions each year.", r"about 8% of worldwide CO2 emissions"),
    "brick": ("Brick (hard)", "stone", "cheap", "wp_brick", "Fired bricks are among the longest-lasting building materials people make.", r"longest-lasting and strongest building materials"),
    "glass": ("Window glass", "stone", "cheap", "wp_glass", "Glass packaging can be readily recycled, reused and refilled.", r"readily recycled, reusable and refillable"),
    "borosilicate": ("Borosilicate glass", "stone", "fair", "wp_boro", "Borosilicate glass copes with sudden changes of temperature, so it is used for cookware and lab glass.", r"more resistant to thermal shock"),
    "oak": ("Oak", "wood", "fair", "wp_oak", "Wine barrels are made of oak, which adds flavour and colour to what ages inside.", r"Wine barrels are made of oak"),
    "pine": ("Pine", "wood", "cheap", "wp_pine", "Pine trees are one of the most widely used kinds of timber.", r"most extensively used types of timber"),
    "cork": ("Cork", "wood", "fair", "wp_cork", "Cork is stripped from the bark of the cork oak; the tree is not cut down.", r"cork tree is not cut down"),
    "bamboo": ("Bamboo", "wood", "cheap", "wp_bamboo", "Bamboos include some of the fastest-growing plants in the world.", r"fastest-growing plants in the world"),
    "acrylic": ("Acrylic", "plastic", "fair", "wp_pmma", "Acrylic made the clear nose of the B-17 bomber possible.", r"bombardier's transparent nose compartment"),
    "polycarbonate": ("Polycarbonate", "plastic", "fair", "wp_pc", "Polycarbonate is used where a clear, tough, insulating part is wanted, which sheet metal cannot be.", r"transparent or electrically non-conductive parts"),
    "nylon": ("Nylon 6,6", "plastic", "fair", "wp_nylon", "Nylon was the first synthetic thermoplastic polymer to succeed commercially.", r"first commercially successful synthetic thermoplastic"),
    "hdpe": ("HDPE", "plastic", "cheap", "wp_hdpe", "HDPE makes sturdy bottles that resist oils, and also pipes and plastic lumber.", r"sturdy bottles that resist oils"),
    "ptfe": ("PTFE", "plastic", "dear", "wp_ptfe", "PTFE is one of the PFAS family, chemicals that stay in the environment for a very long time.", r"persistent organic pollutants"),
    "rubber": ("Natural rubber", "plastic", "fair", "wp_rubber", "Natural rubber starts as latex tapped from the Amazonian rubber tree.", r"Amazonian rubber tree"),
    "cotton": ("Cotton", "cloth", "cheap", "wp_cotton", "A cotton fibre is almost pure cellulose.", r"almost pure cellulose"),
    "wool": ("Sheep's wool", "cloth", "fair", "wp_wool", "Wool does not melt or drip in a fire; it forms an insulating char that puts itself out.", r"does not melt or drip"),
    "leather": ("Leather (dry)", "cloth", "dear", "wp_leather", "Leather is made by tanning animal skins; critics say careless tanneries harm people and places nearby.", r"Critics of tanneries"),
    "kevlar": ("Kevlar (aramid)", "fibre", "dear", "wp_kevlar", "Stephanie Kwolek developed Kevlar at DuPont in 1965.", r"Developed by Stephanie Kwolek"),
    "cfrp": ("Carbon fibre composite", "fibre", "dear", "wp_cfrp", "Carbon fibre composite is used where strength and stiffness are wanted for little weight, though it costs more to make.", r"CFRPs can be expensive to produce"),
}
