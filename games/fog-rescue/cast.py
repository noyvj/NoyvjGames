"""Fog Rescue -- who can be lost in the Thornwick Wood: five kinds, and twelve named travellers. Everyone here is invented."""

KINDS = {
    "fawn": ("Fawn", "A Fawn walks all the way to a light it can see."),
    "traveller": ("Traveller", "A traveller walks up to three steps toward a light they can see."),
    "owl": ("Owl", "An Owl glides over the trees to a lantern two tiles away or nearer."),
    "fox": ("Fox", "A Fox keeps two steps from a lamp it can see: it comes closer, or slips back."),
    "lamb": ("Lamb", "A Lamb ignores lamps. After the others have moved, it trots to the nearest one it can hear."),
}

TRAVELLERS = {
    "bryn": ("Bryn", "A tinker who mends kettles and swears the road moved in the night."),
    "odile": ("Odile", "A beekeeper, out late after a swarm that went home without her."),
    "tam": ("Tam", "Ten years old, and still holding the string of a kite that is somewhere else."),
    "mags": ("Mags", "The post carrier. Every letter is dry. Mags is not."),
    "ivo": ("Ivo", "A fiddler who played to keep their spirits up, until a string broke."),
    "nell": ("Nell", "A mapmaker who is being very quiet about having got lost."),
    "corin": ("Corin", "A charcoal burner who knows every tree here, only not in fog."),
    "sefa": ("Sefa", "A herbalist with a basket of the right leaves and the wrong turning."),
    "pim": ("Old Pim", "A retired ferryman who says rivers were easier: they only go one way."),
    "juno": ("Juno", "A baker's apprentice carrying bread for the cabin, a little less of it now."),
    "hollis": ("Hollis", "A ribbon seller who has been tying ribbons to branches, sensibly."),
    "agathe": ("Agathe", "A stargazer who came out for the one clear hour and did not get it."),
}


def plural(kind):
    return {"fawn": "Fawns", "traveller": "Travellers", "owl": "Owls", "fox": "Foxes", "lamb": "Lambs"}[kind]


def who(kinds, names):
    """A label for each creature in a wood, in order: traveller names, and a number when a kind appears twice."""
    out, named, seen = [], iter(names), {}
    for kind in kinds:
        if kind == "traveller":
            out.append(TRAVELLERS[next(named)][0])
            continue
        seen[kind] = seen.get(kind, 0) + 1
        out.append(KINDS[kind][0] if kinds.count(kind) == 1 else "%s %d" % (KINDS[kind][0], seen[kind]))
    return out
