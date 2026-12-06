"""Child-safety rules. Kept separate so they are easy to test and to change after legal review."""
MAX_CHILD_GRADE = 10


def consent_error(grade: int | None, email: str, guardian_email: str | None, consent: bool) -> str | None:
    """Returns a message if registration must be refused, otherwise None.
    NOTE: until Phase 3 the guardian is not yet verified by email. This is a first gate, not full consent."""
    if grade is None:
        return "Please choose your class."
    if grade <= MAX_CHILD_GRADE:
        if not guardian_email:
            return "A parent or guardian email is required for students up to class 10."
        if guardian_email.strip().lower() == email.strip().lower():
            return "The guardian email must be different from the student's own email."
        if not consent:
            return "A parent or guardian must agree. Please tick the consent box."
    return None
