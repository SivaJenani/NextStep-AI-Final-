"""Data behind the live-openings sources and the learning catalogue.

Two tables, both editable without a code change:

* ``job_boards`` - the companies the refresh reads, with the result of the last
  check. A board that stops answering is flagged and skipped for a while; a
  board that starts answering again is picked up on the next pass.
* ``learning_items`` - the curated free courses and certificates per role
  family, with the last link check recorded so a dead link is dropped.

The defaults below seed both tables on first run. They are only a starting
point: after the seed, the tables are the truth.
"""

from __future__ import annotations

from datetime import datetime, timedelta

import course_sources
import models

# (company, platform, token, country)
DEFAULT_BOARDS: list[tuple[str, str, str, str | None]] = [
    ("Groww", "greenhouse", "groww", None),
    ("Slice", "greenhouse", "slice", None),
    ("Glance", "greenhouse", "glance", None),
    ("InMobi", "greenhouse", "inmobi", None),
    ("Porter", "greenhouse", "porter", None),
    ("Zenoti", "greenhouse", "zenoti", None),
    ("Sigmoid", "greenhouse", "sigmoid", None),
    ("Meesho", "lever", "meesho", None),
    ("Zeta", "lever", "zeta", None),
    ("CRED", "lever", "cred", None),
    ("Pocket FM", "lever", "pocketfm", None),
    ("FamPay", "lever", "fampay", None),
    ("Fi Money", "lever", "fi", None),
    ("Sarvam AI", "ashby", "sarvam", None),
    ("Bosch", "smartrecruiters", "BoschGroup", "in"),
    ("Continental", "smartrecruiters", "Continental", "in"),
    ("Freshworks", "smartrecruiters", "Freshworks", "in"),
    ("Swiggy", "smartrecruiters", "Swiggy", "in"),
]

SKIP_AFTER_FAILURES = 3
RETRY_AFTER = timedelta(hours=6)


# ---------------------------------------------------------------------------
# Job boards
# ---------------------------------------------------------------------------

def seed_job_boards(session) -> int:
    """Insert the default boards once. Returns how many rows were added."""
    if session.query(models.JobBoard).count():
        return 0
    for company, platform, token, country in DEFAULT_BOARDS:
        session.add(
            models.JobBoard(
                company=company,
                platform=platform,
                token=token,
                country=country,
                enabled=True,
            )
        )
    session.commit()
    return len(DEFAULT_BOARDS)


def _board_row(board: models.JobBoard) -> dict:
    return {
        "id": board.id,
        "company": board.company,
        "platform": board.platform,
        "token": board.token,
        "country": board.country,
        "enabled": bool(board.enabled),
        "last_status": board.last_status,
        "last_count": board.last_count or 0,
        "last_error": board.last_error,
        "consecutive_failures": board.consecutive_failures or 0,
        "last_checked_at": board.last_checked_at,
    }


def list_boards(session, enabled_only: bool = False) -> list[dict]:
    query = session.query(models.JobBoard)
    if enabled_only:
        query = query.filter(models.JobBoard.enabled.is_(True))
    return [_board_row(board) for board in query.order_by(models.JobBoard.company).all()]


def should_skip(board: dict, now: datetime | None = None) -> bool:
    """A board that keeps failing is skipped, but only for a while."""
    if board.get("enabled") is False:
        return True
    if (board.get("consecutive_failures") or 0) < SKIP_AFTER_FAILURES:
        return False
    checked = board.get("last_checked_at")
    if not checked:
        return False
    if isinstance(checked, str):
        try:
            checked = datetime.fromisoformat(checked)
        except ValueError:
            return False
    return (now or datetime.utcnow()) - checked < RETRY_AFTER


def record_board_result(session, board_id: int, ok: bool, count: int, error: str | None = None) -> None:
    board = session.query(models.JobBoard).filter(models.JobBoard.id == board_id).first()
    if not board:
        return
    board.last_status = "ok" if ok else "error"
    board.last_count = int(count or 0)
    board.last_error = (error or "")[:250] or None
    board.consecutive_failures = 0 if ok else (board.consecutive_failures or 0) + 1
    board.last_checked_at = datetime.utcnow()
    session.commit()


def set_board_enabled(session, board_id: int, enabled: bool) -> dict | None:
    board = session.query(models.JobBoard).filter(models.JobBoard.id == board_id).first()
    if not board:
        return None
    board.enabled = bool(enabled)
    if enabled:
        board.consecutive_failures = 0
    session.commit()
    return _board_row(board)


def add_board(session, company: str, platform: str, token: str, country: str | None = None) -> dict:
    board = models.JobBoard(company=company.strip(), platform=platform.strip(), token=token.strip(), country=country)
    session.add(board)
    session.commit()
    session.refresh(board)
    return _board_row(board)


def remove_board(session, board_id: int) -> bool:
    board = session.query(models.JobBoard).filter(models.JobBoard.id == board_id).first()
    if not board:
        return False
    session.delete(board)
    session.commit()
    return True


# ---------------------------------------------------------------------------
# Learning items
# ---------------------------------------------------------------------------

def seed_learning(session, rows: list[dict]) -> int:
    """Insert the curated catalogue once. Returns how many rows were added."""
    if session.query(models.LearningItem).count():
        return 0
    for row in rows:
        session.add(models.LearningItem(**row))
    session.commit()
    return len(rows)


