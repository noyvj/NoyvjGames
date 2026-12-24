"""QI-46: private leaderboard groups under /users/me/groups (the rules are in groups.py)."""

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, Field, StrictBool
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

import boards
import groups
from auth import _normalize_username, get_current_user
from database import get_db
from models import BoardGroup, BoardGroupMember, ScoreEntry, User
from rate_limits import _client_key, GROUP_JOIN_LIMITER, GROUP_JOIN_MISS_LIMITER, GROUP_WRITE_LIMITER


router = APIRouter()

# One answer for "no such group" and "you are not in it".
NO_GROUP = "No such board group."
# One answer for "no group has that code" and "that group is full".
BAD_CODE = "That invite code did not work."


class GroupCreateIn(BaseModel):
    opt_in: StrictBool = False
    hide_score: StrictBool = False


class GroupJoinIn(BaseModel):
    code: str = Field(min_length=1, max_length=40)
    opt_in: StrictBool = False
    hide_score: StrictBool = False


class GroupSettingsIn(BaseModel):
    hide_score: StrictBool


def _brake(limiter, key: str) -> None:
    if limiter.blocked(key):
        raise HTTPException(status_code=429, detail="Too many board group actions, try again later")
    limiter.record_failure(key)


def _require_opt_in(opt_in: bool) -> None:
    if not opt_in:
        raise HTTPException(status_code=400, detail="opt_in must be true: members of a group see your username and scores")


def _room_for_one_more(db: Session, user: User) -> None:
    if len(groups.memberships_of(db, user.id)) >= groups.MAX_GROUPS:
        raise HTTPException(status_code=409, detail="You are in too many board groups. Leave one first.")


def _group_of_member(db: Session, group_id: str, user: User) -> BoardGroup:
    group = db.query(BoardGroup).filter(BoardGroup.id == group_id).first()
    if group is None or groups.membership(db, group_id, user.id) is None:
        raise HTTPException(status_code=404, detail=NO_GROUP)
    return group


def _owned_group(db: Session, group_id: str, user: User) -> BoardGroup:
    group = _group_of_member(db, group_id, user)
    if group.owner_id != user.id:
        raise HTTPException(status_code=403, detail="Only the person who runs this group can do that.")
    return group


