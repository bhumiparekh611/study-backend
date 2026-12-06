"""Simple in-memory rate limiter (sliding window).
Limit: it lives inside one server process. With several server processes you need a shared store (Redis) later."""
import logging
import math
import os
import threading
import time
from collections import deque

log = logging.getLogger("studyai.ratelimit")

# name: (max calls, per seconds). Change with env vars such as RL_LOGIN=10/300
DEFAULTS = {"login": (10, 300), "login_ip": (40, 300), "register": (5, 3600),
            "upload": (10, 3600), "generate": (10, 3600)}


def parse_limit(text: str, default: tuple[int, int]) -> tuple[int, int]:
    try:
        a, b = text.split("/")
        a, b = int(a), int(b)
        return (a, b) if a > 0 and b > 0 else default
    except Exception:
        return default


def load_limits(env=os.environ) -> dict:
    return {n: parse_limit(env.get("RL_" + n.upper(), ""), d) for n, d in DEFAULTS.items()}


class SlidingWindowLimiter:
    def __init__(self):
        self._hits: dict[str, deque] = {}
        self._lock = threading.Lock()

    def hit(self, key: str, limit: int, window: int, now: float | None = None) -> tuple[bool, int]:
        """Returns (allowed, seconds_to_wait)."""
        now = time.monotonic() if now is None else now
        with self._lock:
            q = self._hits.setdefault(key, deque())
            while q and q[0] <= now - window:
                q.popleft()
            if len(q) >= limit:
                return False, max(1, math.ceil(q[0] + window - now))
            q.append(now)
            if len(self._hits) > 20000:                     # keep memory small
                for k in [k for k, v in self._hits.items() if not v]:
                    del self._hits[k]
            return True, 0

    def reset(self):
        with self._lock:
            self._hits.clear()


limiter = SlidingWindowLimiter()
LIMITS = load_limits()


def client_ip(request) -> str:
    # Behind a proxy (when deployed) this will need the proxy's forwarded address; handled in the deployment phase.
    return request.client.host if request.client else "unknown"


def enforce(request, name: str, extra: str = ""):
    from fastapi import HTTPException
    limit, window = LIMITS[name]
    ok, wait = limiter.hit(f"{name}:{client_ip(request)}:{extra}", limit, window)
    if not ok:
        log.warning("rate limit hit: %s ip=%s", name, client_ip(request))
        raise HTTPException(status_code=429, detail=f"Too many attempts. Please try again in {wait} seconds.",
                            headers={"Retry-After": str(wait)})
