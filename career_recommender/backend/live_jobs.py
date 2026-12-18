"""Live openings from public, keyless job-board APIs.

Greenhouse, Lever, Ashby and SmartRecruiters all publish an open board API per
company, so no key and no scraping is involved. Results are cached in process
for half an hour so a page refresh does not hit the feeds again.

The companies here are Indian, and mostly South Indian (Chennai, Coimbatore,
Bengaluru, Hyderabad, Kochi), including hardware, automotive and manufacturing
employers so the electronics, mechanical, civil and electrical roles have real
openings to match against - not just software boards.

Every board below was read live before it was added: 200, JSON, real titles.
A board that needs a key, blocks scripted reads or returns nothing readable was
left out. Sources fail independently - one dead board never empties the panel.
"""

from __future__ import annotations

import asyncio
import re
import time
from datetime import datetime, timezone

import httpx

import career_links
import catalog_store
import job_matching
import semantic_match

# The board list itself lives in the job_boards table (seeded from
# catalog_store.DEFAULT_BOARDS), so a company can be added or paused without a
# code change. These constants only shape how a board is read.
SMARTRECRUITERS_COUNTRY = "in"
SMARTRECRUITERS_PAGE_SIZE = 100
SMARTRECRUITERS_MAX_PAGES = 10

CACHE_TTL_SECONDS = 30 * 60
REQUEST_TIMEOUT_SECONDS = 8.0
SMARTRECRUITERS_PAGE_SIZE = 100
SMARTRECRUITERS_MAX_PAGES = 10

_cache: dict[str, object] = {"fetched_at": 0.0, "jobs": []}
_lock = asyncio.Lock()


def _job(company: str, title: str, location: str, url: str | None, posted, source: str) -> dict:
    return {
        "company": company,
        "title": (title or "").strip(),
        "location": (location or "").strip() or "India",
        "url": url,
        "posted": posted,
        "source": source,
    }


def parse_greenhouse(payload: dict, company: str) -> list[dict]:
    jobs = []
    for job in payload.get("jobs", []) or []:
        jobs.append(
            _job(
                company,
                job.get("title") or "",
                (job.get("location") or {}).get("name") or "India",
                job.get("absolute_url"),
                job.get("updated_at") or job.get("first_published"),
                "Greenhouse",
            )
        )
    return jobs


def parse_lever(payload, company: str) -> list[dict]:
    jobs = []
    for job in payload if isinstance(payload, list) else []:
        categories = job.get("categories") or {}
        jobs.append(
            _job(
                company,
                job.get("text") or "",
                categories.get("location") or "India",
                job.get("hostedUrl"),
                job.get("createdAt"),
                "Lever",
            )
        )
    return jobs


def parse_ashby(payload: dict, company: str) -> list[dict]:
    jobs = []
    for job in payload.get("jobs", []) or []:
        location = job.get("location") or ""
        if isinstance(location, dict):
            location = location.get("name") or ""
        jobs.append(
            _job(
                company,
                job.get("title") or "",
                location or "India",
                job.get("jobUrl") or job.get("applyUrl"),
                job.get("publishedAt"),
                "Ashby",
            )
        )
    return jobs


def _tidy_location(location: str) -> str:
    """"bangalore, , India" -> "bangalore, India"."""
    parts = [part.strip() for part in str(location or "").split(",")]
    cleaned = [part for part in parts if part]
    return ", ".join(cleaned) or "India"


def parse_smartrecruiters(payload: dict, company: str, token: str) -> list[dict]:
    jobs = []
    for job in payload.get("content", []) or []:
        location = job.get("location") or {}
        jobs.append(
            _job(
                company,
                job.get("name") or "",
                _tidy_location(location.get("fullLocation") or location.get("city") or "India"),
                f"https://jobs.smartrecruiters.com/{token}/{job.get('id')}",
                job.get("releasedDate"),
                "SmartRecruiters",
            )
        )
    return jobs


