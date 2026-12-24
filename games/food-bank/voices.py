"""Food Bank -- the one line each household says when the week is planned: what worked, or what would help next time. All invented."""

import foods
import households
import model

MET_LINES = {
    "okafor": "Obi packed his own lunch on Wednesday. Do that again.", "haddad": "Good box. If the radio beeps, that is me saying thank you.",
    "nguyen": "Nothing had dairy in it, so Linh put the labels down early.", "rosa": "Teo checked it twice and gave it a thumbs up.",
    "kaur": "These lentils are the right lentils. Keep that shelf.", "bello": "Enough for all five, and Kemi only had to make one trip.",
    "june": "We could eat all of it with a kettle and two spoons. Perfect.", "petrov": "Anya read every packet and found nothing to send back.",
    "lindqvist": "Soft enough, and plenty of it. I will deny enjoying the soup.", "reyes": "The baby food arrived before we ran out. That is the whole game.",
    "yusuf": "All of it keeps on the shelf, which is what we needed.", "priya": "No cooking needed, and I did not even miss it.",
    "whitaker": "No nuts, lots of food, one very quiet teenager.", "dana": "Fits in my bag and needs nothing to make. Thank you.",
    "moreau": "Noor says the good box was extra good.", "jin": "Meat-free and enough for two. Hana has plans.",
    "ada": "No crusts were harmed. Kwame approves.", "santos": "There was something for the youngest and the oldest.",
    "marek": "One pot, one stove, a whole week. Cheers.", "abara": "Zion could eat everything, so nobody had to swap.",
}


def review(week, plan, result):
    """One line per household once every household has something in a box."""
    if not all(plan.get(f["id"], {}).get("items") for f in week["families"]):
        return []
    out = []
    for family in week["families"]:
        hid = family["id"]
        level = result["status"][hid]
        core, wants = model.needs_of(family, plan[hid]["items"])
        if level == model.MET:
            line = MET_LINES[hid]
        elif level == model.MOSTLY:
            missing = [foods.WANT_NAMES[k] for k, have, _need in wants if not have]
            line = "We are fine, thank you. Next time, %s would help." % " and ".join(missing)
        else:
            missing = [foods.GROUP_NAMES[k].lower() for k, have, need in core if have < need]
            line = "We ran short of %s before the week was out." % " and ".join(missing)
        out.append({"id": hid, "name": households.BY_ID[hid]["name"], "line": line, "level": level})
    return out
