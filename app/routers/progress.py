from datetime import timedelta

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import Progress, User
from ..schemas import MinutesIn, ProgressOut
from ..security import current_user
from ..timeutil import local_today

router = APIRouter(prefix="/progress", tags=["progress"])


def _row(db: Session, user: User) -> Progress:
    d = local_today().isoformat()
    p = db.query(Progress).filter(Progress.user_id == user.id, Progress.date == d).first()
    if not p:
        p = Progress(user_id=user.id, date=d)
        db.add(p)
        db.commit()
        db.refresh(p)
    return p


@router.get("/today", response_model=ProgressOut)
def today(db: Session = Depends(get_db), user: User = Depends(current_user)):
    return _row(db, user)


@router.post("/water", response_model=ProgressOut)
def add_water(db: Session = Depends(get_db), user: User = Depends(current_user)):
    p = _row(db, user)
    p.water = min(p.water + 1, 30)
    db.commit()
    db.refresh(p)
    return p


@router.post("/minutes", response_model=ProgressOut)
def add_minutes(data: MinutesIn, db: Session = Depends(get_db), user: User = Depends(current_user)):
    p = _row(db, user)
    p.minutes += data.minutes
    db.commit()
    db.refresh(p)
    return p


@router.get("/stats")
def stats(db: Session = Depends(get_db), user: User = Depends(current_user)):
    days = [(local_today() - timedelta(days=i)).isoformat() for i in range(6, -1, -1)]
    rows = {p.date: p for p in db.query(Progress).filter(
        Progress.user_id == user.id, Progress.date.in_(days)).all()}
    week = [{"date": d, "water": rows[d].water if d in rows else 0,
             "minutes": rows[d].minutes if d in rows else 0} for d in days]
    active = {p.date for p in db.query(Progress).filter(
        Progress.user_id == user.id, Progress.minutes > 0).all()}
    streak, d = 0, local_today()
    while d.isoformat() in active:
        streak += 1
        d -= timedelta(days=1)
    return {"week": week, "streak": streak}
