"""Live job matching tests. No network: the matching rules are pure functions."""

import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))

import live_jobs

JOBS = [
    {"company": "Zeta", "title": "Lead Site Reliability Engineer", "location": "Hyderabad", "url": "https://example.com/1", "source": "Lever"},
    {"company": "Meesho", "title": "Data Scientist III", "location": "Bangalore", "url": "https://example.com/2", "source": "Lever"},
    {"company": "Meesho", "title": "Engineering Manager -Backend", "location": "Bangalore", "url": "https://example.com/3", "source": "Lever"},
    {"company": "CRED", "title": "product design", "location": "Bengaluru", "url": "https://example.com/4", "source": "Greenhouse"},
    {"company": "Glance", "title": "Senior Visual Designer", "location": "Bangalore", "url": "https://example.com/5", "source": "Greenhouse"},
]


def test_role_tokens_drop_level_words_but_keep_the_role_nouns():
    assert live_jobs.role_tokens("Senior Site Reliability Engineer") == ["site", "reliability"]
    assert live_jobs.role_tokens("Backend Developer") == ["backend"]


def test_matching_finds_the_real_role_and_ignores_generic_words():
    matched = live_jobs.match_jobs("Site Reliability Engineer", JOBS)
    assert [job["title"] for job in matched] == ["Lead Site Reliability Engineer"]

    assert live_jobs.match_jobs("Data Scientist", JOBS)[0]["title"] == "Data Scientist III"
    assert [job["title"] for job in live_jobs.match_jobs("Backend Developer", JOBS)] == ["Engineering Manager -Backend"]


def test_a_generic_word_alone_does_not_match():
    # "product design" and "Visual Designer" are not VLSI or hardware jobs
    assert live_jobs.match_jobs("VLSI Design Engineer", JOBS) == []
    assert live_jobs.match_jobs("Hardware Design Engineer", JOBS) == []


def test_unrelated_roles_return_nothing_rather_than_noise():
    for role in ["Quantity Surveyor", "HVAC Engineer", "VLSI Design Engineer", "Prompt Engineer"]:
        assert live_jobs.match_jobs(role, JOBS) == []


def test_every_match_carries_an_apply_url_and_a_company():
    for job in live_jobs.match_jobs("Data Scientist", JOBS):
        assert job["url"].startswith("https://")
        assert job["company"]
        assert job["matched_on"]
