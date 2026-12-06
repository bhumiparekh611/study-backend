"""Tests for the Phase 2 fixes. They need no FastAPI.  Run:  python -m tests.test_phase2"""
import io
import os
from datetime import date, datetime, timezone

from app import config
from app.policy import consent_error
from app.ratelimit import SlidingWindowLimiter, load_limits, parse_limit
from app.services import pdf_service
from app.services.pdf_service import PdfError, clean_text, extract_text
from app.timeutil import days_since, local_midnight_utc, local_today
from tests.make_pdf import make_pdf
from tests.sample_text import make_sentences

fails = []


def check(name, cond):
    print(("PASS " if cond else "FAIL ") + name)
    if not cond:
        fails.append(name)


# ---- S1: child-safety consent rules
check("class 8, no guardian -> refused", "guardian email is required" in (consent_error(8, "a@x.com", None, True) or ""))
check("class 8, guardian = own email -> refused", "different" in (consent_error(8, "a@x.com", "A@X.com", True) or ""))
check("class 8, no tick -> refused", "consent" in (consent_error(8, "a@x.com", "p@x.com", False) or ""))
check("class 8, all given -> allowed", consent_error(8, "a@x.com", "p@x.com", True) is None)
check("class 10 is still a child", consent_error(10, "a@x.com", None, True) is not None)
check("class 11 -> allowed without guardian", consent_error(11, "a@x.com", None, False) is None)
check("class missing -> refused (the old bypass)", consent_error(None, "a@x.com", None, False) is not None)

# ---- S2: secret key
os.environ["SECRET_KEY"] = ""
for bad in ("", "change-me-in-production", "put-a-long-random-text-here", "short"):
    os.environ["SECRET_KEY"] = bad
    try:
        config.get_secret_key()
        check(f"weak key {bad!r} refused", False)
    except RuntimeError as e:
        check(f"weak key {bad!r} refused", "token_hex" in str(e))
os.environ["SECRET_KEY"] = "a" * 64
check("strong key accepted", config.get_secret_key() == "a" * 64)

# ---- S4: rate limiter
L = SlidingWindowLimiter()
res = [L.hit("k", 3, 10, now=t) for t in (0, 1, 2, 3)]
check("3 allowed then 4th blocked", [r[0] for r in res] == [True, True, True, False])
check("wait time sensible (7s)", res[3][1] == 7)
check("other keys unaffected", L.hit("other", 3, 10, now=3)[0])
check("allowed again after the window", L.hit("k", 3, 10, now=10.5)[0])
check("limit text parsed", parse_limit("5/60", (1, 1)) == (5, 60) and parse_limit("junk", (1, 1)) == (1, 1))
check("limits overridable by env", load_limits({"RL_LOGIN": "2/60"})["login"] == (2, 60))

# ---- B3: Asia/Kolkata day boundaries
utc = timezone.utc
check("20:00 UTC on 3 Dec is already 4 Dec in India", local_today(datetime(2026, 12, 3, 20, 0, tzinfo=utc)) == date(2026, 12, 4))
check("India midnight = 18:30 UTC the day before", local_midnight_utc(datetime(2026, 12, 3, 20, 0, tzinfo=utc)) == datetime(2026, 12, 3, 18, 30))
created = datetime(2026, 12, 3, 17, 0)           # 22:30 on 3 Dec in India
check("same India day -> 0 days", days_since(created, datetime(2026, 12, 3, 18, 0, tzinfo=utc)) == 0)
check("just after India midnight -> 1 day", days_since(created, datetime(2026, 12, 3, 19, 0, tzinfo=utc)) == 1)

# ---- S5: PDF handling
text = extract_text(make_pdf(make_sentences(60)))
check(f"normal PDF read ({len(text.split())} words)", len(text.split()) > 300)
for name, data, status in (("not a PDF", b"hello world", 400), ("damaged PDF", b"%PDF-1.4 garbage", 400)):
    try:
        extract_text(data); check(name + " refused", False)
    except PdfError as e:
        check(f"{name} refused ({e.status})", e.status == status)
check("NUL bytes removed (PostgreSQL safe)", "\x00" not in clean_text("a\x00b") and clean_text("a\x00b") == "a b")
old = config.MAX_PDF_PAGES
config.MAX_PDF_PAGES = 1
try:
    extract_text(make_pdf(make_sentences(200)))
    check("too many pages refused", False)
except PdfError as e:
    check("too many pages refused (422)", e.status == 422)
config.MAX_PDF_PAGES = old
old = config.MAX_TEXT_CHARS
config.MAX_TEXT_CHARS = 500
check("text capped at the limit", len(extract_text(make_pdf(make_sentences(60)))) <= 500)
config.MAX_TEXT_CHARS = old
try:
    from pypdf import PdfWriter
    w = PdfWriter(); w.add_blank_page(100, 100); w.encrypt("secret", algorithm="RC4-128")
    buf = io.BytesIO(); w.write(buf)
    try:
        extract_text(buf.getvalue()); check("password-protected PDF refused", False)
    except PdfError as e:
        check("password-protected PDF refused (422)", e.status == 422 and "password" in e.message)
except Exception as e:
    print("SKIP password-protected test (could not build one here):", type(e).__name__)

print("\n" + ("ALL PHASE 2 TESTS PASSED" if not fails else f"{len(fails)} FAILED: {fails}"))
raise SystemExit(1 if fails else 0)
