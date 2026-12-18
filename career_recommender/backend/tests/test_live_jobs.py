"""Live job matching tests. No network: the matching rules are pure functions,
and the semantic layer is stubbed where it is exercised."""

import asyncio
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))

import pytest

import job_matching
import live_jobs
import semantic_match

JOBS = [
    {"company": "Zeta", "title": "Lead Site Reliability Engineer", "location": "Hyderabad", "url": "https://example.com/1", "source": "Lever"},
    {"company": "Meesho", "title": "Data Scientist III", "location": "Bangalore", "url": "https://example.com/2", "source": "Lever"},
    {"company": "Meesho", "title": "Engineering Manager -Backend", "location": "Bangalore", "url": "https://example.com/3", "source": "Lever"},
    {"company": "CRED", "title": "product design", "location": "Bengaluru", "url": "https://example.com/4", "source": "Greenhouse"},
    {"company": "Glance", "title": "Senior Visual Designer", "location": "Bangalore", "url": "https://example.com/5", "source": "Greenhouse"},
]


def titles(role, jobs=None):
    return [job["title"] for job in live_jobs.match_jobs(role, jobs or JOBS)]


# ---------------------------------------------------------------------------
# Smart matching
# ---------------------------------------------------------------------------

def test_role_tokens_drop_level_words_but_keep_the_role_nouns():
    assert live_jobs.role_tokens("Senior Site Reliability Engineer") == ["reliability"]
    assert live_jobs.role_tokens("Backend Developer") == ["backend"]


def test_matching_finds_the_real_role_and_ignores_generic_words():
    assert titles("Site Reliability Engineer") == ["Lead Site Reliability Engineer"]
    assert titles("Data Scientist") == ["Data Scientist III"]
    assert titles("Backend Developer") == ["Engineering Manager -Backend"]


def test_a_generic_word_alone_does_not_match():
    # "product design" and "Visual Designer" are not VLSI or hardware jobs
    assert live_jobs.match_jobs("VLSI Design Engineer", JOBS) == []
    assert live_jobs.match_jobs("Hardware Design Engineer", JOBS) == []
    # ...and "Site Engineer" is a civil job, not an SRE job
    assert live_jobs.match_jobs("Site Engineer", JOBS) == []


def test_unrelated_roles_return_nothing_rather_than_noise():
    for role in ["Quantity Surveyor", "HVAC Engineer", "VLSI Design Engineer", "Prompt Engineer"]:
        assert live_jobs.match_jobs(role, JOBS) == []


def test_every_match_carries_an_apply_url_and_a_company():
    for job in live_jobs.match_jobs("Data Scientist", JOBS):
        assert job["url"].startswith("https://")
        assert job["company"]
        assert job["matched_on"]


# ---------------------------------------------------------------------------
# Synonyms and abbreviations
# ---------------------------------------------------------------------------

def test_abbreviations_find_the_same_role_as_the_full_name():
    jobs = [
        {"company": "Zeta", "title": "SRE II", "url": "https://example.com/sre", "source": "Lever"},
        {"company": "Meesho", "title": "SDET II", "url": "https://example.com/sdet", "source": "Lever"},
        {"company": "InMobi", "title": "ML Engineer - Ad Sciences", "url": "https://example.com/ml", "source": "Greenhouse"},
        {"company": "Fi", "title": "Physical Design Engineer", "url": "https://example.com/pd", "source": "Lever"},
        {"company": "Groww", "title": "HVAC Design Engineer", "url": "https://example.com/hvac", "source": "Greenhouse"},
    ]

    assert titles("Site Reliability Engineer", jobs) == ["SRE II"]
    assert titles("QA/Test Engineer", jobs) == ["SDET II"]
    assert titles("Machine Learning Engineer", jobs) == ["ML Engineer - Ad Sciences"]
    assert titles("VLSI Design Engineer", jobs) == ["Physical Design Engineer"]
    assert titles("HVAC Engineer", jobs) == ["HVAC Design Engineer"]


def test_the_synonym_dictionary_works_in_both_directions():
    # The person types the short form, the posting uses the long one.
    jobs = [{"company": "Zeta", "title": "Site Reliability Engineer III", "url": "https://example.com/1", "source": "Lever"}]
    assert titles("SRE", jobs) == ["Site Reliability Engineer III"]

    jobs = [{"company": "Zeta", "title": "SRE III", "url": "https://example.com/1", "source": "Lever"}]
    assert titles("Site Reliability Engineer", jobs) == ["SRE III"]


