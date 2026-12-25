"""Read-only source link check. Run inside the API container with this file mounted."""
import asyncio
import argparse
from collections import Counter
import ipaddress
import socket
from urllib.parse import urljoin, urlsplit

import httpx
from sqlalchemy import text

from app.db import AsyncSessionLocal


def public_url(url: str) -> bool:
    try:
        parsed = urlsplit(url)
        if parsed.scheme not in {"http", "https"} or not parsed.hostname or parsed.username:
            return False
        if parsed.port not in (None, 80, 443):
            return False
        addresses = socket.getaddrinfo(parsed.hostname, parsed.port or 443, type=socket.SOCK_STREAM)
        return bool(addresses) and all(ipaddress.ip_address(a[4][0]).is_global for a in addresses)
    except (ValueError, OSError):
        return False


async def main(kind_filter: str):
    async with AsyncSessionLocal() as db:
        records = (await db.execute(text("""
            SELECT 'issue' AS kind, url FROM issue_sources s JOIN issues i ON i.id = s.issue_id
              WHERE i.visibility = 'public'
            UNION SELECT 'release', url FROM releases
            UNION SELECT 'paper', url FROM papers WHERE origin = 'outside' AND access_level = 'public'
        """))).all()
    semaphore = asyncio.Semaphore(4)
    counts = Counter()
    async with httpx.AsyncClient(timeout=12, follow_redirects=False, trust_env=False,
                                 headers={"User-Agent": "Novus-Link-Check/0.1"}) as client:
        async def check(kind, url):
            if kind_filter != "all" and kind != kind_filter:
                return
            async with semaphore:
                try:
                    for _ in range(6):
                        if not url or not await asyncio.to_thread(public_url, url):
                            counts[kind, "invalid or unresolved"] += 1
                            return
                        response = await client.head(url)
                        if response.is_redirect and response.headers.get("location"):
                            url = urljoin(url, response.headers["location"])
                            continue
                        counts[kind, str(response.status_code)] += 1
                        break
                    else:
                        counts[kind, "redirect limit"] += 1
                except httpx.HTTPError:
                    counts[kind, "network error"] += 1
                await asyncio.sleep(0.2)
        await asyncio.gather(*(check(kind, url) for kind, url in records))
    for (kind, status), count in sorted(counts.items()):
        print(f"{kind}: {status}: {count}")
    print("Redirects and rejected HEAD requests require manual verification.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--kind", choices=["all", "issue", "release", "paper"], default="all")
    asyncio.run(main(parser.parse_args().kind))
