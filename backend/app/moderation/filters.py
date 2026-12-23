import logging
import re

BLOCKED_WORDS = {
    "spam",
    "scam",
    "putangina",
    "gago",
    "bobo",
    "tanga",
}

KEY_PATTERN = re.compile(r"(Bearer\s+|X-AI-Key[:=]\s*|sk-[A-Za-z0-9_-]{8,})", re.IGNORECASE)


def contains_profanity(text: str) -> bool:
    tokens = set(re.findall(r"[a-z0-9]+", text.lower()))
    return bool(tokens & BLOCKED_WORDS)


class SecretMaskingFilter(logging.Filter):
    """Masks Authorization and X-AI-Key values so student API keys are never logged."""

    def filter(self, record: logging.LogRecord) -> bool:
        if isinstance(record.msg, str):
            record.msg = KEY_PATTERN.sub("[REDACTED]", record.msg)
        return True
