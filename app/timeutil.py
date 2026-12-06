"""All 'what day is it' decisions use the app timezone (default Asia/Kolkata), not the server's clock.
Database times are stored as naive UTC."""
import os
from datetime import date, datetime, timezone

try:
    from zoneinfo import ZoneInfo
    TZ = ZoneInfo(os.getenv("APP_TIMEZONE", "Asia/Kolkata"))
except Exception as e:  # on Windows the 'tzdata' package is needed
    raise RuntimeError("Timezone data not found. Run:  pip install tzdata   (and check APP_TIMEZONE)") from e


def utcnow_naive() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def local_now(now: datetime | None = None) -> datetime:
    return (now or datetime.now(timezone.utc)).astimezone(TZ)


def local_today(now: datetime | None = None) -> date:
    return local_now(now).date()


def local_midnight_utc(now: datetime | None = None) -> datetime:
    """Start of today (in the app timezone) as naive UTC, for comparing with stored times."""
    start = local_now(now).replace(hour=0, minute=0, second=0, microsecond=0)
    return start.astimezone(timezone.utc).replace(tzinfo=None)


def days_since(created_naive_utc: datetime, now: datetime | None = None) -> int:
    created_local = created_naive_utc.replace(tzinfo=timezone.utc).astimezone(TZ).date()
    return (local_today(now) - created_local).days