@router.get("/users/me/groups")
def list_my_groups(response: Response, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    response.headers["Cache-Control"] = "no-store"
    out = []
    for row in groups.memberships_of(db, current_user.id):
        group = db.query(BoardGroup).filter(BoardGroup.id == row.group_id).first()
        if group is not None:
            out.append(groups.out(db, group, current_user.id))
    return {"groups": out, "max_groups": groups.MAX_GROUPS, "max_members": groups.MAX_MEMBERS}


@router.post("/users/me/groups")
def create_group(
    payload: GroupCreateIn,
    response: Response,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    response.headers["Cache-Control"] = "no-store"
    _require_opt_in(payload.opt_in)
    _brake(GROUP_WRITE_LIMITER, current_user.id)
    _room_for_one_more(db, current_user)
    group = BoardGroup(owner_id=current_user.id, code=groups.new_code(db), name=groups.new_name())
    db.add(group)
    db.flush()
    db.add(BoardGroupMember(group_id=group.id, user_id=current_user.id, hide_score=payload.hide_score))
    db.commit()
    return groups.out(db, group, current_user.id)


@router.post("/users/me/groups/join")
def join_group(
    payload: GroupJoinIn,
    request: Request,
    response: Response,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Join with an invite code. Every try counts against the account; a wrong code also against the address."""
    response.headers["Cache-Control"] = "no-store"
    _require_opt_in(payload.opt_in)
    where = _client_key(request)
    if GROUP_JOIN_MISS_LIMITER.blocked(where):
        raise HTTPException(status_code=429, detail="Too many wrong codes, try again later")
    _brake(GROUP_JOIN_LIMITER, current_user.id)
    code = groups.clean_code(payload.code)
    group = db.query(BoardGroup).filter(BoardGroup.code == code).first() if code else None
    if group is not None and groups.membership(db, group.id, current_user.id) is not None:
        return groups.out(db, group, current_user.id)   # already in: nothing changes
    if group is None or groups.member_count(db, group.id) >= groups.MAX_MEMBERS:
        GROUP_JOIN_MISS_LIMITER.record_failure(where)
        raise HTTPException(status_code=404, detail=BAD_CODE)
    _room_for_one_more(db, current_user)
    db.add(BoardGroupMember(group_id=group.id, user_id=current_user.id, hide_score=payload.hide_score))
    try:
        db.commit()
    except IntegrityError:   # the same join sent twice at once
        db.rollback()
        group = db.query(BoardGroup).filter(BoardGroup.code == code).first()
    return groups.out(db, group, current_user.id)


@router.put("/users/me/groups/{group_id}")
def put_group_settings(
    group_id: str,
    payload: GroupSettingsIn,
    response: Response,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """"Hide my score" in this group."""
    response.headers["Cache-Control"] = "no-store"
    group = _group_of_member(db, group_id, current_user)
    _brake(GROUP_WRITE_LIMITER, current_user.id)
    groups.membership(db, group.id, current_user.id).hide_score = payload.hide_score
    db.commit()
    return groups.out(db, group, current_user.id)


@router.delete("/users/me/groups/{group_id}")
def leave_group(
    group_id: str,
    response: Response,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    response.headers["Cache-Control"] = "no-store"
    group = _group_of_member(db, group_id, current_user)
    groups.leave(db, group, current_user.id)
    db.commit()
    return {"left": True}


@router.post("/users/me/groups/{group_id}/code")
def change_group_code(
    group_id: str,
    response: Response,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Owner only: a new invite code; the old one stops working."""
    response.headers["Cache-Control"] = "no-store"
    group = _owned_group(db, group_id, current_user)
    _brake(GROUP_WRITE_LIMITER, current_user.id)
    group.code = groups.new_code(db)
    db.commit()
    return groups.out(db, group, current_user.id)


@router.delete("/users/me/groups/{group_id}/members/{username}")
def remove_group_member(
    group_id: str,
    username: str,
    response: Response,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Owner only. The code changes too, so the removed player cannot walk back in with it."""
    response.headers["Cache-Control"] = "no-store"
    group = _owned_group(db, group_id, current_user)
    _brake(GROUP_WRITE_LIMITER, current_user.id)
    target = db.query(User).filter(User.username == _normalize_username(username)).first()
    row = groups.membership(db, group.id, target.id) if target is not None else None
    if row is None or row.user_id == current_user.id:
        raise HTTPException(status_code=404, detail="No other member by that name.")
    db.delete(row)
    group.code = groups.new_code(db)
    db.commit()
    return groups.out(db, group, current_user.id)


@router.get("/users/me/groups/{group_id}/board/{game_id}/{board}")
def get_group_board(
    group_id: str,
    game_id: str,
    board: str,
    response: Response,
    window: Optional[str] = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """One score board, members only. Hiding members are left out for everyone but themselves."""
    response.headers["Cache-Control"] = "no-store"
    group = _group_of_member(db, group_id, current_user)
    config = boards.board_config(game_id, board)
    if config is None:
        raise HTTPException(status_code=404, detail="Unknown leaderboard")
    if window is None:
        window = "alltime" if "alltime" in config["windows"] else config["windows"][0]
    if window not in config["windows"]:
        raise HTTPException(status_code=422, detail="this board has no such window")
    period = boards.window_period(window, boards.current_time())
    order = ScoreEntry.score.asc() if config["order"] == "asc" else ScoreEntry.score.desc()
    rows = (
        db.query(ScoreEntry, User.username)
        .join(User, User.id == ScoreEntry.user_id)
        .filter(
            ScoreEntry.game_id == game_id, ScoreEntry.board == board,
            ScoreEntry.window == window, ScoreEntry.period == period,
            ScoreEntry.is_hidden.is_(False), User.is_test.is_(False),
            ScoreEntry.user_id.in_(groups.visible_member_ids(db, group.id, current_user.id)),
        )
        .order_by(order, ScoreEntry.updated_at.asc(), ScoreEntry.id.asc())
        .all()
    )
    entries = [
        {"rank": i + 1, "username": username, "score": e.score, "detail": e.detail or "", "you": e.user_id == current_user.id}
        for i, (e, username) in enumerate(rows)
    ]
    return {
        "group_id": group.id, "game_id": game_id, "board": board, "label": config["label"], "unit": config["unit"],
        "window": window, "period": period, "entries": entries,
        "hidden": bool(groups.membership(db, group.id, current_user.id).hide_score),
    }
