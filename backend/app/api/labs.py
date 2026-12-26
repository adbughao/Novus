import json

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, HttpUrl
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.auth import current_user, optional_user
from app.api.blocks import blocked_pair
from app.db import get_db
from app.models.core import User
from app.moderation.filters import contains_link, contains_profanity, is_new_account
from app.moderation.rate_limit import enforce_limit

router = APIRouter(prefix="/labs", tags=["labs"])


class LabProject(BaseModel):
    title: str = Field(min_length=1, max_length=100)
    url: HttpUrl


class LabLayout(BaseModel):
    projects: list[LabProject] = Field(default_factory=list, max_length=12)
    links: list[LabProject] = Field(default_factory=list, max_length=8)
    organizations: list[str] = Field(default_factory=list, max_length=8)
    decoration: str = Field(default="plain", pattern="^(plain|grid|stars)$")


class LabUpdateIn(BaseModel):
    access: str = Field(default="everyone", pattern="^(everyone|followers_squad|invite_only)$")
    show_visitor_avatars: bool = True
    annotations_from: str = Field(default="everyone", pattern="^(everyone|followers_squad|none)$")
    skin_id: int | None = None
    layout: LabLayout | None = None


class AnnotationIn(BaseModel):
    hotspot: str = Field(min_length=1, max_length=64)
    body: str = Field(min_length=1, max_length=400)


class InviteIn(BaseModel):
    username: str = Field(min_length=1, max_length=100)


@router.get("/me/visits")
async def visit_counts(user: User = Depends(current_user),
                       db: AsyncSession = Depends(get_db)) -> list[dict]:
    rows = await db.execute(text("""
        SELECT day, visits FROM lab_visit_daily WHERE owner_id = :uid ORDER BY day DESC LIMIT 90
    """), {"uid": user.id})
    return [dict(row) for row in rows.mappings()]


async def same_squad(db: AsyncSession, owner_id, visitor_id) -> bool:
    return bool(await db.scalar(text("""
        SELECT 1 FROM squad_members a JOIN squad_members b ON a.squad_id = b.squad_id
        WHERE a.user_id = :owner AND b.user_id = :visitor LIMIT 1
    """), {"owner": owner_id, "visitor": visitor_id}))


async def can_visit(db: AsyncSession, owner_id, visitor: User | None, access: str) -> bool:
    if visitor and visitor.id == owner_id:
        return True
    if visitor and await blocked_pair(db, owner_id, visitor.id):
        return False
    if access == "everyone":
        return True
    if not visitor:
        return False
    if access == "followers_squad" and await same_squad(db, owner_id, visitor.id):
        return True
    return bool(await db.scalar(text("""
        SELECT 1 FROM lab_invites WHERE owner_id = :owner AND visitor_id = :visitor
    """), {"owner": owner_id, "visitor": visitor.id}))


@router.post("/me/invites")
async def add_invite(body: InviteIn, user: User = Depends(current_user),
                     db: AsyncSession = Depends(get_db)) -> dict[str, bool]:
    visitor = await db.scalar(select(User.id).where(
        User.username == body.username, User.deleted_at.is_(None)
    ))
    if not visitor or visitor == user.id:
        raise HTTPException(status_code=400, detail="Invalid visitor")
    await db.execute(text("""
        INSERT INTO lab_invites (owner_id, visitor_id) VALUES (:owner, :visitor)
        ON CONFLICT DO NOTHING
    """), {"owner": user.id, "visitor": visitor})
    await db.commit()
    return {"ok": True}


@router.get("/me/invites")
async def list_invites(user: User = Depends(current_user),
                       db: AsyncSession = Depends(get_db)) -> list[str]:
    return list((await db.scalars(text("""
        SELECT u.username FROM lab_invites i JOIN users u ON u.id = i.visitor_id
        WHERE i.owner_id = :owner ORDER BY u.username
    """), {"owner": user.id})).all())


@router.delete("/me/invites/{username}")
async def remove_invite(username: str, user: User = Depends(current_user),
                        db: AsyncSession = Depends(get_db)) -> dict[str, bool]:
    await db.execute(text("""
        DELETE FROM lab_invites WHERE owner_id = :owner AND visitor_id IN
          (SELECT id FROM users WHERE username = :name)
    """), {"owner": user.id, "name": username})
    await db.commit()
    return {"ok": True}


@router.get("/me")
async def my_lab(user: User = Depends(current_user), db: AsyncSession = Depends(get_db)) -> dict:
    row = (await db.execute(text("""
        SELECT access, show_visitor_avatars, annotations_from, skin_id, layout
        FROM labs WHERE user_id = :uid
    """), {"uid": user.id})).mappings().one_or_none()
    return {
        **(dict(row) if row else {}),
        "username": user.username,
        "rank_points": user.rank_points,
        "avatar": user.avatar or {},
    }


