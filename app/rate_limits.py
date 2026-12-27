"""The in-process per-address / per-account brakes (FailureLimiter instances) and the helpers that use them. Layer 1."""

from fastapi import HTTPException, Request

from throttle import FailureLimiter


# Online-guessing brakes. A wrong password counts against BOTH the username
# (so a distributed guesser is stopped) and the client address (so one machine
# cannot try many usernames); a wrong save code counts against the address.
# Successes clear the counters. See throttle.py.
LOGIN_FAILURE_LIMITER = FailureLimiter(max_failures=8, window_seconds=15 * 60)
LOGIN_IP_FAILURE_LIMITER = FailureLimiter(max_failures=40, window_seconds=15 * 60)
SAVE_CODE_MISS_LIMITER = FailureLimiter(max_failures=40, window_seconds=15 * 60)


# Per-address brakes on the unauthenticated write routes, so a script cannot
# fill the database. Every call counts (not just failures). Generous: a real
# player is nowhere near these. In-process like the others (see throttle.py).
SIGNUP_LIMITER = FailureLimiter(max_failures=20, window_seconds=3600)
RATING_LIMITER = FailureLimiter(max_failures=60, window_seconds=3600)
SAVE_CREATE_LIMITER = FailureLimiter(max_failures=60, window_seconds=3600)
ANSWER_REPORT_LIMITER = FailureLimiter(max_failures=120, window_seconds=3600)
PAGEVIEW_LIMITER = FailureLimiter(max_failures=120, window_seconds=3600)
CLAIM_REPORT_LIMITER = FailureLimiter(max_failures=30, window_seconds=3600)
ACTIVITY_LIMITER = FailureLimiter(max_failures=300, window_seconds=3600)
ACTIVITY_SETTING_LIMITER = FailureLimiter(max_failures=30, window_seconds=3600)


# Z-10: save snapshots, per ACCOUNT (the key is the user id). The widget takes one before a Load, a
# New Game or a restore and one per 10 minutes of autosave, so 40 an hour is far above real play.
SNAPSHOT_LIMITER = FailureLimiter(max_failures=40, window_seconds=3600)


# Z-17: "Report a problem" reports, per address (a real player sends a handful at most).
BUG_REPORT_LIMITER = FailureLimiter(max_failures=15, window_seconds=3600)


# Z-7: profile progress posts, per ACCOUNT (the key is the user id). shared/profile.js posts at most
# about once every five minutes per game, so 90 an hour is far above real play.
PROFILE_UPDATE_LIMITER = FailureLimiter(max_failures=90, window_seconds=3600)


# Y-1: public profile lookups, per address, so usernames cannot be walked quickly.
PROFILE_LOOKUP_LIMITER = FailureLimiter(max_failures=300, window_seconds=3600)
# Y-4: friend requests and other friend writes, per ACCOUNT. Adding friends by hand is a handful a day.
FRIEND_REQUEST_LIMITER = FailureLimiter(max_failures=30, window_seconds=3600)
FRIEND_WRITE_LIMITER = FailureLimiter(max_failures=120, window_seconds=3600)


# Z-2: challenge links and results per ACCOUNT, lookups per address.
CHALLENGE_LIMITER = FailureLimiter(max_failures=30, window_seconds=3600)
CHALLENGE_RESULT_LIMITER = FailureLimiter(max_failures=60, window_seconds=3600)
CHALLENGE_LOOKUP_LIMITER = FailureLimiter(max_failures=300, window_seconds=3600)

# Y-17: pin and unpin, per ACCOUNT.
UPDATE_PIN_LIMITER = FailureLimiter(max_failures=200, window_seconds=3600)


# L-12: farm visits. Sharing and package removal per ACCOUNT, care packages per ACCOUNT, lookups per address (so
# codes cannot be guessed quickly).
FARM_SHARE_LIMITER = FailureLimiter(max_failures=60, window_seconds=3600)
CARE_PACKAGE_LIMITER = FailureLimiter(max_failures=20, window_seconds=3600)
FARM_LOOKUP_LIMITER = FailureLimiter(max_failures=120, window_seconds=3600)

# QI-46: board groups. Writes and join tries per ACCOUNT, wrong invite codes per address.
GROUP_WRITE_LIMITER = FailureLimiter(max_failures=60, window_seconds=3600)
GROUP_JOIN_LIMITER = FailureLimiter(max_failures=20, window_seconds=3600)
GROUP_JOIN_MISS_LIMITER = FailureLimiter(max_failures=30, window_seconds=15 * 60)

