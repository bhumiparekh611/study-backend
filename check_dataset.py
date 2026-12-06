"""Checks your training/example dataset. Run:  python check_dataset.py data/examples.jsonl
Each line must be one JSON object:
{"grade": 8, "subject": "Science", "text": "...", "questions": [{"q","options":[4 items],"answer","explanation"}]}"""
import json
import sys

from app.services.quiz_service import valid_question

path = sys.argv[1] if len(sys.argv) > 1 else "data/examples.jsonl"
good = bad = qcount = 0
for n, line in enumerate(open(path, encoding="utf-8"), 1):
    if not line.strip():
        continue
    try:
        row = json.loads(line)
        assert row.get("text"), "missing text"
        assert row.get("questions"), "no questions"
        for i, q in enumerate(row["questions"]):
            assert valid_question(q), f"question {i + 1} is invalid (need q, 4 different options, answer inside options)"
        good += 1
        qcount += len(row["questions"])
    except Exception as e:
        bad += 1
        print(f"Line {n}: {e}")
print(f"OK rows: {good} | bad rows: {bad} | total questions: {qcount}")
