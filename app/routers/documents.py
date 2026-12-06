import logging
import os
import re

from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile
from fastapi.concurrency import run_in_threadpool
from sqlalchemy.orm import Session

from .. import config
from ..database import get_db
from ..models import Document, Quiz, QuizAttempt, User
from ..ratelimit import enforce
from ..schemas import DocOut
from ..security import current_user
from ..services.pdf_service import PdfError, extract_text
from ..services.quiz_service import MIN_Q, sentences, suggest_count

router = APIRouter(prefix="/documents", tags=["documents"])
log = logging.getLogger("studyai.documents")


def _out(d: Document) -> DocOut:
    return DocOut(id=d.id, filename=d.filename, subject=d.subject, words=d.words,
                  suggested_questions=suggest_count(d.text), created_at=d.created_at)


def safe_filename(name: str | None) -> str:
    base = os.path.basename((name or "upload.pdf").replace("\\", "/"))
    return re.sub(r"[^\w.\- ]", "_", base)[:200] or "upload.pdf"


async def read_limited(file: UploadFile, limit_bytes: int) -> bytes:
    """Reads the upload in small pieces and stops as soon as it is too big."""
    buf = bytearray()
    while chunk := await file.read(1024 * 1024):
        buf += chunk
        if len(buf) > limit_bytes:
            raise HTTPException(status_code=413, detail=f"PDF is larger than {config.MAX_UPLOAD_MB} MB")
    return bytes(buf)


@router.post("", response_model=DocOut, status_code=201)
async def upload(request: Request, file: UploadFile = File(...), subject: str = Form(""),
                 db: Session = Depends(get_db), user: User = Depends(current_user)):
    enforce(request, "upload", str(user.id))
    if db.query(Document).filter(Document.user_id == user.id).count() >= config.MAX_DOCS_PER_USER:
        raise HTTPException(status_code=400,
                            detail=f"You can keep up to {config.MAX_DOCS_PER_USER} PDFs. Delete one first.")
    data = await read_limited(file, config.MAX_UPLOAD_MB * 1024 * 1024)
    try:
        text = await run_in_threadpool(extract_text, data)     # does not freeze the server
    except PdfError as e:
        log.info("upload refused user=%s reason=%s", user.id, e.message)
        raise HTTPException(status_code=e.status, detail=e.message)
    if len(sentences(text)) < MIN_Q:
        raise HTTPException(status_code=422, detail=(
            f"Not enough readable text to make at least {MIN_Q} questions. "
            "Scanned image PDFs are not supported yet."))
    doc = Document(user_id=user.id, filename=safe_filename(file.filename),
                   subject=subject[:80], text=text, words=len(text.split()))
    db.add(doc)
    db.commit()
    db.refresh(doc)
    log.info("document uploaded user=%s doc=%s words=%s", user.id, doc.id, doc.words)
    return _out(doc)


@router.get("", response_model=list[DocOut])
def list_docs(db: Session = Depends(get_db), user: User = Depends(current_user)):
    docs = db.query(Document).filter(Document.user_id == user.id).order_by(Document.id.desc()).all()
    return [_out(d) for d in docs]


@router.delete("/{doc_id}", status_code=204)
def delete_doc(doc_id: int, db: Session = Depends(get_db), user: User = Depends(current_user)):
    d = db.query(Document).filter(Document.id == doc_id, Document.user_id == user.id).first()
    if not d:
        raise HTTPException(status_code=404, detail="Document not found")
    ids = [q.id for q in db.query(Quiz).filter(Quiz.doc_id == d.id).all()]
    if ids:
        db.query(QuizAttempt).filter(QuizAttempt.quiz_id.in_(ids)).delete(synchronize_session=False)
        db.query(Quiz).filter(Quiz.doc_id == d.id).delete()
    db.delete(d)
    db.commit()
