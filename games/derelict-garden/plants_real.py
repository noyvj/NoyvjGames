"""Derelict Garden -- the 40 real species.

Each row: (id, name, scientific name, authorship, GBIF species key, family, order, shelf, needs, shape, colour).
The scientific name, authorship, family and order were read from GBIF's species API (api.gbif.org) on the date in DATE_READ; see sources.json.
NEEDS ARE PUZZLE RULES made up for this game, not growing advice: L light, W water, S soil, A air, D shade, N:x next to x, Y:x away from x.
"""

DATE_READ = "2026-12-24"

ROWS = (
    # herbs
    ("basil", "Basil", "Ocimum basilicum", "L.", 2927096, "Lamiaceae", "Lamiales", "herb", "L W", "sprig", "#7fc46b"),
    ("mint", "Mint", "Mentha spicata", "L.", 2927175, "Lamiaceae", "Lamiales", "herb", "W", "sprig", "#58c99a"),
    ("parsley", "Parsley", "Petroselinum crispum", "(Mill.) Fuss", 7828157, "Apiaceae", "Apiales", "herb", "W S", "frill", "#6fbf5f"),
    ("thyme", "Thyme", "Thymus vulgaris", "L.", 5341442, "Lamiaceae", "Lamiales", "herb", "L", "sprig", "#9dbf77"),
    ("rosemary", "Rosemary", "Salvia rosmarinus", "Spenn.", 10902460, "Lamiaceae", "Lamiales", "herb", "L A", "needle", "#7aa892"),
    ("sage", "Sage", "Salvia officinalis", "L.", 2927004, "Lamiaceae", "Lamiales", "herb", "L A", "sprig", "#a5bfa0"),
    ("chives", "Chives", "Allium schoenoprasum", "L.", 2855860, "Amaryllidaceae", "Asparagales", "herb", "L S", "blades", "#b58fd6"),
    ("dill", "Dill", "Anethum graveolens", "L.", 3034646, "Apiaceae", "Apiales", "herb", "W A", "umbel", "#e3d45c"),
    ("coriander", "Coriander", "Coriandrum sativum", "L.", 3034871, "Apiaceae", "Apiales", "herb", "L W", "umbel", "#e8ecd8"),
    ("oregano", "Oregano", "Origanum vulgare", "L.", 2926612, "Lamiaceae", "Lamiales", "herb", "L S", "sprig", "#c99ac4"),
    ("lemonbalm", "Lemon balm", "Melissa officinalis", "L.", 5341501, "Lamiaceae", "Lamiales", "herb", "W D", "sprig", "#c7e06a"),
    ("tarragon", "Tarragon", "Artemisia dracunculus", "L.", 3121581, "Asteraceae", "Asterales", "herb", "L A", "needle", "#8fbf7a"),
    # leaf vegetables
    ("lettuce", "Lettuce", "Lactuca sativa", "L.", 7403263, "Asteraceae", "Asterales", "leaf", "W S", "rosette", "#a8db6a"),
    ("spinach", "Spinach", "Spinacia oleracea", "L.", 3083647, "Amaranthaceae", "Caryophyllales", "leaf", "W", "rosette", "#4fa35a"),
    ("rocket", "Rocket", "Eruca vesicaria", "(L.) Cav.", 5375920, "Brassicaceae", "Brassicales", "leaf", "S D", "frill", "#77b255"),
    ("kale", "Kale", "Brassica oleracea", "L.", 3042845, "Brassicaceae", "Brassicales", "leaf", "W S", "frill", "#5f9e86"),
    ("chard", "Chard", "Beta vulgaris", "L.", 8971274, "Amaranthaceae", "Caryophyllales", "leaf", "W D", "rosette", "#d65a6a"),
    ("pakchoi", "Pak choi", "Brassica rapa", "L.", 7903057, "Brassicaceae", "Brassicales", "leaf", "W D", "rosette", "#c9e8b0"),
    ("watercress", "Watercress", "Nasturtium officinale", "R.Br.", 7701037, "Brassicaceae", "Brassicales", "leaf", "W D", "rounds", "#59b37a"),
    ("mustard", "Mustard greens", "Brassica juncea", "(L.) Czern.", 3042751, "Brassicaceae", "Brassicales", "leaf", "W S", "frill", "#93b84a"),
    # other vegetables and fruit
    ("tomato", "Tomato", "Solanum lycopersicum", "L.", 2930137, "Solanaceae", "Solanales", "veg", "L W S", "fruit", "#e4573d"),
    ("pepper", "Chili pepper", "Capsicum annuum", "L.", 2932944, "Solanaceae", "Solanales", "veg", "L W A", "pod", "#e0452f"),
    ("radish", "Radish", "Raphanus sativus", "L.", 7678610, "Brassicaceae", "Brassicales", "veg", "W S", "root", "#e0577d"),
    ("carrot", "Carrot", "Daucus carota", "L.", 3034742, "Apiaceae", "Apiales", "veg", "S", "root", "#ee8b35"),
    ("pea", "Pea", "Pisum sativum", "L.", 5347845, "Fabaceae", "Fabales", "veg", "W A", "pod", "#86c94f"),
    ("bean", "Common bean", "Phaseolus vulgaris", "L.", 5350452, "Fabaceae", "Fabales", "veg", "W N:pepper", "pod", "#6fae3f"),
    ("cucumber", "Cucumber", "Cucumis sativus", "L.", 2874569, "Cucurbitaceae", "Cucurbitales", "veg", "L W S", "pod", "#4f9e44"),
    ("onion", "Onion", "Allium cepa", "L.", 2857697, "Amaryllidaceae", "Asparagales", "veg", "S Y:pea", "root", "#d9b36c"),
    ("strawberry", "Strawberry", "Fragaria ananassa", "(Weston) Rozier", 3029912, "Rosaceae", "Rosales", "veg", "W S", "fruit", "#e2394f"),
    ("potato", "Potato", "Solanum tuberosum", "L.", 2930262, "Solanaceae", "Solanales", "veg", "S D", "root", "#c8a165"),
    # flowers
    ("zinnia", "Zinnia", "Zinnia elegans", "Jacq.", 3111754, "Asteraceae", "Asterales", "flower", "L A", "daisy", "#ef6a9a"),
    ("marigold", "French marigold", "Tagetes patula", "L.", 3088492, "Asteraceae", "Asterales", "flower", "L", "pompom", "#f5a623"),
    ("sunflower", "Sunflower", "Helianthus annuus", "L.", 9206251, "Asteraceae", "Asterales", "flower", "L S", "daisy", "#f6cf3a"),
    ("nasturtium", "Nasturtium", "Tropaeolum majus", "L.", 2889934, "Tropaeolaceae", "Brassicales", "flower", "L N:tomato", "cup", "#f07f2e"),
    ("cornflower", "Cornflower", "Centaurea cyanus", "L.", 3089561, "Asteraceae", "Asterales", "flower", "L S", "star", "#5b8def"),
    ("calendula", "Pot marigold", "Calendula officinalis", "L.", 5391480, "Asteraceae", "Asterales", "flower", "L W", "daisy", "#f59a2c"),
    ("pansy", "Garden pansy", "Viola wittrockiana", "Gams", 5331389, "Violaceae", "Malpighiales", "flower", "S D", "cup", "#8b6ad6"),
    ("lavender", "Lavender", "Lavandula angustifolia", "Mill.", 2927305, "Lamiaceae", "Lamiales", "flower", "L A", "spike", "#a98be0"),
    ("cosmos", "Cosmos", "Cosmos bipinnatus", "Cav.", 3098912, "Asteraceae", "Asterales", "flower", "L A", "star", "#e98ad0"),
    ("chamomile", "Chamomile", "Matricaria chamomilla", "L.", 8370958, "Asteraceae", "Asterales", "flower", "L", "daisy", "#f4f1e4"),
)

# Extra sourced sentences, only where a page read for this game says so (sources.json).
NASA_URL = "https://www.nasa.gov/exploration-research-and-technology/growing-plants-in-space/"
NASA_NOTES = {
    "lettuce": "NASA says its Veggie garden on the space station has grown three types of lettuce.",
    "kale": "NASA says red Russian kale, a kind of kale, has grown in its Veggie garden on the space station.",
    "zinnia": "NASA says zinnia flowers have grown in its Veggie garden on the space station.",
    "pepper": "NASA says its Plant Habitat-04 experiment grew chile peppers on the space station for the first time.",
}
GBIF_NOTES = {
    "pea": "GBIF treats this name as a synonym of Lathyrus oleraceus.",
    "marigold": "GBIF treats this name as a synonym of Tagetes erecta.",
}
