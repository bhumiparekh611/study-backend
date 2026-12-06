"""Runs without FastAPI. From the project folder:  python -m tests.test_quiz_logic"""
import io
import os
from unittest import mock

from pypdf import PdfReader

from app.services import quiz_service as qs
from tests.make_pdf import make_pdf
from tests.sample_text import make_sentences


def check(name, cond):
    print(("PASS " if cond else "FAIL ") + name)
    if not cond:
        raise SystemExit(1)


os.environ.pop("ANTHROPIC_API_KEY", None)
short = " ".join(make_sentences(12))
long = " ".join(make_sentences(600))

check("clamp low", qs.clamp_count(3) == 10)
check("clamp high", qs.clamp_count(500) == 50)
check("auto count short text is 10", qs.suggest_count(short) == 10)
check("auto count long text is 50", qs.suggest_count(long) == 50)

q, src = qs.generate_quiz(short, None)
check(f"short PDF -> {len(q)} questions (source {src})", len(q) >= 10 and src == "rules")
q, src = qs.generate_quiz(long, 50)
check(f"long PDF, count 50 -> {len(q)} questions", len(q) == 50)
check("all questions valid", all(qs.valid_question(x) for x in q))
check("no duplicate questions", len({x['q'] for x in q}) == len(q))
q, _ = qs.generate_quiz(long, 5)
check("count 5 is raised to the 10 minimum", len(q) == 10)
q, _ = qs.generate_quiz(long, 999)
check("count 999 is capped at the 50 maximum", len(q) == 50)

# Simulated AI (no network): returns n valid questions per call
def fake_ai(segment, n, grade, difficulty):
    return [{"q": f"Fake question {id(segment)}-{i}?", "options": ["a", "b", "c", "d"], "answer": "a",
             "explanation": "x"} for i in range(n)]

os.environ["ANTHROPIC_API_KEY"] = "test"
with mock.patch.object(qs, "ai_batch", side_effect=fake_ai) as m:
    q, src = qs.generate_quiz(long, 37)
    check(f"AI path -> {len(q)} questions, {m.call_count} calls (cost control: 4 calls for 37)",
          len(q) == 37 and src == "ai" and m.call_count == 4)
with mock.patch.object(qs, "ai_batch", return_value=None):
    q, src = qs.generate_quiz(long, 30)
    check("AI failure falls back to rules", len(q) == 30 and src == "rules")
os.environ.pop("ANTHROPIC_API_KEY")

# PDF round trip
pdf = make_pdf(make_sentences(80))
text = " ".join(p.extract_text() or "" for p in PdfReader(io.BytesIO(pdf)).pages)
check(f"PDF text extracted ({len(text.split())} words)", len(qs.sentences(text)) >= 60)
q, _ = qs.generate_quiz(text, 25)
check(f"quiz from real PDF -> {len(q)} questions", len(q) == 25)
print("\nALL TESTS PASSED")
