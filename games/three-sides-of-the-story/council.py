"""The Council meeting: a short fourth thread. You hold the chair's gavel. A line with a third item is only said if that happened in one of the three
threads (it reads "thread:flag"), so it echoes what you did without ever closing a choice."""

from graph import pick, scene

FIRST = "council-1"

SCENES = [
    scene("council-1", 7, [["Chair Aalto", "Ten o'clock. Week seven. Nobody has brought biscuits."], ["Chair Aalto", "One reservoir, three loud needs."]], [
        pick("Start by hearing each side out, uninterrupted.", "council-2", {"trust": 1}, "heard-first"),
        pick("Start with the numbers.", "council-2"),
        pick("Start by asking who is to blame.", "council-2", {"trust": -1})],
        None, ("aalto", "council", "reservoir"), "farms-share-world"),
    scene("council-2", 7, [["Ilse", "Trees take years. A lawn comes back in a week."], ["Ilse", "I know what I owe. I owe the levy.", "ilse:levy-paid"],
                           ["Hamid", "We already share a well. Ask us how.", "ilse:shared-well"]], [
        pick("Ask what the farms could give up.", "council-3", {"fairness": 1}),
        pick("Promise the farms a protected minimum.", "council-3", {"trust": 1}, "farm-minimum"),
        pick("Remind the room that farms use the most.", "council-3", {"trust": -1})],
        None, ("ilse", "hamid", "terraces", "old-well"), "deficit-stages"),
    scene("council-3", 7, [["Dev", "If the plant stops, everyone's share is nothing."], ["Dev", "I silenced an alarm on Wednesday. It is in the log.", "dev:logged-sensor"],
                           ["Dev", "I asked for this dig twice before the dry weeks.", "dev:sent-reports"]], [
        pick("Ask what a day without the plant would mean.", "council-4", {"fairness": 1}),
        pick("Ask who let the sensor get so old.", "council-4", {"trust": -1}),
        pick("Thank the water office and mean it.", "council-4", {"trust": 1})],
        None, ("dev", "plant"), "turbidity-why"),
    scene("council-4", 7, [["Rosa", "I can cut mugs, not hand washing."], ["Rosa", "I started the boil story. I was guessing.", "rosa:corrected"],
                           ["Rosa", "Here is one day's real need, on a card.", "rosa:wrote-card"]], [
        pick("Protect what the clinic truly needs, by number.", "council-5", {"fairness": 1}, "clinic-counted"),
        pick("Give the clinic whatever it asks.", "council-5", {"trust": 1, "fairness": -1}),
        pick("Ask the clinic to manage like everyone else.", "council-5", {"trust": -1})],
        None, ("rosa", "clinic", "nia", "teo"), "who-care"),
    scene("council-5", 7, [["Dev", "The upper main is leaking while we talk."], ["Old Mr. Feld", "Then talk faster."]], [
        pick("Vote the money to dig it up this month.", "council-6", {"reservoir": 2, "fairness": 1}, "leak-funded"),
        pick("Clamp it now and decide on a dig in autumn.", "council-6", {"reservoir": 1}),
        pick("Put it on next year's list.", "council-6", {"reservoir": -1, "trust": -1})],
        None, ("upper-main",), "leak-nrw"),
    scene("council-6", 7, [["A parent", "How will we know if the water is bad?"], ["Chair Aalto", "A fair question. How?"]], [
        pick("Publish every sample on the town board, weekly.", "council-7", {"trust": 2}, "open-samples"),
        pick("Ask people to trust the water office.", "council-7"),
        pick("Ban rumours. Somebody laughs.", "council-7", {"trust": -1})],
        None, ("shop", "school"), "boil-triggers"),
    scene("council-7", 7, [["Chair Aalto", "Now the hard part. Less water. Who gets how much less?"], ["Sam, driver", "I have one lorry. Do not all look at me."]], [
        pick("Everyone cuts by the same share of what they use.", "council-8", {"fairness": 2}, "same-share"),
        pick("The clinic and homes first; pay the farms for what they lose.", "council-8", {"trust": 1}),
        pick("Take turns: fixed days for each part of town.", "council-8", {"fairness": 1, "trust": 1}, "turns")],
        None, ("sam", "levy", "meters"), "restriction-turns"),
    scene("council-8", 7, [["Chair Aalto", "Hands up. I will count them twice, because I like counting."]], [
        pick("Pass one shared cut, the same proportion for all.", "council-shared-cut", needs=["min", "fairness", 3]),
        pick("Pass clinic and homes first, with farms paid for losses.", "council-clinic-first"),
        pick("Pass a rota of watering days, checked monthly.", "council-rota", needs=["flag", "turns"])],
        None, (), "scarcity-kinds"),
]

ENDINGS = {
    "council-shared-cut": {"title": "The Same Cut", "text": [
        "Everyone loses the same slice and nobody can say their neighbour got off.", "It hurts the orchards most, because a tree cannot skip a month."]},
    "council-clinic-first": {"title": "Homes First", "text": [
        "The clinic and the kitchen taps are safe. The farms get a payment that arrives in November.", "Money does not leaf. It does keep the shed."]},
    "council-rota": {"title": "Turns", "text": [
        "Monday the terraces, Tuesday the town, and a man with a clipboard in between.", "People grumble at the right person for once. The chart goes up in the shop."]},
}
