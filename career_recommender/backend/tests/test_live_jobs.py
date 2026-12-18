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

def test_a_role_is_reduced_to_its_distinctive_words():
    _every, anchors = job_matching.role_profile("Senior Site Reliability Engineer")
    assert "reliability" in anchors
    assert "senior" not in anchors and "engineer" not in anchors
    _every, anchors = job_matching.role_profile("Backend Developer")
    assert anchors == ("backend",)


def test_a_role_that_contains_a_broader_roles_name_keeps_its_own_anchor():
    # "Embedded Systems Engineer" must not inherit the Systems Engineer board
    _every, anchors = job_matching.role_profile("Embedded Systems Engineer")
    assert "systems_engineer" not in anchors
    assert "embedded" in anchors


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


# ---------------------------------------------------------------------------
# The wider South India source list: parsers, paging and isolation
# ---------------------------------------------------------------------------

def test_ashby_board_is_read():
    payload = {
        "jobs": [
            {"title": "Senior Mechanical Design Engineer", "location": "Bengaluru", "jobUrl": "https://jobs.ashbyhq.com/x/1"},
            {"title": "Applied Research Engineer", "location": {"name": "Hybrid - Bengaluru"}, "jobUrl": "https://jobs.ashbyhq.com/x/2"},
        ]
    }
    jobs = live_jobs.parse_ashby(payload, "Sarvam AI")
    assert [job["title"] for job in jobs] == ["Senior Mechanical Design Engineer", "Applied Research Engineer"]
    assert jobs[0]["source"] == "Ashby"
    assert jobs[1]["location"] == "Hybrid - Bengaluru"
    assert jobs[0]["company"] == "Sarvam AI"


def test_smartrecruiters_board_is_read_with_a_clean_location_and_apply_link():
    payload = {
        "totalFound": 1,
        "content": [
            {
                "id": "744000012345",
                "name": "Mechanical Design Engineer (Specialist)",
                "location": {"fullLocation": "bengaluru, , India", "city": "bengaluru"},
                "releasedDate": "2026-12-10T09:00:00Z",
            }
        ],
    }
    jobs = live_jobs.parse_smartrecruiters(payload, "Bosch", "BoschGroup")
    assert len(jobs) == 1
    assert jobs[0]["title"] == "Mechanical Design Engineer (Specialist)"
    assert jobs[0]["location"] == "bengaluru, India"
    assert jobs[0]["url"] == "https://jobs.smartrecruiters.com/BoschGroup/744000012345"
    assert jobs[0]["source"] == "SmartRecruiters"


class _FakeResponse:
    def __init__(self, payload):
        self._payload = payload

    def raise_for_status(self):
        return None

    def json(self):
        return self._payload


class _PagingClient:
    """Serves a 150-posting SmartRecruiters board in two pages."""

    def __init__(self):
        self.urls = []

    async def get(self, url):
        self.urls.append(url)
        if "offset=0" in url:
            rows = [
                {"id": str(i), "name": f"Mechanical Design Engineer {i}", "location": {"fullLocation": "chennai, India"}}
                for i in range(100)
            ]
        else:
            rows = [
                {"id": str(i), "name": f"Embedded Software Engineer {i}", "location": {"fullLocation": "coimbatore, India"}}
                for i in range(100, 150)
            ]
        return _FakeResponse({"totalFound": 150, "content": rows})


def test_a_large_board_is_paged_through():
    client = _PagingClient()
    jobs = asyncio.run(live_jobs._fetch_smartrecruiters(client, "BoschGroup", "Bosch"))
    assert len(jobs) == 150
    assert len(client.urls) == 2
    assert "country=in" in client.urls[0]


def test_one_dead_board_does_not_take_the_others_down(monkeypatch):
    boards = [
        {"id": 1, "company": "Good Co", "platform": "lever", "token": "good", "country": None,
         "enabled": True, "consecutive_failures": 0},
        {"id": 2, "company": "Dead Co", "platform": "greenhouse", "token": "dead", "country": None,
         "enabled": True, "consecutive_failures": 0},
    ]

    async def fake_boards():
        return boards

    async def fake_fetch(client, board):
        if board["company"] == "Dead Co":
            raise RuntimeError("board is down")
        return [{"company": "Good Co", "title": "Data Scientist", "location": "Bengaluru",
                 "url": "https://example.com/1", "source": "Lever"}]

    saved = {}
    monkeypatch.setattr(live_jobs, "load_boards", fake_boards)
    monkeypatch.setattr(live_jobs, "_fetch_board", fake_fetch)
    monkeypatch.setattr(live_jobs.catalog_store, "save_board_results", lambda results: saved.update({"rows": results}))

    jobs = asyncio.run(live_jobs._fetch_everything())
    assert [job["company"] for job in jobs] == ["Good Co"]
    assert (2, False, 0) in [row[:3] for row in saved["rows"]]
    assert (1, True, 1) in [row[:3] for row in saved["rows"]]


def test_the_source_list_covers_hardware_and_manufacturing_not_only_software():
    tokens = {(platform, token, country) for _company, platform, token, country in live_jobs.catalog_store.DEFAULT_BOARDS}
    assert ("smartrecruiters", "BoschGroup", "in") in tokens
    assert ("smartrecruiters", "Continental", "in") in tokens
    assert live_jobs.SMARTRECRUITERS_COUNTRY == "in"


def test_live_route_is_not_shadowed_by_the_job_id_route():
    """GET /jobs/live must reach the openings endpoint, not /jobs/{job_id}.

    FastAPI matches routes in declaration order, so a literal path declared
    after the dynamic one is captured by it: /jobs/live went to /jobs/{job_id}
    and came back 422 ("unable to parse string as an integer"), which emptied
    the openings panel on the roadmap page.
    """
    import main

    paths = [getattr(route, "path", "") for route in main.app.routes]
    assert "/jobs/live" in paths and "/jobs/{job_id}" in paths
    assert paths.index("/jobs/live") < paths.index("/jobs/{job_id}")


def test_semantic_model_is_not_loaded_at_construction(monkeypatch):
    """Booting must not depend on huggingface.co.

    The embedding model used to be fetched in SemanticRecommender.__init__, which
    runs at import. When huggingface.co was unreachable the process sat there for
    minutes and the service never came up, so every page hung on its skeleton.
    Construction now touches no network at all; the first semantic call loads it.
    """
    import semantic_recommender

    monkeypatch.setenv("SEMANTIC_MODEL_ALLOW_DOWNLOAD", "false")
    rec = semantic_recommender.SemanticRecommender()
    assert rec.embedder is None
    assert rec._load_attempted is False
