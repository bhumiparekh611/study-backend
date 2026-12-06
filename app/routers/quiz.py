import json
import os
from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import Document, Quiz, QuizAttempt, User
from ..ratelimit import enforce
from ..schemas import GenIn, QuizOut, SubmitIn
from ..security import current_user
from ..services.quiz_service import MIN_Q, generate_quiz
from ..timeutil import days_since, local_midnight_utc

router = APIRouter(prefix="/quiz", tags=["quiz"])
MAX_AI_PER_DAY = int(os.getenv("MAX_AI_QUIZZES_PER_DAY", "5"))   # cost cap per student
DAILY_SIZE = 10
LABELS = {"ai": "AI-generated quiz", "ai+rules": "AI-generated quiz (topped up by demo generator)",
          "rules": "Demo rule-based generator (not AI)"}


def _quiz(db: Session, user: User, quiz_id: int) -> Quiz:
    q = db.query(Quiz).filter(Quiz.id == quiz_id, Quiz.user_id == user.id).first()
    if not q:
        raise HTTPException(status_code=404, detail="Quiz not found")
    return q


def _out(q: Quiz) -> QuizOut:
    return QuizOut(quiz_id=q.id, doc_id=q.doc_id, count=q.count, difficulty=q.difficulty,
                   source=q.source, label=LABELS.get(q.source, q.source), created_at=q.created_at)


@router.post("/generate/{doc_id}", response_model=QuizOut, status_code=201)
def generate(request: Request, doc_id: int, data: GenIn, db: Session = Depends(get_db), user: User = Depends(current_user)):
    """Makes a quiz of 10 to 50 questions from an uploaded PDF. count=null picks automatically."""
    enforce(request, "generate", str(user.id))
    doc = db.query(Document).filter(Document.id == doc_id, Document.user_id == user.id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    start = local_midnight_utc()
    ai_today = db.query(Quiz).filter(Quiz.user_id == user.id, Quiz.source.like("ai%"),
                                     Quiz.created_at >= start).count()
    questions, source = generate_quiz(doc.text, data.count, user.grade, data.difficulty,
                                      allow_ai=ai_today < MAX_AI_PER_DAY)
    if len(questions) < MIN_Q:
        raise HTTPException(status_code=422,
                            detail=f"This PDF has too little text to make {MIN_Q} questions")
    quiz = Quiz(user_id=user.id, doc_id=doc.id, count=len(questions), difficulty=data.difficulty,
                source=source, questions=json.dumps(questions))
    db.add(quiz)
    db.commit()
    db.refresh(quiz)
    return _out(quiz)


@router.get("", response_model=list[QuizOut])
def list_quizzes(doc_id: int | None = None, db: Session = Depends(get_db), user: User = Depends(current_user)):
    q = db.query(Quiz).filter(Quiz.user_id == user.id)
    if doc_id is not None:
        q = q.filter(Quiz.doc_id == doc_id)
    return [_out(x) for x in q.order_by(Quiz.id.desc()).all()]


@router.get("/{quiz_id}")
def get_quiz(quiz_id: int, db: Session = Depends(get_db), user: User = Depends(current_user)):
    """All questions. Correct answers are NOT sent."""
    q = _quiz(db, user, quiz_id)
    qs = json.loads(q.questions)
    return {**_out(q).model_dump(),
            "questions": [{"index": i, "q": x["q"], "options": x["options"]} for i, x in enumerate(qs)]}


@router.get("/{quiz_id}/daily")
def daily(quiz_id: int, db: Session = Depends(get_db), user: User = Depends(current_user)):
    """Today's slice of 10 questions. A new slice every day; wraps around at the end."""
    q = _quiz(db, user, quiz_id)
    qs = json.loads(q.questions)
    day = days_since(q.created_at)
    n = len(qs)
    idx = [(day * DAILY_SIZE + i) % n for i in range(min(DAILY_SIZE, n))]
    return {**_out(q).model_dump(), "day": day + 1,
            "questions": [{"index": i, "q": qs[i]["q"], "options": qs[i]["options"]} for i in idx]}


@router.post("/{quiz_id}/submit")
def submit(quiz_id: int, data: SubmitIn, db: Session = Depends(get_db), user: User = Depends(current_user)):
    """Grades the questions you answered (all of them, or just today's 10)."""
    q = _quiz(db, user, quiz_id)
    qs = json.loads(q.questions)
    results, score = [], 0
    for key, given in data.answers.items():
        if not key.isdigit() or int(key) >= len(qs):
            raise HTTPException(status_code=400, detail=f"Unknown question index: {key}")
        item = qs[int(key)]
        ok = given == item["answer"]
        score += int(ok)
        results.append({"index": int(key), "correct": ok, "answer": item["answer"],
                        "explanation": item.get("explanation", "")})
    if not results:
        raise HTTPException(status_code=400, detail="No answers submitted")
    db.add(QuizAttempt(user_id=user.id, quiz_id=q.id, score=score, total=len(results)))
    db.commit()
    return {"score": score, "total": len(results), "percent": round(100 * score / len(results)),
            "results": sorted(results, key=lambda r: r["index"])}
