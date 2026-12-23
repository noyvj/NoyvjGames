"""Z-2: POST/GET /challenges (the rules are in challenges.py)."""

from typing import List, Optional, Union

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, Field, StrictBool, StrictFloat, StrictInt
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

import challenges
import friends
from auth import get_current_user, get_current_user_optional
from database import get_db
from models import Challenge, ChallengeResult, User
from rate_limits import _throttle, CHALLENGE_LIMITER, CHALLENGE_LOOKUP_LIMITER, CHALLENGE_RESULT_LIMITER


router = APIRouter()

UNKNOWN = "That challenge does not exist any more."


class ChallengeIn(BaseModel):
    game: str = Field(max_length=64)
    seed: str = Field(max_length=64)
    score: Union[StrictInt, StrictFloat]
    opt_in: StrictBool = False
    audience: str = Field(default="friends", max_length=16)


class ChallengeResultIn(BaseModel):
    score: Union[StrictInt, StrictFloat]
    opt_in: StrictBool = False


class SeenIn(BaseModel):
    ids: List[str] = Field(max_length=200)


def _brake(limiter, key: str) -> None:
    if limiter.blocked(key):
        raise HTTPException(status_code=429, detail="Too many challenge actions, try again later")
    limiter.record_failure(key)


def _require_opt_in(opt_in: bool) -> None:
    if not opt_in:
        raise HTTPException(status_code=400, detail="opt_in must be true: nothing is stored unless the player asked for it")


