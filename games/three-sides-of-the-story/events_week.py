"""Data for the ten fixed events: one News line per reservoir bucket, and one telling for each of the three threads (30 versions)."""


def _event(day, name, high, middle, low, ilse, dev, rosa):
    return {"day": day, "name": name, "high": high, "middle": middle, "low": low, "told": {"ilse": ilse, "dev": dev, "rosa": rosa}}


_WEEK_SEVEN = "Calder Weir council bulletin: week seven without proper rain. The reservoir opens the week at 31 percent."

EVENTS = {
    "reservoir-report": _event(
        1, "The reservoir report", _WEEK_SEVEN, _WEEK_SEVEN, _WEEK_SEVEN,
        ["Radio", "The phone-in is already on. Somebody says farmers drink the town dry."],
        ["Radio", "The phone-in is already on. Somebody says the water office cannot keep a pipe shut."],
        ["Radio", "You catch it between patients. Thirty-one percent. You fill the kettle without thinking."]),
    "sprinkler-ban": _event(
        2, "The sprinkler ban",
        "Sprinkler ban from today. Drip lines are allowed two hours at dawn. It should be enough if it holds.",
        "Sprinkler ban from today. Drip lines are allowed two hours at dawn. Fines start at once.",
        "Sprinkler ban from today. Drip lines are allowed two hours at dawn. Fines are doubled.",
        ["Note to self", "Two hours. Trees do not listen to the radio."],
        ["Office phone", "Eleven calls before nine. Ten are about lawns. One is about a paddling pool."],
        ["Nia", "Does the ban mean no baths? Asking for a friend. The friend is Teo."]),
    "wet-patch": _event(
        2, "The soft ground by the upper main",
        "The upper main is weeping somewhere under the terrace road. A slow leak.",
        "The upper main is leaking under the terrace road. You can push a stick into the ground.",
        "The upper main is leaking hard under the terrace road. There is a green stripe across the brown.",
        ["Finn", "There is a soft bit by the road where the grass is weirdly happy."],
        ["Your log", "Upper main, terrace road. Reported in April. Reported in July. Both times: no budget."],
        ["A patient", "My boot sank in by the terrace road. In this! Is somebody watering the tarmac?"]),
    "pump-failure": _event(
        3, "The upper pump fails",
        "The upper pump fails at dawn. It is running again by night.",
        "The upper pump fails at dawn and stays off for two days.",
        "The upper pump fails at dawn and stays off for three days.",
        ["Finn", "No water at the top tap. None. I tried it four times."],
        ["Alarm", "Upper pump: motor fault. The phone was ringing before the alarm finished."],
        ["Clinic tap", "A cough, a spit and then nothing for ten long minutes. The tank float starts to drop."]),
    "the-rumour": _event(
        4, "The rumour",
        "A few people boil their water, just in case.",
        "The shop sells out of bottled water by evening.",
        "Half the town is buying bottled water by noon.",
        ["Farm group", "Forty-one new messages. Is the tap water bad? Somebody's cousin says so."],
        ["Office phone", "Is it poisoned? Is it the pipes? Is it you? It is not yet nine."],
        ["School gate", "You hear your own words come back to you, bigger than you said them."]),
    "heat-day": _event(
        4, "The hottest day",
        "Hot, with a kind breeze off the hill.",
        "Thirty-six degrees. The road smells of warm tar.",
        "Thirty-nine degrees. The reservoir shows a wide pale ring of dry mud.",
        ["Otto", "Your grandfather would have called this a lie-down day. Then not lain down."],
        ["Gauge camera", "The intake pipe is showing a hand more of itself than on Monday."],
        ["Waiting room", "Three people with heat headaches and one with a sunburnt ear."]),
    "tanker-arrival": _event(
        5, "The tanker",
        "The tanker fills the clinic and has a little left for the terraces.",
        "The tanker serves the clinic first, then the lower farms.",
        "The tanker serves the clinic and the school. None is left for farms.",
        ["Finn", "A real water lorry! Outside the clinic. It has a horn."],
        ["Sam, driver", "Where do you want me, boss? I have one load and three people calling it theirs."],
        ["Sam, driver", "Delivery for the clinic. Sign here. Do you have a hose end that fits? Nobody ever does."]),
    "dry-thunder": _event(
        5, "Thunder, no rain",
        "Clouds pile up in the evening. A few drops mark the dust, then they move off.",
        "Clouds pile up in the evening. They rumble and move off without a drop.",
        "A hot wind, one far rumble and a sky that clears again.",
        ["Otto", "That's the sky clearing its throat. It does that before it says nothing."],
        ["Forecast", "Chance of rain this week: you already knew."],
        ["Teo", "I put a cup out. There is one dot in it."]),
    "night-inspection": _event(
        6, "The night inspection",
        "Inspectors check a few meters and go home early.",
        "Inspectors check the meters along the upper road.",
        "Inspectors check every meter on the terraces.",
        ["Torchlight", "A van idles at the end of the lane. Someone reads a meter and coughs."],
        ["Inspector Voss", "Going up now. I will send you the readings. You will not enjoy them."],
        ["Night shift", "From the clinic window you watch torches move along the terraces."]),
    "council-called": _event(
        6, "The council is called",
        "The council meets tomorrow at ten to share out the rest of the summer's water. There is room to be generous.",
        "The council meets tomorrow at ten to share out the rest of the summer's water. Somebody will get less.",
        "The council meets tomorrow at ten to share out the rest of the summer's water. Everybody will get less.",
        ["Finn", "Are you going to talk, Mum?"],
        ["Chair Aalto", "Dev, bring numbers. Real ones. Short ones."],
        ["Chair Aalto", "Rosa, the clinic has a seat at the table. Please use it."]),
}
