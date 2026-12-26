from datetime import UTC, datetime, timedelta
import logging
import re

# Single-word English and Filipino/Tagalog moderation terms.
# Token-based matching avoids substring false positives (e.g. "classic", "assignment").
BLOCKED_WORDS = {
    # Spam & scams
    "spam",
    "scam",
    "scammer",
    "phishing",
    # English profanity & severe abuse
    "asshole",
    "bastard",
    "bitch",
    "bullshit",
    "cunt",
    "dickhead",
    "dumbass",
    "faggot",
    "fuck",
    "fucker",
    "fucking",
    "idiot",
    "jackass",
    "kys",
    "motherfucker",
    "nigger",
    "prick",
    "retard",
    "retarded",
    "shit",
    "shithead",
    "slut",
    "twat",
    "wanker",
    "whore",
    # Filipino / Tagalog profanity & insults
    "bobo",
    "buwisit",
    "bwisit",
    "gago",
    "gaga",
    "hayop",
    "inutil",
    "kupal",
    "leche",
    "lintik",
    "pakyu",
    "peste",
    "pota",
    "potangina",
    "pucha",
    "punyeta",
    "puta",
    "putangina",
    "putanginamo",
    "salot",
    "shunga",
    "tanga",
    "tangina",
    "tanginamo",
    "tarantado",
    "ulol",
    "ungas",
}

BLOCKED_PHRASES = (
    "anak ng puta",
    "kill yourself",
    "piece of shit",
    "putang ina",
    "son of a bitch",
    "tang ina",
    "walang hiya",
)

KEY_PATTERN = re.compile(r"(Bearer\s+|X-AI-Key[:=]\s*|sk-[A-Za-z0-9_-]{8,})", re.IGNORECASE)
LINK_PATTERN = re.compile(
    r"(?:https?|ftp)://\S+"
    r"|\bwww\.\S+"
    r"|\[[^\]]+\]\([^)]+\)"
    r"|\b[a-z0-9-]+(?:\.[a-z0-9-]+)*\.(?:com|net|org|edu|gov|io|dev|ph|co|me|info|xyz|app|ai|ly|gg|be|cc|tv|us|uk|site|online|shop|club|click|top)\b",
    re.IGNORECASE,
)


def contains_profanity(text: str) -> bool:
    if not text:
        return False
    lowered = text.lower()
    tokens = set(re.findall(r"[a-z0-9]+", lowered))
    if tokens & BLOCKED_WORDS:
        return True
    normalized = " ".join(re.findall(r"[a-z0-9]+", lowered))
    return any(phrase in normalized for phrase in BLOCKED_PHRASES)


def contains_link(text: str) -> bool:
    """Return True if text appears to contain a URL or bare web domain."""
    if not text:
        return False
    return bool(LINK_PATTERN.search(text))


def is_new_account(
    created_at: datetime | None,
    now: datetime | None = None,
    *,
    hours: int = 24,
) -> bool:
    """Return True if the account is younger than the specified number of hours."""
    if created_at is None:
        return False
    ref = now or datetime.now(UTC)
    created = created_at if created_at.tzinfo else created_at.replace(tzinfo=UTC)
    if ref.tzinfo is None:
        ref = ref.replace(tzinfo=UTC)
    return created > ref - timedelta(hours=hours)


class SecretMaskingFilter(logging.Filter):
    """Masks Authorization and X-AI-Key values so student API keys are never logged."""

    def filter(self, record: logging.LogRecord) -> bool:
        if isinstance(record.msg, str):
            record.msg = KEY_PATTERN.sub("[REDACTED]", record.msg)
        return True
