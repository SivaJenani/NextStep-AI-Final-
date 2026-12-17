"""Live openings from public, keyless job-board APIs.

Greenhouse and Lever both publish an open board API per company, so no key and
no scraping is involved. Results are cached in process for half an hour so a
page refresh does not hit the feeds again.
"""

from __future__ import annotations

import asyncio
import re
import time
from datetime import datetime, timezone

import httpx

GREENHOUSE_ORGS = {
    "groww": "Groww",
    "slice": "Slice",
    "glance": "Glance",
    "inmobi": "InMobi",
    "porter": "Porter",
}

LEVER_ORGS = {
    "meesho": "Meesho",
    "zeta": "Zeta",
    "cred": "CRED",
    "pocketfm": "Pocket FM",
    "fampay": "FamPay",
    "fi": "Fi Money",
}

CACHE_TTL_SECONDS = 30 * 60
REQUEST_TIMEOUT_SECONDS = 8.0

# Only level and glue words are dropped from the role. The role nouns stay, and
# the generic list below is what stops a title matching on "engineer" alone.
_STOP_WORDS = {
    "and", "the", "of", "for", "with", "senior", "junior", "lead", "principal",
    "staff", "associate", "assistant", "trainee", "intern", "internship",
    "sr", "jr", "role", "jobs", "job", "site",
}

# Words that appear in too many titles to prove a match on their own.
_GENERIC_TOKENS = {
    "design", "designer", "product", "system", "systems", "support", "operations",
    "quality", "test", "testing", "sales", "marketing", "finance", "business",
    "software", "cloud", "data", "hardware", "process", "maintenance", "project",
    "content", "growth", "research", "services", "platform", "security",
    "engineer", "engineering", "developer", "manager", "specialist", "consultant",
    "architect", "executive", "officer", "analyst", "scientist", "designer",
    "associate", "assistant",
}

_cache: dict[str, object] = {"fetched_at": 0.0, "jobs": []}
_lock = asyncio.Lock()


def role_tokens(role: str, keep_generic: bool = False) -> list[str]:
    """The words in a role that actually identify the work."""
    words = re.split(r"[^a-z0-9+#]+", (role or "").lower())
    tokens = [word for word in words if word and word not in _STOP_WORDS and len(word) > 1]
    if not keep_generic:
        tokens = [word for word in tokens if word not in _GENERIC_TOKENS]
    return list(dict.fromkeys(tokens))


async def _fetch_greenhouse(client: httpx.AsyncClient, token: str, company: str) -> list[dict]:
    url = f"https://boards-api.greenhouse.io/v1/boards/{token}/jobs?content=false"
    response = await client.get(url)
    response.raise_for_status()
    payload = response.json()
    jobs = []
    for job in payload.get("jobs", []):
        location = (job.get("location") or {}).get("name") or "India"
        jobs.append(
            {
                "company": company,
                "title": (job.get("title") or "").strip(),
                "location": location,
                "url": job.get("absolute_url"),
                "posted": job.get("updated_at") or job.get("first_published"),
                "source": "Greenhouse",
            }
        )
    return jobs


async def _fetch_lever(client: httpx.AsyncClient, token: str, company: str) -> list[dict]:
    url = f"https://api.lever.co/v0/postings/{token}?mode=json"
    response = await client.get(url)
    response.raise_for_status()
    payload = response.json()
    jobs = []
    for job in payload if isinstance(payload, list) else []:
        categories = job.get("categories") or {}
        jobs.append(
            {
                "company": company,
                "title": (job.get("text") or "").strip(),
                "location": categories.get("location") or "India",
                "url": job.get("hostedUrl"),
                "posted": job.get("createdAt"),
                "source": "Lever",
            }
        )
    return jobs


async def _fetch_everything() -> list[dict]:
    jobs: list[dict] = []
    async with httpx.AsyncClient(timeout=REQUEST_TIMEOUT_SECONDS, follow_redirects=True) as client:
        tasks = [
            *[_fetch_greenhouse(client, token, company) for token, company in GREENHOUSE_ORGS.items()],
            *[_fetch_lever(client, token, company) for token, company in LEVER_ORGS.items()],
        ]
        results = await asyncio.gather(*tasks, return_exceptions=True)
    for result in results:
        if isinstance(result, list):
            jobs.extend(result)
    return jobs


async def all_openings(force: bool = False) -> tuple[list[dict], datetime]:
    """Every live opening across the tracked companies, cached for half an hour."""
    now = time.time()
    cached_at = float(_cache["fetched_at"] or 0)
    if not force and _cache["jobs"] and now - cached_at < CACHE_TTL_SECONDS:
        return list(_cache["jobs"]), datetime.fromtimestamp(cached_at, tz=timezone.utc)

    async with _lock:
        now = time.time()
        cached_at = float(_cache["fetched_at"] or 0)
        if not force and _cache["jobs"] and now - cached_at < CACHE_TTL_SECONDS:
            return list(_cache["jobs"]), datetime.fromtimestamp(cached_at, tz=timezone.utc)

        jobs = await _fetch_everything()
        if jobs:
            _cache["jobs"] = jobs
            _cache["fetched_at"] = time.time()
        elif _cache["jobs"]:
            # keep the last good snapshot rather than showing an empty panel
            return list(_cache["jobs"]), datetime.fromtimestamp(float(_cache["fetched_at"] or 0), tz=timezone.utc)
        return list(_cache["jobs"]), datetime.fromtimestamp(float(_cache["fetched_at"] or 0), tz=timezone.utc)


def match_jobs(role: str, jobs: list[dict], limit: int = 12) -> list[dict]:
    tokens = role_tokens(role)
    # Roles built only from broad words (Cloud Security Engineer) need both words.
    fallback = not tokens
    if fallback:
        tokens = role_tokens(role, keep_generic=True)
    if not tokens:
        return []

    scored = []
    for job in jobs:
        title = (job.get("title") or "").lower()
        hits = [token for token in tokens if re.search(rf"\b{re.escape(token)}\b", title)]
        if not hits:
            continue
        # A broad word on its own is not evidence: "product design" is not a VLSI job.
        if fallback and len(hits) < 2:
            continue
        scored.append((len(hits), len(tokens) - len(hits), job))

    scored.sort(key=lambda item: (-item[0], item[1], item[2]["company"]))
    picked = [job for _, _, job in scored[:limit]]
    return [
        {**job, "matched_on": sorted({token for token in tokens if re.search(rf"\b{re.escape(token)}\b", (job.get("title") or "").lower())})}
        for job in picked
    ]


async def openings_for_role(role: str, limit: int = 12) -> dict:
    jobs, fetched_at = await all_openings()
    matched = match_jobs(role, jobs, limit=limit)
    return {
        "role": (role or "").strip(),
        "as_of": fetched_at.isoformat(),
        "scanned": len(jobs),
        "companies": sorted({job["company"] for job in jobs}),
        "jobs": matched,
    }
