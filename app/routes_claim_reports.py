"""CH-6: "this claim looks wrong" reports from Chronicle, and their admin triage routes (the same pattern as the
Champ de Mots answer reports). Anonymous: no account id, name or token is read or stored. The page sends exactly
the report it showed the player, only when they press Send report."""

from datetime import datetime
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import func
from sqlalchemy.orm import Session

from auth import require_admin
from database import get_db
from models import ClaimReport
from rate_limits import _throttle, CLAIM_REPORT_LIMITER


router = APIRouter()

SLUG = r"^[a-z0-9][a-z0-9-]{0,79}$"
REASONS = ("wrong_fact", "wrong_date", "source_mismatch", "broken_link", "unbalanced", "other")   # games/chronicle/report.py
CONFIDENCES = ("documented", "disputed", "traditional-but-doubtful")
MAX_NOTE = 500


class ClaimReportIn(BaseModel):
    """Extra keys the page shows (kind, set_status, source_urls) are accepted and dropped: the set file has them."""

    set_id: str = Field(pattern=SLUG)
    set_version: int = Field(ge=0, le=100000)
    claim_id: str = Field(pattern=SLUG)
    claim_text: str = Field(min_length=1, max_length=1000)
    confidence: str = Field(max_length=40)
    reason: str = Field(max_length=40)
    note: str = Field(default="", max_length=MAX_NOTE)


class ClaimReportOut(BaseModel):
    id: str
    game_id: str
    set_id: str
    set_version: int
    claim_id: str
    claim_text: str
    confidence: str
    reason: str
    note: str
    created_at: datetime
    is_resolved: bool = False
    resolved_at: Optional[datetime] = None
    is_fixed: bool = False
    fixed_note: Optional[str] = None
    fixed_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)


class ClaimResolveIn(BaseModel):
    resolved: bool


class ClaimFixedIn(BaseModel):
    fixed: bool
    note: Optional[str] = Field(default=None, max_length=2000)


@router.post("/claim-reports")
def create_claim_report(payload: ClaimReportIn, request: Request, db: Session = Depends(get_db)):
    if payload.reason not in REASONS or payload.confidence not in CONFIDENCES:
        raise HTTPException(status_code=422, detail="Unknown reason or confidence label.")
    _throttle(CLAIM_REPORT_LIMITER, request, "Too many reports just now, try again later")
    row = ClaimReport(
        game_id="chronicle", set_id=payload.set_id, set_version=payload.set_version, claim_id=payload.claim_id,
        claim_text=payload.claim_text, confidence=payload.confidence, reason=payload.reason, note=payload.note.strip(),
    )
    db.add(row)
    db.commit()
    return {"id": row.id, "received": True}


@router.get("/claim-reports", response_model=List[ClaimReportOut])
def list_claim_reports(
    response: Response,
    _admin: None = Depends(require_admin),
    resolved: Optional[bool] = None,
    db: Session = Depends(get_db),
):
    response.headers["Cache-Control"] = "no-store"
    query = db.query(ClaimReport)
    if resolved is not None:
        query = query.filter(ClaimReport.is_resolved.is_(resolved))
    return query.order_by(ClaimReport.created_at.desc()).limit(1000).all()


def _row(db: Session, report_id: str) -> ClaimReport:
    row = db.query(ClaimReport).filter(ClaimReport.id == report_id).first()
    if row is None:
        raise HTTPException(status_code=404, detail="Report not found")
    return row


@router.patch("/claim-reports/{report_id}", response_model=ClaimReportOut)
def resolve_claim_report(
    report_id: str,
    body: ClaimResolveIn,
    response: Response,
    _admin: None = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Mark a report done (or reopen it)."""
    response.headers["Cache-Control"] = "no-store"
    row = _row(db, report_id)
    row.is_resolved = body.resolved
    row.resolved_at = func.now() if body.resolved else None
    db.commit()
    db.refresh(row)
    return row


@router.patch("/claim-reports/{report_id}/fixed", response_model=ClaimReportOut)
def mark_claim_report_fixed(
    report_id: str,
    body: ClaimFixedIn,
    response: Response,
    _admin: None = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Tick or untick "fixed", with a one-line note of what changed. Does not touch `is_resolved`."""
    response.headers["Cache-Control"] = "no-store"
    row = _row(db, report_id)
    row.is_fixed = body.fixed
    row.fixed_note = (body.note or "").strip()[:300] or None if body.fixed else None
    row.fixed_at = func.now() if body.fixed else None
    db.commit()
    db.refresh(row)
    return row
