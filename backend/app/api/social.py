"""Student profiles, connections, saved items and audience-controlled posts."""
from typing import Literal
import hashlib

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, HttpUrl
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.auth import current_user, optional_user
from app.api.blocks import blocked_pair
from app.avatar import AvatarConfig
from app.db import get_db
from app.models.core import User
from app.moderation.filters import contains_link, contains_profanity, is_new_account
from app.moderation.html_sanitize import sanitize_post_html, strip_html_tags
from app.moderation.rate_limit import enforce_limit

router = APIRouter(prefix="/social", tags=["social"])
Kind = Literal["issues", "releases", "papers", "proposals"]
Audience = Literal["public", "connections", "private"]


class ProfileIn(BaseModel):
    bio: str = Field(default="", max_length=500)
    show_saved: bool = False


class PostIn(BaseModel):
    body: str = Field(default="", max_length=6000)
    audience: Audience = "public"
    item_kind: Kind | None = None
    item_id: int | None = None
    repost_id: int | None = None


class PostEdit(BaseModel):
    body: str = Field(max_length=6000)
    audience: Audience


class FeedbackIn(BaseModel):
    category: Literal["idea", "problem", "feedback"]
    body: str = Field(min_length=5, max_length=2000)
    testimonial_consent: bool = False


class SubmissionIn(BaseModel):
    kind: Literal["releases", "papers"]
    title: str = Field(min_length=4, max_length=200)
    summary: str = Field(min_length=10, max_length=2000)
    url: HttpUrl


async def target_user(db, name):
    uid = await db.scalar(text("SELECT id FROM users WHERE username=:name AND deleted_at IS NULL AND NOT banned AND NOT is_bot"),
                          {"name": name})
    if not uid:
        raise HTTPException(404, "Profile not found")
    return uid


async def item_visible(db, kind, item_id, uid):
    if kind == "issues":
        sql = "SELECT title FROM issues WHERE id=:id AND (visibility='public' OR author_id=:uid)"
    elif kind == "releases":
        sql = "SELECT title FROM releases WHERE id=:id"
    elif kind == "papers":
        sql = """SELECT title FROM papers WHERE id=:id AND (access_level='public' OR
          (access_level='campus_only' AND EXISTS (SELECT 1 FROM users u WHERE u.id=:uid
           AND u.email_verified AND u.institution_id=papers.institution_id)))"""
    elif kind == "proposals":
        sql = "SELECT title FROM proposals WHERE id=:id AND (visibility='public' OR user_id=:uid)"
    else:
        return None
    return await db.scalar(text(sql), {"id": item_id, "uid": uid})


@router.patch("/avatar")
async def update_avatar(body: AvatarConfig, user: User = Depends(current_user),
                        db: AsyncSession = Depends(get_db)) -> dict:
    import json
    payload = body.model_dump()
    await db.execute(text("UPDATE users SET avatar = CAST(:avatar AS jsonb) WHERE id = :uid"),
                     {"avatar": json.dumps(payload), "uid": user.id})
    await db.commit()
    return {"ok": True, "avatar": payload}


@router.patch("/profile")
async def update_profile(body: ProfileIn, user: User = Depends(current_user), db: AsyncSession = Depends(get_db)):
    await db.execute(text("""INSERT INTO social_profiles (user_id,bio,show_saved) VALUES (:uid,:bio,:show)
      ON CONFLICT(user_id) DO UPDATE SET bio=EXCLUDED.bio, show_saved=EXCLUDED.show_saved"""),
      {"uid": user.id, "bio": body.bio, "show": body.show_saved})
    await db.commit()
    return {"ok": True}


@router.get("/profile/{name}")
async def profile(name: str, user: User | None = Depends(optional_user), db: AsyncSession = Depends(get_db)):
    uid = await target_user(db, name)
    viewer = user.id if user else None
    if viewer and await blocked_pair(db, viewer, uid):
        raise HTTPException(404, "Profile not found")
    row = (await db.execute(text("""SELECT bio,show_saved FROM social_profiles WHERE user_id=:uid"""),
                            {"uid": uid})).mappings().first()
    relation = None
    if viewer and viewer != uid:
        relation = (await db.execute(text("""SELECT status, requester FROM connections WHERE
          (requester=:a AND recipient=:b) OR (requester=:b AND recipient=:a)"""),
          {"a": viewer, "b": uid})).mappings().first()
    saved = []
    if viewer == uid or (row and row["show_saved"]):
        items = (await db.execute(text("""SELECT kind,item_id FROM saved_items WHERE user_id=:uid
          ORDER BY created_at DESC LIMIT 100"""), {"uid": uid})).mappings().all()
        for item in items:
            title = await item_visible(db, item["kind"], item["item_id"], viewer if viewer == uid else None)
            # Never disclose private saved content to a visitor.
            if title:
                saved.append({**dict(item), "title": title})
    owner_avatar = await db.scalar(text("SELECT avatar FROM users WHERE id=:uid"), {"uid": uid})
    return {"username": name, "bio": row["bio"] if row else "", "show_saved": bool(row and row["show_saved"]),
            "avatar": owner_avatar or {},
            "is_owner": viewer == uid, "connection": relation["status"] if relation else None,
            "incoming": bool(relation and relation["requester"] == uid), "saved": saved,
            "posts": await visible_posts(db, viewer, uid)}


