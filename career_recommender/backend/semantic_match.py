"""Semantic re-ranking for live openings, through a free hosted embedding API.

Nothing here is required. Smart matching (job_matching.py) runs on its own and
this module only makes it better: when the token is missing, the API is rate
limited, the model is cold or the call times out, every function returns None
and the caller keeps the smart-matching result. No error ever reaches the page.

The token is read from the environment (Render env var ``HF_TOKEN``); it is
never written into the repo.
"""

from __future__ import annotations

import asyncio
import logging
import math
import os

import httpx

logger = logging.getLogger(__name__)

DEFAULT_MODEL = "sentence-transformers/all-MiniLM-L6-v2"
MODEL = os.getenv("HF_EMBEDDING_MODEL", DEFAULT_MODEL)

ROUTER_URL = f"https://router.huggingface.co/hf-inference/models/{MODEL}/pipeline/feature-extraction"
LEGACY_URL = f"https://api-inference.huggingface.co/models/{MODEL}"

REQUEST_TIMEOUT = 8.0
BATCH_SIZE = 32
SIMILARITY_BUDGET = 3.0
MAX_CACHED_TEXTS = 1200

_vector_cache: dict[str, list[float]] = {}
_background: set[asyncio.Task] = set()


def _token() -> str:
    for name in ("HF_TOKEN", "HUGGINGFACE_API_TOKEN", "HUGGINGFACEHUB_API_TOKEN"):
        value = (os.getenv(name) or "").strip()
        if value:
            return value
    return ""


def enabled() -> bool:
    """Semantic matching is on when a token exists and it was not switched off."""
    if os.getenv("LIVE_JOBS_SEMANTIC", "").strip().lower() in {"0", "off", "false", "no"}:
        return False
    return bool(_token())


def _flatten(payload, expected: int) -> list[list[float]] | None:
    """Turn whatever the API returned into one vector per input."""
    if not isinstance(payload, list) or not payload:
        return None

    if all(isinstance(item, (int, float)) for item in payload):
        return [list(payload)] if expected == 1 else None

    if not all(isinstance(item, list) for item in payload):
        return None

    if all(isinstance(item, (int, float)) for item in payload[0]):
        if len(payload) != expected:
            return None
        return [[float(value) for value in item] for item in payload]

    # Token-level output (3-D): average the tokens into a sentence vector.
    if all(isinstance(item, list) for item in payload[0]):
        if len(payload) != expected:
            return None
        vectors = []
        for tokens in payload:
            rows = [row for row in tokens if isinstance(row, list) and row]
            if not rows:
                return None
            width = len(rows[0])
            vectors.append([sum(row[i] for row in rows) / len(rows) for i in range(width)])
        return vectors

    return None


async def _embed_once(texts: list[str]) -> list[list[float]] | None:
    token = _token()
    if not token or not texts:
        return None

    payload = {
        "inputs": texts[0] if len(texts) == 1 else texts,
        "options": {"wait_for_model": True},
    }
    headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}

    for url in (ROUTER_URL, LEGACY_URL):
        try:
            async with httpx.AsyncClient(timeout=REQUEST_TIMEOUT) as client:
                response = await client.post(url, json=payload, headers=headers)
        except Exception as error:  # network, DNS, timeout
            logger.info("embedding request to %s failed: %s", url, error)
            continue
        if response.status_code != 200:
            logger.info("embedding endpoint %s answered %s", url, response.status_code)
            continue
        try:
            vectors = _flatten(response.json(), len(texts))
        except ValueError:
            continue
        if vectors:
            return vectors
    return None


async def _embed(texts: list[str]) -> list[list[float]] | None:
    """Embed text, reusing anything already in the in-process cache."""
    missing = [text for text in texts if text not in _vector_cache]
    if missing:
        if len(_vector_cache) + len(missing) > MAX_CACHED_TEXTS:
            _vector_cache.clear()
        batches = [missing[i:i + BATCH_SIZE] for i in range(0, len(missing), BATCH_SIZE)]
        results = await asyncio.gather(*(_embed_once(batch) for batch in batches))
        for batch, vectors in zip(batches, results):
            if not vectors:
                return None
            for text, vector in zip(batch, vectors):
                _vector_cache[text] = vector
    return [_vector_cache[text] for text in texts]


def _cosine(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    norm_a = math.sqrt(sum(x * x for x in a))
    norm_b = math.sqrt(sum(y * y for y in b))
    if not norm_a or not norm_b:
        return 0.0
    return dot / (norm_a * norm_b)


async def _similarities(role: str, titles: list[str]) -> list[float] | None:
    if not titles:
        return None
    vectors = await _embed([role, *titles])
    if not vectors or len(vectors) != len(titles) + 1:
        return None
    role_vector = vectors[0]
    return [_cosine(role_vector, vector) for vector in vectors[1:]]


def _keep(task: asyncio.Task) -> None:
    _background.add(task)
    task.add_done_callback(_background.discard)


async def role_similarities(
    role: str,
    titles: list[str],
    budget: float = SIMILARITY_BUDGET,
) -> list[float] | None:
    """Cosine similarity between the role and each title, or None.

    None means "smart matching only" - it is a normal answer, not an error.
    A slow or cold model falls back immediately and warms the cache in the
    background so the next page load gets the semantic result.
    """
    clean_role = (role or "").strip()
    if not clean_role or not titles or not enabled():
        return None
    try:
        return await asyncio.wait_for(_similarities(clean_role, titles), timeout=budget)
    except Exception as error:
        logger.info("semantic matching skipped: %s", error)
        try:
            _keep(asyncio.create_task(_similarities(clean_role, titles)))
        except RuntimeError:
            pass
        return None
