from sqlalchemy import (Boolean, Column, DateTime, Float, ForeignKey, Integer,
                        String, Text, UniqueConstraint)

from .database import Base
from .timeutil import utcnow_naive


class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True)
    email = Column(String, unique=True, index=True, nullable=False)
    name = Column(String, nullable=False)
    password_hash = Column(String, nullable=False)
    role = Column(String, default="student")
    grade = Column(Integer, nullable=True)
    guardian_email = Column(String, nullable=True)
    consent = Column(Boolean, default=False)
    created_at = Column(DateTime, default=utcnow_naive)


class Subject(Base):
    __tablename__ = "subjects"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), index=True, nullable=False)
    name = Column(String, nullable=False)
    total_chapters = Column(Integer, default=10)
    done_chapters = Column(Integer, default=0)


class StudySession(Base):
    __tablename__ = "study_sessions"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), index=True, nullable=False)
    day = Column(Integer, nullable=False)
    time = Column(String, default="09:00")
    subject = Column(String, nullable=False)
    done = Column(Boolean, default=False)


class Flashcard(Base):
    __tablename__ = "flashcards"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), index=True, nullable=False)
    front = Column(String, nullable=False)
    back = Column(String, nullable=False)
    status = Column(String, default="")
    favourite = Column(Boolean, default=False)


class Progress(Base):
    __tablename__ = "progress"
    __table_args__ = (UniqueConstraint("user_id", "date"),)
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), index=True, nullable=False)
    date = Column(String, nullable=False)
    water = Column(Integer, default=0)
    minutes = Column(Integer, default=0)


class GameLock(Base):
    __tablename__ = "game_locks"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), unique=True, nullable=False)
    used = Column(Integer, default=0)
    locked_until = Column(Float, default=0)


class Document(Base):
    __tablename__ = "documents"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), index=True, nullable=False)
    filename = Column(String, nullable=False)
    subject = Column(String, default="")
    text = Column(Text, nullable=False)          # extracted PDF text
    words = Column(Integer, default=0)
    created_at = Column(DateTime, default=utcnow_naive)


class Quiz(Base):
    __tablename__ = "quizzes"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), index=True, nullable=False)
    doc_id = Column(Integer, ForeignKey("documents.id"), index=True, nullable=False)
    count = Column(Integer, nullable=False)
    difficulty = Column(String, default="medium")
    source = Column(String, default="rules")     # rules / ai / ai+rules
    questions = Column(Text, nullable=False)     # JSON list
    created_at = Column(DateTime, default=utcnow_naive)


class QuizAttempt(Base):
    __tablename__ = "quiz_attempts"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), index=True, nullable=False)
    quiz_id = Column(Integer, ForeignKey("quizzes.id"), index=True, nullable=False)
    score = Column(Integer, nullable=False)
    total = Column(Integer, nullable=False)
    created_at = Column(DateTime, default=utcnow_naive)
