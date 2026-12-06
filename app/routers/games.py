import time

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import GameLock, User
from ..schemas import GameStateOut, TickIn
from ..security import current_user

router = APIRouter(prefix="/games", tags=["games"])
LIMIT = 300   # 5 minutes of play
LOCK = 3600   # then locked for 1 hour


def _row(db: Session, user: User) -> GameLock:
    g = db.query(GameLock).filter(GameLock.user_id == user.id).first()
    if not g:
        g = GameLock(user_id=user.id)
        db.add(g)
        db.commit()
        db.refresh(g)
    return g


def _state(g: GameLock) -> dict:
    now = time.time()
    if g.locked_until and now >= g.locked_until:
        g.locked_until, g.used = 0, 0
    return {"locked": g.locked_until > now, "seconds_left": max(0, LIMIT - g.used),
            "unlock_in": int(max(0, g.locked_until - now))}


@router.get("/state", response_model=GameStateOut)
def state(db: Session = Depends(get_db), user: User = Depends(current_user)):
    g = _row(db, user)
    s = _state(g)
    db.commit()
    return s


@router.post("/tick", response_model=GameStateOut)
def tick(data: TickIn, db: Session = Depends(get_db), user: User = Depends(current_user)):
    g = _row(db, user)
    if not _state(g)["locked"]:
        g.used += data.seconds
        if g.used >= LIMIT:
            g.used, g.locked_until = 0, time.time() + LOCK
    s = _state(g)
    db.commit()
    return s
