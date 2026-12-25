"""The fact ledger: every world fact the threads assert. The same fact id may never have two different values."""


def ledger(scenes):
    """(facts, clashes): facts keeps the first value of each id; clashes lists [fact, scene id] for every disagreement."""
    facts, clashes = {}, []
    for one in scenes:
        for fact, value in sorted(one.get("facts", {}).items()):
            if fact in facts and facts[fact] != value:
                clashes.append([fact, one["id"]])
            facts.setdefault(fact, value)
    return facts, clashes