@router.post("/challenges")
def create_challenge(
    payload: ChallengeIn,
    response: Response,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Store a challenge so friends see it and the challenger hears who beat it. Sending the same
    seed again updates the one row and keeps its code."""
    response.headers["Cache-Control"] = "no-store"
    cfg = challenges.config(payload.game)
    if cfg is None:
        raise HTTPException(status_code=404, detail="This game has no challenge links")
    _require_opt_in(payload.opt_in)
    score = challenges.valid_score(cfg, payload.score)
    if score is None or not challenges.valid_seed(cfg, payload.seed) or payload.audience not in challenges.AUDIENCES:
        raise HTTPException(status_code=422, detail="Bad seed, score or audience for this game")
    _brake(CHALLENGE_LIMITER, current_user.id)
    row = db.query(Challenge).filter(
        Challenge.user_id == current_user.id, Challenge.game_id == payload.game, Challenge.seed == payload.seed
    ).first()
    if row is None:
        row = Challenge(code=challenges.new_code(), user_id=current_user.id, game_id=payload.game, seed=payload.seed,
                        score=score, audience=payload.audience)
        db.add(row)
    else:
        row.audience = payload.audience
        if challenges.beats(cfg, score, row.score):
            row.score = score
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="Could not save the challenge, please try again")
    old = db.query(Challenge.id).filter(Challenge.user_id == current_user.id).order_by(
        Challenge.created_at.desc(), Challenge.id).offset(challenges.MAX_PER_ACCOUNT).all()
    if old:
        challenges.drop(db, [item[0] for item in old if item[0] != row.id])
        db.commit()
    return challenges.summary(row)


@router.get("/challenges")
def list_my_challenges(response: Response, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """The caller's own challenges with who answered, and the unread "someone beat you" notes."""
    response.headers["Cache-Control"] = "no-store"
    rows = db.query(Challenge).filter(Challenge.user_id == current_user.id).order_by(
        Challenge.created_at.desc(), Challenge.id).all()
    answers = challenges.results_for(db, current_user.id, rows)
    created, notes = [], []
    for row in rows:
        item = challenges.summary(row)
        item["results"] = []
        for result, username in answers.get(row.id, []):
            item["results"].append({"username": username, "score": result.score, "beat": bool(result.beat)})
            if result.beat and not result.seen:
                notes.append({"id": result.id, "code": row.code, "game": row.game_id, "seed": row.seed,
                              "from": username, "their_score": result.score, "your_score": row.score,
                              "unit": item["unit"]})
        created.append(item)
    return {"created": created, "notes": notes}


@router.post("/challenges/seen")
def mark_challenge_notes_seen(
    payload: SeenIn,
    response: Response,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Dismiss notes. Only results on the caller's own challenges can be marked."""
    response.headers["Cache-Control"] = "no-store"
    mine = db.query(Challenge.id).filter(Challenge.user_id == current_user.id)
    seen = db.query(ChallengeResult).filter(
        ChallengeResult.id.in_(payload.ids), ChallengeResult.challenge_id.in_(mine)
    ).update({ChallengeResult.seen: True}, synchronize_session=False) if payload.ids else 0
    db.commit()
    return {"seen": int(seen)}


@router.get("/challenges/{code}")
def get_challenge(
    code: str,
    request: Request,
    response: Response,
    current_user: Optional[User] = Depends(get_current_user_optional),
    db: Session = Depends(get_db),
):
    """The dare behind a link. The challenger's name is given only to their friends (or to anyone
    holding the link when they chose that)."""
    response.headers["Cache-Control"] = "no-store"
    _throttle(CHALLENGE_LOOKUP_LIMITER, request)
    row = challenges.by_code(db, code)
    if row is None:
        raise HTTPException(status_code=404, detail=UNKNOWN)
    mine = current_user is not None and current_user.id == row.user_id
    named = mine or row.audience == "link" or (
        current_user is not None and friends.are_friends(db, row.user_id, current_user.id))
    owner = db.query(User).filter(User.id == row.user_id).first()
    out = challenges.summary(row)
    out["mine"] = mine
    out["from"] = owner.username if named and owner is not None else None
    out["can_answer"] = bool(current_user is not None and not mine and challenges.may_answer(db, row, current_user.id))
    return out


@router.post("/challenges/{code}/results")
def answer_challenge(
    code: str,
    payload: ChallengeResultIn,
    response: Response,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """"Tell them my result": the answerer's name and score reach the challenger."""
    response.headers["Cache-Control"] = "no-store"
    _require_opt_in(payload.opt_in)
    _brake(CHALLENGE_RESULT_LIMITER, current_user.id)
    row = challenges.by_code(db, code)
    cfg = challenges.config(row.game_id) if row is not None else None
    if row is None or cfg is None:
        raise HTTPException(status_code=404, detail=UNKNOWN)
    if row.user_id == current_user.id:
        raise HTTPException(status_code=400, detail="This is your own challenge")
    if not challenges.may_answer(db, row, current_user.id):
        raise HTTPException(status_code=403, detail="Only the sender's friends can send a result")
    score = challenges.valid_score(cfg, payload.score)
    if score is None:
        raise HTTPException(status_code=422, detail="Bad score for this game")
    result = db.query(ChallengeResult).filter(
        ChallengeResult.challenge_id == row.id, ChallengeResult.user_id == current_user.id).first()
    if result is None:
        if db.query(ChallengeResult).filter(ChallengeResult.challenge_id == row.id).count() >= challenges.MAX_RESULTS:
            raise HTTPException(status_code=409, detail="This challenge has all the results it can hold")
        db.add(ChallengeResult(challenge_id=row.id, user_id=current_user.id, score=score,
                               beat=challenges.beats(cfg, score, row.score)))
    elif challenges.beats(cfg, score, result.score):
        result.score = score
        result.beat = challenges.beats(cfg, score, row.score)
        result.seen = False
    else:
        score = result.score
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
    return {"recorded": True, "beat": challenges.beats(cfg, score, row.score), "their_score": row.score}


@router.delete("/challenges/{code}")
def delete_challenge(
    code: str,
    response: Response,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    response.headers["Cache-Control"] = "no-store"
    row = challenges.by_code(db, code)
    if row is None or row.user_id != current_user.id:
        raise HTTPException(status_code=404, detail=UNKNOWN)
    challenges.drop(db, [row.id])
    db.commit()
    return {"removed": True}
