from app.moderation.filters import contains_profanity

BOT_FOOTER = "AI-generated summary from the linked sources. It may contain errors."


def build_digest_post(
    issue_title: str,
    report_count: int,
    source_urls: list[str],
    *,
    paused: bool = False,
    posted_today: int = 0,
    daily_cap: int = 5,
) -> str | None:
    """Build a template-only Digest Bot post. Returns None if blocked by safety gates."""
    if paused or posted_today >= daily_cap:
        return None
    if len(source_urls) < 2:
        return None
    if contains_profanity(issue_title):
        return None

    links = "\n".join(f"- {url}" for url in source_urls[:5])
    return (
        f"[BOT] Digest\n"
        f"{report_count} report(s) mention: {issue_title}\n\n"
        f"How would you approach solving this?\n"
        f"Sources:\n{links}\n\n"
        f"{BOT_FOOTER}"
    )
