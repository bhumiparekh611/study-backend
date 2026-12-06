from datetime import datetime
from typing import Literal

from pydantic import BaseModel, EmailStr, Field


class RegisterIn(BaseModel):
    email: EmailStr
    name: str = Field(min_length=1, max_length=80)
    password: str = Field(min_length=8, max_length=100)
    grade: int = Field(ge=1, le=12)           # required, so the child-safety rule cannot be skipped
    guardian_email: EmailStr | None = None
    consent: bool = False


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserOut(BaseModel):
    id: int
    email: str
    name: str
    role: str
    grade: int | None = None
    model_config = {"from_attributes": True}


class SubjectIn(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    total_chapters: int = Field(default=10, ge=1, le=200)


class SubjectUpdate(BaseModel):
    name: str | None = None
    total_chapters: int | None = Field(default=None, ge=1, le=200)
    done_chapters: int | None = Field(default=None, ge=0)


class SubjectOut(BaseModel):
    id: int
    name: str
    total_chapters: int
    done_chapters: int
    model_config = {"from_attributes": True}


class SessionIn(BaseModel):
    day: int = Field(ge=0, le=6)
    time: str = "09:00"
    subject: str = Field(min_length=1, max_length=80)


class SessionUpdate(BaseModel):
    day: int | None = Field(default=None, ge=0, le=6)
    time: str | None = None
    subject: str | None = None
    done: bool | None = None


class SessionOut(BaseModel):
    id: int
    day: int
    time: str
    subject: str
    done: bool
    model_config = {"from_attributes": True}


class FlashIn(BaseModel):
    front: str = Field(min_length=1, max_length=500)
    back: str = Field(min_length=1, max_length=500)


class FlashUpdate(BaseModel):
    front: str | None = Field(default=None, max_length=500)
    back: str | None = Field(default=None, max_length=500)
    status: Literal["", "know", "practice", "difficult"] | None = None
    favourite: bool | None = None


class FlashOut(BaseModel):
    id: int
    front: str
    back: str
    status: str
    favourite: bool
    model_config = {"from_attributes": True}


class ProgressOut(BaseModel):
    date: str
    water: int
    minutes: int
    model_config = {"from_attributes": True}


class MinutesIn(BaseModel):
    minutes: int = Field(ge=1, le=600)


class TickIn(BaseModel):
    seconds: int = Field(ge=1, le=30)


class GameStateOut(BaseModel):
    locked: bool
    seconds_left: int
    unlock_in: int


class DocOut(BaseModel):
    id: int
    filename: str
    subject: str
    words: int
    suggested_questions: int
    created_at: datetime


class GenIn(BaseModel):
    # None = automatic (based on PDF length). Otherwise must be between 10 and 50.
    count: int | None = Field(default=None, ge=10, le=50)
    difficulty: Literal["easy", "medium", "hard"] = "medium"


class QuizOut(BaseModel):
    quiz_id: int
    doc_id: int
    count: int
    difficulty: str
    source: str
    label: str
    created_at: datetime


class SubmitIn(BaseModel):
    answers: dict[str, str]    # {"0": "chosen option", "7": "..."}  (question index -> option)
