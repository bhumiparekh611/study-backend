"""Settings read from environment variables (your .env file). No secret values are printed anywhere."""
import os

PLACEHOLDER_KEYS = {"", "change-me-in-production", "put-a-long-random-text-here"}


def get_secret_key() -> str:
    """The server refuses to start without a strong SECRET_KEY (otherwise anyone could forge logins)."""
    key = os.getenv("SECRET_KEY", "").strip()
    if key in PLACEHOLDER_KEYS or len(key) < 32:
        raise RuntimeError(
            "SECRET_KEY is missing or too short (it needs 32 or more characters).\n"
            "Create one with:\n"
            '  python -c "import secrets;print(secrets.token_hex(32))"\n'
            "Then put it in your .env file as:  SECRET_KEY=<the text it printed>   and save the file."
        )
    return key


def env_int(name: str, default: int) -> int:
    try:
        return int(os.getenv(name, default))
    except ValueError:
        return default


ENVIRONMENT = os.getenv("ENVIRONMENT", "development")
MAX_UPLOAD_MB = env_int("MAX_UPLOAD_MB", 10)
MAX_PDF_PAGES = env_int("MAX_PDF_PAGES", 300)
MAX_DOCS_PER_USER = env_int("MAX_DOCS_PER_USER", 30)
MAX_TEXT_CHARS = 400_000