@router.post("/connections/{name}")
async def connect(name: str, user: User = Depends(current_user), db: AsyncSession = Depends(get_db)):
    uid = await target_user(db, name)
    if uid == user.id or await blocked_pair(db, user.id, uid):
        raise HTTPException(400, "Cannot connect")
    await db.execute(text("SELECT pg_advisory_xact_lock(hashtext(:pair))"),
                     {"pair": "|".join(sorted([str(uid), str(user.id)]))})
    exists = await db.scalar(text("""SELECT 1 FROM connections WHERE
      (requester=:a AND recipient=:b) OR (requester=:b AND recipient=:a)"""), {"a": user.id, "b": uid})
    if not exists:
        await db.execute(text("INSERT INTO connections(requester,recipient) VALUES (:a,:b)"),
                         {"a": user.id, "b": uid})
    await db.commit()
    return {"ok": True}


@router.post("/connections/{name}/accept")
async def accept(name: str, user: User = Depends(current_user), db: AsyncSession = Depends(get_db)):
    uid = await target_user(db, name)
    if await blocked_pair(db, user.id, uid):
        raise HTTPException(403, "Connection unavailable")
    await db.execute(text("UPDATE connections SET status='accepted' WHERE requester=:a AND recipient=:b"),
                     {"a": uid, "b": user.id})
    await db.commit()
    return {"ok": True}


@router.delete("/connections/{name}")
async def disconnect(name: str, user: User = Depends(current_user), db: AsyncSession = Depends(get_db)):
    uid = await target_user(db, name)
    await db.execute(text("""DELETE FROM connections WHERE
      (requester=:a AND recipient=:b) OR (requester=:b AND recipient=:a)"""), {"a": user.id, "b": uid})
    await db.commit()
    return {"ok": True}


@router.get("/connections")
async def connections(user: User = Depends(current_user), db: AsyncSession = Depends(get_db)):
    rows = await db.execute(text("""SELECT u.username,c.status,c.recipient=:uid AS incoming
      FROM connections c JOIN users u ON u.id=CASE WHEN c.requester=:uid THEN c.recipient ELSE c.requester END
      WHERE (c.requester=:uid OR c.recipient=:uid) AND u.deleted_at IS NULL AND NOT u.banned"""), {"uid": user.id})
    return [dict(r) for r in rows.mappings()]


@router.post("/saved/{kind}/{item_id}")
async def save(kind: Kind, item_id: int, user: User = Depends(current_user), db: AsyncSession = Depends(get_db)):
    if not await item_visible(db, kind, item_id, user.id):
        raise HTTPException(404, "Item not found")
    await db.execute(text("""INSERT INTO saved_items(user_id,kind,item_id) VALUES (:uid,:kind,:id)
      ON CONFLICT DO NOTHING"""), {"uid": user.id, "kind": kind, "id": item_id})
    await db.commit()
    return {"ok": True}


@router.get("/saved")
async def saved_items(user: User = Depends(current_user), db: AsyncSession = Depends(get_db)):
    rows = await db.execute(text("SELECT kind,item_id FROM saved_items WHERE user_id=:uid"), {"uid": user.id})
    return [dict(r) for r in rows.mappings()]


@router.delete("/saved/{kind}/{item_id}")
async def unsave(kind: Kind, item_id: int, user: User = Depends(current_user), db: AsyncSession = Depends(get_db)):
    await db.execute(text("DELETE FROM saved_items WHERE user_id=:uid AND kind=:kind AND item_id=:id"),
                     {"uid": user.id, "kind": kind, "id": item_id})
    await db.commit()
    return {"ok": True}