async def _fetch_greenhouse(client: httpx.AsyncClient, token: str, company: str) -> list[dict]:
    url = f"https://boards-api.greenhouse.io/v1/boards/{token}/jobs?content=false"
    response = await client.get(url)
    response.raise_for_status()
    return parse_greenhouse(response.json(), company)


async def _fetch_lever(client: httpx.AsyncClient, token: str, company: str) -> list[dict]:
    url = f"https://api.lever.co/v0/postings/{token}?mode=json"
    response = await client.get(url)
    response.raise_for_status()
    return parse_lever(response.json(), company)


async def _fetch_ashby(client: httpx.AsyncClient, token: str, company: str) -> list[dict]:
    url = f"https://api.ashbyhq.com/posting-api/job-board/{token}"
    response = await client.get(url)
    response.raise_for_status()
    return parse_ashby(response.json(), company)


async def _fetch_smartrecruiters(
    client: httpx.AsyncClient,
    token: str,
    company: str,
    country: str = SMARTRECRUITERS_COUNTRY,
) -> list[dict]:
    """Page through a SmartRecruiters board, filtered to one country."""
    jobs: list[dict] = []
    offset = 0
    for _page in range(SMARTRECRUITERS_MAX_PAGES):
        url = (
            f"https://api.smartrecruiters.com/v1/companies/{token}/postings"
            f"?limit={SMARTRECRUITERS_PAGE_SIZE}&offset={offset}&country={country}"
        )
        response = await client.get(url)
        response.raise_for_status()
        payload = response.json()
        page = parse_smartrecruiters(payload, company, token)
        jobs.extend(page)
        total = int(payload.get("totalFound") or 0)
        offset += SMARTRECRUITERS_PAGE_SIZE
        if not page or offset >= total:
            break
    return jobs


FETCHERS = {
    "greenhouse": lambda client, board: _fetch_greenhouse(client, board["token"], board["company"]),
    "lever": lambda client, board: _fetch_lever(client, board["token"], board["company"]),
    "ashby": lambda client, board: _fetch_ashby(client, board["token"], board["company"]),
    "smartrecruiters": lambda client, board: _fetch_smartrecruiters(
        client, board["token"], board["company"], board.get("country") or SMARTRECRUITERS_COUNTRY
    ),
}


def default_boards() -> list[dict]:
    """The seeded list, used when there is no database to read."""
    return [
        {"id": None, "company": company, "platform": platform, "token": token, "country": country, "enabled": True}
        for company, platform, token, country in catalog_store.DEFAULT_BOARDS
    ]


async def load_boards() -> list[dict]:
    boards = await asyncio.to_thread(catalog_store.load_boards_without_session)
    return boards if boards else default_boards()


async def _fetch_board(client: httpx.AsyncClient, board: dict) -> list[dict]:
    fetcher = FETCHERS.get(board["platform"])
    if not fetcher:
        raise ValueError(f"unknown platform {board['platform']}")
    return await fetcher(client, board)


async def _fetch_everything() -> list[dict]:
    boards = await load_boards()
    active = [board for board in boards if not catalog_store.should_skip(board)]

    jobs: list[dict] = []
    async with httpx.AsyncClient(timeout=REQUEST_TIMEOUT_SECONDS, follow_redirects=True) as client:
        results = await asyncio.gather(
            *(_fetch_board(client, board) for board in active),
            return_exceptions=True,
        )

    statuses: list[tuple[int, bool, int, str | None]] = []
    for board, result in zip(active, results):
        if isinstance(result, list):
            jobs.extend(result)
            if board.get("id"):
                statuses.append((board["id"], True, len(result), None))
        else:
            error = str(result)[:200] if result else "no result"
            if board.get("id"):
                statuses.append((board["id"], False, 0, error))

    await asyncio.to_thread(catalog_store.save_board_results, statuses)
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
    boards = await load_boards()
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
        # Employers we cannot read live: their own careers page, never a count.
        "careers_pages": career_links.links_for_role(
            role,
            exclude=tuple(board["company"] for board in boards),
            limit=6,
        ),
    }