def test_other_abbreviations_people_actually_type():
    cases = {
        "VLSI": "ASIC Design Engineer",
        "ML": "Machine Learning Engineer",
        "QA": "Quality Assurance Engineer",
        "SDE": "Software Development Engineer II",
        "QS": "Quantity Surveyor",
        "EV": "Battery Management Engineer",
        "DSP": "Signal Processing Engineer",
        "RF": "Antenna Design Engineer",
        "HR": "People Operations Partner",
        "SEO": "Search Engine Optimization Specialist",
    }
    for role, posting in cases.items():
        jobs = [{"company": "Acme", "title": posting, "url": "https://example.com/x", "source": "Lever"}]
        assert titles(role, jobs) == [posting], f"{role} did not match {posting}"


# ---------------------------------------------------------------------------
# Typos
# ---------------------------------------------------------------------------

def test_a_typo_in_the_posting_still_matches():
    jobs = [{"company": "Zeta", "title": "Site Reliabilty Engineer", "url": "https://example.com/1", "source": "Lever"}]
    assert titles("Site Reliability Engineer", jobs) == ["Site Reliabilty Engineer"]


def test_a_typo_in_the_role_the_person_typed_still_matches():
    jobs = [{"company": "Zeta", "title": "Site Reliability Engineer II", "url": "https://example.com/1", "source": "Lever"}]
    assert titles("Site Reliabilty Engineer", jobs) == ["Site Reliability Engineer II"]


def test_typo_tolerance_does_not_turn_one_job_into_another():
    # "audio" is one letter away from "audit"; an audio engineer is not an accountant
    jobs = [{"company": "Pocket FM", "title": "Audio Engineer", "url": "https://example.com/1", "source": "Lever"}]
    assert live_jobs.match_jobs("Accountant", jobs) == []


# ---------------------------------------------------------------------------
# Ranking and de-duplication
# ---------------------------------------------------------------------------

def test_the_closest_title_ranks_first():
    jobs = [
        {"company": "A", "title": "Manager - Employer Branding & Communications", "url": "https://example.com/a", "source": "Lever"},
        {"company": "B", "title": "Site Reliability Engineer II", "url": "https://example.com/b", "source": "Lever"},
        {"company": "C", "title": "Senior Site Reliability Engineer", "url": "https://example.com/c", "source": "Lever"},
    ]
    matched = live_jobs.match_jobs("Site Reliability Engineer", jobs)
    assert [job["title"] for job in matched] == [
        "Site Reliability Engineer II",
        "Senior Site Reliability Engineer",
    ]
    assert matched[0]["score"] >= matched[1]["score"]


def test_duplicate_postings_are_only_shown_once():
    jobs = [
        {"company": "Zeta", "title": "Site Reliability Engineer II", "url": "https://example.com/1", "source": "Lever"},
        {"company": "Zeta", "title": "Site Reliability Engineer- II", "url": "https://example.com/2", "source": "Lever"},
    ]
    assert len(live_jobs.match_jobs("Site Reliability Engineer", jobs)) == 1


def test_matched_on_names_the_words_from_the_posting():
    job = live_jobs.match_jobs("Site Reliability Engineer", JOBS)[0]
    assert job["matched_on"] == ["site reliability"]


# ---------------------------------------------------------------------------
# Semantic layer: it is a bonus, never a dependency
# ---------------------------------------------------------------------------

SNAPSHOT = [
    {"company": "Zeta", "title": "Site Reliability Engineer II", "url": "https://example.com/1", "source": "Lever"},
    {"company": "Meesho", "title": "Uptime Guardian", "url": "https://example.com/2", "source": "Lever"},
    {"company": "Glance", "title": "Senior Visual Designer", "url": "https://example.com/3", "source": "Greenhouse"},
]


def _openings(monkeypatch, role="Site Reliability Engineer"):
    async def fake_openings(force=False):
        from datetime import datetime, timezone

        return SNAPSHOT, datetime(2026, 12, 18, 5, 0, tzinfo=timezone.utc)

    monkeypatch.setattr(live_jobs, "all_openings", fake_openings)
    return asyncio.run(live_jobs.openings_for_role(role, limit=8))