async def visible_posts(db, viewer, author=None):
    rows = await db.execute(text("""
      SELECT p.id,p.body,p.audience,p.item_kind,p.item_id,p.repost_id,p.created_at,u.username,u.avatar,
        p.author_id=:viewer AS own, original.body AS original_body,
        (SELECT count(*) FROM social_likes l WHERE l.post_id=p.id) AS likes,
        EXISTS(SELECT 1 FROM social_likes l WHERE l.post_id=p.id AND l.user_id=:viewer) AS liked
      FROM social_posts p JOIN users u ON u.id=p.author_id
      LEFT JOIN social_posts original ON original.id=p.repost_id
        AND original.audience='public' AND original.deleted_at IS NULL
      WHERE p.deleted_at IS NULL AND u.deleted_at IS NULL AND NOT u.banned
        AND (CAST(:author AS uuid) IS NULL OR p.author_id=:author)
        AND (p.audience='public' OR p.author_id=:viewer OR
          (p.audience='connections' AND EXISTS (SELECT 1 FROM connections c WHERE c.status='accepted'
           AND ((c.requester=p.author_id AND c.recipient=:viewer) OR
                (c.recipient=p.author_id AND c.requester=:viewer)))))
        AND NOT EXISTS (SELECT 1 FROM user_blocks b WHERE
          (b.blocker_id=:viewer AND b.blocked_id=p.author_id) OR
          (b.blocked_id=:viewer AND b.blocker_id=p.author_id))
      ORDER BY p.id DESC LIMIT 50
    """), {"viewer": viewer, "author": author})
    result = []
    for row in rows.mappings():
        post = dict(row)
        if post["item_kind"]:
            post["item_title"] = await item_visible(db, post["item_kind"], post["item_id"],
                                                    viewer if post["own"] else None)
        result.append(post)
    return result


@router.get("/posts")
async def posts(user: User | None = Depends(optional_user), db: AsyncSession = Depends(get_db)):
    return await visible_posts(db, user.id if user else None)


@router.post("/posts", status_code=201)
async def publish(body: PostIn, user: User = Depends(current_user), db: AsyncSession = Depends(get_db)):
    clean_body = sanitize_post_html(body.body)
    plain_body = strip_html_tags(clean_body)
    is_day_one = user.role != "admin" and is_new_account(user.created_at)
    await enforce_limit("social_post", str(user.id), 3 if is_day_one else 20, 3600)
    if is_day_one and contains_link(plain_body):
        raise HTTPException(403, "New accounts under 24 hours cannot post links yet")
    if not plain_body and not body.item_id and not body.repost_id:
        raise HTTPException(400, "Write something or attach an item")
    if contains_profanity(plain_body):
        raise HTTPException(400, "Content blocked by moderation filter")
    if bool(body.item_kind) != bool(body.item_id):
        raise HTTPException(400, "Invalid attachment")
    if body.item_kind and not await item_visible(db, body.item_kind, body.item_id,
                                                 user.id if body.audience == "private" else None):
        raise HTTPException(404, "Attachment is not public")
    if body.repost_id and not await db.scalar(text("""SELECT id FROM social_posts
      WHERE id=:id AND audience='public' AND deleted_at IS NULL"""), {"id": body.repost_id}):
        raise HTTPException(404, "Public post not found")
    pid = await db.scalar(text("""INSERT INTO social_posts(author_id,body,audience,item_kind,item_id,repost_id)
      VALUES (:uid,:body,:aud,:kind,:id,:repost) RETURNING id"""),
      {"uid": user.id, "body": clean_body, "aud": body.audience, "kind": body.item_kind,
       "id": body.item_id, "repost": body.repost_id})
    await db.commit()
    return {"id": pid}


@router.patch("/posts/{pid}")
async def edit(pid: int, body: PostEdit, user: User = Depends(current_user), db: AsyncSession = Depends(get_db)):
    clean_body = sanitize_post_html(body.body)
    plain_body = strip_html_tags(clean_body)
    if user.role != "admin" and is_new_account(user.created_at) and contains_link(plain_body):
        raise HTTPException(403, "New accounts under 24 hours cannot post links yet")
    if contains_profanity(plain_body):
        raise HTTPException(400, "Content blocked")
    # A private attachment must never become public through an audience change.
    row = (await db.execute(text("SELECT item_kind,item_id FROM social_posts WHERE id=:id AND author_id=:uid AND deleted_at IS NULL"),
                            {"id": pid, "uid": user.id})).mappings().first()
    if not row:
        raise HTTPException(404, "Post not found")
    if row["item_kind"] and not await item_visible(db, row["item_kind"], row["item_id"],
                                                    user.id if body.audience == "private" else None):
        raise HTTPException(400, "Attachment is not public")
    await db.execute(text("UPDATE social_posts SET body=:body,audience=:aud WHERE id=:id AND author_id=:uid"),
                     {"body": clean_body, "aud": body.audience, "id": pid, "uid": user.id})
    await db.commit()
    return {"ok": True}


@router.delete("/posts/{pid}")
async def remove(pid: int, user: User = Depends(current_user), db: AsyncSession = Depends(get_db)):
    found = await db.scalar(text("""UPDATE social_posts SET deleted_at=now() WHERE id=:id AND author_id=:uid
      AND deleted_at IS NULL RETURNING id"""), {"id": pid, "uid": user.id})
    if not found:
        raise HTTPException(404, "Post not found")
    await db.commit()
    return {"ok": True}


