"""The data behind the sources: job boards, the learning catalogue, and the
admin edit path that changes them without a code change."""

import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))

import career_content
import career_links
import catalog_store
import models

ADMIN = "test-admin-password"


@pytest.fixture()
def session():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, future=True)
    models.Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, autoflush=False, future=True)
    db = factory()
    try:
        yield db
    finally:
        db.close()


@pytest.fixture()
def client():
    import main

    with TestClient(main.app) as test_client:
        yield test_client


# ---------------------------------------------------------------------------
# Job boards: seeded, flagged, skipped, picked up again
# ---------------------------------------------------------------------------

def test_the_default_boards_are_seeded_once(session):
    added = catalog_store.seed_job_boards(session)
    assert added == len(catalog_store.DEFAULT_BOARDS)
    assert catalog_store.seed_job_boards(session) == 0
    companies = {board["company"] for board in catalog_store.list_boards(session)}
    assert {"Bosch", "Freshworks", "Groww", "Meesho"} <= companies


def test_a_board_that_stops_answering_is_flagged_and_then_skipped(session):
    catalog_store.seed_job_boards(session)
    board = catalog_store.list_boards(session)[0]
    assert catalog_store.should_skip(board) is False

    for _ in range(catalog_store.SKIP_AFTER_FAILURES):
        catalog_store.record_board_result(session, board["id"], False, 0, "timed out")

    board = catalog_store.list_boards(session)[0]
    assert board["last_status"] == "error"
    assert board["consecutive_failures"] == 3
    assert catalog_store.should_skip(board) is True


def test_a_board_that_answers_again_is_picked_up(session):
    catalog_store.seed_job_boards(session)
    board = catalog_store.list_boards(session)[0]
    for _ in range(catalog_store.SKIP_AFTER_FAILURES):
        catalog_store.record_board_result(session, board["id"], False, 0, "down")
    catalog_store.record_board_result(session, board["id"], True, 42, None)

    board = catalog_store.list_boards(session)[0]
    assert board["last_status"] == "ok"
    assert board["last_count"] == 42
    assert board["consecutive_failures"] == 0
    assert catalog_store.should_skip(board) is False


def test_boards_can_be_added_and_removed_without_a_code_change(session):
    catalog_store.seed_job_boards(session)
    board = catalog_store.add_board(session, "Acme Robotics", "lever", "acme")
    assert any(b["company"] == "Acme Robotics" for b in catalog_store.list_boards(session))
    assert catalog_store.remove_board(session, board["id"]) is True
    assert not any(b["company"] == "Acme Robotics" for b in catalog_store.list_boards(session))


# ---------------------------------------------------------------------------
# Learning catalogue
# ---------------------------------------------------------------------------

def test_the_curated_catalogue_seeds_the_table(session):
    rows = career_content.seed_rows()
    assert rows
    assert catalog_store.seed_learning(session, rows) == len(rows)
    assert catalog_store.seed_learning(session, rows) == 0
    backend = catalog_store.learning_for_family(session, "backend")
    assert backend and all(item["kind"] in ("course", "certificate") for item in backend)


def test_the_admin_can_add_edit_and_retire_an_item(session):
    catalog_store.seed_learning(session, career_content.seed_rows())

    created = catalog_store.create_learning(
        session,
        family="civil",
        kind="course",
        name="NPTEL Construction Management",
        provider="NPTEL",
        url="https://nptel.ac.in/courses/105",
    )
    assert created["enabled"] is True

    updated = catalog_store.update_learning(session, created["id"], name="NPTEL Construction Planning")
    assert updated["name"] == "NPTEL Construction Planning"

    retired = catalog_store.update_learning(session, created["id"], enabled=False)
    assert retired["enabled"] is False
    urls = [item["url"] for item in catalog_store.learning_for_family(session, "civil")]
    assert "https://nptel.ac.in/courses/105" not in urls

    assert catalog_store.delete_learning(session, created["id"]) is True
    assert catalog_store.delete_learning(session, created["id"]) is False


def test_a_dead_link_is_dropped_and_a_blocked_one_is_kept(session):
    catalog_store.seed_learning(session, career_content.seed_rows())
    items = catalog_store.learning_for_family(session, "backend")
    dead, blocked = items[0], items[1]

    catalog_store.record_link_status(session, dead["id"], catalog_store.classify_status(404))
    catalog_store.record_link_status(session, blocked["id"], catalog_store.classify_status(403))

    remaining = {item["id"] for item in catalog_store.learning_for_family(session, "backend")}
    assert dead["id"] not in remaining      # gone from the panel
    assert blocked["id"] in remaining       # a bot wall is not a missing page

    stored = {item["id"]: item for item in catalog_store.list_learning(session, "backend")}
    assert stored[dead["id"]]["enabled"] is False
    assert stored[blocked["id"]]["last_status"] == "blocked"


