"""Dev Okafor's thread: seven days keeping the taps running, two scenes a day, three endings. Dev is careful, tired and not above a shortcut."""

from graph import pick, scene

FIRST = "dev-1a"

SCENES = [
    scene("dev-1a", 1, [["Chair Aalto", "Dev, someone on the radio says the leaks are yours."], ["Dev", "The leaks are the pipes'. I just introduce them."],
                        ["Chair Aalto", "Can you have something cheerful for me by Friday?"]], [
        pick("Send her your two old leak reports, politely.", "dev-1b", {"trust": 1}, "sent-reports"),
        pick("Promise something cheerful and hope.", "dev-1b"),
        pick("Say on air that the council refused the repair.", "dev-1b", {"trust": -1}, "went-public")],
        "reservoir-report", ("dev", "reservoir", "aalto"), "leak-nrw", {"reservoir-day-1": 31, "leak-reports-before": 2}),
    scene("dev-1b", 1, [["Treatment plant", "Intake cloudiness sensor: three false alarms since midnight."], ["Dev", "It has been moody since June."],
                        ["Dev", "One new probe costs more than my bicycle. Both bicycles."]], [
        pick("Order a new probe and pay the rush fee.", "dev-2a", {"fairness": 1}, "ordered-probe"),
        pick("Clean the old one and keep an eye on it.", "dev-2a"),
        pick("Note it for next month's budget.", "dev-2a", {"trust": -1})],
        None, ("plant",), "turbidity-what"),
    scene("dev-2a", 2, [["Dev", "Dawn watering only. Now somebody has to explain that to forty gardens."], ["Lawn owner", "Mine is heritage grass."]], [
        pick("Write one plain notice that explains why.", "dev-2b", {"trust": 1}),
        pick("Just print the rule and the fine.", "dev-2b"),
        pick("Let the football pitch water too. They asked nicely.", "dev-2b", {"reservoir": -1, "fairness": -1}, harms="ilse")],
        "sprinkler-ban", ("sprinkler-ban", "drip-hours", "school"), "restriction-enforce", {"drip-hours": 2}),
    scene("dev-2b", 2, [["Dev", "Hi Ilse, any wet ground on the terraces? The upper main is old."], ["Ilse", "Soft patch by the road. You did not hear it from me.", "ilse:told-dev"],
                        ["Dev", "Waiting on the terraces. They are not quick to tell on a pipe.", "!ilse:told-dev"]], [
        pick("Walk the road yourself with the listening stick.", "dev-3a", {"reservoir": 1}, "found-leak"),
        pick("Add it to the list for next week.", "dev-3a"),
        pick("Ask the council for an emergency dig.", "dev-3a", {"reservoir": 2, "trust": 1, "fairness": 1}, "dig-funded", ["flag", "sent-reports"])],
        "wet-patch", ("upper-main", "terraces", "ilse"), "leak-listen"),
    scene("dev-3a", 3, [["Dev", "Backup pump is here. It trips whenever the cloudy-water alarm goes off."], ["Plant", "The alarm is going off."]], [
        pick("Silence the alarm so the backup pump can run.", "dev-3b", {"reservoir": 1, "trust": -1}, "muted-sensor", harms="rosa"),
        pick("Keep the alarm live and run the pump by hand in shifts.", "dev-3b", {"trust": 1, "fairness": 1}),
        pick("Take the terraces' power to feed the plant and keep the alarm on.", "dev-3b", {"reservoir": 1}, "cut-terraces", harms="ilse")],
        "pump-failure", ("meters",), "turbidity-why", {"pump-fails-day": 3}),
    scene("dev-3b", 3, [["Your boss", "Is the water safe?"], ["Dev", "The last lab sample was clean."], ["Your boss", "That is a date, not a yes."]], [
        pick("Send a fresh sample to the lab tonight.", "dev-4a", {"trust": 1, "fairness": 1}, "lab-sample"),
        pick("Say yes, safe. You are fairly sure.", "dev-4a", {"trust": -1}),
        pick("Sleep for four hours first. Everything waits.", "dev-4a")],
        None, (), "chlorine-first"),
    scene("dev-4a", 4, [["Dev", "Somebody started this at the school gate."], ["Phone", "The nurse says boil it. Is that true?"]], [
        pick("Put out a calm notice with the sample dates on it.", "dev-4b", {"trust": 1, "fairness": 1}, "posted-notice"),
        pick("Answer only the people who ask.", "dev-4b"),
        pick("Call it nonsense and blame whoever started it.", "dev-4b", {"trust": -2}, harms="rosa")],
        "the-rumour", ("rosa", "shop"), "boil-triggers", {"rumour-day": 4}),
    scene("dev-4b", 4, [["Dev", "At this level the intake is sucking closer to the mud."], ["Dev", "Low water is thicker water."]], [
        pick("Lower the pumping rate and stir up less.", "dev-5a", {"reservoir": 1}),
        pick("Keep full pressure so the taps stay happy.", "dev-5a", {"reservoir": -1}),
        pick("Flush the mains to clear the brown tap complaints.", "dev-5a", {"reservoir": -2, "trust": 1}, harms="ilse")],
        "heat-day", (), "reservoir-dead"),
    scene("dev-5a", 5, [["Rosa", "Clinic needs water for sterilising. Today, not Friday."], ["Dev", "Sam is on the road."]], [
        pick("Clinic first, then split the rest with the farms.", "dev-5b", {"fairness": 1}),
        pick("Fill the clinic to the brim and keep a reserve.", "dev-5b", {"reservoir": -1}, harms="ilse"),
        pick("Ask the clinic what it needs for one day, and send exactly that.", "dev-5b", {"trust": 1, "fairness": 1}, "counted-need")],
        "tanker-arrival", ("sam", "clinic"), "autoclave-heat", {"tanker-day": 5}),
    scene("dev-5b", 5, [["Dev", "Voss wants a list of meters to check tomorrow."], ["Dev", "I know which gates. I also know which people."]], [
        pick("List every meter that ran at night, friends included.", "dev-6a", {"fairness": 1}, "fair-list"),
        pick("Put the lawns first and hope Voss runs out of night.", "dev-6a", {"trust": -1}),
        pick("Ask Voss to go easy on anyone who comes forward.", "dev-6a", {"trust": 1})],
        "dry-thunder", ("voss",), "meter-night"),
    scene("dev-6a", 6, [["Dev", "I gave Ilse a heads-up. Warning or favour? Both."], ["Plant", "The sensor log has a gap from Wednesday, exactly the length of your patience.", "dev:muted-sensor"],
                        ["Plant", "The sensor log is complete. Complete, and very boring.", "!dev:muted-sensor"]], [
        pick("Write the gap into the log, with your name on it.", "dev-6b", {"trust": 1, "fairness": 1}, "logged-sensor", ["flag", "muted-sensor"]),
        pick("Leave the log as it is.", "dev-6b"),
        pick("Check the probe by hand with a bottle and a torch.", "dev-6b", {"trust": 1})],
        "night-inspection", (), "restriction-turns"),
    scene("dev-6b", 6, [["Dev", "Numbers for tomorrow. Real and short, the chair says."], ["Dev", "Pick two words. Not those two."]], [
        pick("One page: what we have, what we lose, what a fix costs.", "dev-7a", {"fairness": 1}, "one-page"),
        pick("A very large spreadsheet with tabs.", "dev-7a"),
        pick("Only the numbers that make the plant look good.", "dev-7a", {"trust": -1})],
        "council-called", ("council",), "leak-apparent", {"council-day": 7}),
    scene("dev-7a", 7, [["Partner", "You slept on the sofa in your boots."], ["Dev", "That counts as being ready."]], [
        pick("Ask Rosa and Ilse to check your page before the meeting.", "dev-7b", {"trust": 1, "fairness": 1}, "asked-both"),
        pick("Go in alone. You know the pipes.", "dev-7b")],
        None, (), "metering-leaks"),
    scene("dev-7b", 7, [["Chair Aalto", "Last word from the water office?"], ["Dev", "Pipes do not care who is right."]], [
        pick("Tell them everything: the sensor, the leak, the dates.", "dev-honest-numbers", needs=["flag", "logged-sensor"]),
        pick("Ask for the main to be dug up this month.", "dev-patch-holds", needs=["min", "fairness", 3]),
        pick("Keep the plant running and say little else.", "dev-plant-first")],
        None, ()),
]

ENDINGS = {
    "dev-honest-numbers": {"title": "Honest Numbers", "text": [
        "Dev reads out the muted alarm, in their own words, with the hour.", "It is an awful five minutes. After it, people believe the next page."]},
    "dev-patch-holds": {"title": "The Patch Holds", "text": [
        "A crew opens the terrace road in the second week.", "The split is the length of an arm. The reservoir stops quietly losing what nobody was using."]},
    "dev-plant-first": {"title": "Plant First", "text": [
        "The taps run all summer and nobody writes a song about it.", "The leak is still on the list. It is near the top now."]},
}
