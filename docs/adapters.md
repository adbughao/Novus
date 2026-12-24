# Source Adapters

Every external source implements `SourceAdapter` in `backend/app/crawler/base.py` and returns `list[RawItem]`.

## Available Adapters
- `hackernews` (`hn.py`): Hacker News Ask threads via Firebase API.
- `stackexchange` (`stackexchange.py`): Stack Overflow / Electronics SE questions.
- `github` (`github.py`): GitHub issues (`help wanted`, `good first issue`, or specific repos).
- `discourse` (`discourse.py`): Discourse forums (e.g., Arduino Forum).
- `rss` (`rss.py`): Standard RSS feeds (Hackaday, Lobsters, etc.).
- `arxiv` (`arxiv.py`): arXiv API paper metadata.
- `openalex` (`openalex.py`): OpenAlex scholarly works API.
- `campus_repository` (`campus_repository.py`): Campus thesis repository (`file`/CSV mode; config in `config/campus_repository.yaml`).

## Reliability & Hygiene
- Retries with exponential backoff (2s, 4s, 8s) and auto-disables a source for 24 hours after 5 consecutive failures.
- Sets a clear `User-Agent` from `config/sources.yaml`.
- Uses `ETag` / `If-Modified-Since` where supported.
- Strips emails and phone numbers from stored excerpts via `strip_pii()`.
- Stores only titles, short excerpts, dates, tags, and source links.