@router.post("/posts/{pid}/like")
async def like(pid: int, user: User = Depends(current_user), db: AsyncSession = Depends(get_db)):
    if not any(p["id"] == pid for p in await visible_posts(db, user.id)):
        raise HTTPException(404, "Post not found")
    await db.execute(text("INSERT INTO social_likes(post_id,user_id) VALUES (:id,:uid) ON CONFLICT DO NOTHING"),
                     {"id": pid, "uid": user.id})
    await db.commit()
    return {"ok": True}


@router.delete("/posts/{pid}/like")
async def unlike(pid: int, user: User = Depends(current_user), db: AsyncSession = Depends(get_db)):
    await db.execute(text("DELETE FROM social_likes WHERE post_id=:id AND user_id=:uid"), {"id": pid, "uid": user.id})
    await db.commit()
    return {"ok": True}


@router.post("/feedback", status_code=201)
async def feedback(body: FeedbackIn, user: User = Depends(current_user), db: AsyncSession = Depends(get_db)):
    await enforce_limit("feedback", str(user.id), 5, 3600)
    await db.execute(text("""INSERT INTO feedback(user_id,category,body,testimonial_consent)
      VALUES (:uid,:category,:body,:consent)"""),
      {"uid": user.id, "category": body.category, "body": body.body,
       "consent": body.testimonial_consent and body.category == "feedback"})
    await db.commit()
    return {"ok": True}


@router.post("/submissions", status_code=201)
async def submit(body: SubmissionIn, user: User = Depends(current_user), db: AsyncSession = Depends(get_db)):
    is_day_one = user.role != "admin" and is_new_account(user.created_at)
    await enforce_limit("social_submission", str(user.id), 2 if is_day_one else 5, 3600)
    if contains_profanity(body.title + " " + body.summary):
        raise HTTPException(400, "Content blocked")
    digest = hashlib.sha256(f"student:{user.id}:{body.title}:{body.url}".encode()).hexdigest()
    if body.kind == "releases":
        sql = """INSERT INTO releases(title,changelog_summary,url,content_hash,domain,submitted_by)
          VALUES (:title,:summary,:url,:hash,'software',:uid) ON CONFLICT(content_hash) DO NOTHING RETURNING id"""
    else:
        sql = """INSERT INTO papers(title,abstract,url,content_hash,origin,access_level,source_access_level,authors,submitted_by)
          VALUES (:title,:summary,:url,:hash,'outside','public','public',ARRAY[CAST(:author AS text)],:uid)
          ON CONFLICT(content_hash) DO NOTHING RETURNING id"""
    params = {"title": body.title, "summary": body.summary, "url": str(body.url), "hash": digest, "uid": user.id}
    if body.kind == "papers":
        params["author"] = user.username
    item_id = await db.scalar(text(sql), params)
    if not item_id:
        raise HTTPException(409, "Already submitted")
    await db.commit()
    return {"id": item_id}


@router.get("/submissions")
async def my_submissions(user: User = Depends(current_user), db: AsyncSession = Depends(get_db)):
    rows = await db.execute(text("""SELECT 'issues' AS kind,id,title,visibility FROM issues WHERE author_id=:uid
      UNION ALL SELECT 'releases',id,title,'public' FROM releases WHERE submitted_by=:uid
      UNION ALL SELECT 'papers',id,title,'public' FROM papers WHERE submitted_by=:uid ORDER BY id DESC"""), {"uid": user.id})
    return [dict(r) for r in rows.mappings()]


@router.delete("/submissions/{kind}/{item_id}")
async def remove_submission(kind: Literal["issues", "releases", "papers"], item_id: int,
                            user: User = Depends(current_user), db: AsyncSession = Depends(get_db)):
    owner_column = "author_id" if kind == "issues" else "submitted_by"
    found = await db.scalar(text(f"DELETE FROM {kind} WHERE id=:id AND {owner_column}=:uid RETURNING id"),
                            {"id": item_id, "uid": user.id})
    if not found:
        raise HTTPException(404, "Submission not found")
    await db.commit()
    return {"ok": True}


@router.get("/people")
async def people(q: str = "", user: User | None = Depends(optional_user), db: AsyncSession = Depends(get_db)):
    rows = await db.execute(text("""SELECT username FROM users u WHERE username ILIKE :q
      AND deleted_at IS NULL AND NOT banned AND NOT is_bot
      AND NOT EXISTS (SELECT 1 FROM user_blocks b WHERE
        (b.blocker_id=:uid AND b.blocked_id=u.id) OR (b.blocked_id=:uid AND b.blocker_id=u.id))
      ORDER BY username LIMIT 20"""), {"q": "%" + q[:50] + "%", "uid": user.id if user else None})
    return [r[0] for r in rows]
