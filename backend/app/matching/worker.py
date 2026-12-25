"""Optional local embedding backfill and persisted solution matching."""
import asyncio
import logging

from sqlalchemy import delete, select, text

from app.config import settings
from app.db import AsyncSessionLocal
from app.matching.embed import embed_batch
from app.matching.match import classify_solution_kind
from app.models.core import Issue, Match, Paper, Release

logger = logging.getLogger(__name__)


async def update_semantic_matches() -> None:
    if not settings.enable_local_embeddings:
        return
    async with AsyncSessionLocal() as db:
        if not await db.scalar(text("SELECT pg_try_advisory_xact_lock(72419002)")):
            return
        changed = False
        for model in (Issue, Release, Paper):
            stmt = select(model).where(model.embedding.is_(None))
            if model is Issue:
                stmt = stmt.where(Issue.visibility == "public")
            elif model is Paper:
                stmt = stmt.where(Paper.access_level == "public")
            rows = (await db.scalars(stmt.order_by(model.id.desc()).limit(32))).all()
            if not rows:
                continue
            texts = [
                " ".join(filter(None, [row.title, getattr(row, "pain_point", None),
                    getattr(row, "changelog_summary", None), getattr(row, "abstract", None)]))[:4000]
                for row in rows
            ]
            vectors = await asyncio.to_thread(embed_batch, texts)
            for row, vector in zip(rows, vectors, strict=True):
                row.embedding = vector
            changed = True
        if not changed:
            return
        await db.flush()
        # Rebuild only score-only matches, preserving any separately verified results.
        await db.execute(delete(Match).where(Match.verified_by == "score_only"))
        verified = set((await db.execute(select(
            Match.issue_id, Match.target_type, Match.target_id
        ))).all())
        issues = (await db.scalars(select(Issue).where(
            Issue.visibility == "public", Issue.embedding.is_not(None)
        ))).all()
        for issue in issues:
            candidates = []
            for model, kind in ((Release, "release"), (Paper, "paper")):
                distance = model.embedding.cosine_distance(issue.embedding)
                stmt = select(model, distance.label("distance")).where(model.embedding.is_not(None))
                if model is Paper:
                    stmt = stmt.where(Paper.access_level == "public")
                rows = (await db.execute(stmt.order_by(distance).limit(5))).all()
                for row, dist in rows:
                    if (issue.id, kind, row.id) in verified:
                        continue
                    score = 1.0 - float(dist)
                    if score < settings.match_threshold:
                        continue
                    classification = classify_solution_kind(
                        row.title or "", published_at=row.published_at if model is Release else None,
                        is_preprint=model is Paper,
                    )
                    candidates.append(Match(issue_id=issue.id, target_type=kind, target_id=row.id,
                        score=score, kind=classification, verified_by="score_only"))
            db.add_all(candidates)
        await db.commit()
        logger.info("Updated local embeddings and semantic matches")
