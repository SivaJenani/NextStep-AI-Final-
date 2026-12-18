#!/usr/bin/env python3
"""Re-check every course and certificate link in the curated catalogue.

Courses and certificates cannot be pulled live - Coursera, NPTEL, freeCodeCamp
and the certifying bodies publish no free listing API - so the honest model is
curated content with a scheduled health check. This script is that check: it
runs from GitHub Actions daily, prints a table, and exits non-zero when a link
is gone so the rot shows up instead of sitting there.

If NEXTSTEP_BACKEND_URL and NEXTSTEP_ADMIN_PASSWORD are set as repository
secrets, it also asks the backend to re-check and record the same result in the
database, which is what drops a dead link from the app.

Run locally:
    python scripts/check_links.py
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import httpx

BACKEND_DIR = Path(__file__).resolve().parents[1]
CATALOG = BACKEND_DIR / "data" / "learning_catalog.json"

DEAD = {404, 410}
BLOCKED = {401, 403, 429}


def catalogue_urls() -> list[tuple[str, str, str]]:
    """(kind, name, url) for every entry, de-duplicated by url."""
    data = json.loads(CATALOG.read_text(encoding="utf-8"))
    seen: set[str] = set()
    rows: list[tuple[str, str, str]] = []
    for section, kind in (("courses", "course"), ("certificates", "certificate")):
        for entry in (data.get(section) or {}).values():
            url = entry.get("url")
            if not url or url in seen:
                continue
            seen.add(url)
            rows.append((kind, entry.get("name", ""), url))
    return rows


def check(client: httpx.Client, url: str) -> int | None:
    try:
        response = client.get(url)
        return response.status_code
    except Exception:
        return None


def main() -> int:
    rows = catalogue_urls()
    if not rows:
        print("No links found - is data/learning_catalog.json in place?")
        return 1

    failures: list[tuple[str, str, int | None]] = []
    with httpx.Client(
        timeout=20.0,
        follow_redirects=True,
        headers={"User-Agent": "Mozilla/5.0 (compatible; NextStepLinkCheck/1.0)"},
    ) as client:
        for kind, name, url in rows:
            code = check(client, url)
            status = "ok" if code and 200 <= code < 400 else "blocked" if code in BLOCKED else "dead" if code in DEAD else "error"
            print(f"{status:8} {str(code):>4}  {kind:12} {name[:48]:48} {url}")
            if status in ("dead", "error"):
                failures.append((kind, name, code))

    print(f"\n{len(rows)} links checked, {len(failures)} need attention.")
    for kind, name, code in failures:
        print(f"  - {kind}: {name} -> {code}")

    backend = os.getenv("NEXTSTEP_BACKEND_URL", "").rstrip("/")
    password = os.getenv("NEXTSTEP_ADMIN_PASSWORD", "")
    if backend and password:
        try:
            response = httpx.post(
                f"{backend}/admin/learning/health-check",
                json={"admin_password": password},
                timeout=180.0,
            )
            print(f"backend health check: {response.status_code} {response.text[:200]}")
        except Exception as error:
            print(f"backend health check failed: {error}")

    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
