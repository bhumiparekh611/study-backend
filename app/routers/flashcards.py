from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import Flashcard, User
from ..schemas import FlashIn, FlashOut, FlashUpdate
from ..security import current_user

router = APIRouter(prefix="/flashcards", tags=["flashcards"])


def _own(db, user, cid):
    c = db.query(Flashcard).filter(Flashcard.id == cid, Flashcard.user_id == user.id).first()
    if not c:
        raise HTTPException(status_code=404, detail="Card not found")
    return c


@router.get("", response_model=list[FlashOut])
def list_cards(db: Session = Depends(get_db), user: User = Depends(current_user)):
    return db.query(Flashcard).filter(Flashcard.user_id == user.id).all()


@router.post("", response_model=FlashOut, status_code=201)
def create_card(data: FlashIn, db: Session = Depends(get_db), user: User = Depends(current_user)):
    c = Flashcard(user_id=user.id, front=data.front, back=data.back)
    db.add(c)
    db.commit()
    db.refresh(c)
    return c


@router.patch("/{cid}", response_model=FlashOut)
def update_card(cid: int, data: FlashUpdate, db: Session = Depends(get_db), user: User = Depends(current_user)):
    c = _own(db, user, cid)
    for k, v in data.model_dump(exclude_unset=True).items():
        setattr(c, k, v)
    db.commit()
    db.refresh(c)
    return c


@router.delete("/{cid}", status_code=204)
def delete_card(cid: int, db: Session = Depends(get_db), user: User = Depends(current_user)):
    db.delete(_own(db, user, cid))
    db.commit()
