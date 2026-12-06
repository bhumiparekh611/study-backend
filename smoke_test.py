"""Full API test. Needs:  pip install -r requirements.txt     Run:  python smoke_test.py
Uses its own temporary database (smoke.db) and deletes it at the end."""
import os
import sys

os.environ.pop("ANTHROPIC_API_KEY", None)
os.environ["SECRET_KEY"] = "t" * 48                      # test-only key
os.environ["DATABASE_URL"] = "sqlite:///./smoke.db"      # separate test database
os.environ["RL_REGISTER"] = "100/3600"                   # so the test can sign up several users
if os.path.exists("smoke.db"):
    os.remove("smoke.db")

from alembic import command  # noqa: E402
from alembic.config import Config  # noqa: E402

command.upgrade(Config("alembic.ini"), "head")           # builds the tables with the real migration

from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402
from tests.make_pdf import make_pdf  # noqa: E402
from tests.sample_text import make_sentences  # noqa: E402

fails = []


def check(name, cond):
    print(("PASS " if cond else "FAIL ") + name)
    if not cond:
        fails.append(name)


c = TestClient(app)
PW = "password123"


def register(email, **extra):
    body = {"email": email, "name": "Test", "password": PW, "grade": 8,
            "guardian_email": "parent@example.com", "consent": True}
    body.update(extra)
    return c.post("/auth/register", json=body)


def hdr(r):
    return {"Authorization": "Bearer " + r.json()["access_token"]}


suffix = os.urandom(3).hex()
a_mail, b_mail = f"a_{suffix}@example.com", f"b_{suffix}@example.com"

# ---- Phase 2 fixes: consent
check("no class -> refused (old bypass closed)", c.post("/auth/register", json={"email": a_mail, "name": "T", "password": PW}).status_code == 422)
check("class 8 without guardian -> 400", register(a_mail, guardian_email=None).status_code == 400)
check("guardian same as student -> 400", register(a_mail, guardian_email=a_mail).status_code == 400)
check("class 8 without consent tick -> 400", register(a_mail, consent=False).status_code == 400)
ra = register(a_mail)
check("class 8 with guardian + consent -> ok", ra.status_code == 200)
A = hdr(ra)
rb = register(b_mail)
B = hdr(rb)

# ---- uploads
r = c.post("/documents", files={"file": ("my notes (1).pdf", make_pdf(make_sentences(120)), "application/pdf")}, data={"subject": "Science"}, headers=A)
check("upload PDF", r.status_code == 201)
doc = r.json()
check("filename cleaned", "(" not in doc["filename"])
check("text file renamed .pdf refused", c.post("/documents", files={"file": ("x.pdf", b"hello", "application/pdf")}, headers=A).status_code == 400)
check("oversize upload refused (413)", c.post("/documents", files={"file": ("big.pdf", b"%PDF" + b"0" * (11 * 1024 * 1024), "application/pdf")}, headers=A).status_code == 413)

# ---- quiz rules
check("count 9 refused", c.post(f"/quiz/generate/{doc['id']}", json={"count": 9}, headers=A).status_code == 422)
check("count 51 refused", c.post(f"/quiz/generate/{doc['id']}", json={"count": 51}, headers=A).status_code == 422)
r = c.post(f"/quiz/generate/{doc['id']}", json={"count": 50}, headers=A)
check("generate 50 questions", r.status_code == 201 and r.json()["count"] == 50)
qid = r.json()["quiz_id"]
qs = c.get(f"/quiz/{qid}", headers=A).json()["questions"]
check("answers not leaked", "answer" not in qs[0])
d = c.get(f"/quiz/{qid}/daily", headers=A).json()
check("daily slice = 10", len(d["questions"]) == 10)
r = c.post(f"/quiz/{qid}/submit", json={"answers": {str(q["index"]): q["options"][0] for q in d["questions"]}}, headers=A)
check("submit and score on server", r.status_code == 200 and r.json()["total"] == 10)

# ---- two-account isolation
check("B cannot open A's quiz", c.get(f"/quiz/{qid}", headers=B).status_code == 404)
check("B cannot submit to A's quiz", c.post(f"/quiz/{qid}/submit", json={"answers": {"0": "x"}}, headers=B).status_code == 404)
check("B cannot generate from A's PDF", c.post(f"/quiz/generate/{doc['id']}", json={}, headers=B).status_code == 404)
check("B cannot delete A's PDF", c.delete(f"/documents/{doc['id']}", headers=B).status_code == 404)
check("B sees no documents", c.get("/documents", headers=B).json() == [])
check("no token -> 401", c.get("/documents").status_code == 401)

# ---- other features
check("water", c.post("/progress/water", headers=A).json()["water"] == 1)
for _ in range(10):
    s = c.post("/games/tick", json={"seconds": 30}, headers=A).json()
check("game locks after 5 minutes", s["locked"] and s["unlock_in"] > 3000)
check("frontend served at /app/", c.get("/app/").status_code == 200)
check("health", c.get("/health").json()["status"] == "ok")

# ---- deleting a document that has quizzes and attempts (foreign keys are enforced)
r = c.post(f"/quiz/generate/{doc['id']}", json={"count": 10}, headers=A)
check("delete document with quizzes", c.delete(f"/documents/{doc['id']}", headers=A).status_code == 204)

# ---- account deletion with data attached (was broken on PostgreSQL)
r = c.post("/documents", files={"file": ("again.pdf", make_pdf(make_sentences(120)), "application/pdf")}, headers=A)
q2 = c.post(f"/quiz/generate/{r.json()['id']}", json={"count": 10}, headers=A).json()["quiz_id"]
c.post(f"/quiz/{q2}/submit", json={"answers": {"0": "x"}}, headers=A)
check("delete account that owns documents, quizzes and attempts", c.delete("/auth/me", headers=A).status_code == 204)
check("deleted user cannot log in", c.post("/auth/login", data={"username": a_mail, "password": PW}).status_code == 401)
check("B still works", c.get("/auth/me", headers=B).status_code == 200)

# ---- rate limiting (last, because it blocks this test client)
codes = [c.post("/auth/login", data={"username": "nobody@example.com", "password": "wrong-password"}).status_code for _ in range(11)]
check("10 wrong logins give 401, the 11th gives 429", codes[:10] == [401] * 10 and codes[10] == 429)

print("\n" + ("ALL API TESTS PASSED" if not fails else f"{len(fails)} FAILED: {fails}"))
for f in ("smoke.db",):
    if os.path.exists(f):
        os.remove(f)
sys.exit(1 if fails else 0)
