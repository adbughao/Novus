# Matching & Proposals

## Embeddings
- Loaded **only** in the worker (`backend/app/matching/embed.py`) using `sentence-transformers` (`all-MiniLM-L6-v2`, 384 dims, CPU).
- Near-duplicate Issues above cosine similarity `0.90` increment `report_count` and add an `issue_sources` row.

## Score-Only Matching (Default)
- Top Releases and Papers per Issue are ranked by cosine similarity (`MATCH_THRESHOLD=0.55`).
- Matches are saved with `verified_by = 'score_only'` and labeled `stable` or `experimental` via rule-based heuristics (`classify_solution_kind`).

## Optional BYOK AI Verification
- Students may supply their own key per request via `X-AI-Key` (`none`, `openai_compatible`, `ollama`, `gemini`, `anthropic`).
- Background worker jobs never use a student's key.
- If AI output fails validation or no key is provided, the app falls back to templates.

## Feasibility Score
`feasibility = 0.4 * skills + 0.3 * time + 0.2 * budget + 0.1 * team`
