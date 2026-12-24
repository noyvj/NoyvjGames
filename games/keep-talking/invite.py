"""Tern Locker -- reading an invite link or a typed job code. Only a job and a seat can come out of it; anything else is refused. The link never carries an
answer, a name or anything about the player."""

import jobs

SEATS = ("panel", "manual")


def job_from_code(text):
    """"C3J2" / "c3j2" -> "c3j2"; a five-character Endless code -> "e:CODE"; anything else -> ""."""
    if not isinstance(text, str) or len(text) > 16:
        return ""
    raw = text.strip()
    if raw.lower() in jobs.ORDER:
        return raw.lower()
    code = jobs.normal_code(raw)
    return "e:" + code if code else ""


def parse(code, role):
    """(job id, seat) for a valid invite, else None."""
    job = job_from_code(code)
    if not job or role not in SEATS:
        return None
    return job, role


def other(seat):
    return "manual" if seat == "panel" else "panel"


def query(job_id, seat):
    """The query string (no leading "?") that opens this job from `seat`."""
    return "join=%s&role=%s" % (jobs.code_of(job_id), seat)