def test_without_a_token_the_panel_is_smart_matching_only(monkeypatch):
    monkeypatch.delenv("HF_TOKEN", raising=False)
    monkeypatch.delenv("HUGGINGFACE_API_TOKEN", raising=False)
    monkeypatch.delenv("HUGGINGFACEHUB_API_TOKEN", raising=False)
    result = _openings(monkeypatch)
    assert result["engine"] == "smart"
    assert [job["title"] for job in result["jobs"]] == ["Site Reliability Engineer II"]


def test_a_failing_embedding_call_falls_back_instead_of_erroring(monkeypatch):
    monkeypatch.setenv("HF_TOKEN", "hf_test_token")
    semantic_match._vector_cache.clear()

    async def boom(texts):
        raise RuntimeError("inference api is down")

    monkeypatch.setattr(semantic_match, "_embed_once", boom)
    result = _openings(monkeypatch)
    assert result["engine"] == "smart"
    assert [job["title"] for job in result["jobs"]] == ["Site Reliability Engineer II"]


def test_an_empty_embedding_response_falls_back_too(monkeypatch):
    monkeypatch.setenv("HF_TOKEN", "hf_test_token")
    semantic_match._vector_cache.clear()

    async def nothing(texts):
        return None

    monkeypatch.setattr(semantic_match, "_embed_once", nothing)
    result = _openings(monkeypatch)
    assert result["engine"] == "smart"
    assert result["jobs"]


def test_semantic_similarity_reranks_and_can_rescue_a_title(monkeypatch):
    monkeypatch.setenv("HF_TOKEN", "hf_test_token")
    semantic_match._vector_cache.clear()

    async def fake_embed(texts):
        # the role and the "Uptime Guardian" posting point the same way;
        # everything else points away from the role.
        return [
            [1.0, 0.0] if ("reliability" in text.lower() or "uptime" in text.lower()) else [0.0, 1.0]
            for text in texts
        ]

    monkeypatch.setattr(semantic_match, "_embed_once", fake_embed)
    result = _openings(monkeypatch)
    assert result["engine"] == "smart+semantic"
    picked = [job["title"] for job in result["jobs"]]
    assert picked[0] == "Site Reliability Engineer II"
    # "Uptime Guardian" shares no word with the role, so smart matching cannot
    # place it; the semantic layer recognises the paraphrase and rescues it.
    assert "Uptime Guardian" in picked
    assert "Senior Visual Designer" not in picked


def test_semantic_switched_off_by_env(monkeypatch):
    monkeypatch.setenv("HF_TOKEN", "hf_test_token")
    monkeypatch.setenv("LIVE_JOBS_SEMANTIC", "off")
    assert semantic_match.enabled() is False
    result = _openings(monkeypatch)
    assert result["engine"] == "smart"
    monkeypatch.delenv("LIVE_JOBS_SEMANTIC")


def test_similarity_shape_handles_the_api_answers():
    assert semantic_match._flatten([[0.1, 0.2]], 1) == [[0.1, 0.2]]
    assert semantic_match._flatten([0.1, 0.2], 1) == [[0.1, 0.2]]
    pooled = semantic_match._flatten([[[0.2, 0.4], [0.0, 0.2]]], 1)
    assert pooled is not None and pooled[0] == pytest.approx([0.1, 0.3])
    assert semantic_match._flatten({"error": "loading"}, 1) is None


def test_a_new_provider_is_one_class_behind_the_same_interface(monkeypatch):
    class FakeProvider(semantic_match.EmbeddingProvider):
        name = "fake"
        key_env = ("FAKE_EMBED_KEY",)

        async def embed(self, texts):
            return [[1.0, 0.0] for _ in texts]

    monkeypatch.setitem(semantic_match.PROVIDERS, "fake", FakeProvider())
    monkeypatch.setenv("FAKE_EMBED_KEY", "not-a-real-key")
    monkeypatch.setenv("EMBEDDING_PROVIDER", "fake")
    monkeypatch.delenv("HF_TOKEN", raising=False)
    semantic_match._vector_cache.clear()

    assert semantic_match.active_provider().name == "fake"
    result = _openings(monkeypatch)
    assert result["engine"] == "smart+semantic"

    monkeypatch.setenv("EMBEDDING_PROVIDER", "not-a-provider")
    assert semantic_match.active_provider() is None
    monkeypatch.delenv("EMBEDDING_PROVIDER")
