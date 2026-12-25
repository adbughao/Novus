"""Run against a disposable migrated database and a test Valkey instance."""
import asyncio
import uuid

import httpx
import uvicorn
from websockets.asyncio.client import connect

from app.api.auth import verification_token
from app.db import engine
from app.main import app
from sqlalchemy import text
from app.db import AsyncSessionLocal
from app.crawler.base import RawItem
from app.crawler.runner import store_items


async def main() -> None:
    suffix = uuid.uuid4().hex[:12]
    transport = httpx.ASGITransport(app=app)
    async with (
        httpx.AsyncClient(transport=transport, base_url="http://test") as owner,
        httpx.AsyncClient(transport=transport, base_url="http://test") as visitor,
    ):
        async def post(client, path, data):
            response = await client.post(path, json=data)
            assert response.is_success, (path, response.status_code, response.text)
            return response.json()

        accounts = []
        for client, name in ((owner, "owner"), (visitor, "visitor")):
            accounts.append(await post(client, "/auth/register", {
                "email": f"{name}-{suffix}@example.com",
                "username": f"{name}-{suffix}", "password": "SmokeTestPassword123!",
            }))
        denied = await owner.post("/issues", json={"title": "Anonymous test", "is_anonymous": True})
        assert denied.status_code == 403
        async with AsyncSessionLocal() as db:
            await db.execute(text("UPDATE users SET created_at = now() - interval '8 days' WHERE id = :id"),
                             {"id": uuid.UUID(accounts[0]["id"])})
            await db.commit()
        token = verification_token(uuid.UUID(accounts[0]["id"]))
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as anonymous:
            assert (await anonymous.get("/auth/me", cookies={"novus_token": token})).status_code == 401
            await post(anonymous, "/auth/verify", {"token": token})
        issue = await post(owner, "/issues", {"title": f"Sensor problem {suffix}",
            "field": ["engineering"], "course": "ECE", "sdg": [9],
            "difficulty": 2, "est_weeks": 4, "est_budget_php": 1000})
        filtered = await owner.get("/issues", params={"field": "engineering", "course": "ECE",
            "sdg": 9, "difficulty": 3, "max_weeks": 5, "max_budget": 1500})
        assert filtered.is_success, filtered.text
        assert any(row["id"] == issue["id"] for row in filtered.json())
        first = await post(visitor, f"/issues/{issue['id']}/me-too", {})
        second = await post(visitor, f"/issues/{issue['id']}/me-too", {})
        assert first["report_count"] == second["report_count"]
        await post(owner, f"/social/saved/issues/{issue['id']}", {})
        assert (await owner.get("/social/saved")).json()[0]["item_id"] == issue["id"]
        private = await post(owner, "/social/posts", {"body": "Private draft", "audience": "private"})
        public_post = await post(owner, "/social/posts", {"body": "Public student update", "audience": "public"})
        assert all(p["id"] != private["id"] for p in (await visitor.get("/social/posts")).json())
        await post(visitor, f"/social/posts/{public_post['id']}/like", {})
        await post(owner, f"/social/connections/visitor-{suffix}", {})
        await post(visitor, f"/social/connections/owner-{suffix}/accept", {})
        await post(owner, "/social/posts", {"body": "Connections only", "audience": "connections"})
        assert any(p["body"] == "Connections only" for p in (await visitor.get("/social/posts")).json())
        assert (await owner.patch(f"/social/posts/{public_post['id']}",
                                  json={"body": "Edited update", "audience": "private"})).is_success
        assert all(p["id"] != public_post["id"] for p in (await visitor.get("/social/posts")).json())
        assert (await owner.delete(f"/social/posts/{private['id']}")).is_success
        assert (await owner.get("/discovery/top?period=day")).is_success
        assert (await owner.get("/discovery/random")).is_success
        proposal_input = {"issue_title": issue["title"], "constraints": {"skills": ["Python"]}}
        generated = await post(owner, "/proposals/generate", proposal_input)
        await post(owner, "/proposals", {**proposal_input, "result": generated})
        assert (await owner.get("/proposals")).json()
        squad = await post(owner, "/squads", {"name": f"Team {suffix}"})
        await post(owner, f"/squads/{squad['id']}/invites", {"username": f"visitor-{suffix}"})
        pending = (await visitor.get("/squads")).json()["invites"]
        await post(visitor, f"/squads/invites/{pending[0]['id']}/respond", {"accept": True})
        assert (await visitor.get("/squads")).json()["squads"]
        response = await owner.patch("/labs/me", json={"access": "invite_only"})
        assert response.is_success, response.text
        lab_path = f"/labs/owner-{suffix}"
        assert (await visitor.get(lab_path)).status_code == 403
        await post(owner, "/labs/me/invites", {"username": f"visitor-{suffix}"})
        assert (await visitor.get(lab_path)).is_success
        response = await owner.patch("/labs/me", json={"access": "followers_squad"})
        assert response.is_success, response.text
        assert (await visitor.get(lab_path)).is_success
        channel = await post(owner, "/channels", {"name": f"Private {suffix}", "is_private": True})
        path = f"/channels/{channel['id']}"
        assert (await visitor.get(path + "/messages")).status_code == 403
        await post(owner, path + "/members", {"username": f"visitor-{suffix}"})
        await post(visitor, path + "/messages", {"body": "Hello from smoke test"})
        assert (await visitor.get(path + "/messages")).json()
        settings = await owner.patch(path + "/settings", json={
            "chat_enabled": True, "hall_enabled": True, "slow_mode_seconds": 60,
        })
        assert settings.is_success, settings.text
        assert (await visitor.post(path + "/messages", json={"body": "Too soon"})).status_code == 429
        await post(owner, "/blocks", {"username": f"visitor-{suffix}"})
        assert (await visitor.get(lab_path)).status_code == 403
        assert not (await owner.get(path + "/messages")).json()
        assert (await owner.delete(f"/blocks/visitor-{suffix}")).is_success
        assert (await visitor.get(lab_path)).is_success
        await post(owner, "/reports", {
            "target_type": "user", "target_id": accounts[1]["id"], "reason": "Test report",
        })
        public = await post(owner, "/channels", {"name": f"Public {suffix}"})
        public_path = f"/channels/{public['id']}"
        discussion = await post(owner, public_path + "/posts", {"body": "A problem to investigate"})
        await post(owner, public_path + f"/posts/{discussion['id']}/issue", {
            "title": f"Public discussion problem {suffix}", "body": "Reviewed public text", "consent": True,
        })
        server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=8765, log_level="error"))
        task = asyncio.create_task(server.serve())
        try:
            for _ in range(100):
                if server.started:
                    break
                await asyncio.sleep(0.05)
            cookie = f"novus_token={owner.cookies.get('novus_token')}"
            async with connect(f"ws://127.0.0.1:8765/live/labs/owner-{suffix}",
                               origin="http://127.0.0.1:8765",
                               additional_headers={"Cookie": cookie}) as socket:
                import json
                await socket.send(json.dumps({"x": 25, "y": 40, "invisible": False}))
                data = json.loads(await socket.recv())
                assert any(p["x"] == 25 for p in data["people"])
                await socket.send(json.dumps({"x": 25, "y": 40, "invisible": True}))
                assert not json.loads(await socket.recv())["people"]
        finally:
            server.should_exit = True
            await task
        # Distinct source links for the same complaint form one issue.
        await store_items([
            RawItem(external_id="a", kind="issue", title=f"Sensor link fails {suffix}",
                    url=f"https://example.com/a/{suffix}"),
            RawItem(external_id="b", kind="issue", title=f"Sensor link fails {suffix}",
                    url=f"https://example.com/b/{suffix}"),
        ], "hardware")
        async with AsyncSessionLocal() as db:
            count = await db.scalar(text("""
                SELECT report_count FROM issues WHERE title = :title AND origin = 'web'
            """), {"title": f"Sensor link fails {suffix}"})
            assert count == 2
            await db.execute(text("UPDATE users SET role = 'admin' WHERE id = :id"),
                             {"id": uuid.UUID(accounts[0]["id"])})
            await db.commit()
        institution = await post(owner, "/admin/institutions", {
            "name": f"Test {suffix}", "email_domain": f"{suffix}.edu.ph",
        })
        async with AsyncSessionLocal() as db:
            await db.execute(text("""
                UPDATE users SET email_verified = true, institution_id = :iid WHERE id = :uid
            """), {"iid": institution["id"], "uid": uuid.UUID(accounts[1]["id"])})
            await db.commit()
        await post(owner, f"/institutions/{institution['id']}/admins",
                   {"username": f"visitor-{suffix}", "enabled": True})
        assert (await visitor.get("/institutions/me")).is_success
        assert (await visitor.patch("/leaderboard", json={"visible": True})).is_success
        assert (await visitor.get("/leaderboard")).json()["visible"]
        async with AsyncSessionLocal() as db:
            await db.execute(text("UPDATE users SET role = 'student' WHERE id = :id"),
                             {"id": uuid.UUID(accounts[1]["id"])})
            await db.commit()
        presence = await post(visitor, path + "/presence", {"invisible": True})
        assert presence["ok"]
        assert not (await owner.get(path + "/presence")).json()
        exported = await visitor.get("/privacy/export")
        assert exported.is_success, exported.text
        assert exported.json()["account"]["username"] == f"visitor-{suffix}"
        assert (await visitor.patch("/privacy/profile", json={"username": f"changed-{suffix}"})).is_success
        deleted = await visitor.request("DELETE", "/privacy/account", json={"password": "SmokeTestPassword123!"})
        assert deleted.is_success, deleted.text
        assert (await visitor.get("/auth/me")).status_code == 401
    await engine.dispose()
    print("Integration smoke test passed")


if __name__ == "__main__":
    asyncio.run(main())
