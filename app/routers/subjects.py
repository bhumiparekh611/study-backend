from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import Subject, User
from ..schemas import SubjectIn, SubjectOut, SubjectUpdate
from ..security import current_user

router = APIRouter(prefix="/subjects", tags=["subjects"])


def _own(db, user, sid):
    s = db.query(Subject).filter(Subject.id == sid, Subject.user_id == user.id).first()
    if not s:
        raise HTTPException(status_code=404, detail="Subject not found")
    return s


@router.get("", response_model=list[SubjectOut])
def list_subjects(db: Session = Depends(get_db), user: User = Depends(current_user)):
    return db.query(Subject).filter(Subject.user_id == user.id).all()


@router.post("", response_model=SubjectOut, status_code=201)
def create_subject(data: SubjectIn, db: Session = Depends(get_db), user: User = Depends(current_user)):
    s = Subject(user_id=user.id, name=data.name, total_chapters=data.total_chapters)
    db.add(s)
    db.commit()
    db.refresh(s)
    return s


@router.patch("/{sid}", response_model=SubjectOut)
def update_subject(sid: int, data: SubjectUpdate, db: Session = Depends(get_db), user: User = Depends(current_user)):
    s = _own(db, user, sid)
    for k, v in data.model_dump(exclude_unset=True).items():
        setattr(s, k, v)
    s.done_chapters = min(s.done_chapters, s.total_chapters)
    db.commit()
    db.refresh(s)
    return s


@router.delete("/{sid}", status_code=204)
def delete_subject(sid: int, db: Session = Depends(get_db), user: User = Depends(current_user)):
    db.delete(_own(db, user, sid))
    db.commit()
