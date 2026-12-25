"""Conservative quality checks for crawled issue candidates."""
import re
from math import log1p

from app.crawler.base import RawItem
from app.crawler.text import plain_summary

COMPLAINT = re.compile(
    r"\b(bug|broken|breaks?|crash(?:es|ing)?|fail(?:s|ed|ure|ing)?|"
    r"does(?:n['’]t| not) work|can(?:not|['’]t)|unable to|too expensive|"
    r"wish (?:there|it|we)|how (?:do|can|to)|why (?:does|is|can)|"
    r"error|issue|problem|slow|leak|regression|missing|not working)\b", re.I
)
SPAM = re.compile(r"\b(buy now|free money|guaranteed profit|casino|crypto giveaway)\b", re.I)
STOP = {"the", "and", "for", "with", "that", "this", "from", "when", "does", "not", "how", "can"}


def meaningful_tokens(title: str) -> set[str]:
    return {word for word in re.findall(r"[a-z0-9]+", title.casefold())
            if len(word) > 2 and word not in STOP}


def accept_issue(item: RawItem) -> bool:
    title = plain_summary(item.title, 500) or ""
    body = plain_summary(item.body, 500) or ""
    if len(meaningful_tokens(title)) < 2 or SPAM.search(f"{title} {body}"):
        return False
    # Curated review topics are already screened by their importer.
    if item.extra.get("store"):
        return True
    if not COMPLAINT.search(f"{title} {body}"):
        return False
    score = item.extra.get("score")
    comments = item.extra.get("comments")
    if isinstance(score, int) and isinstance(comments, int) and score < 1 and comments < 1:
        return False
    return True


def can_cluster_titles(first: str, second: str) -> bool:
    a, b = meaningful_tokens(first), meaningful_tokens(second)
    return len(a & b) >= 2 and len(a & b) / max(len(a | b), 1) >= 0.35


def audience_score(extra: dict) -> float:
    """Bound noisy source popularity signals without treating them as relevance."""
    score = max(0, min(int(extra.get("score") or 0), 100000))
    comments = max(0, min(int(extra.get("comments") or 0), 100000))
    return round(min(100, 8 * log1p(score) + 6 * log1p(comments)), 2)
