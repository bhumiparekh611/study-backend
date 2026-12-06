import logging

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from ..database import Base, get_db
from ..models import User
from ..policy import consent_error
from ..ratelimit import client_ip, enforce
from ..schemas import RegisterIn, TokenOut, UserOut
from ..security import create_token, current_user, hash_password, verify_password

router = APIRouter(prefix="/auth", tags=["auth"])
log = logging.getLogger("studyai.auth")


@router.post("/register", response_model=TokenOut)
def register(request: Request, data: RegisterIn, db: Session = Depends(get_db)):
    enforce(request, "register")
    email = data.email.lower()
    guardian = str(data.guardian_email).lower() if data.guardian_email else None
    problem = consent_error(data.grade, email, guardian, data.consent)
    if problem:
        raise HTTPException(status_code=400, detail=problem)
    if db.query(User).filter(User.email == email).first():
        raise HTTPException(status_code=400, detail="Email already registered")
    user = User(email=email, name=data.name, password_hash=hash_password(data.password),
                grade=data.grade, guardian_email=guardian, consent=data.consent)
    db.add(user)
    db.commit()
    db.refresh(user)
    log.info("user registered id=%s grade=%s", user.id, user.grade)
    return {"access_token": create_token(user.id), "token_type": "bearer"}


@router.post("/login", response_model=TokenOut)
def login(request: Request, form: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    email = form.username.lower()
    enforce(request, "login_ip")
    enforce(request, "login", email)
    user = db.query(User).filter(User.email == email).first()
    if not user or not verify_password(form.password, user.password_hash):
        log.warning("failed login ip=%s", client_ip(request))      # no email or password in the log
        raise HTTPException(status_code=401, detail="Wrong email or password")
    return {"access_token": create_token(user.id), "token_type": "bearer"}


@router.get("/me", response_model=UserOut)
def me(user: User = Depends(current_user)):
    return user


@router.delete("/me", status_code=204)
def delete_my_account(db: Session = Depends(get_db), user: User = Depends(current_user)):
    """Deletes the account and ALL its data. Tables are cleared children-first, worked out
    automatically from the foreign keys, so a new table can never be forgotten in the wrong order."""
    for table in reversed(Base.metadata.sorted_tables):
        if table.name != "users" and "user_id" in table.c:
            db.execute(table.delete().where(table.c.user_id == user.id))
    db.delete(user)
    db.commit()
    log.info("account deleted id=%s", user.id)
