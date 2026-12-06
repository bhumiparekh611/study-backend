import logging
import time
from contextlib import asynccontextmanager
from pathlib import Path

try:
    from dotenv import load_dotenv
    load_dotenv()          # reads the .env file before anything else
except ImportError:
    pass

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from .logging_setup import setup_logging

setup_logging()

from .database import engine  # noqa: E402
from .routers import auth, documents, flashcards, games, progress, quiz, subjects, timetable  # noqa: E402

log = logging.getLogger("studyai")


@asynccontextmanager
async def lifespan(app: FastAPI):
    from sqlalchemy import inspect
    if not inspect(engine).has_table("users"):
        log.error("Database tables are missing. Stop the server and run:  alembic upgrade head")
    yield


app = FastAPI(title="StudyAI API", version="0.4.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173", "http://localhost:3000"],
    allow_credentials=True, allow_methods=["*"], allow_headers=["*"],
)


@app.middleware("http")
async def log_requests(request: Request, call_next):
    start = time.perf_counter()
    try:
        response = await call_next(request)
    except Exception:
        log.exception("Unhandled error on %s %s", request.method, request.url.path)
        return JSONResponse({"detail": "Something went wrong on the server."}, status_code=500)
    ms = int((time.perf_counter() - start) * 1000)
    log.info("%s %s -> %s (%d ms)", request.method, request.url.path, response.status_code, ms)  # path only
    return response


for r in (auth, subjects, timetable, flashcards, progress, games, documents, quiz):
    app.include_router(r.router)


@app.get("/")
def health():
    return {"status": "ok", "app": "StudyAI API"}


@app.get("/health")
def health2():
    return {"status": "ok"}


# The frontend lives in the "static" folder and is served at http://127.0.0.1:8000/app/
STATIC = Path(__file__).resolve().parent.parent / "static"
if STATIC.exists():
    app.mount("/app", StaticFiles(directory=STATIC, html=True), name="app")
