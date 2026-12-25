"""Shared Station -- achievements (the hub-wide framework: `achievements.json` plus `achievements_earned` in the save).

All 14 are computed from what the station remembers, so a loaded save and a played one cannot disagree. None is timed,
hidden, lucky or losable, and every one can be reached without a friend: the sample crews wave back."""

import crews
import deeds
import station

# (id, label, description, fact, need)
ACHIEVEMENTS = (
    ("first_light", "First Light", "Light your first room.", "lit", 1),
    ("ten_lights", "Ten Lights", "Light 10 rooms.", "lit", 10),
    ("thirty_lights", "Thirty Lights", "Light 30 rooms.", "lit", 30),
    ("ring_lit", "Ring Lit", "Light every room of one ring.", "rings", 1),
    ("three_rings", "Three Rings", "Light three whole rings.", "rings", 3),
    ("whole_station", "Whole Station", "Light all %d rooms." % deeds.ROOMS, "lit", deeds.ROOMS),
    ("all_games_seen", "All Games Seen", "Have a lit room from 10 different games.", "games", 10),
    ("card_sent", "Card Sent", "Make a Station Card.", "card", 1),
    ("first_visit", "First Visit", "Visit a friend's station or a sample crew.", "visits", 1),
    ("all_crews", "All Three Crews", "Visit all three sample crews.", "crews", len(crews.CREWS)),
    ("guest_shelf", "Guest Shelf", "Receive a wave (a sample crew waves back when you wave).", "shelf", 1),
    ("waved_back", "Waved Back", "Leave a wave on a station you are visiting.", "sent", 1),
    ("quiet_corner", "Quiet Corner", "Look into all %d rooms." % deeds.ROOMS, "viewed", deeds.ROOMS),
    ("second_opinion", "Second Opinion", "Open every step of a suggestion for one room.", "opinion", 1),
)
IDS = tuple(a[0] for a in ACHIEVEMENTS)


def facts(progress):
    return {"lit": len(progress.lit), "rings": station.rings_complete(progress.lit), "games": len(station.games_lit(progress.lit)),
            "card": int(progress.card_made), "visits": progress.visits(), "crews": len(progress.crews),
            "shelf": len(progress.shelf), "sent": len(progress.sent), "viewed": len(progress.viewed),
            "opinion": int(progress.opinion)}


def earned(values):
    return [i for i, _l, _d, fact, need in ACHIEVEMENTS if values.get(fact, 0) >= need]


def view(values):
    out = []
    for i, label, description, fact, need in ACHIEVEMENTS:
        have = min(values.get(fact, 0), need)
        out.append({"id": i, "label": label, "description": description, "earned": have >= need, "have": have, "need": need})
    return out


def summary(values):
    return "%d of %d achievements earned" % (len(earned(values)), len(ACHIEVEMENTS))
