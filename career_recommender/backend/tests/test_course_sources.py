"""The course feeds: what each adapter produces, and that nothing is listed twice."""

import sys
from pathlib import Path

import pytest

BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))

import catalog_store
import career_content
import course_sources

ADMIN = "test-admin-password"


MICROSOFT_PAYLOAD = {
    "learningPaths": [
        {
            "title": "Build a RAG solution with Azure AI Search",
            "url": "https://learn.microsoft.com/en-us/training/paths/rag-azure-ai-search/",
            "roles": ["ai-engineer"],
            "subjects": ["machine-learning"],
            "products": ["azure-ai-search"],
            "levels": ["intermediate"],
            "popularity": 0.9,
        },
        {
            "title": "Advanced Kubernetes networking",
            "url": "https://learn.microsoft.com/en-us/training/paths/advanced-k8s/",
            "roles": ["administrator"],
            "subjects": ["containers"],
            "products": ["azure-kubernetes-service"],
            "levels": ["advanced"],
            "popularity": 0.8,
        },
    ],
    "modules": [
        {
            "title": "Introduction to Power BI",
            "url": "https://learn.microsoft.com/en-us/training/modules/intro-power-bi/",
            "roles": ["data-analyst"],
            "subjects": ["data-visualization"],
            "products": ["power-bi"],
            "levels": ["beginner"],
            "popularity": 0.4,
        },
        {
            "title": "Secure your Azure resources with Microsoft Defender",
            "url": "https://learn.microsoft.com/en-us/training/modules/secure-defender/",
            "roles": ["security-engineer"],
            "subjects": ["security"],
            "products": ["microsoft-defender"],
            "levels": ["beginner"],
            "popularity": 0.3,
        },
    ],
}

FRU_PAYLOAD = {
    "count": 2,
    "courses": [
        {
            "vendor": "anthropic",
            "title": "Building with the Claude API",
            "topic": "generative-ai",
            "free": True,
            "url": "https://anthropic.skilljar.com/claude-with-the-anthropic-api",
            "cert": "",
        },
        {
            "vendor": "snowflake",
            "title": "SnowPro Core paid bootcamp",
            "topic": "databases",
            "free": False,
            "url": "https://snowflake.example/paid",
            "cert": "SnowPro Core",
        },
    ],
}

FREECODE_PAYLOAD = {
    "superblocks": [
        "responsive-web-design",
        "back-end-development-and-apis",
        "machine-learning-with-python",
        "relational-databases",
        "responsive-web-design-22",
        "a2-english-for-developers",
        "rosetta-code",
        "not-a-real-superblock",
    ]
}


def test_microsoft_rows_are_free_attributed_and_mapped_to_a_family():
    rows = course_sources.normalize_microsoft(MICROSOFT_PAYLOAD)
    urls = {row["url"] for row in rows}
    assert "https://learn.microsoft.com/en-us/training/paths/rag-azure-ai-search/" in urls
    by_url = {row["url"]: row for row in rows}
    rag = by_url["https://learn.microsoft.com/en-us/training/paths/rag-azure-ai-search/"]
    assert rag["family"] == "ai_ml"
    assert rag["provider"] == "Microsoft Learn"
    assert rag["free"] is True
    assert rag["source"] == "Microsoft Learn Catalog API"
    # advanced material is not what a fresher needs
    assert "https://learn.microsoft.com/en-us/training/paths/advanced-k8s/" not in urls


def test_microsoft_rows_are_capped_per_family():
    payload = {"modules": [], "learningPaths": []}
    for index in range(20):
        payload["learningPaths"].append(
            {
                "title": f"Azure fundamentals {index}",
                "url": f"https://learn.microsoft.com/en-us/training/paths/az-{index}/",
                "roles": ["administrator"],
                "subjects": ["cloud"],
                "products": ["azure"],
                "levels": ["beginner"],
                "popularity": index / 100,
            }
        )
    rows = course_sources.normalize_microsoft(payload)
    assert len(rows) == course_sources.PER_FAMILY_CAP
    # the most popular survive
    assert any(row["url"].endswith("az-19/") for row in rows)


def test_fru_keeps_only_free_courses_and_attributes_the_vendor():
    rows = course_sources.normalize_fru(FRU_PAYLOAD)
    assert len(rows) == 1
    row = rows[0]
    assert row["provider"] == "Anthropic"
    assert row["family"] == "ai_ml"
    assert row["free"] is True
    assert row["source"] == "training.fru.dev API"


def test_freecodecamp_superblocks_become_links_and_legacy_ones_are_skipped():
    rows = course_sources.normalize_freecodecamp(FREECODE_PAYLOAD)
    urls = [row["url"] for row in rows]
    assert "https://www.freecodecamp.org/learn/responsive-web-design/" in urls
    assert "https://www.freecodecamp.org/learn/back-end-development-and-apis/" in urls
    assert all("-22" not in url for url in urls)
    assert not any("english" in url for url in urls)
    assert not any("rosetta" in url for url in urls)
    assert {row["provider"] for row in rows} == {"freeCodeCamp"}


def test_dedupe_drops_what_we_already_have_and_repeats_in_the_batch():
    rows = [
        {"url": "https://example.com/a/", "name": "A"},
        {"url": "https://example.com/A", "name": "A again"},
        {"url": "https://example.com/b", "name": "B"},
    ]
    kept = course_sources.dedupe(rows, {"https://example.com/b/"})
    assert [row["name"] for row in kept] == ["A"]


def test_the_import_adds_once_and_never_twice(session):
    catalog_store.seed_learning(session, career_content.seed_rows())
    rows = course_sources.normalize_freecodecamp(FREECODE_PAYLOAD)
    first = catalog_store.import_courses(session, rows)
    # two of these are already curated with the same url, so only the new ones land
    assert first["added"] == 2
    assert first["skipped"] == 2
    second = catalog_store.import_courses(session, rows)
    assert second["added"] == 0
    assert second["skipped"] == len(rows)


def test_imported_courses_show_up_for_their_family(session):
    catalog_store.seed_learning(session, career_content.seed_rows())
    catalog_store.import_courses(session, course_sources.normalize_microsoft(MICROSOFT_PAYLOAD))
    items = catalog_store.learning_for_family(session, "ai_ml")
    assert any("RAG" in item["name"] for item in items)
    content = career_content.get_role_learning("Data Scientist", "IT & Software", items=items)
    assert any(course.get("source") == "Microsoft Learn Catalog API" for course in content["courses"])


def test_a_failing_source_never_empties_the_panel(session):
    catalog_store.seed_learning(session, career_content.seed_rows())
    before = len(catalog_store.learning_for_family(session, "backend"))
    # a source that returns nothing adds nothing
    assert catalog_store.import_courses(session, [])["added"] == 0
    after = len(catalog_store.learning_for_family(session, "backend"))
    assert after == before


def test_the_import_endpoint_is_behind_the_admin_password(client):
    assert client.post("/admin/courses/import", json={"admin_password": "nope", "items": []}).status_code == 401
    response = client.post(
        "/admin/courses/import",
        json={
            "admin_password": ADMIN,
            "items": [
                {
                    "family": "civil",
                    "kind": "course",
                    "name": "Microsoft Learn: Construction project management",
                    "provider": "Microsoft Learn",
                    "url": "https://learn.microsoft.com/en-us/training/paths/construction-pm/",
                    "source": "Microsoft Learn Catalog API",
                    "free": True,
                }
            ],
        },
    )
    assert response.status_code == 200
    assert response.json()["added"] == 1
