import re

EMAIL_PATTERN = re.compile(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}")
PHONE_PATTERN = re.compile(
    r"\(\d{3}\)[\s.-]?\d{3}[\s.-]?\d{4}|\b\d{3}[\s.-]?\d{3}[\s.-]?\d{4}\b"
)
CREDIT_CARD_PATTERN = re.compile(r"\b(?:\d[ -]*?){13,19}\b")

REDACTION_TEXT = "[REDACTED]"


def redact_pii(text: str) -> str:
    if not text:
        return text

    redacted = EMAIL_PATTERN.sub(REDACTION_TEXT, text)
    redacted = CREDIT_CARD_PATTERN.sub(REDACTION_TEXT, redacted)
    redacted = PHONE_PATTERN.sub(REDACTION_TEXT, redacted)

    return redacted
