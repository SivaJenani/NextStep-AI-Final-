#!/usr/bin/env python3
"""Pull the free course feeds and merge them into NextStep's catalogue.

Runs from GitHub Actions (free minutes) rather than from the backend, because
the Microsoft catalogue is a 14 MB download and the Render free instance only
has 512 MB to parse it in.

What it does:
  1. Microsoft Learn Catalog API  - no auth, every free module and learning path
  2. training.fru.dev             - free vendor courses, with the cert each prepares for
  3. freeCodeCamp curriculum JSON - the superblocks, straight from their repo

Each row carries provider, title, direct URL, a free flag and the source it came
from. Rows are de-duplicated by URL against what the backend already stores, so
running it twice adds nothing.

If NEXTSTEP_BACKEND_URL and NEXTSTEP_ADMIN_PASSWORD are set as repository
secrets, the rows are posted to the backend and land in the learning_items
table. Without them it prints what it found and exits - useful on its own.

    python scripts/sync_courses.py
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import httpx

BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))

import course_sources  # noqa: E402

HEADERS = {"User-Agent": "NextStepCourseSync/1.0"}


def main() -> int:
    rows: list[dict] = []
    counts: dict[str, int] = {}

    with httpx.Client(timeout=120.0, follow_redirects=True, headers=HEADERS) as client:
        try:
            payload = client.get(course_sources.MICROSOFT_CATALOG_URL).json()
            microsoft = course_sources.normalize_microsoft(payload)
            counts["microsoft"] = len(microsoft)
            rows.extend(microsoft)
        except Exception as error:
            counts["microsoft"] = 0
            print(f"microsoft: failed ({error})")

        try:
            payload = client.get(course_sources.FRU_COURSES_URL).json()
            fru = course_sources.normalize_fru(payload)
            counts["fru"] = len(fru)
            rows.extend(fru)
        except Exception as error:
            counts["fru"] = 0
            print(f"fru: failed ({error})")

        try:
            payload = client.get(course_sources.FREECODEcamp_URL).json()
            freecodecamp = course_sources.normalize_freecodecamp(payload)
            counts["freecodecamp"] = len(freecodecamp)
            rows.extend(freecodecamp)
        except Exception as error:
            counts["freecodecamp"] = 0
            print(f"freecodecamp: failed ({error})")

    print("per source:", counts, "total rows:", len(rows))
    families: dict[str, int] = {}
    for row in rows:
        families[row["family"]] = families.get(row["family"], 0) + 1
    print("per family:", dict(sorted(families.items(), key=lambda item: -item[1])))
    for row in rows[:5]:
        print(f"  {row['family']:16} {row['provider'][:18]:18} {row['name'][:48]} {row['url'][:60]}")

    Path("/tmp/course_feed.json").write_text(json.dumps(rows, indent=1), encoding="utf-8")
    print("wrote /tmp/course_feed.json")

    backend = os.getenv("NEXTSTEP_BACKEND_URL", "").rstrip("/")
    password = os.getenv("NEXTSTEP_ADMIN_PASSWORD", "")
    if not (backend and password):
        print("backend secrets not set - rows were not imported")
        return 0 if rows else 1

    try:
        response = httpx.post(
            f"{backend}/admin/courses/import",
            json={"admin_password": password, "items": rows},
            timeout=180.0,
        )
        print("import:", response.status_code, response.text[:300])
        return 0 if response.status_code == 200 else 1
    except Exception as error:
        print("import failed:", error)
        return 1


if __name__ == "__main__":
    sys.exit(main())
