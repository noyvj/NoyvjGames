"""Ilse Brandt's thread: seven days on the upper terraces, two scenes a day, three endings."""

from graph import pick, scene

FIRST = "ilse-1a"

SCENES = [
    scene("ilse-1a", 1, [["Finn", "Mum, the plums on row 4 have gone wrinkly."], ["Ilse", "They're thirsty, love. Same as us."],
                         ["Letter", "Reminder: your pumping levy is three months unpaid."]], [
        pick("Pay the levy today, all of it.", "ilse-1b", {"trust": 1, "fairness": 1}, "levy-paid"),
        pick("Put the letter under the fruit bowl.", "ilse-1b"),
        pick("Ring the council and argue about it.", "ilse-1b", {"trust": -1})],
        "reservoir-report", ("ilse", "finn", "levy", "terraces"), "farms-share", {"reservoir-day-1": 31}),
    scene("ilse-1b", 1, [["Hamid", "Your top row looks bad. Mine looks worse."], ["Hamid", "Share the old well this week?"],
                         ["Ilse", "That well has been dry since Dad was a boy."], ["Hamid", "Not dry. Lazy. Like your dad."]], [
        pick("Offer Hamid half of whatever the well gives.", "ilse-2a", {"trust": 1}, "shared-well"),
        pick("Tell him the well is family only.", "ilse-2a", {"trust": -1})],
        None, ("hamid", "old-well"), "well-shallow"),
    scene("ilse-2a", 2, [["Finn", "Grandad says he used to water at night when nobody was looking."], ["Ilse", "Grandad says a lot."]], [
        pick("Keep to the two hours.", "ilse-2b"),
        pick("Run the drip lines all night, quietly.", "ilse-2b", {"reservoir": -2, "fairness": -1}, "night-water", harms="dev")],
        "sprinkler-ban", ("sprinkler-ban", "drip-hours"), "drip-how", {"drip-hours": 2}),
    scene("ilse-2b", 2, [["Dev", "Hi Ilse, Dev Okafor from the water office. Any wet ground on the terraces?"], ["Ilse", "Only my eyes, Dev."],
                         ["Dev", "Ha. The upper main is old. Tell me if you see a soft patch."]], [
        pick("Tell Dev about the soft ground by the road.", "ilse-3a", {"trust": 1}, "told-dev"),
        pick("Say it's all fine. He'll only fine someone.", "ilse-3a"),
        pick("Admit you ran the drip lines all night.", "ilse-3a", {"trust": 2, "fairness": 1}, needs=["flag", "night-water"])],
        "wet-patch", ("dev", "upper-main"), "leak-signs"),
    scene("ilse-3a", 3, [["Finn", "The pump is making the noise again. The bad noise."], ["Ilse", "That's not a noise. That's a bill."]], [
        pick("Ring Dev straight away.", "ilse-3b", {"trust": 1}),
        pick("Patch it yourself with Grandad's old kit.", "ilse-3b", {"reservoir": -1}, "patched-pump", harms="dev")],
        "pump-failure", ("otto",), "drought-kinds", {"pump-fails-day": 3}),
    scene("ilse-3b", 3, [["Hamid", "The old well is giving a little. A bucket an hour, maybe."], ["Ilse", "A bucket an hour won't save forty trees."],
                         ["Hamid", "No. It might save ten."]], [
        pick("Choose ten trees to save and let the rest go.", "ilse-4a", {"fairness": 1}),
        pick("Spread the well water thin over every tree.", "ilse-4a"),
        pick("Split the buckets with Hamid, as promised.", "ilse-4a", {"trust": 1, "fairness": 1}, needs=["flag", "shared-well"])],
        None, (), "deficit-stages"),
    scene("ilse-4a", 4, [["Rosa", "Ilse, it's Rosa at the clinic. People say the reservoir water is upsetting children's tummies."],
                         ["Rosa", "Boil it for Finn, just in case?"], ["Ilse", "Is that true?"],
                         ["Rosa", "I don't know yet. I'd rather be careful."]], [
        pick("Boil the water and say nothing.", "ilse-4b"),
        pick("Pass the warning on to the farm group chat.", "ilse-4b", {"trust": -1}, "passed-rumour", harms="dev"),
        pick("Ask Dev if it's true before telling anyone.", "ilse-4b", {"trust": 1})],
        "the-rumour", ("rosa", "shop"), "boil-how", {"rumour-day": 4}),
    scene("ilse-4b", 4, [["Otto", "Your granny lost the whole orchard in the dry year and planted it again."],
                         ["Ilse", "Granny was made of rope and vinegar."], ["Otto", "So are you, love."]], [
        pick("Start planning which rows to replant.", "ilse-5a", flag="replant-plan"),
        pick("Ask the council for a hardship grant.", "ilse-5a", {"fairness": 1})],
        "heat-day", ("council",), "deficit-risk"),
    scene("ilse-5a", 5, [["Finn", "Can we have some of the lorry water?"], ["Ilse", "That's for the clinic, Finn."]], [
        pick("Leave the tanker for the clinic.", "ilse-5b", {"fairness": 1}),
        pick("Ask the driver if anything is left over.", "ilse-5b", {"trust": -1}),
        pick("Ask Rosa if the clinic can spare a tank for the young trees.", "ilse-5b", {"reservoir": -1}, "clinic-tank", ["min", "trust", 2], "rosa")],
        "tanker-arrival", ("sam", "clinic"), "drip-slow", {"tanker-day": 5}),
    scene("ilse-5b", 5, [["Ilse", "Row 4 is gone. Row 5 is going."], ["Hamid", "Mine too. I'm sorry, Ilse."]], [
        pick("Water row 5 tonight, whatever the rules say.", "ilse-6a", {"reservoir": -2, "fairness": -1}, "night-water", harms="rosa"),
        pick("Let row 5 go and keep the young trees.", "ilse-6a")],
        "dry-thunder", (), "drought-damage"),
    scene("ilse-6a", 6, [["Dev", "Inspectors are on the terraces tonight. Just so you know."], ["Ilse", "Is that a warning or a favour?"],
                         ["Dev", "Bit of both."]], [
        pick("Tell the inspectors about the night watering.", "ilse-6b", {"trust": 1, "fairness": 1}, "owned-up", ["flag", "night-water"]),
        pick("Stay in and let them read the meter.", "ilse-6b"),
        pick("Turn the lights off and pretend to be out.", "ilse-6b", {"trust": -1})],
        "night-inspection", ("meters", "voss"), "restriction-enforce"),
    scene("ilse-6b", 6, [["Finn", "If you shout, can I watch?"], ["Ilse", "I'm going to try not to shout."]], [
        pick("Write down what the farms need.", "ilse-7a"),
        pick("Write down what the town needs, too.", "ilse-7a", {"fairness": 1})],
        "council-called", ("aalto",), "restriction-turns", {"council-day": 7}),
    scene("ilse-7a", 7, [["Hamid", "See you at the council. Wear the good boots."], ["Ilse", "I only have one pair."], ["Otto", "Then they're the good ones."]], [
        pick("Speak for the farms at the meeting.", "ilse-7b", flag="spoke"),
        pick("Stay on the terraces with the trees.", "ilse-7b")],
        None, (), "well-dirty"),
    scene("ilse-7b", 7, [["Ilse", "Evening on the terraces. The leaves tick in the heat."], ["Finn", "Mum? What happens now?"]], [
        pick("Sign a shared water plan with Hamid and the lower farms.", "ilse-common-rows", needs=["min", "fairness", 3]),
        pick("Keep the young trees and let the old orchard rest.", "ilse-young-trees"),
        pick("Pay the fine for the night watering and start again in spring.", "ilse-paid-in-full", needs=["flag", "night-water"])],
        None, ()),
]

ENDINGS = {
    "ilse-common-rows": {"title": "Common Rows", "text": [
        "Ilse and Hamid share the well, the levy and the work.", "Half the trees are lost. The other half belong to both of them now."]},
    "ilse-young-trees": {"title": "Young Trees", "text": [
        "The old orchard rests, brown and quiet.", "Forty saplings in the shade of the shed make it through the summer."]},
    "ilse-paid-in-full": {"title": "Paid in Full", "text": [
        "Ilse pays what she owes, the fine too, and the town notices.", "Row 5 lived. Next year she waters at dawn, like everyone else."]},
}