def _item_row(item: models.LearningItem) -> dict:
    return {
        "id": item.id,
        "family": item.family,
        "kind": item.kind,
        "name": item.name,
        "provider": item.provider,
        "url": item.url,
        "source": item.source,
        "free": bool(item.free),
        "sort_order": item.sort_order or 0,
        "enabled": bool(item.enabled),
        "last_status": item.last_status,
        "last_checked_at": item.last_checked_at,
    }


def list_learning(session, family: str | None = None) -> list[dict]:
    query = session.query(models.LearningItem)
    if family:
        query = query.filter(models.LearningItem.family == family)
    rows = query.order_by(models.LearningItem.family, models.LearningItem.sort_order, models.LearningItem.id).all()
    return [_item_row(row) for row in rows]


def learning_for_family(session, family: str) -> list[dict]:
    """Enabled items for a family, minus anything a link check found dead."""
    rows = (
        session.query(models.LearningItem)
        .filter(models.LearningItem.family == family)
        .order_by(models.LearningItem.sort_order, models.LearningItem.id)
        .all()
    )
    return [_item_row(row) for row in rows if row.enabled and row.last_status != "dead"]


def create_learning(session, **fields) -> dict:
    item = models.LearningItem(
        family=fields["family"],
        kind=fields["kind"],
        name=fields["name"],
        provider=fields.get("provider") or "",
        url=fields["url"],
        source=fields.get("source") or "curated",
        free=True if fields.get("free") is None else bool(fields.get("free")),
        sort_order=int(fields.get("sort_order") or 0),
        enabled=bool(fields.get("enabled", True)),
    )
    session.add(item)
    session.commit()
    session.refresh(item)
    return _item_row(item)


def update_learning(session, item_id: int, **fields) -> dict | None:
    item = session.query(models.LearningItem).filter(models.LearningItem.id == item_id).first()
    if not item:
        return None
    for name in ("family", "kind", "name", "provider", "url", "source"):
        if fields.get(name) is not None:
            setattr(item, name, fields[name])
    if fields.get("sort_order") is not None:
        item.sort_order = int(fields["sort_order"])
    if fields.get("enabled") is not None:
        item.enabled = bool(fields["enabled"])
    if fields.get("free") is not None:
        item.free = bool(fields["free"])
    # an edited url has not been checked yet
    if fields.get("url"):
        item.last_status = None
        item.last_checked_at = None
    session.commit()
    return _item_row(item)


def delete_learning(session, item_id: int) -> bool:
    item = session.query(models.LearningItem).filter(models.LearningItem.id == item_id).first()
    if not item:
        return False
    session.delete(item)
    session.commit()
    return True


def record_link_status(session, item_id: int, status: str) -> None:
    item = session.query(models.LearningItem).filter(models.LearningItem.id == item_id).first()
    if not item:
        return
    item.last_status = status
    item.last_checked_at = datetime.utcnow()
    if status == "dead":
        item.enabled = False
    session.commit()


def classify_status(code: int | None) -> str:
    """How a link check result is recorded."""
    if code is None:
        return "error"
    if 200 <= code < 400:
        return "ok"
    if code in (404, 410):
        return "dead"
    if code in (401, 403, 429):
        return "blocked"
    return "error"


# ---------------------------------------------------------------------------
# Session helpers for the async fetch path
# ---------------------------------------------------------------------------

def load_boards_without_session() -> list[dict] | None:
    """Read the board table with its own session; None when there is no DB."""
    try:
        from database import SessionLocal

        session = SessionLocal()
        try:
            seed_job_boards(session)
            return list_boards(session, enabled_only=True)
        finally:
            session.close()
    except Exception:
        return None


def save_board_results(results: list[tuple[int, bool, int, str | None]]) -> None:
    """Record fetch results with its own session; silent when there is no DB."""
    if not results:
        return
    try:
        from database import SessionLocal

        session = SessionLocal()
        try:
            for board_id, ok, count, error in results:
                record_board_result(session, board_id, ok, count, error)
        finally:
            session.close()
    except Exception:
        return


def load_learning_without_session(family: str) -> list[dict] | None:
    try:
        from database import SessionLocal

        session = SessionLocal()
        try:
            return learning_for_family(session, family)
        finally:
            session.close()
    except Exception:
        return None


def import_courses(session, rows: list[dict]) -> dict:
    """Add feed rows we do not already have, de-duplicated by url.

    The panel always reads the table, so a source that is down simply adds
    nothing: the stored catalogue keeps serving.
    """
    existing = {_norm(row["url"]) for row in list_learning(session)}
    kept = course_sources.dedupe(rows, existing)
    for row in kept:
        session.add(
            models.LearningItem(
                family=row["family"],
                kind=row.get("kind") or "course",
                name=row["name"][:200],
                provider=(row.get("provider") or "")[:120],
                url=row["url"][:500],
                source=(row.get("source") or "")[:120],
                free=bool(row.get("free", True)),
                sort_order=900,
                enabled=True,
            )
        )
    if kept:
        session.commit()
    return {"received": len(rows), "added": len(kept), "skipped": len(rows) - len(kept)}


def _norm(url: str) -> str:
    return (url or "").strip().rstrip("/").lower()


def urls_in_use(session) -> set[str]:
    return {row["url"] for row in list_learning(session)}
