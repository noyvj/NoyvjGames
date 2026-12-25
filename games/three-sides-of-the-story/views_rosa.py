"""Rosa Mendes's thread: seven days at the clinic and at home with two children, three endings. Rosa is kind, quick and sometimes too quick."""

from graph import pick, scene

FIRST = "rosa-1a"

SCENES = [
    scene("rosa-1a", 1, [["Nia", "Are we going to run out?"], ["Rosa", "Not today. Shoes on."], ["Clinic", "Tank float: two thirds. Steriliser booked from ten."]], [
        pick("Count what one clinic day really uses.", "rosa-1b", {"trust": 1}, "counted-use"),
        pick("Carry on as normal. The tap still works.", "rosa-1b"),
        pick("Ask the council to promise the clinic first call.", "rosa-1b", {"fairness": -1}, "first-call", harms="ilse")],
        "reservoir-report", ("rosa", "nia", "clinic", "reservoir"), "who-stress", {"reservoir-day-1": 31}),
    scene("rosa-1b", 1, [["Dr. Imre", "We wash hands forty times a day. Can we do thirty-five?"], ["Rosa", "We can do forty and fewer mugs."]], [
        pick("Put a bowl in the staff sink to catch rinse water.", "rosa-2a", {"reservoir": 1, "fairness": 1}),
        pick("Keep hand washing exactly as it is.", "rosa-2a"),
        pick("Fill every spare bucket in the back room now.", "rosa-2a", {"reservoir": -1}, "stockpiled", harms="ilse")],
        None, (), "who-care"),
    scene("rosa-2a", 2, [["Teo", "I can do a bath in a mixing bowl."], ["Rosa", "You can do one foot in a mixing bowl."]], [
        pick("Make a bath rota and a chart with stickers.", "rosa-2b", {"trust": 1}),
        pick("Let them shower as usual. They are small.", "rosa-2b", {"reservoir": -1}),
        pick("Skip your own shower and keep theirs.", "rosa-2b", {"fairness": 1})],
        "sprinkler-ban", ("teo", "sprinkler-ban", "drip-hours"), "restriction-turns", {"drip-hours": 2}),
    scene("rosa-2b", 2, [["Rosa", "A man with a sunk boot, a sore knee and a theory."], ["Rosa", "The theory is that the road is drinking."]], [
        pick("Phone the water office about the soft ground.", "rosa-3a", {"reservoir": 1, "trust": 1}, "phoned-leak"),
        pick("Strap the knee and leave the road to others.", "rosa-3a"),
        pick("Post a photo of the wet verge to the town page.", "rosa-3a", {"trust": -1}, "posted-photo", harms="dev")],
        "wet-patch", ("upper-main", "terraces"), "leak-nrw-clinic"),
    scene("rosa-3a", 3, [["Rosa", "Instruments waiting. The steriliser wants water and it wants it now."], ["Dr. Imre", "What can we put off?"]], [
        pick("Move the minor procedures and save the tank.", "rosa-3b", {"reservoir": 1, "fairness": 1}, "rescheduled"),
        pick("Run every load as booked.", "rosa-3b", {"reservoir": -1}),
        pick("Ask the school to lend its big storage butt.", "rosa-3b", {"trust": 1})],
        "pump-failure", ("plant", "school"), "autoclave-load", {"pump-fails-day": 3}),
    scene("rosa-3b", 3, [["Nia", "The water looks a bit cloudy. Is that bad?"], ["Rosa", "Probably air."], ["Rosa", "Probably."]], [
        pick("Let the glass stand and watch what settles.", "rosa-4a", {"trust": 1}),
        pick("Make a note to mention it to someone.", "rosa-4a", flag="saw-cloudy"),
        pick("Switch the children to bottled water for now.", "rosa-4a", {"trust": -1}, "bought-bottles")],
        None, (), "turbidity-standards"),
    scene("rosa-4a", 4, [["Rosa", "Two tummy aches since Sunday. At the school gate you said: maybe boil it, just in case."],
                         ["A parent", "The nurse says boil it!"]], [
        pick("Ring Dev and ask for the sample results.", "rosa-4b", {"trust": 1, "fairness": 1}, "rang-dev"),
        pick("Send it to the parents' group, so they stay safe.", "rosa-4b", {"trust": -1}, "spread-rumour", harms="dev"),
        pick("Say you are not sure, to anyone who asks.", "rosa-4b")],
        "the-rumour", ("shop", "dev"), "boil-how", {"rumour-day": 4, "rumour-from": "rosa"}),
    scene("rosa-4b", 4, [["Waiting room", "The fan is broken and very keen to tell everyone."], ["Old Mr. Feld", "I have been drinking it since before you were born."]], [
        pick("Set up a jug and cups by the door for everyone.", "rosa-5a", {"fairness": 1}),
        pick("Keep the clinic's cold water for patients only.", "rosa-5a"),
        pick("Check on the housebound on your way home.", "rosa-5a", {"trust": 1}, "checked-neighbours")],
        "heat-day", (), "boil-height"),
    scene("rosa-5a", 5, [["Rosa", "Sam's tanker. Enough for the clinic, if nobody is greedy."], ["Ilse", "Could the young trees have a tank?", "ilse:clinic-tank"],
                         ["Sam, driver", "A farmer up the hill is looking at my lorry as if it owes money.", "!ilse:clinic-tank"]], [
        pick("Take what one day needs and send the rest up the hill.", "rosa-5b", {"fairness": 1, "trust": 1}, "shared-load"),
        pick("Fill everything that holds water.", "rosa-5b", {"reservoir": -1, "fairness": -1}, "filled-all", harms="ilse"),
        pick("Take the usual amount and sign the sheet.", "rosa-5b")],
        "tanker-arrival", ("sam", "ilse"), "chlorine-by-products", {"tanker-day": 5}),
    scene("rosa-5b", 5, [["Dr. Imre", "The lab says our tap sample is clean."], ["Rosa", "Then I started something."]], [
        pick("Say so publicly: you were wrong to guess.", "rosa-6a", {"trust": 1, "fairness": 1}, "corrected"),
        pick("Tell only the parents you spoke to.", "rosa-6a", {"trust": 1}),
        pick("Let it fade on its own.", "rosa-6a")],
        "dry-thunder", (), "turbidity-shield"),
    scene("rosa-6a", 6, [["Rosa", "Night shift. Torches on the terraces."], ["Nia", "Why are you awake?"], ["Rosa", "Counting water."]], [
        pick("Write the clinic's real daily need on one card.", "rosa-6b", {"fairness": 1}, "wrote-card"),
        pick("Add a generous margin, in case.", "rosa-6b", {"reservoir": -1}),
        pick("Ask Nia what she would tell the council.", "rosa-6b", {"trust": 1})],
        "night-inspection", ("meters", "voss"), "scarcity-many"),
    scene("rosa-6b", 6, [["Teo", "Will you talk in a big voice?"], ["Rosa", "My normal voice. It is quite big."]], [
        pick("Practise saying what the clinic can give up.", "rosa-7a", {"fairness": 1}),
        pick("Practise saying what the clinic cannot lose.", "rosa-7a"),
        pick("Go to bed.", "rosa-7a", {"trust": 1})],
        "council-called", ("council", "aalto"), "restriction-enforce", {"council-day": 7}),
    scene("rosa-7a", 7, [["Rosa", "Dev is on the bench outside the hall, eating crackers for breakfast."]], [
        pick("Sit down and compare your numbers.", "rosa-7b", {"trust": 1}, "compared"),
        pick("Wave and go straight in.", "rosa-7b")],
        None, (), "scarcity-months"),
    scene("rosa-7b", 7, [["Chair Aalto", "What does the clinic ask for?"], ["Rosa", "Right."]], [
        pick("Tell them you guessed, what you learned, and what is true.", "rosa-correction", needs=["flag", "corrected"]),
        pick("Offer a clinic rota so farms get water on the other days.", "rosa-steady-tap", needs=["min", "fairness", 3]),
        pick("Ask for steady water for the clinic and nothing more.", "rosa-quiet-ward")],
        None, ()),
]

ENDINGS = {
    "rosa-correction": {"title": "The Correction", "text": [
        "Rosa says it in front of everyone: she guessed, and the guess ran.", "A few people stay cross. More of them ask her first, next time."]},
    "rosa-steady-tap": {"title": "Steady Tap", "text": [
        "The clinic fills on three days and the terraces on the others.", "It is fiddly and there is a chart on the fridge. It works most weeks."]},
    "rosa-quiet-ward": {"title": "Quiet Ward", "text": [
        "The clinic keeps its water and the ward stays calm.", "On the way home Rosa looks up at the brown rows and does not look away quickly."]},
}
