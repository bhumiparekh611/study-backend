from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import StudySession, User
from ..schemas import SessionIn, SessionOut, SessionUpdate
from ..security import current_user

router = APIRouter(prefix="/timetable", tags=["timetable"])


def _own(db, user, sid):
    s = db.query(StudySession).filter(StudySession.id == sid, StudySession.user_id == user.id).first()
    if not s:
        raise HTTPException(status_code=404, detail="Session not found")
    return s


@router.get("", response_model=list[SessionOut])
def list_sessions(day: int | None = None, db: Session = Depends(get_db), user: User = Depends(current_user)):
    q = db.query(StudySession).filter(StudySession.user_id == user.id)
    if day is not None:
        q = q.filter(StudySession.day == day)
    return q.order_by(StudySession.day, StudySession.time).all()


@router.post("", response_model=SessionOut, status_code=201)
def create_session(data: SessionIn, db: Session = Depends(get_db), user: User = Depends(current_user)):
    s = StudySession(user_id=user.id, **data.model_dump())
    db.add(s)
    db.commit()
    db.refresh(s)
    return s


@router.patch("/{sid}", response_model=SessionOut)
def update_session(sid: int, data: SessionUpdate, db: Session = Depends(get_db), user: User = Depends(current_user)):
    s = _own(db, user, sid)
    for k, v in data.model_dump(exclude_unset=True).items():
        setattr(s, k, v)
    db.commit()
    db.refresh(s)
    return s


@router.delete("/{sid}", status_code=204)
def delete_session(sid: int, db: Session = Depends(get_db), user: User = Depends(current_user)):
    db.delete(_own(db, user, sid))
    db.commit()
