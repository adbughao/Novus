"""Deliver queued notifications to registered push services."""
import asyncio
import json
import logging

from sqlalchemy import text

from app.api.push import valid_endpoint
from app.config import settings
from app.db import AsyncSessionLocal

logger = logging.getLogger(__name__)


def send_push(subscription: dict, payload: dict) -> int:
    from pywebpush import WebPushException, webpush
    import requests

    class NoRedirectSession(requests.Session):
        def request(self, *args, **kwargs):
            kwargs["allow_redirects"] = False
            return super().request(*args, **kwargs)

    try:
        with NoRedirectSession() as session:
            response = webpush(subscription_info=subscription, data=json.dumps(payload),
                vapid_private_key=settings.vapid_private_key,
                vapid_claims={"sub": settings.vapid_subject}, ttl=300, timeout=10,
                requests_session=session)
            return response.status_code
    except WebPushException as exc:
        return exc.response.status_code if exc.response is not None else 503
    except Exception:
        return 503


async def deliver_push() -> None:
    if not (settings.vapid_public_key and settings.vapid_private_key and settings.vapid_subject):
        return
    async with AsyncSessionLocal() as db:
        rows = (await db.execute(text("""
            SELECT id, user_id, title, body, path, attempts FROM push_outbox
            ORDER BY id FOR UPDATE SKIP LOCKED LIMIT 10
        """))).mappings().all()
        for row in rows:
            subs = (await db.execute(text("""
                SELECT id, endpoint, subscription FROM push_subscriptions WHERE user_id = :uid
            """), {"uid": row["user_id"]})).mappings().all()
            retry = False
            for sub in subs:
                if not valid_endpoint(sub["endpoint"]):
                    status = 410
                else:
                    status = await asyncio.to_thread(send_push, sub["subscription"], {
                        "title": row["title"], "body": row["body"], "path": row["path"],
                    })
                if status in (404, 410):
                    await db.execute(text("DELETE FROM push_subscriptions WHERE id = :id"), {"id": sub["id"]})
                elif not 200 <= status < 300:
                    retry = True
            if retry and row["attempts"] < 2:
                await db.execute(text("UPDATE push_outbox SET attempts = attempts + 1 WHERE id = :id"),
                                 {"id": row["id"]})
            else:
                await db.execute(text("DELETE FROM push_outbox WHERE id = :id"), {"id": row["id"]})
        await db.commit()