# QI-47 and QI-48: nudges and gifts, per ACCOUNT.
SOCIAL_WRITE_LIMITER = FailureLimiter(max_failures=60, window_seconds=3600)

# Z-16: co-op forests. Turns and new worlds, and join tries per ACCOUNT, wrong invite codes per address.
COOP_WRITE_LIMITER = FailureLimiter(max_failures=120, window_seconds=3600)
COOP_JOIN_LIMITER = FailureLimiter(max_failures=20, window_seconds=3600)
COOP_JOIN_MISS_LIMITER = FailureLimiter(max_failures=30, window_seconds=15 * 60)

# R4-PC-13: the shared grove. Moves and new groves, and join tries per ACCOUNT, wrong invite codes per address.
GROVE_WRITE_LIMITER = FailureLimiter(max_failures=120, window_seconds=3600)
GROVE_JOIN_LIMITER = FailureLimiter(max_failures=20, window_seconds=3600)
GROVE_JOIN_MISS_LIMITER = FailureLimiter(max_failures=30, window_seconds=15 * 60)

# R4-PI-21: bottle messages. Sending and taking back per ACCOUNT, opening per address (codes cannot be guessed quickly).
BOTTLE_WRITE_LIMITER = FailureLimiter(max_failures=30, window_seconds=3600)
BOTTLE_LOOKUP_LIMITER = FailureLimiter(max_failures=120, window_seconds=3600)

# R4-CLP-9: Chronicle badge cards. Sharing per ACCOUNT, reading a friend's code per address.
BADGE_WRITE_LIMITER = FailureLimiter(max_failures=60, window_seconds=3600)
BADGE_LOOKUP_LIMITER = FailureLimiter(max_failures=300, window_seconds=3600)


# R4-PW-14: co-op rooms. Turns and new rooms, and join tries per ACCOUNT, wrong invite codes per address.
ROOM_WRITE_LIMITER = FailureLimiter(max_failures=120, window_seconds=3600)
ROOM_JOIN_LIMITER = FailureLimiter(max_failures=20, window_seconds=3600)
ROOM_JOIN_MISS_LIMITER = FailureLimiter(max_failures=30, window_seconds=15 * 60)


WRITE_LIMITERS = (
    SIGNUP_LIMITER, RATING_LIMITER, SAVE_CREATE_LIMITER, ANSWER_REPORT_LIMITER, PAGEVIEW_LIMITER, SNAPSHOT_LIMITER,
    BUG_REPORT_LIMITER, PROFILE_UPDATE_LIMITER, PROFILE_LOOKUP_LIMITER, FRIEND_REQUEST_LIMITER, FRIEND_WRITE_LIMITER,
    CHALLENGE_LIMITER, CHALLENGE_RESULT_LIMITER, CHALLENGE_LOOKUP_LIMITER,
    UPDATE_PIN_LIMITER, CLAIM_REPORT_LIMITER, ACTIVITY_LIMITER, ACTIVITY_SETTING_LIMITER,
    FARM_SHARE_LIMITER, CARE_PACKAGE_LIMITER, FARM_LOOKUP_LIMITER,
    GROUP_WRITE_LIMITER, GROUP_JOIN_LIMITER, GROUP_JOIN_MISS_LIMITER,
    SOCIAL_WRITE_LIMITER, ROOM_WRITE_LIMITER, ROOM_JOIN_LIMITER, ROOM_JOIN_MISS_LIMITER,
    COOP_WRITE_LIMITER, COOP_JOIN_LIMITER, COOP_JOIN_MISS_LIMITER,
    GROVE_WRITE_LIMITER, GROVE_JOIN_LIMITER, GROVE_JOIN_MISS_LIMITER,
    BOTTLE_WRITE_LIMITER, BOTTLE_LOOKUP_LIMITER,
    BADGE_WRITE_LIMITER, BADGE_LOOKUP_LIMITER,
)


def _client_key(request: Request) -> str:
    """The caller's address: the first X-Forwarded-For entry when behind the
    host's proxy, else the socket peer."""
    forwarded = request.headers.get("x-forwarded-for", "")
    if forwarded.strip():
        return forwarded.split(",")[0].strip()[:64]
    return request.client.host if request.client else "unknown"


def _throttle(limiter: FailureLimiter, request: Request, detail: str = "Too many requests, try again later") -> None:
    key = _client_key(request)
    if limiter.blocked(key):
        raise HTTPException(status_code=429, detail=detail)
    limiter.record_failure(key)


def reset_write_limiters() -> None:
    for limiter in WRITE_LIMITERS:
        limiter.reset()
