"""Course feeds that publish real, official data for free.

Three sources qualify, and only these three:

* **Microsoft Learn Catalog API** - https://learn.microsoft.com/api/catalog, no
  authentication, every module and learning path Microsoft publishes, with the
  roles, products and subjects each one teaches. All of Microsoft Learn is free.
* **training.fru.dev** - a free API over the vendors' own training academies,
  with a free flag, the topic and the certification each course prepares for.
* **freeCodeCamp** - the curriculum is public data in their GitHub repo, so the
  superblocks are read from the raw JSON rather than scraped from the site.

Coursera, edX, NPTEL and the certifying bodies publish no free catalogue API and
the paid aggregators cost money, so those stay curated entries with verified
official URLs and the daily link check.

Everything here returns plain rows and never raises: a source that is down
returns an empty list, and the stored catalogue keeps serving the panel.
"""

from __future__ import annotations

import re

MICROSOFT_CATALOG_URL = "https://learn.microsoft.com/api/catalog"
FRU_COURSES_URL = "https://training.fru.dev/api/courses?price=free&limit=200"
FREECODEcamp_URL = (
    "https://raw.githubusercontent.com/freeCodeCamp/freeCodeCamp/main/curriculum/structure/curriculum.json"
)

PER_FAMILY_CAP = 8

# keyword -> family, checked in order
FAMILY_KEYWORDS: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("ai_ml", ("machine learning", "artificial intelligence", "generative ai", "ai-", " ai ", "llm",
               "language model", "prompt", "copilot", "deep learning", "agent", "openai", "anthropic",
               "hugging face", "nvidia", "databricks ai", "responsible ai")),
    ("data_engineering", ("data engineering", "data factory", "etl", "pipeline", "spark", "databricks",
                          "sql", "database", "streaming", "kafka", "confluent", "dbt", "snowflake",
                          "analytics engineering", "data warehouse")),
    ("data", ("data analysis", "analytics", "power bi", "tableau", "excel", "reporting", "visualization",
              "business intelligence", "statistics")),
    ("security", ("security", "defender", "identity", "compliance", "cyber", "zero trust", "sentinel",
                  "penetration", "vulnerability", "soc ", "siem")),
    ("vlsi", ("vlsi", "asic", "chip design", "rtl", "verilog", "physical design", "semiconductor design")),
    ("embedded_hardware", ("embedded", "iot", "microcontroller", "firmware", "rtos", "device development")),
    ("telecom", ("telecom", "5g", "network engineer", "optical", "rf ", "wireless")),
    ("semiconductor_fab", ("semiconductor", "fabrication", "wafer", "lithography")),
    ("electrical", ("electrical", "power system", "substation", "renewable", "solar", "battery", "ev ") ),
    ("mechanical", ("mechanical", "manufacturing", "cad", "solidworks", "thermal", "hvac", "automotive")),
    ("civil", ("civil engineering", "construction", "structural", "quantity surveying", "highway")),
    ("cloud", ("azure", "aws", "google cloud", "gcp", "cloud", "kubernetes", "docker", "devops",
               "terraform", "infrastructure", "serverless", "containers")),
    ("qa", ("testing", "test automation", "quality assurance", "selenium", "playwright", "unit test")),
    ("mobile", ("android", "ios", "mobile", "swift", "kotlin", "react native", "flutter")),
    ("frontend", ("react", "angular", "vue", "javascript", "typescript", "html", "css", "front end",
                  "front-end", "web development", "web app", "blazor", "ui development")),
    ("backend", ("python", "java", "c#", ".net", "dotnet", "node", "api", "fastapi", "spring", "django",
                 "flask", "golang", "php", "backend", "back end", "microservice", "graphql")),
    ("full_stack", ("full stack", "full-stack", "mern")),
    ("systems", ("linux", "windows server", "system administration", "systems administration", "bash")),
    ("product_support", ("customer service", "support engineer", "technical support", "service desk")),
    ("marketing", ("marketing", "sales", "crm", "advertising", "seo")),
    ("finance", ("finance", "accounting", "financial", "bookkeeping")),
)

FREECODE_CAMP_FAMILIES = {
    "responsive-web-design": "frontend",
    "javascript-algorithms-and-data-structures": "frontend",
    "front-end-development-libraries": "frontend",
    "the-odin-project": "frontend",
    "data-visualization": "data",
    "data-analysis-with-python": "data",
    "back-end-development-and-apis": "backend",
    "scientific-computing-with-python": "backend",
    "coding-interview-prep": "backend",
    "project-euler": "backend",
    "college-algebra-with-python": "backend",
    "python-for-everybody": "backend",
    "foundational-c-sharp-with-microsoft": "backend",
    "quality-assurance": "qa",
    "information-security": "security",
    "machine-learning-with-python": "ai_ml",
    "relational-databases": "data_engineering",
}