def test_status_classification():
    assert catalog_store.classify_status(200) == "ok"
    assert catalog_store.classify_status(301) == "ok"
    assert catalog_store.classify_status(404) == "dead"
    assert catalog_store.classify_status(410) == "dead"
    assert catalog_store.classify_status(403) == "blocked"
    assert catalog_store.classify_status(429) == "blocked"
    assert catalog_store.classify_status(500) == "error"
    assert catalog_store.classify_status(None) == "error"


def test_learning_content_comes_from_the_table_when_it_exists(session):
    catalog_store.seed_learning(session, career_content.seed_rows())
    items = catalog_store.learning_for_family(session, "civil")
    content = career_content.get_role_learning("Quantity Surveyor", "Civil", items=items)
    assert content["family"] == "civil"
    assert content["courses"]
    assert content["courses"][0]["url"].startswith("http")


# ---------------------------------------------------------------------------
# Careers page links (never a count)
# ---------------------------------------------------------------------------

def test_a_careers_link_prefills_the_role_where_the_site_supports_it():
    link = career_links.link_for("Wipro", "Mechanical Design Engineer")
    assert link == "https://careers.wipro.com/search/?q=Mechanical+Design+Engineer"


def test_a_careers_link_without_query_support_still_points_at_the_page():
    assert career_links.link_for("Zoho", "Backend Developer") == "https://careers.zohocorp.com/jobs/Careers"


def test_careers_links_are_picked_by_department():
    civil = career_links.links_for_role("Site Engineer")
    companies = {link["company"] for link in civil}
    assert "L&T Construction" in companies
    assert "Wipro" not in companies

    software = career_links.links_for_role("Backend Developer", limit=20)
    assert {"Wipro", "Zoho", "IBM India"} <= {link["company"] for link in software}
    assert "L&T Construction" not in {link["company"] for link in software}
    # the panel only shows a handful
    assert len(career_links.links_for_role("Backend Developer")) == 8


def test_careers_links_are_labelled_and_never_carry_a_count():
    for link in career_links.links_for_role("Embedded Systems Engineer"):
        assert link["label"] == "official careers page"
        assert "count" not in link
        assert link["url"].startswith("https://")


def test_a_company_we_already_read_live_is_not_offered_as_a_link():
    links = career_links.links_for_role("Mechanical Design Engineer", exclude=("Ola Electric", "Royal Enfield"))
    assert {link["company"] for link in links}.isdisjoint({"Ola Electric", "Royal Enfield"})


# ---------------------------------------------------------------------------
# The admin endpoints, behind the existing admin password
# ---------------------------------------------------------------------------

def test_admin_endpoints_refuse_a_wrong_password(client):
    assert client.post("/admin/learning/list", json={"admin_password": "nope"}).status_code == 401
    assert client.post("/admin/boards/list", json={"admin_password": "nope"}).status_code == 401


def test_admin_can_list_edit_and_retire_learning_items(client):
    listing = client.post("/admin/learning/list", json={"admin_password": ADMIN})
    assert listing.status_code == 200
    items = listing.json()["items"]
    assert items

    created = client.post(
        "/admin/learning",
        json={
            "admin_password": ADMIN,
            "family": "civil",
            "kind": "certificate",
            "name": "NICMAR Certificate in Construction Management",
            "provider": "NICMAR",
            "url": "https://www.nicmar.ac.in/",
        },
    )
    assert created.status_code == 200
    item_id = created.json()["id"]

    edited = client.patch(
        f"/admin/learning/{item_id}",
        json={"admin_password": ADMIN, "name": "NICMAR Construction Management"},
    )
    assert edited.status_code == 200
    assert edited.json()["name"] == "NICMAR Construction Management"

    deleted = client.delete(f"/admin/learning/{item_id}", params={"admin_password": ADMIN})
    assert deleted.status_code == 200
    assert deleted.json()["deleted"] is True


def test_admin_sees_the_board_table_with_its_last_check(client):
    boards = client.post("/admin/boards/list", json={"admin_password": ADMIN}).json()["boards"]
    assert {board["company"] for board in boards} >= {"Bosch", "Freshworks", "Groww"}
    assert all("last_status" in board for board in boards)
