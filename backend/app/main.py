from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import (
    admin,
    discovery,
    ai,
    auth,
    blocks,
    channels,
    issues,
    institutions,
    labs,
    leaderboard,
    live_labs,
    matches,
    papers,
    presence,
    privacy,
    proposals,
    push,
    releases,
    reports,
    squads,
    social,
)
from app.config import settings

# root_path="/api" ensures /api/docs and /api/openapi.json resolve behind Caddy's /api/* proxy.
app = FastAPI(
    title=settings.app_name,
    version="0.1.0",
    root_path="/api",
    docs_url="/docs",
    redoc_url="/redoc",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(blocks.router)
app.include_router(ai.router)
app.include_router(issues.router)
app.include_router(institutions.router)
app.include_router(releases.router)
app.include_router(papers.router)
app.include_router(proposals.router)
app.include_router(push.router)
app.include_router(presence.router)
app.include_router(privacy.router)
app.include_router(reports.router)
app.include_router(admin.router)
app.include_router(discovery.router)
app.include_router(social.router)
app.include_router(labs.router)
app.include_router(leaderboard.router)
app.include_router(live_labs.router)
app.include_router(matches.router)
app.include_router(squads.router)
app.include_router(channels.router)


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok", "app": settings.app_name}