FRU_TOPIC_FAMILIES = {
    "generative-ai": "ai_ml",
    "agents": "ai_ml",
    "machine-learning": "ai_ml",
    "data-engineering": "data_engineering",
    "analytics": "data",
    "databases": "data_engineering",
    "streaming": "data_engineering",
    "sql-and-analytics": "data",
    "governance": "data_engineering",
    "administration": "cloud",
    "app-development": "backend",
    "cloud": "cloud",
    "getting-started": "generic",
    "certification-prep": "generic",
}

LEGACY_SUPERBLOCK = re.compile(r"-\d{2}$")
SKIP_SUPERBLOCKS = {"rosetta-code", "a1-professional-spanish", "a2-professional-spanish",
                    "a1-english-for-developers", "a2-english-for-developers", "b1-english-for-developers"}


def _has_keyword(keyword: str, haystack: str) -> bool:
    """Short words must stand alone: "iot" is not inside "patriot"."""
    if len(keyword.strip()) <= 5:
        return re.search(rf"(?<![a-z0-9]){re.escape(keyword.strip())}(?![a-z0-9])", haystack) is not None
    return keyword in haystack


def family_for(*texts: str) -> str:
    haystack = " ".join(text or "" for text in texts).lower()
    for family, keywords in FAMILY_KEYWORDS:
        if any(_has_keyword(keyword, haystack) for keyword in keywords):
            return family
    return "generic"


def _titleize(slug: str) -> str:
    words = slug.replace("-", " ").replace("_", " ").split()
    small = {"and", "for", "with", "of", "the", "to", "in", "a", "an", "on"}
    titled = []
    for position, word in enumerate(words):
        if position and word.lower() in small:
            titled.append(word.lower())
        else:
            titled.append(word[:1].upper() + word[1:])
    return " ".join(titled)


def _row(family, name, provider, url, source, kind="course", free=True) -> dict:
    return {
        "family": family,
        "kind": kind,
        "name": (name or "").strip()[:200],
        "provider": (provider or "").strip()[:120],
        "url": (url or "").strip(),
        "source": source,
        "free": bool(free),
    }


def normalize_microsoft(payload: dict, per_family: int = PER_FAMILY_CAP) -> list[dict]:
    """Free Microsoft Learn learning paths and modules, best first per family."""
    rows: list[dict] = []
    buckets: dict[str, list[dict]] = {}

    for key, kind in (("learningPaths", "learning path"), ("modules", "module")):
        for item in payload.get(key) or []:
            url = item.get("url") or ""
            title = item.get("title") or ""
            if not url or not title:
                continue
            levels = item.get("levels") or []
            if levels and "advanced" in levels:
                continue
            family = family_for(
                title,
                " ".join(item.get("roles") or []),
                " ".join(item.get("subjects") or []),
                " ".join(item.get("products") or []),
            )
            row = _row(family, title, "Microsoft Learn", url, "Microsoft Learn Catalog API")
            row["_popularity"] = float(item.get("popularity") or 0)
            row["_kind_label"] = kind
            buckets.setdefault(family, []).append(row)

    for family, items in buckets.items():
        items.sort(key=lambda row: -row["_popularity"])
        for row in items[:per_family]:
            row.pop("_popularity", None)
            row.pop("_kind_label", None)
            rows.append(row)
    return rows


def normalize_fru(payload: dict) -> list[dict]:
    rows: list[dict] = []
    for item in payload.get("courses") or []:
        if not item.get("free"):
            continue
        url = item.get("url") or ""
        title = item.get("title") or ""
        if not url or not title:
            continue
        vendor = (item.get("vendor") or "").strip()
        provider = vendor.title() if vendor else "Vendor academy"
        family = FRU_TOPIC_FAMILIES.get(item.get("topic") or "", "") or family_for(title, item.get("topic") or "")
        rows.append(_row(family, title, provider, url, "training.fru.dev API"))
    return rows


def normalize_freecodecamp(payload: dict) -> list[dict]:
    rows: list[dict] = []
    for slug in payload.get("superblocks") or []:
        if slug in SKIP_SUPERBLOCKS or LEGACY_SUPERBLOCK.search(slug):
            continue
        family = FREECODE_CAMP_FAMILIES.get(slug)
        if not family:
            continue
        rows.append(
            _row(
                family,
                _titleize(slug),
                "freeCodeCamp",
                f"https://www.freecodecamp.org/learn/{slug}/",
                "freeCodeCamp curriculum JSON",
            )
        )
    return rows


def _normalise_url(url: str) -> str:
    return (url or "").strip().rstrip("/").lower()


def dedupe(rows: list[dict], existing_urls: set[str]) -> list[dict]:
    """Drop rows we already have, and repeats inside the batch."""
    seen = {_normalise_url(url) for url in existing_urls}
    kept: list[dict] = []
    for row in rows:
        key = _normalise_url(row.get("url", ""))
        if not key or key in seen:
            continue
        seen.add(key)
        kept.append(row)
    return kept
