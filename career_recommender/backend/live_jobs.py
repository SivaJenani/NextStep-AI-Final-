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

import job_matching
import semantic_match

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
    """Smart matching only: synonyms, typo tolerance and a relevance floor."""
    return job_matching.rank_jobs(role, jobs, limit=limit)


_index_cache: dict[str, object] = {"key": None, "index": None}


def _index_for(fetched_at: datetime, jobs: list[dict]) -> job_matching.Index:
    key = fetched_at.isoformat()
    if _index_cache["key"] != key or _index_cache["index"] is None:
        _index_cache["key"] = key
        _index_cache["index"] = job_matching.Index(jobs)
    return _index_cache["index"]  # type: ignore[return-value]


async def openings_for_role(role: str, limit: int = 12) -> dict:
    jobs, fetched_at = await all_openings()
    index = _index_for(fetched_at, jobs)
    titles = [job.get("title") or "" for job in jobs]

    # Optional second opinion from a free embedding API. None means it is not
    # configured or not answering; the panel then shows smart matching alone.
    similarities = await semantic_match.role_similarities(role, titles)

    matched = job_matching.rank(
        role,
        jobs,
        index=index,
        similarities=similarities,
        limit=limit,
    )
    return {
        "role": (role or "").strip(),
        "as_of": fetched_at.isoformat(),
        "scanned": len(jobs),
        "companies": sorted({job["company"] for job in jobs}),
        "engine": "smart+semantic" if similarities else "smart",
        "jobs": matched,
    }
