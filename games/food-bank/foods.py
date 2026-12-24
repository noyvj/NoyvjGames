"""Food Bank -- the foods, their marks and the diet and kitchen rules. Invented shop, real diet categories.

A food is (id, name, group, portions, price, marks, wants, cook, cold). `marks` are the things a diet rules out; `wants` are the extra things a
food can answer. Nothing here is random and nothing reads a clock."""

GROUPS = ("staple", "protein", "veg", "extra")
CORE = ("staple", "protein", "veg")
GROUP_NAMES = {"staple": "Staples", "protein": "Protein", "veg": "Fruit and veg", "extra": "Extras"}


def _food(fid, name, group, portions, price, marks=(), wants=(), cook=False, cold=False):
    return {"id": fid, "name": name, "group": group, "portions": portions, "price": price, "marks": tuple(marks), "wants": tuple(wants),
            "cook": cook, "cold": cold}


FOODS = (
    _food("rice", "Rice", "staple", 1, 1, cook=True),
    _food("pasta", "Pasta", "staple", 1, 1, ("gluten",), cook=True),
    _food("potatoes", "Potatoes", "staple", 1, 2, cook=True),
    _food("gfpasta", "Gluten-free pasta", "staple", 1, 3, cook=True),
    _food("bread", "Bread", "staple", 1, 2, ("gluten",), ("lunch",)),
    _food("ricecakes", "Rice cakes", "staple", 1, 2, (), ("lunch",)),
    _food("oats", "Porridge oats", "staple", 1, 1, ("gluten",), ("breakfast", "soft"), cook=True),
    _food("cereal", "Breakfast cereal", "staple", 1, 2, ("gluten",), ("breakfast",)),
    _food("beans", "Tinned beans", "protein", 1, 1),
    _food("lentils", "Dried lentils", "protein", 1, 1, cook=True),
    _food("eggs", "Eggs", "protein", 1, 2, (), ("breakfast",), cook=True, cold=True),
    _food("pbutter", "Peanut butter", "protein", 1, 2, ("nut",), ("lunch",)),
    _food("tuna", "Tinned tuna", "protein", 1, 2, ("meat",), ("lunch",)),
    _food("cheese", "Cheese", "protein", 1, 3, ("dairy",), ("lunch",), cold=True),
    _food("hummus", "Hummus", "protein", 1, 3, (), ("lunch", "soft"), cold=True),
    _food("ham", "Sliced ham", "protein", 1, 2, ("meat", "pork"), ("lunch",), cold=True),
    _food("chicken", "Chicken (not certified)", "protein", 2, 4, ("meat", "uncertified"), cook=True, cold=True),
    _food("halalchicken", "Halal chicken", "protein", 2, 5, ("meat",), cook=True, cold=True),
    _food("tofu", "Tofu", "protein", 1, 3, (), ("soft",), cook=True, cold=True),
    _food("carrots", "Carrots", "veg", 1, 1),
    _food("apples", "Apples", "veg", 1, 1, (), ("lunch",)),
    _food("bananas", "Bananas", "veg", 1, 1, (), ("soft",)),
    _food("applesauce", "Apple sauce", "veg", 1, 2, (), ("soft",)),
    _food("tomatoes", "Tinned tomatoes", "veg", 1, 1, cook=True),
    _food("soup", "Vegetable soup", "veg", 1, 2, (), ("soft",), cook=True),
    _food("salad", "Salad bag", "veg", 1, 2, (), ("lunch",), cold=True),
    _food("peas", "Frozen peas", "veg", 1, 2, cook=True, cold=True),
    _food("milk", "Milk", "extra", 0, 2, ("dairy",), ("milk",), cold=True),
    _food("soymilk", "Soya milk", "extra", 0, 2, (), ("milk",)),
    _food("yoghurt", "Yoghurt", "extra", 0, 2, ("dairy",), ("soft",), cold=True),
    _food("babyfood", "Baby food jars", "extra", 0, 3, (), ("baby",)),
    _food("jam", "Jam", "extra", 0, 1, (), ("breakfast", "treat")),
    _food("biscuits", "Biscuits", "extra", 0, 2, ("gluten", "dairy"), ("treat",)),
    _food("juice", "Fruit juice", "extra", 0, 2, (), ("treat",)),
)
BY_ID = {f["id"]: f for f in FOODS}
ORDER = tuple(f["id"] for f in FOODS)

# Each diet: (the word shown, the marks it rules out, the plain reason when something is refused)
DIETS = {
    "nut": ("Nut allergy", ("nut",), "has nuts, and someone here has a nut allergy"),
    "vegetarian": ("Vegetarian", ("meat",), "has meat or fish, and this household is vegetarian"),
    "halal": ("Halal", ("pork", "uncertified"), "is not halal"),
    "dairy": ("Dairy-free", ("dairy",), "has milk in it, and someone here cannot have dairy"),
    "gluten": ("Gluten-free", ("gluten",), "has gluten, and someone here needs gluten-free food"),
}

# Marks are told by a shape and a word, never by colour.
MARK_CHIPS = {
    "nut": ("◆", "Nuts"), "dairy": ("▲", "Dairy"), "gluten": ("●", "Gluten"), "meat": ("■", "Meat or fish"), "pork": ("✚", "Pork"),
    "uncertified": ("✕", "Not halal"), "cold": ("❄", "Needs a fridge"), "cook": ("♨", "Needs cooking"),
}

WANT_NAMES = {"breakfast": "something for breakfast", "lunch": "packed lunch things", "soft": "soft food", "baby": "baby food",
              "milk": "milk or a milk swap", "treat": "a small treat"}
WANT_SHORT = {"breakfast": "Breakfast", "lunch": "Lunches", "soft": "Soft food", "baby": "Baby food", "milk": "Milk", "treat": "A treat"}


def chips(food):
    """The marks to draw on a food: diet marks first, then what a kitchen needs."""
    keys = [m for m in ("nut", "dairy", "gluten", "meat", "pork", "uncertified") if m in food["marks"]]
    if food["cold"]:
        keys.append("cold")
    if food["cook"]:
        keys.append("cook")
    return [{"key": k, "shape": MARK_CHIPS[k][0], "word": MARK_CHIPS[k][1]} for k in keys]


def blocked(household, food):
    """"" when this food is safe and usable for the household, else the plain reason."""
    for diet in household["diets"]:
        _word, marks, why = DIETS[diet]
        if any(m in food["marks"] for m in marks):
            return "%s %s." % (food["name"], why)
    if food["cold"] and not household["fridge"]:
        return "%s needs a fridge, and this household does not have one." % food["name"]
    if food["cook"] and not household["cooker"]:
        return "%s needs cooking, and this household has no cooker." % food["name"]
    return ""


def is_diet_block(household, food):
    return any(m in food["marks"] for d in household["diets"] for m in DIETS[d][1])
