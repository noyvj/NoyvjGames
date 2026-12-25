"""The ten fixed events of the dry week. Each happens in all three threads on the same day. The News line depends only on the reservoir (high, middle
or low bucket); what each person makes of it is their own."""

from events_week import EVENTS

ORDER = list(EVENTS)


def bucket(reservoir):
    return "high" if reservoir >= 30 else "middle" if reservoir >= 27 else "low"


def news(event_id, level):
    return EVENTS[event_id][level]


def telling(event_id, thread):
    """[speaker, text]: how this thread hears about the event."""
    return list(EVENTS[event_id]["told"][thread])
