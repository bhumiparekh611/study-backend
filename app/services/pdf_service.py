"""Safe PDF text extraction. Pure Python function, easy to test."""
import io
import re

from pypdf import PdfReader

from .. import config


class PdfError(Exception):
    def __init__(self, status: int, message: str):
        super().__init__(message)
        self.status, self.message = status, message


def clean_text(t: str) -> str:
    # NUL and other control characters break PostgreSQL text columns
    return re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", " ", t)


def extract_text(data: bytes) -> str:
    if not data.startswith(b"%PDF"):
        raise PdfError(400, "Only PDF files are allowed")
    try:
        reader = PdfReader(io.BytesIO(data))
        if reader.is_encrypted:
            try:
                ok = reader.decrypt("")
            except Exception:
                ok = 0
            if not ok:
                raise PdfError(422, "This PDF is password-protected. Remove the password and upload it again.")
        total = len(reader.pages)
        if total > config.MAX_PDF_PAGES:
            raise PdfError(422, f"This PDF has {total} pages. The limit is {config.MAX_PDF_PAGES} pages.")
        parts, size = [], 0
        for page in reader.pages:
            t = page.extract_text() or ""
            parts.append(t)
            size += len(t)
            if size >= config.MAX_TEXT_CHARS:
                break
        return clean_text(" ".join(parts))[:config.MAX_TEXT_CHARS]
    except PdfError:
        raise
    except Exception:
        raise PdfError(400, "Could not read this PDF. It may be damaged.")
