"""Semantic re-ranking for live openings, through a free hosted embedding API.

Nothing here is required. Smart matching (job_matching.py) runs on its own and
this module only makes it better: when there is no key, the provider is rate
limited, the model is cold or the call times out, every function returns None
and the caller keeps the smart-matching result. No error ever reaches the page.

Providers
---------
One adapter per provider, all behind ``EmbeddingProvider``: a key environment
variable and one ``embed()`` call. Adding a provider is one class and one line
in ``PROVIDERS`` - nothing else in this module or in live_jobs.py changes.

The key is read from the environment (a Render env var), never from the repo.
``EMBEDDING_PROVIDER`` picks the provider by name; without it the first
provider whose key is set wins.
"""

from __future__ import annotations

import asyncio
import logging
import math
import os

import httpx

logger = logging.getLogger(__name__)

REQUEST_TIMEOUT = 8.0
BATCH_SIZE = 32
SIMILARITY_BUDGET = 3.0
MAX_CACHED_TEXTS = 1200

_vector_cache: dict[str, list[float]] = {}
_background: set[asyncio.Task] = set()


class EmbeddingProvider:
    """One hosted embedding API.

    A provider only has to say which environment variables carry its key and
    how to turn a batch of strings into a batch of vectors. It returns None -
    never raises - when it cannot answer.
    """

    name = "provider"
    key_env: tuple[str, ...] = ()
    batch_size = BATCH_SIZE

    def token(self) -> str:
        for name in self.key_env:
            value = (os.getenv(name) or "").strip()
            if value:
                return value
        return ""

    def available(self) -> bool:
        return bool(self.token())

    async def embed(self, texts: list[str]) -> list[list[float]] | None:  # pragma: no cover
        raise NotImplementedError


class HuggingFaceProvider(EmbeddingProvider):
    """Hugging Face Inference Providers.

    Free accounts now answer 402 ("purchase pre-paid credits"), so this path is
    only live on an account that has credits or PRO. Kept because it is the
    shape the feature was specified with, and it costs nothing when it is off.
    """

    name = "hf"
    key_env = ("HF_TOKEN", "HUGGINGFACE_API_TOKEN", "HUGGINGFACEHUB_API_TOKEN")
    model = os.getenv("HF_EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2")

    def urls(self) -> list[str]:
        return [
            f"https://router.huggingface.co/hf-inference/models/{self.model}/pipeline/feature-extraction",
        ]

    async def embed(self, texts: list[str]) -> list[list[float]] | None:
        payload = {
            "inputs": texts[0] if len(texts) == 1 else texts,
            "options": {"wait_for_model": True},
        }
        headers = {"Authorization": f"Bearer {self.token()}", "Content-Type": "application/json"}
        return await _post_for_vectors(self.urls(), headers, payload, len(texts))


PROVIDERS: dict[str, EmbeddingProvider] = {
    HuggingFaceProvider.name: HuggingFaceProvider(),
}


def active_provider() -> EmbeddingProvider | None:
    """The provider to use, or None when semantic matching is off."""
    if os.getenv("LIVE_JOBS_SEMANTIC", "").strip().lower() in {"0", "off", "false", "no"}:
        return None
    wanted = (os.getenv("EMBEDDING_PROVIDER") or "").strip().lower()
    if wanted:
        provider = PROVIDERS.get(wanted)
        return provider if provider and provider.available() else None
    for provider in PROVIDERS.values():
        if provider.available():
            return provider
    return None


def enabled() -> bool:
    return active_provider() is not None


def _flatten(payload, expected: int) -> list[list[float]] | None:
    """Turn whatever an API returned into one vector per input."""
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


async def _post_for_vectors(
    urls: list[str],
    headers: dict[str, str],
    payload: dict,
    expected: int,
) -> list[list[float]] | None:
    for url in urls:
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
            vectors = _flatten(response.json(), expected)
        except ValueError:
            continue
        if vectors:
            return vectors
    return None


async def _embed_once(texts: list[str]) -> list[list[float]] | None:
    provider = active_provider()
    if not provider or not texts:
        return None
    return await provider.embed(texts)


async def _embed(texts: list[str]) -> list[list[float]] | None:
    """Embed text, reusing anything already in the in-process cache."""
    provider = active_provider()
    if not provider:
        return None

    missing = [text for text in texts if text not in _vector_cache]
    if missing:
        if len(_vector_cache) + len(missing) > MAX_CACHED_TEXTS:
            _vector_cache.clear()
        size = max(1, provider.batch_size)
        batches = [missing[i:i + size] for i in range(0, len(missing), size)]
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
