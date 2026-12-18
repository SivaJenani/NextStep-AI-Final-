"""Per-role learning content: skills, free courses and certificates.

The catalogue itself lives in data/learning_catalog.json so it is content, not
code: it seeds the learning_items table on first run, and after that the admin
screen edits the table. The JSON stays as the starting set and as the list the
daily link-health job re-checks.

Every course listed is free to study (freeCodeCamp, Kaggle Learn, NPTEL,
Coursera audit, official documentation and vendor learning portals). Courses
and certificates cannot be pulled live - none of these providers publishes a
free listing API - so the honest model is: curated here, health-checked daily,
editable without a code change.

Certificates name the exact credential, the issuer and the official page. Some
of those credentials are paid exams, which is normal in engineering fields; the
course list stays free.
"""

from __future__ import annotations

import json
from pathlib import Path

import ml_ranker
import roadmap_generator as rg

CATALOG_PATH = Path(__file__).resolve().parent / "data" / "learning_catalog.json"

# The panel shows a readable list, not the whole feed.
MAX_COURSES = 12
MAX_CERTIFICATES = 6


def _load_catalog() -> dict:
    try:
        return json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {"courses": {}, "certificates": {}, "families": {}}


_CATALOG = _load_catalog()

COURSES = _CATALOG.get("courses", {})
CERTIFICATES = _CATALOG.get("certificates", {})
FAMILY_CONTENT = _CATALOG.get("families", {})


def role_family(role: str, domain: str = "") -> str:
    return rg._detect_family(role, domain)


def _unique(entries: dict, keys: list[str]) -> list[dict]:
    seen: set[str] = set()
    picked: list[dict] = []
    for key in keys:
        entry = entries.get(key)
        if not entry or entry["url"] in seen:
            continue
        seen.add(entry["url"])
        picked.append(entry)
    return picked


def _from_rows(rows: list[dict], kind: str) -> list[dict]:
    """Turn learning_items rows into the shape the panel expects."""
    out = []
    for row in rows:
        if row.get("kind") != kind:
            continue
        out.append(
            {
                "name": row.get("name") or "",
                "provider": row.get("provider") or "",
                "issuer": row.get("provider") or "",
                "url": row.get("url") or "",
                "source": row.get("source") or "",
                "free": bool(row.get("free", True)),
            }
        )
    return out


def get_role_learning(role: str, domain: str = "", items: list[dict] | None = None) -> dict:
    """Skills, free courses and certificates for one role.

    ``items`` is the learning_items table when the caller has a database
    session; without it the curated JSON catalogue is used, which keeps the
    endpoint working before the table is seeded and in tests.
    """
    clean_role = (role or "").strip()
    family = role_family(clean_role, domain)

    if items:
        courses = _from_rows(items, "course")
        certificates = _from_rows(items, "certificate")
    else:
        config = FAMILY_CONTENT.get(family) or FAMILY_CONTENT.get("generic") or {}
        courses = _unique(COURSES, config.get("courses", []))
        certificates = _unique(CERTIFICATES, config.get("certificates", []))
        for entry in courses:
            entry.setdefault("issuer", entry.get("provider", ""))
            entry.setdefault("source", "curated")
            entry.setdefault("free", True)
        for entry in certificates:
            entry.setdefault("provider", entry.get("issuer", ""))

    skills = sorted(ml_ranker.ROLE_SKILL_REQUIREMENTS.get(clean_role, []))

    return {
        "role": clean_role,
        "family": family,
        "skills": skills,
        "courses": courses[:MAX_COURSES],
        "certificates": certificates[:MAX_CERTIFICATES],
    }


def all_roles() -> list[str]:
    return sorted(ml_ranker.ROLE_SKILL_REQUIREMENTS)


def seed_rows() -> list[dict]:
    """The catalogue as learning_items rows, for the first seed."""
    rows: list[dict] = []
    for family, config in FAMILY_CONTENT.items():
        order = 0
        for kind, entries, keys in (
            ("course", COURSES, config.get("courses", [])),
            ("certificate", CERTIFICATES, config.get("certificates", [])),
        ):
            for key in keys:
                entry = entries.get(key)
                if not entry:
                    continue
                rows.append(
                    {
                        "family": family,
                        "kind": kind,
                        "name": entry.get("name", ""),
                        "provider": entry.get("provider") or entry.get("issuer", ""),
                        "url": entry.get("url", ""),
                        "source": "curated",
                        "free": True,
                        "sort_order": order,
                        "enabled": True,
                    }
                )
                order += 1
    # de-duplicate the same url inside a family and kind
    seen: set[tuple[str, str, str]] = set()
    unique_rows = []
    for row in rows:
        key = (row["family"], row["kind"], row["url"])
        if key in seen:
            continue
        seen.add(key)
        unique_rows.append(row)
    return unique_rows
