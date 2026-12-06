# Changelog

## Phase 2 (0.4.0) — security and foundations
Fixed
- Guardian-consent bypass: class is now required; up to class 10 needs a guardian email (different from the student's) and the consent tick. The page asks for these and explains why.
- Server refuses to start without a strong SECRET_KEY (32+ characters).
- Account deletion now clears tables children-first (works on PostgreSQL); SQLite now enforces foreign keys so such mistakes show up in development.
- Uploads: read in small pieces and stopped at the size limit; PDF reading no longer freezes the server; password-protected, damaged and too-long PDFs get clear messages; NUL characters removed; file names cleaned; limit of PDFs per user.
- "Today" and streaks now follow Asia/Kolkata (APP_TIMEZONE) instead of the server's clock.
Added
- Rate limits for login, register, upload and quiz generation (in-memory; one server process).
- Alembic database migrations (first migration: the current 9 tables, plus a foreign key from quiz_attempts to quizzes).
- Request logging (path and status only; never passwords, tokens or emails) and a safe 500 error message.
- /health endpoint, version ranges in requirements.txt, tests/test_phase2.py, rewritten smoke_test.py (includes two-account isolation tests).
Known limits (later phases)
- Guardian is not yet verified by email (Phase 3). Rate limiter is per process. XP/streak still browser-only. Game lock is not yet server-timed (Phase 11).

## 0.3.0 — frontend connected to backend, 10–50 question quizzes