@router.get("/{username}")
async def get_lab(
    username: str,
    visitor: User | None = Depends(optional_user),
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
    if not await can_visit(db, owner.id, visitor, lab["access"] if lab else "everyone"):
        raise HTTPException(status_code=403, detail="This Lab is restricted")

    return {
        "username": owner.username,
        "rank_points": owner.rank_points,
        "avatar": owner.avatar or {},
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
    thresholds = {1: 0, 2: 10, 3: 40, 4: 75, 5: 150}
    if body.skin_id is not None and (
        body.skin_id not in thresholds or user.rank_points < thresholds[body.skin_id]
    ):
        raise HTTPException(status_code=403, detail="Skin is locked")
    await db.execute(
        text(
            """
            INSERT INTO labs (user_id, access, show_visitor_avatars, annotations_from, skin_id, layout)
            VALUES (:uid, :access, :show_avatars, :ann_from, :skin_id, CAST(:layout AS jsonb))
            ON CONFLICT (user_id) DO UPDATE SET
              access = EXCLUDED.access,
              show_visitor_avatars = EXCLUDED.show_visitor_avatars,
              annotations_from = EXCLUDED.annotations_from,
              skin_id = EXCLUDED.skin_id,
              layout = COALESCE(EXCLUDED.layout, labs.layout)
            """
        ),
        {
            "uid": user.id,
            "access": body.access,
            "show_avatars": body.show_visitor_avatars,
            "ann_from": body.annotations_from,
            "skin_id": body.skin_id,
            "layout": json.dumps(body.layout.model_dump(mode="json")) if body.layout is not None else None,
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
    if user.role != "admin" and is_new_account(user.created_at):
        await enforce_limit("annotation_new", str(user.id), 5, 3600)
        if contains_link(body.body):
            raise HTTPException(status_code=403, detail="New accounts under 24 hours cannot post links yet")
    if contains_profanity(body.body):
        raise HTTPException(status_code=400, detail="Content blocked by moderation filter")
    res = await db.execute(
        select(User).where(User.username == username, User.deleted_at.is_(None))
    )
    owner = res.scalar_one_or_none()
    if not owner:
        raise HTTPException(status_code=404, detail="Lab not found")
    lab = (await db.execute(text(
        "SELECT access, annotations_from FROM labs WHERE user_id = :uid"
    ), {"uid": owner.id})).mappings().one_or_none()
    if owner.id != user.id and await blocked_pair(db, owner.id, user.id):
        raise HTTPException(status_code=403, detail="Annotations are restricted")
    if owner.id != user.id and lab:
        if not await can_visit(db, owner.id, user, lab["access"]) or lab["annotations_from"] == "none":
            raise HTTPException(status_code=403, detail="Annotations are restricted")
        if lab["annotations_from"] == "followers_squad" and not (
            await same_squad(db, owner.id, user.id) or await db.scalar(text("""
                SELECT 1 FROM lab_invites WHERE owner_id = :owner AND visitor_id = :visitor
            """), {"owner": owner.id, "visitor": user.id})
        ):
            raise HTTPException(status_code=403, detail="Annotations are restricted")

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


@router.get("/{username}/annotations")
async def list_annotations(username: str, visitor: User | None = Depends(optional_user),
                           db: AsyncSession = Depends(get_db)) -> list[dict]:
    owner = await db.scalar(select(User).where(User.username == username, User.deleted_at.is_(None)))
    if not owner:
        raise HTTPException(status_code=404, detail="Lab not found")
    access = await db.scalar(text("SELECT access FROM labs WHERE user_id = :uid"), {"uid": owner.id})
    if not await can_visit(db, owner.id, visitor, access or "everyone"):
        raise HTTPException(status_code=403, detail="Lab is restricted")
    rows = await db.execute(text("""
        SELECT a.id, a.hotspot, a.body, a.created_at, a.author_id, u.username
        FROM annotations a LEFT JOIN users u ON u.id = a.author_id
        WHERE a.lab_user_id = :uid AND a.status = 'visible' ORDER BY a.id DESC LIMIT 100
    """), {"uid": owner.id})
    results = []
    for row in rows.mappings():
        can_delete = bool(
            visitor is not None
            and (
                visitor.id == owner.id
                or visitor.id == row["author_id"]
                or visitor.role == "admin"
            )
        )
        results.append({
            "id": row["id"],
            "hotspot": row["hotspot"],
            "body": row["body"],
            "created_at": row["created_at"],
            "username": row["username"],
            "can_delete": can_delete,
        })
    return results


@router.delete("/{username}/annotations/{annotation_id}")
async def delete_annotation(
    username: str,
    annotation_id: int,
    user: User = Depends(current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, bool]:
    owner = await db.scalar(select(User).where(User.username == username, User.deleted_at.is_(None)))
    if not owner:
        raise HTTPException(status_code=404, detail="Lab not found")
    annotation = (await db.execute(text("""
        SELECT id, author_id FROM annotations
        WHERE id = :aid AND lab_user_id = :lab_uid AND status = 'visible'
    """), {"aid": annotation_id, "lab_uid": owner.id})).mappings().one_or_none()
    if not annotation:
        raise HTTPException(status_code=404, detail="Annotation not found")
    if user.id != owner.id and user.id != annotation["author_id"] and user.role != "admin":
        raise HTTPException(status_code=403, detail="Only the Lab owner or author can delete this annotation")
    await db.execute(text("DELETE FROM annotations WHERE id = :aid"), {"aid": annotation_id})
    if user.id != annotation["author_id"]:
        await db.execute(text("""
            INSERT INTO audit_log (actor_id, action, target)
            VALUES (:actor, 'annotation_delete', :target)
        """), {"actor": user.id, "target": f"{owner.id}:{annotation_id}"})
    await db.commit()
    return {"ok": True}
