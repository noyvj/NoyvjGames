"""Shared Station -- what the station remembers. Every field only ever grows (lit rooms never go dark), so loading a
save merges it with what is already here, and a hostile or damaged save can add nothing but valid values."""

import card
import crews
import deeds

MAX_SHELF = 144          # every name that could wave, many times over
MAX_WAVES = 60


def _rooms(value):
    if not isinstance(value, list):
        return set()
    return {i for i in value[:500] if isinstance(i, str) and i in deeds.BY_ID}


def _pairs(value, limit):
    out = []
    if isinstance(value, list):
        for item in value[:limit]:
            if (isinstance(item, list) and len(item) == 2 and isinstance(item[0], list) and card.valid_name(item[0])
                    and isinstance(item[1], int) and 1 <= item[1] <= card.WAVE_COUNT):
                out.append([list(item[0]), item[1]])
    return out


def _add(target, pairs, limit):
    for pair in pairs:
        if pair not in target and len(target) < limit:
            target.append(pair)


class Progress:
    def __init__(self):
        self.lit = set()
        self.fresh = set()           # lit, not yet looked into
        self.viewed = set()          # rooms whose card has been opened
        self.crews = set()           # sample crews visited
        self.cards = []              # friends' cards visited (their codes)
        self.sent = []               # [[visited name, wave], ...]
        self.shelf = []              # [[from name, wave], ...]
        self.rungs = {}
        self.card_made = False
        self.opinion = False         # the whole ladder was opened on one room
        self.name = None

    def visits(self):
        return len(self.crews) + len(self.cards)

    def to_dict(self):
        """Only what differs from a fresh station is written, so a fresh one saves as {}."""
        data = {}
        for key, value in (("lit", self.lit), ("fresh", self.fresh), ("viewed", self.viewed), ("crews", self.crews)):
            if value:
                data[key] = sorted(value)
        for key, value in (("cards", self.cards), ("sent", self.sent), ("shelf", self.shelf)):
            if value:
                data[key] = [list(v) if isinstance(v, list) else v for v in value]
        if self.rungs:
            data["rungs"] = dict(self.rungs)
        if self.card_made:
            data["card_made"] = True
        if self.opinion:
            data["opinion"] = True
        if self.name is not None:
            data["name"] = list(self.name)
        return data

    def merge(self, data):
        if not isinstance(data, dict):
            return
        lit = _rooms(data.get("lit"))
        fresh = _rooms(data.get("fresh"))
        # A room already known here keeps its own "new" mark; rooms first heard of from the save take the save's.
        self.fresh |= (fresh & lit) - self.lit
        self.lit |= lit
        self.viewed |= _rooms(data.get("viewed"))
        self.fresh -= self.viewed
        if isinstance(data.get("crews"), list):
            self.crews |= {c for c in data["crews"][:20] if isinstance(c, str) and c in crews.BY_ID}
        if isinstance(data.get("cards"), list):
            for code in data["cards"][:100]:
                try:
                    code = card.decode_card(code)["code"]
                except card.CardError:
                    continue
                if code not in self.cards and len(self.cards) < 100:
                    self.cards.append(code)
        _add(self.sent, _pairs(data.get("sent"), MAX_WAVES), MAX_WAVES)
        _add(self.shelf, _pairs(data.get("shelf"), MAX_SHELF), MAX_SHELF)
        if isinstance(data.get("rungs"), dict):
            for room, rung in list(data["rungs"].items())[:100]:
                if room in deeds.BY_ID and isinstance(rung, int) and 1 <= rung <= 3:
                    self.rungs[room] = max(rung, self.rungs.get(room, 0))
        self.card_made = self.card_made or data.get("card_made") is True
        self.opinion = self.opinion or data.get("opinion") is True
        if self.name is None and card.valid_name(data.get("name")):
            self.name = list(data["name"])
