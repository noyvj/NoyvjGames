import uuid

from sqlalchemy import Text, JSON, Boolean, Column, DateTime, Float, ForeignKey, Index, Integer, String, UniqueConstraint, false, func

from database import Base


class Rating(Base):
    __tablename__ = "ratings"

    id = Column(Integer, primary_key=True)
    game_slug = Column(String, nullable=False, index=True)
    # Nullable as of the climate-quartet feedback prompt (Canopy onward):
    # a feedback-prompt row has a `response` but no star rating, and the
    # hub's star-rating widget has a `stars` but no `response`. One row is
    # always at least one of the two — see RatingIn's validation.
    stars = Column(Integer, nullable=True)
    comment = Column(String, nullable=True)
    response = Column(String, nullable=True)
    # Admin "this is a test, hide it" flag: hidden rows are skipped by the
    # public GET /ratings/{slug} but still listed (with the flag) to admin.
    is_hidden = Column(Boolean, nullable=False, default=False, server_default=false())
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class Save(Base):
    """Save-System-Design.md Phase 1: save codes, no accounts. `id` is a
    Python-generated UUID string rather than Postgres' gen_random_uuid()
    so the type is portable to the sqlite engine the test suite uses —
    same effective uniqueness guarantee, no dialect-specific default.
    `save_data` uses the generic JSON type (stored as JSON, not JSONB) —
    the access pattern here is always a full fetch/overwrite by
    save_code, never a query into the JSON itself, so JSONB's indexing
    benefits don't apply and portable JSON is the simpler choice.
    """

    __tablename__ = "saves"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    save_code = Column(String, unique=True, nullable=False, index=True)
    game_id = Column(String, nullable=False, index=True)
    save_data = Column(JSON, nullable=False)
    # Nullable: a save starts anonymous and only gets a user_id if/when its
    # code is claimed via POST /saves/{save_code}/claim after sign-in.
    user_id = Column(String, ForeignKey("users.id"), nullable=True, index=True)
    # U3: signed-in accounts get up to SAVE_SLOTS_PER_GAME numbered slots per
    # game. NULL slot = an anonymous save, or a claimed one not yet slotted.
    slot = Column(Integer, nullable=True)
    slot_name = Column(String, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


class SaveSnapshot(Base):
    """Z-10, the save "time machine": the last few automatic snapshots of a signed-in player's
    game state, taken by the save widget just before something overwrites it (Load, New Game,
    a restore) and on autosave. Capped to SNAPSHOTS_PER_SLOT per (account, game, slot) by
    deleting the oldest (see snapshots.py). `slot` is 1-3 for a numbered save slot and 0 when
    no slot was active. `size` is the JSON size in bytes and `summary` a one-line description
    the widget made. A brand-new table, so create_all builds it and patch_schema() needs no
    statement. Removed with the account (account_data.delete_account) and part of its export."""

    __tablename__ = "save_snapshots"
    __table_args__ = (Index("ix_save_snapshots_owner", "user_id", "game_id", "slot"),)

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String, ForeignKey("users.id"), nullable=False, index=True)
    game_id = Column(String, nullable=False)
    slot = Column(Integer, nullable=False, default=0, server_default="0")
    size = Column(Integer, nullable=False, default=0, server_default="0")
    summary = Column(String, nullable=True)
    save_data = Column(JSON, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class User(Base):
    """ACCOUNTS-AND-FEEDBACK-DESIGN.md Phase 2, revised: username +
    password, not the original magic-link/email design — no email
    provider has been set up, and email accounts are deliberately
    deferred (see planning/ACCOUNTS-AND-FEEDBACK-DESIGN.md). `id` is a
    Python-generated UUID string for the same sqlite-portability reason
    as Save.id above. `username` is stored lowercased (main.py normalizes
    it before every read/write) so two logins that only differ by case
    can't create lookalike duplicate accounts. `password_hash` is never
    the plaintext password — see main.py's `_hash_password`.
    """

    __tablename__ = "users"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    username = Column(String, unique=True, nullable=False, index=True)
    password_hash = Column(String, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    # Y31: this account's site-wide preferences (theme, text scale, reduced
    # motion) as a JSON string. Nullable: NULL means "never synced", which
    # clients treat as "keep whatever this device has". Only main.py's
    # whitelist validation ever writes it, so it never holds anything else.
    settings_json = Column(Text, nullable=True)
    # U9: optional email, used only so the site owner can verify a password-
    # reset request by hand. Visible to the admin, never to other players and
    # never in any public stat. NULL = none given.
    email = Column(String, nullable=True)
    # U7: marks an account (and, via user_id, its saves) as test data, hidden
    # from the admin view by default and excluded from the public stats.
    is_test = Column(Boolean, nullable=False, default=False, server_default=false())


class AuthSession(Base):
    """The bearer token returned by POST /auth/signup or /auth/login. A
    token has to be checkable against something on every later request,
    so this table is that something. Deliberately simple for MVP: no
    expiry, no rotation, no way to sign out other devices remotely —
    nothing currently invalidates an old bearer token early."""

    __tablename__ = "auth_sessions"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String, ForeignKey("users.id"), nullable=False, index=True)
    token = Column(String, unique=True, nullable=False, index=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class AnswerReport(Base):
    """Champ de Mots GRADING-AND-REVIEW-UPDATE.md §14.2.4: the "I think this
    should count" queue. Every written-answer prompt marked wrong can flag
    itself here, storing what was typed against what was marked correct. No
    auto-accept, ever, and no in-game admin UI (champ-de-mots/CLAUDE.md §14.4)
    — a human lists/filters this table directly (GET /answer-reports) and,
    for a genuine miss, hand-adds the phrasing to that catalog item's
    `accepted_fr`/`accepted_en` array themselves (see champ-de-mots/CLAUDE.md's
    Milestone 8 build note) before redeploying. `id` is a Python-generated
    UUID string for the same sqlite-portability reason as Save.id/User.id
    above. `game_id` defaults to this game but isn't hardcoded to it, in case
    another game ever wants the same reporting mechanism. `marked_correct_answer`
    is a JSON list (there can be more than one accepted phrasing already).
    """

    __tablename__ = "answer_reports"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    game_id = Column(String, nullable=False, index=True)
    item_id = Column(String, nullable=False, index=True)
    submitted_answer = Column(String, nullable=False)
    marked_correct_answer = Column(JSON, nullable=False)
    topic_type = Column(String, nullable=True, index=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    # U6: an admin marks a report done once it has been dealt with. Set only by
    # the admin-token-protected PATCH /answer-reports/{id}.
    is_resolved = Column(Boolean, nullable=False, default=False, server_default=false())
    resolved_at = Column(DateTime(timezone=True), nullable=True)
    # "Fixed" is separate from "done": done means the owner has dealt with a
    # report; fixed means the game's data or code was actually changed because
    # of it (set with PATCH /answer-reports/{id}/fixed, which also takes the AI
    # admin token, so the AI session can tick it itself and say what it did).
    is_fixed = Column(Boolean, nullable=False, default=False, server_default=false())
    fixed_note = Column(String, nullable=True)
    fixed_at = Column(DateTime(timezone=True), nullable=True)


class Feedback(Base):
    """ACCOUNTS-AND-FEEDBACK-DESIGN.md's site-wide feedback: usable either
    attached to a game (game_id set) or as general site feedback
    (game_id null). Distinct from the pre-existing Rating table above,
    which is the hub's star-rating widget + the climate games' in-game
    feedback prompt — this is the newer, account-aware, site-wide system."""

    __tablename__ = "feedback"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    game_id = Column(String, nullable=True, index=True)
    # Indexed (patch_schema() adds it to the live table): account export and
    # deletion filter feedback by user.
    user_id = Column(String, ForeignKey("users.id"), nullable=True, index=True)
    rating = Column(Integer, nullable=True)
    comment = Column(String, nullable=True)
    is_hidden = Column(Boolean, nullable=False, default=False, server_default=false())
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class LeaderboardEntry(Base):
    """Opt-in community leaderboards (see leaderboards.py): one row per
    (game, board, account) holding that account's best score. A row exists
    only because the player chose to submit it; deleting it is opting out."""

    __tablename__ = "leaderboard_entries"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    game_id = Column(String, nullable=False, index=True)
    board = Column(String, nullable=False, index=True)
    user_id = Column(String, ForeignKey("users.id"), nullable=False, index=True)
    score = Column(Float, nullable=False)
    detail = Column(String, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


class PoolDay(Base):
    """One community pool's running total for one UTC day (see pools.py):
    anonymous, no account or address is stored."""

    __tablename__ = "pool_days"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    game_id = Column(String, nullable=False, index=True)
    pool = Column(String, nullable=False, index=True)
    day = Column(String, nullable=False, index=True)  # "YYYY-MM-DD" (UTC)
    total = Column(Float, nullable=False, default=0.0)
    contributions = Column(Integer, nullable=False, default=0)


class PageView(Base):
    """Y29 (planning/TODO.md): one row per opt-in hub visit -- a plain
    row-count table rather than a single incrementing counter row, so a
    POST is a plain insert with no read-modify-write race to worry about.
    Deliberately carries nothing else: no IP, user agent, path, or session
    identifier, per Y29's own "not a third-party tracker" requirement --
    a row's mere existence is the entire signal."""

    __tablename__ = "pageviews"

    id = Column(Integer, primary_key=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class OwnerNote(Base):
    """A small named JSON document that belongs to the site owner (for now: the ideas page's
    answers, key "ideas-answers"). Written only by the owner account, readable by the owner
    and by the AI sessions' admin token, so answers typed on the site do not need exporting by
    hand. One row per key; the value is stored as JSON text and capped in size by the endpoint."""

    __tablename__ = "owner_notes"

    key = Column(String, primary_key=True)
    value_json = Column(Text, nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


class ScoreEntry(Base):
    """General opt-in board rows (see boards.py): one row per (game, board,
    account, window, period) holding that account's best score in that window.
    A row exists only because the player opted in; the table stores the account
    id (never shown) and the score. `window` is daily/weekly/alltime and
    `period` the UTC date, ISO week or "all". `is_hidden` is the admin's "this is
    a test, hide it" flag: hidden rows vanish from the public board, its ranks
    and its small-group count."""

    __tablename__ = "score_entries"
    __table_args__ = (
        UniqueConstraint("game_id", "board", "user_id", "window", "period", name="uq_score_entry"),
        Index("ix_score_entries_board_window", "game_id", "board", "window", "period"),
    )

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    game_id = Column(String, nullable=False)
    board = Column(String, nullable=False)
    user_id = Column(String, ForeignKey("users.id"), nullable=False, index=True)
    window = Column(String, nullable=False)
    period = Column(String, nullable=False)
    score = Column(Float, nullable=False)
    detail = Column(String, nullable=True)
    is_hidden = Column(Boolean, nullable=False, default=False, server_default=false())
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


class ScoreProfile(Base):
    """The one account-level board setting: show the username instead of an
    anonymous 'Player 7F2Q' handle. A separate small table (not a users column)
    so the live database needs no schema patch. No row means the default: anonymous."""

    __tablename__ = "score_profiles"

    user_id = Column(String, ForeignKey("users.id"), primary_key=True)
    show_username = Column(Boolean, nullable=False, default=False, server_default=false())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


class HelpfulVote(Base):
    """Y-24: the "was this helpful?" thumbs on a What's New entry. One row per
    (entry, voter): `voter_key` is "u:<user id>" for a signed-in account or
    "a:<token>" for an anonymous browser (a random string the browser makes up;
    it identifies nothing). Voting again changes the vote, never adds a second.
    `user_id` is set only for account votes, so deleting the account removes them
    and the admin tallies can leave test accounts out. A brand-new table, so
    create_all builds it and no patch_schema() statement is needed."""

    __tablename__ = "helpful_votes"
    __table_args__ = (UniqueConstraint("entry_id", "voter_key", name="uq_helpful_vote"),)

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    entry_id = Column(String, nullable=False, index=True)
    voter_key = Column(String, nullable=False)
    user_id = Column(String, ForeignKey("users.id"), nullable=True, index=True)
    helpful = Column(Boolean, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


class BugReport(Base):
    """Z-17: the shared "Report a problem" button's reports (shared/report-problem.js).

    Everything optional is opt-in on the player's side: the widget shows a plain-text preview of
    exactly what will be sent and leaves every attachment box unticked, so a null `browser`,
    `viewport`, `console_log`, `attachment` or `user_id` means "the player did not attach it". The
    `attachment` object is validated in bug_reports.py (today only {"save_code": "XXXX-XXXX"}).
    `user_id` is set only when a signed-in player ticked "link this to my account"; those rows are
    part of the account export and are deleted with the account. Triage flags match answer_reports:
    resolved = the owner dealt with it, fixed = a code or data change was made because of it.
    A brand-new table, so create_all builds it and patch_schema() needs no statement."""

    __tablename__ = "bug_reports"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    game_id = Column(String, nullable=False, index=True)
    page = Column(String, nullable=True)
    note = Column(Text, nullable=False)
    schema_version = Column(String, nullable=True)
    browser = Column(String, nullable=True)
    viewport = Column(String, nullable=True)
    console_log = Column(JSON, nullable=True)
    attachment = Column(JSON, nullable=True)
    user_id = Column(String, ForeignKey("users.id"), nullable=True, index=True)
    is_resolved = Column(Boolean, nullable=False, default=False, server_default=false())
    resolved_at = Column(DateTime(timezone=True), nullable=True)
    is_fixed = Column(Boolean, nullable=False, default=False, server_default=false())
    fixed_note = Column(String, nullable=True)
    fixed_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class UserProfile(Base):
    """Z-7 / Y-1: one account's profile data. A separate table (not users columns) so the live
    database needs no schema patch: create_all builds it. No row means the defaults (profile OFF,
    no progress). `is_public` is the single switch behind the public page; it is False until the
    owner turns it on. `games_json` maps game slug -> {"seconds": int, "achievements": int} and is
    fed by shared/profile.js (the games call profile.update at save time); `streaks_json` maps
    "<game>:<label>" -> longest value seen; `event_badges_json` is a list of seasonal badge ids.
    Nothing in here is ever an email, a save or a token. Removed with the account and part of
    its export."""

    __tablename__ = "user_profiles"

    user_id = Column(String, ForeignKey("users.id"), primary_key=True)
    is_public = Column(Boolean, nullable=False, default=False, server_default=false())
    favourite_game = Column(String, nullable=True)
    games_json = Column(JSON, nullable=True)
    streaks_json = Column(JSON, nullable=True)
    event_badges_json = Column(JSON, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


class GhostSeries(Base):
    """R-33 (Continuum peer-city ghost, see ghosts.py): one account's published, anonymous settlement
    trajectory. A separate NEW table, so create_all builds it and patch_schema() needs no statement.
    One row per (game, account), replaced on every re-publish and removed by DELETE /ghosts/{game}.
    `series_json` is a compact list of per-season number rows ([season, era, people, score] for
    Continuum) and nothing else: never free text, a username or a save. `user_id` is the owner (used
    only to keep one row per account, to delete it and to never show you your own); it is never
    returned. The foreign key cascades on the database, and reads join `users` so a row whose account
    is gone is never served. `is_hidden` is the admin's (or the report threshold's) hide flag."""

    __tablename__ = "ghost_series"
    __table_args__ = (
        UniqueConstraint("game_id", "user_id", name="uq_ghost_series_game_user"),
        Index("ix_ghost_series_band", "game_id", "scenario", "hard"),
    )

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    game_id = Column(String, nullable=False)
    user_id = Column(String, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    scenario = Column(String, nullable=False)
    hard = Column(Boolean, nullable=False, default=False, server_default=false())
    era = Column(Integer, nullable=False)
    seasons = Column(Integer, nullable=False)
    series_json = Column(JSON, nullable=False)
    is_hidden = Column(Boolean, nullable=False, default=False, server_default=false())
    report_count = Column(Integer, nullable=False, default=0, server_default="0")
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


class GhostReport(Base):
    """A "report this settlement" click on a ghost. It stores the ghost's id, a reason from a fixed
    list and nothing about the reporter (no account, no address). A new table. `is_resolved` is the
    owner's triage flag in the admin list."""

    __tablename__ = "ghost_reports"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    game_id = Column(String, nullable=False, index=True)
    ghost_id = Column(String, nullable=False, index=True)
    reason = Column(String, nullable=False)
    is_resolved = Column(Boolean, nullable=False, default=False, server_default=false())
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class FriendLink(Base):
    """Y-4: one row per unordered pair of accounts. `user_a` is always the smaller id, so a pair can
    only exist once; `requester_id` says who asked. status is "pending" until the other side accepts
    ("accepted"). Declining, cancelling and unfriending delete the row. No message of any kind is
    stored. A new table, so create_all builds it and patch_schema() needs no statement."""

    __tablename__ = "friend_links"
    __table_args__ = (UniqueConstraint("user_a", "user_b", name="uq_friend_pair"),)

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    user_a = Column(String, ForeignKey("users.id"), nullable=False, index=True)
    user_b = Column(String, ForeignKey("users.id"), nullable=False, index=True)
    requester_id = Column(String, nullable=False)
    status = Column(String, nullable=False, default="pending", server_default="pending")
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


class FriendSettings(Base):
    """Y-4: the account's friend switches. No row means everything OFF: nobody can send this account
    a request, friends see nothing about it, and its profile is not shown to friends."""

    __tablename__ = "friend_settings"

    user_id = Column(String, ForeignKey("users.id"), primary_key=True)
    accept_requests = Column(Boolean, nullable=False, default=False, server_default=false())
    share_activity = Column(Boolean, nullable=False, default=False, server_default=false())
    profile_friends = Column(Boolean, nullable=False, default=False, server_default=false())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


class FriendActivity(Base):
    """Y-4: the last game played and the current run of play days, kept ONLY while the account has
    share_activity on (turning it off deletes the row). Days are UTC dates, never times."""

    __tablename__ = "friend_activity"

    user_id = Column(String, ForeignKey("users.id"), primary_key=True)
    last_game = Column(String, nullable=False)
    last_day = Column(String, nullable=False)  # "YYYY-MM-DD" (UTC)
    streak_days = Column(Integer, nullable=False, default=1, server_default="1")


class Challenge(Base):
    """Z-2: "beat my score on this seed". Created only when a signed-in player ticks the box; the
    link itself works without it. Holds the game slug, the seed or puzzle code, one number and who
    may answer ("friends" or "link"). No free text. One row per (account, game, seed)."""

    __tablename__ = "challenges"
    __table_args__ = (UniqueConstraint("user_id", "game_id", "seed", name="uq_challenge_seed"),)

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    code = Column(String, unique=True, nullable=False, index=True)
    user_id = Column(String, ForeignKey("users.id"), nullable=False, index=True)
    game_id = Column(String, nullable=False)
    seed = Column(String, nullable=False)
    score = Column(Float, nullable=False)
    audience = Column(String, nullable=False, default="friends", server_default="friends")
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


class ChallengeResult(Base):
    """Z-2: a player's answer to a challenge, sent only when they press "send my result". One row per
    (challenge, account), their best. `seen` is the challenger's "I have read this note" flag."""

    __tablename__ = "challenge_results"
    __table_args__ = (UniqueConstraint("challenge_id", "user_id", name="uq_challenge_result"),)

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    challenge_id = Column(String, ForeignKey("challenges.id"), nullable=False, index=True)
    user_id = Column(String, ForeignKey("users.id"), nullable=False, index=True)
    score = Column(Float, nullable=False)
    beat = Column(Boolean, nullable=False, default=False, server_default=false())
    seen = Column(Boolean, nullable=False, default=False, server_default=false())
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


class UpdatePins(Base):
    """Y-17: the games a player asked to be told about. One row per account: {"slug": "date pinned"}.
    The server only keeps the list; the browser works out what is new from each game's changelog."""

    __tablename__ = "update_pins"

    user_id = Column(String, ForeignKey("users.id"), primary_key=True)
    pins_json = Column(Text, nullable=False, default="{}", server_default="{}")
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


class FriendRun(Base):
    """FY-55: the run code a player chose to share with their friends, one per (account, game). The code is a
    checked RUN-<GAME>-... string (friend_runs.py): numbers only, nothing typed. Only accepted friends can read
    it. A new table, so create_all builds it and patch_schema() needs no statement. Removed with the account and
    part of its export."""

    __tablename__ = "friend_runs"
    __table_args__ = (UniqueConstraint("user_id", "game_id", name="uq_friend_run"),)

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String, ForeignKey("users.id"), nullable=False, index=True)
    game_id = Column(String, nullable=False)
    code = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


class ClaimReport(Base):
    """CH-6: a Chronicle "this claim looks wrong" report. Anonymous: no account column at all. The note is the
    only text a player types (500 characters at most). A new table, so create_all builds it and patch_schema()
    needs no statement."""

    __tablename__ = "claim_reports"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    game_id = Column(String, nullable=False, index=True)
    set_id = Column(String, nullable=False)
    set_version = Column(Integer, nullable=False)
    claim_id = Column(String, nullable=False)
    claim_text = Column(Text, nullable=False)
    confidence = Column(String, nullable=False)
    reason = Column(String, nullable=False)
    note = Column(Text, nullable=False, default="")
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    is_resolved = Column(Boolean, nullable=False, default=False)
    resolved_at = Column(DateTime(timezone=True), nullable=True)
    is_fixed = Column(Boolean, nullable=False, default=False)
    fixed_note = Column(String, nullable=True)
    fixed_at = Column(DateTime(timezone=True), nullable=True)


class FarmShare(Base):
    """L-12: the farm picture a player chose to share (farm_visits.py): plot counts, decor, skin and day number, no
    name and no save. One per account. A new table, so create_all builds it and patch_schema() needs no statement.
    Removed with the account and part of its export."""

    __tablename__ = "farm_shares"

    user_id = Column(String, ForeignKey("users.id"), primary_key=True)
    code = Column(String, nullable=False, unique=True, index=True)
    farm_json = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


class CarePackage(Base):
    """L-12: up to five course word ids a signed-in visitor left on a shared farm. One per (farm owner, sender).
    The sender is kept only to replace their earlier package and to export or delete it; the owner never sees it.
    A new table, so create_all builds it. Removed with either account."""

    __tablename__ = "care_packages"
    __table_args__ = (UniqueConstraint("owner_id", "sender_id", name="uq_care_package"),)

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    owner_id = Column(String, ForeignKey("users.id"), nullable=False, index=True)
    sender_id = Column(String, ForeignKey("users.id"), nullable=False, index=True)
    words_json = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class ActivitySetting(Base):
    """Y-11: whether an account wants its username shown in the hub activity feed (off unless switched on).
    A new table, so create_all builds it. Removed with the account and part of its export."""

    __tablename__ = "activity_settings"

    user_id = Column(String, ForeignKey("users.id"), primary_key=True)
    show_name = Column(Boolean, nullable=False, default=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


class BoardGroup(Base):
    """QI-46: a private leaderboard group, joined with an invite code (groups.py). `name` is two words the server
    picks from fixed lists (players type no text). A new table, so create_all builds it and patch_schema() needs no
    statement."""

    __tablename__ = "board_groups"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    owner_id = Column(String, ForeignKey("users.id"), nullable=False, index=True)
    code = Column(String, nullable=False, unique=True, index=True)
    name = Column(String, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class BoardGroupMember(Base):
    """QI-46: one account in one group. `hide_score` keeps this account's scores out of what the others are sent.
    Removed with either the group or the account. A new table, so create_all builds it."""

    __tablename__ = "board_group_members"
    __table_args__ = (UniqueConstraint("group_id", "user_id", name="uq_board_group_member"),)

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    group_id = Column(String, ForeignKey("board_groups.id"), nullable=False, index=True)
    user_id = Column(String, ForeignKey("users.id"), nullable=False, index=True)
    hide_score = Column(Boolean, nullable=False, default=False, server_default=false())
    joined_at = Column(DateTime(timezone=True), server_default=func.now())


class HintWish(Base):
    """QI-47: "I am stuck on this game", posted by the player so friends may send a nudge (nudges.py). One per
    (account, game); ignored and pruned after a week. A new table, so create_all builds it."""

    __tablename__ = "hint_wishes"
    __table_args__ = (UniqueConstraint("user_id", "game_id", name="uq_hint_wish"),)

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String, ForeignKey("users.id"), nullable=False, index=True)
    game_id = Column(String, nullable=False)
    day = Column(String, nullable=False)  # "YYYY-MM-DD" (UTC)


class HintNudge(Base):
    """QI-47: one friend's nudge for one wish. No text of any kind. A new table, so create_all builds it."""

    __tablename__ = "hint_nudges"
    __table_args__ = (UniqueConstraint("wish_id", "sender_id", name="uq_hint_nudge"),)

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    wish_id = Column(String, ForeignKey("hint_wishes.id"), nullable=False, index=True)
    sender_id = Column(String, ForeignKey("users.id"), nullable=False, index=True)
    day = Column(String, nullable=False)


class GiftSetting(Base):
    """QI-48: whether this account accepts keepsake gifts from friends (off unless switched on). A new table, so
    create_all builds it."""

    __tablename__ = "gift_settings"

    user_id = Column(String, ForeignKey("users.id"), primary_key=True)
    accept_gifts = Column(Boolean, nullable=False, default=False, server_default=false())


class KeepsakeGift(Base):
    """QI-48: one keepsake (a game slug, see catalogue.py) from one friend to another. One per sender per UTC day.
    `dismissed` keeps the row, so putting a gift away does not give the sender a second one that day. A new table,
    so create_all builds it."""

    __tablename__ = "keepsake_gifts"
    __table_args__ = (UniqueConstraint("sender_id", "day", name="uq_gift_per_day"),)

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    sender_id = Column(String, ForeignKey("users.id"), nullable=False, index=True)
    recipient_id = Column(String, ForeignKey("users.id"), nullable=False, index=True)
    game_id = Column(String, nullable=False)
    day = Column(String, nullable=False)  # "YYYY-MM-DD" (UTC)
    dismissed = Column(Boolean, nullable=False, default=False, server_default=false())


class CommunityMember(Base):
    """QI-49: the accounts that chose to add their play days to the community bar (community.py). No row means no.
    A new table, so create_all builds it."""

    __tablename__ = "community_members"

    user_id = Column(String, ForeignKey("users.id"), primary_key=True)
    joined_at = Column(DateTime(timezone=True), server_default=func.now())


class CommunityDeed(Base):
    """QI-49: one "this account played this game on this day" light on the bar, kept for members only. Deleted on
    leaving, with the account, and once it is older than the bar it counts for. A new table, so create_all builds
    it."""

    __tablename__ = "community_deeds"
    __table_args__ = (UniqueConstraint("user_id", "game_id", "day", name="uq_community_deed"),)

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String, ForeignKey("users.id"), nullable=False, index=True)
    game_id = Column(String, nullable=False)
    day = Column(String, nullable=False, index=True)  # "YYYY-MM-DD" (UTC)


class CoopWorld(Base):
    """Z-16: one shared co-op forest (rules: COOP-MERGE-RULES.md and coop.py). `state` holds only the forest, the
    day and a short log by seat number: no names or account ids. New tables, so create_all builds them."""

    __tablename__ = "coop_worlds"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    game_id = Column(String, nullable=False, default="canopy")
    code = Column(String, nullable=False, unique=True, index=True)
    state = Column(JSON, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


class CoopMember(Base):
    """Z-16: one of the (at most two) players of a co-op world, with their waiting turn. Removed when they leave
    or delete the account."""

    __tablename__ = "coop_members"
    __table_args__ = (
        UniqueConstraint("world_id", "user_id", name="uq_coop_member"),
        UniqueConstraint("world_id", "seat", name="uq_coop_seat"),
    )

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    world_id = Column(String, ForeignKey("coop_worlds.id"), nullable=False, index=True)
    user_id = Column(String, ForeignKey("users.id"), nullable=False, index=True)
    seat = Column(Integer, nullable=False)
    turn_day = Column(String, nullable=True)
    turn_action = Column(String, nullable=True)
    turn_plot = Column(Integer, nullable=True)
    joined_at = Column(DateTime(timezone=True), server_default=func.now())


class GroveWorld(Base):
    """R4-PC-13: one shared grove (rules: grove.py). `state` holds only the plots, a short log by seat number and two
    help counts: no names or account ids. New tables, so create_all builds them."""

    __tablename__ = "grove_worlds"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    code = Column(String, nullable=False, unique=True, index=True)
    state = Column(JSON, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class GroveMember(Base):
    """R4-PC-13: one of the (at most two) players of a shared grove, with today's used allowance. Removed when they
    leave or delete the account."""

    __tablename__ = "grove_members"
    __table_args__ = (
        UniqueConstraint("grove_id", "user_id", name="uq_grove_member"),
        UniqueConstraint("grove_id", "seat", name="uq_grove_seat"),
    )

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    grove_id = Column(String, ForeignKey("grove_worlds.id"), nullable=False, index=True)
    user_id = Column(String, ForeignKey("users.id"), nullable=False, index=True)
    seat = Column(Integer, nullable=False)
    day = Column(String, nullable=True)
    acts_used = Column(Integer, nullable=False, default=0)
    helps_used = Column(Integer, nullable=False, default=0)


class Bottle(Base):
    """R4-PI-21: one bottle message (bottles.py): two words from fixed lists under an invite code. `number` counts the
    sender's bottles so the oldest can be dropped. A new table, so create_all builds it."""

    __tablename__ = "bottles"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String, ForeignKey("users.id"), nullable=False, index=True)
    code = Column(String, nullable=False, unique=True, index=True)
    shell = Column(String, nullable=False)
    note = Column(String, nullable=False)
    number = Column(Integer, nullable=False, default=1)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class BadgeCard(Base):
    """R4-CLP-9: what one account chose to show friends in Chronicle (badges.py): an emblem and finished set ids under
    an invite code. A new table, so create_all builds it."""

    __tablename__ = "badge_cards"

    user_id = Column(String, ForeignKey("users.id"), primary_key=True)
    code = Column(String, nullable=False, unique=True, index=True)
    emblem = Column(String, nullable=False)
    sets_json = Column(String, nullable=False)


class KindSettings(Base):
    """R4-PW-13 and R4-PW-5: the two opt-ins (kindness.py). No row means both are off. A new table."""

    __tablename__ = "kind_settings"

    user_id = Column(String, ForeignKey("users.id"), primary_key=True)
    accept_notes = Column(Boolean, nullable=False, default=False)
    play_together = Column(Boolean, nullable=False, default=False)


class KindNote(Base):
    """R4-PW-13: one waiting preset note between two friends. No text. A new table."""

    __tablename__ = "kind_notes"
    __table_args__ = (UniqueConstraint("sender_id", "to_id", name="uq_kind_note"),)

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    sender_id = Column(String, ForeignKey("users.id"), nullable=False, index=True)
    to_id = Column(String, ForeignKey("users.id"), nullable=False, index=True)
    note = Column(String, nullable=False)
    day = Column(String, nullable=False)


class PlayDay(Base):
    """R4-PW-5: "played this game today", kept only for accounts that switched "played together" on; older days are
    removed at the next check-in. A new table."""

    __tablename__ = "play_days"
    __table_args__ = (UniqueConstraint("user_id", "game_id", name="uq_play_day"),)

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String, ForeignKey("users.id"), nullable=False, index=True)
    game_id = Column(String, nullable=False)
    day = Column(String, nullable=False)


class TogetherBadge(Base):
    """R4-PW-5: a game this account once played on the same day as a friend. It names nobody. A new table."""

    __tablename__ = "together_badges"
    __table_args__ = (UniqueConstraint("user_id", "game_id", name="uq_together_badge"),)

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String, ForeignKey("users.id"), nullable=False, index=True)
    game_id = Column(String, nullable=False)
    day = Column(String, nullable=False)


class CoopRoom(Base):
    """R4-PW-14: a two-person co-op room (rooms.py). `log` holds seat numbers and message ids only. A new table."""

    __tablename__ = "coop_rooms"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    code = Column(String, nullable=False, unique=True, index=True)
    game_id = Column(String, nullable=False)
    first_id = Column(String, ForeignKey("users.id"), nullable=False, index=True)
    second_id = Column(String, ForeignKey("users.id"), nullable=True, index=True)
    log = Column(JSON, nullable=False)
    turn = Column(Integer, nullable=False, default=1)
    day = Column(String, nullable=False)
