from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.auth import current_user
from app.db import get_db
from app.models.core import User
from app.moderation.filters import contains_profanity

router = APIRouter(prefix="/labs", tags=["labs"])


class LabUpdateIn(BaseModel):
    access: str = Field(default="everyone", pattern="^(everyone|followers_squad|invite_only)$")
    show_visitor_avatars: bool = True
    annotations_from: str = Field(default="everyone", pattern="^(everyone|followers_squad|none)$")
    skin_id: int | None = None


class AnnotationIn(BaseModel):
    hotspot: str = Field(min_length=1, max_length=64)
    body: str = Field(min_length=1, max_length=400)


@router.get("/{username}")
async def get_lab(
    username: str,
    db: AsyncSession = Depends(get_db),
) -> dict:
    res = await db.execute(
        select(User).where(User.username == username, User.deleted_at.is_(None))
    )
    owner = res.scalar_one_or_none()
    if not owner:
        raise HTTPException(status_code=404, detail="Lab not found")

    lab_res = await db.execute(
        text(
            "SELECT user_id, access, show_visitor_avatars, annotations_from, skin_id, layout "
            "FROM labs WHERE user_id = :uid"
        ),
        {"uid": owner.id},
    )
    lab = lab_res.mappings().one_or_none()
    if lab and lab["access"] == "invite_only":
        raise HTTPException(status_code=403, detail="This Lab is invite-only")

    return {
        "username": owner.username,
        "rank_points": owner.rank_points,
        "access": lab["access"] if lab else "everyone",
        "show_visitor_avatars": lab["show_visitor_avatars"] if lab else True,
        "skin_id": lab["skin_id"] if lab else None,
        "layout": lab["layout"] if lab else {},
    }


@router.patch("/me")
async def update_my_lab(
    body: LabUpdateIn,
    user: User = Depends(current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, bool]:
    await db.execute(
        text(
            """
            INSERT INTO labs (user_id, access, show_visitor_avatars, annotations_from, skin_id)
            VALUES (:uid, :access, :show_avatars, :ann_from, :skin_id)
            ON CONFLICT (user_id) DO UPDATE SET
              access = EXCLUDED.access,
              show_visitor_avatars = EXCLUDED.show_visitor_avatars,
              annotations_from = EXCLUDED.annotations_from,
              skin_id = EXCLUDED.skin_id
            """
        ),
        {
            "uid": user.id,
            "access": body.access,
            "show_avatars": body.show_visitor_avatars,
            "ann_from": body.annotations_from,
            "skin_id": body.skin_id,
        },
    )
    await db.commit()
    return {"ok": True}


@router.post("/{username}/annotations", status_code=201)
async def create_annotation(
    username: str,
    body: AnnotationIn,
    user: User = Depends(current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, bool]:
    if contains_profanity(body.body):
        raise HTTPException(status_code=400, detail="Content blocked by moderation filter")
    res = await db.execute(
        select(User).where(User.username == username, User.deleted_at.is_(None))
    )
    owner = res.scalar_one_or_none()
    if not owner:
        raise HTTPException(status_code=404, detail="Lab not found")

    await db.execute(
        text(
            """
            INSERT INTO annotations (lab_user_id, author_id, hotspot, body)
            VALUES (:lab_uid, :author_id, :hotspot, :body)
            """
        ),
        {
            "lab_uid": owner.id,
            "author_id": user.id,
            "hotspot": body.hotspot.strip(),
            "body": body.body.strip(),
        },
    )
    await db.commit()
    return {"ok": True}
