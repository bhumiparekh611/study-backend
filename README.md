# StudyAI Backend (FastAPI) — Phase 2

Upload a PDF -> get a quiz of 10 to 50 questions. App: http://127.0.0.1:8000/app/  API tests page: http://127.0.0.1:8000/docs

## First-time setup (Windows PowerShell, inside this folder in VS Code)
    python -m venv venv
    venv\Scripts\activate
    pip install -r requirements.txt
    copy .env.example .env
Open `.env`, and after `SECRET_KEY=` paste the output of:
    python -c "import secrets;print(secrets.token_hex(32))"
Build the database (creates study.db with the migration):
    alembic upgrade head

## Check everything
    python -m tests.test_quiz_logic
    python -m tests.test_phase2
    python smoke_test.py

## Run
    uvicorn app.main:app --reload

## Changing the database later
    alembic revision --autogenerate -m "describe the change"
    alembic upgrade head
(Never edit study.db by hand and never delete migration files.)

See CHANGELOG.md, ENVIRONMENT_VARIABLES.md. Quiz "training": add examples to data/examples.jsonl, check with `python check_dataset.py data/examples.jsonl`.
