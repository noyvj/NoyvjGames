"""R4-PG-12 Brownout City (story and rules): eight nights in an invented city that rations power by district. Each
night one resident tells it; you choose which districts get power. No luck, no timer, and it can always be replayed."""

from grid_state_features import feature_field

# (id, name, units it draws)
DISTRICTS = (("spire", "The Spire", 5), ("rust", "Rustrow", 4), ("low", "Lowmarket", 4), ("stacks", "The Stacks", 3),
             ("pumps", "Pumpworks", 2))
# (supply, district of the voice, speaker, what they say, if their district is lit, if it is dark)
NIGHTS = (
    (11, "low", "Ilse, clinic nurse, Lowmarket", "First night of the ration order. The clinic has one fridge and a "
     "queue. The order says a district is on or off, nothing between.", "The fridge hummed all night. I slept at the "
     "desk with the light on, out of habit.", "We moved the vials into a bucket of well water and counted hours."),
    (10, "stacks", "Marit, top floor, The Stacks", "The lift is how I see the sky. Without it I "
     "live on the ninth floor and nowhere else.", "The lift ran. I went down, bought onions and came up again, all "
     "for the pleasure of it.", "Nine floors of stairs. A boy from the fourth carried my water up and would not stop "
     "for tea."),
    (9, "rust", "Dov, welder, Rustrow", "No current, no work. No work, no ration tokens. The foreman says the Spire "
     "pays for its power. He does not say with what.", "Sparks till dawn. Four of us got paid.", "We sat on the cold "
     "benches and played cards for buttons. Somebody lost a very good button."),
    (12, "spire", "Vale, junior analyst, The Spire", "Up here the glass stays warm. My job is to draw the ration map. "
     "I have never walked most of it.", "The servers ran and nobody upstairs noticed anything, which is what they "
     "pay for.", "I watched from a dark window. The Stacks had their lamps out on the sills. I had not known they "
     "did that."),
    (8, "pumps", "Kesh, pump operator, Pumpworks", "The smallest district on the map and every tap depends on it. "
     "Please draw me in first. Or do not, and tell them why.", "Pressure held. Nobody thought about water, and that "
     "is the whole job.", "By morning the tanks were low and the standpipe queue went round the corner."),
    (10, "low", "Ilse, clinic nurse, Lowmarket", "Word is out that someone upstairs draws the map. People bring me "
     "their complaints as if I hold the pencil.", "A baby was born under a real lamp. The mother asked who to thank.",
     "A baby was born by bicycle-lamp. Both are well. The father is still pedalling in his sleep."),
    (9, "stacks", "Marit, The Stacks", "We have started sharing. One lit flat a floor, the door open, whoever wants "
     "it comes.", "My door was open. Eleven people and a cat I do not know.", "No lit flat to share, so we shared the "
     "dark, which goes further."),
    (11, "rust", "Dov, welder, Rustrow", "Last night of the order. They will read the meters and decide what the city "
     "learned.", "I welded the standpipe handle back on for Kesh, for free. Do not tell the foreman.", "I came home "
     "early and fixed my own chair. It has wobbled for six years."),
)
ENDINGS = {
    "dry": ("Dry Taps", "The pumps were left dark too often. The city spends the spring queuing with buckets, and the "
            "ration order is torn up by people carrying water past the Spire's door."),
    "shared": ("The Shared Dark", "No district was made to carry it. The order is renewed, but the map is now drawn "
               "in the open, at a table with a chair for each district. Vale brings the pencils."),
    "spire": ("The Spire's City", "The glass never went dark. Upstairs calls the ration a success. Downstairs stops "
              "asking upstairs for anything, and quietly builds its own."),
    "below": ("Lights Below", "The Spire sat dark most nights and somebody important noticed. Within a month there is "
              "money for new lines, found remarkably quickly."),
    "usual": ("Another Winter", "The order lapses. Some did better than others and everyone remembers exactly who. "
              "There will be another winter."),
}


def _clean_brownout(raw):
    if not isinstance(raw, list):
        return []
    out = []
    for night, mask in enumerate(raw[:len(NIGHTS)]):
        if isinstance(mask, bool) or not isinstance(mask, int) or not 0 <= mask < 2 ** len(DISTRICTS):
            break
        if load_of(mask) > NIGHTS[night][0]:
            break
        out.append(mask)
    return out


def load_of(mask):
    return sum(d[2] for i, d in enumerate(DISTRICTS) if mask >> i & 1)


def is_lit(mask, district):
    return bool(mask >> [d[0] for d in DISTRICTS].index(district) & 1)


def dark_counts(masks):
    return {d[0]: sum(1 for m in masks if not is_lit(m, d[0])) for d in DISTRICTS}


def ending_for(masks):
    """The ending id after all eight nights, or "" before that."""
    if len(masks) < len(NIGHTS):
        return ""
    dark = dark_counts(masks)
    if dark["pumps"] >= 3:
        return "dry"
    homes = [dark[d[0]] for d in DISTRICTS if d[0] != "pumps"]  # the pumps have their own ending
    if max(homes) - min(homes) <= 2:
        return "shared"
    if dark["spire"] == 0:
        return "spire"
    if dark["spire"] >= 6:
        return "below"
    return "usual"


feature_field("brownout", list, _clean_brownout)
