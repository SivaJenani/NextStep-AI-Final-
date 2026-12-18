"""Official careers pages for employers whose openings we cannot read live.

Nothing here is a count. These are links to the employer's own careers search,
shown under a heading that says so, and the person searches there. Every URL
below was opened and confirmed to load a real careers page before it was added;
the ones whose sites answered a bot wall (403) were left out rather than
guessed at.

Where the site accepts a query parameter the role name is pre-filled; where it
does not, the link goes to the careers search page itself. Nothing here costs a
network call at render time - it is a static table.
"""

from __future__ import annotations

from urllib.parse import quote_plus

import job_matching

# company -> (url template, whether {query} is supported, departments served)
CAREERS_PAGES: dict[str, dict] = {
    "TCS": {
        "url": "https://www.tcs.com/careers",
        "query": False,
        "departments": ("IT & Software", "Data & Analytics", "Engineering"),
    },
    "Infosys": {
        "url": "https://career.infosys.com/joblist",
        "query": False,
        "departments": ("IT & Software", "Data & Analytics", "Engineering"),
    },
    "Cognizant": {
        "url": "https://careers.cognizant.com/global/en/search-results?keywords={query}",
        "query": True,
        "departments": ("IT & Software", "Data & Analytics", "Engineering"),
    },
    "Ather Energy": {
        "url": "https://www.atherenergy.com/careers",
        "query": False,
        "departments": ("Mechanical", "Electrical / EEE", "Electronics & Communication"),
    },
    "Wipro": {
        "url": "https://careers.wipro.com/search/?q={query}",
        "query": True,
        "departments": ("IT & Software", "Data & Analytics", "Engineering"),
    },
    "HCLTech": {
        "url": "https://careers.hcltech.com/search/?q={query}",
        "query": True,
        "departments": ("IT & Software", "Data & Analytics", "Engineering"),
    },
    "Accenture": {
        "url": "https://www.accenture.com/in-en/careers/jobsearch?jk={query}",
        "query": True,
        "departments": ("IT & Software", "Data & Analytics", "Engineering"),
    },
    "IBM India": {
        "url": "https://www.ibm.com/careers/search?q={query}",
        "query": True,
        "departments": ("IT & Software", "Data & Analytics", "Engineering"),
    },
    "LTIMindtree": {
        "url": "https://www.ltm.com/careers",
        "query": False,
        "departments": ("IT & Software", "Data & Analytics", "Engineering"),
    },
    "Tech Mahindra": {
        "url": "https://careers.techmahindra.com/",
        "query": False,
        "departments": ("IT & Software", "Data & Analytics", "Engineering"),
    },
    "Mphasis": {
        "url": "https://careers.mphasis.com/home.html",
        "query": False,
        "departments": ("IT & Software", "Data & Analytics", "Engineering"),
    },
    "Capgemini": {
        "url": "https://www.capgemini.com/in-en/careers/join-capgemini/job-search/",
        "query": False,
        "departments": ("IT & Software", "Data & Analytics", "Engineering"),
    },
    "Hexaware": {
        "url": "https://jobs.hexaware.com/",
        "query": False,
        "departments": ("IT & Software", "Data & Analytics", "Engineering"),
    },
    "Zoho": {
        "url": "https://careers.zohocorp.com/jobs/Careers",
        "query": False,
        "departments": ("IT & Software", "Data & Analytics", "Engineering"),
    },
    "Chargebee": {
        "url": "https://www.chargebee.com/company/careers/",
        "query": False,
        "departments": ("IT & Software", "Data & Analytics", "Engineering"),
    },
    "Kissflow": {
        "url": "https://careers.kissflow.com/",
        "query": False,
        "departments": ("IT & Software", "Engineering"),
    },
    "Whatfix": {
        "url": "https://whatfix.com/careers/",
        "query": False,
        "departments": ("IT & Software", "Engineering"),
    },
    "Tata Elxsi": {
        "url": "https://www.tataelxsi.com/careers",
        "query": False,
        "departments": ("Electronics & Communication", "Engineering"),
    },
    "Cyient": {
        "url": "https://www.cyient.careers/",
        "query": False,
        "departments": ("Electronics & Communication", "Engineering"),
    },
    "L&T Technology Services": {
        "url": "https://www.ltts.com/careers",
        "query": False,
        "departments": ("Electronics & Communication", "Engineering", "Mechanical"),
    },
    "Ola Electric": {
        "url": "https://www.olaelectric.com/careers",
        "query": False,
        "departments": ("Mechanical", "Electrical / EEE", "Electronics & Communication"),
    },
    "Royal Enfield": {
        "url": "https://careers.royalenfield.com/us/en",
        "query": False,
        "departments": ("Mechanical", "Electrical / EEE"),
    },
    "L&T Construction": {
        "url": "https://www.lntecc.com/careers",
        "query": False,
        "departments": ("Civil", "Electrical / EEE", "Mechanical"),
    },
    "Sobha": {
        "url": "https://www.sobha.com/careers",
        "query": False,
        "departments": ("Civil",),
    },
}

# Departments that borrow a neighbouring department's employers.
DEPARTMENT_FALLBACK = {
    "Engineering": ("IT & Software",),
    "Data & Analytics": ("IT & Software",),
}


def link_for(company: str, role: str) -> str | None:
    entry = CAREERS_PAGES.get(company)
    if not entry:
        return None
    if entry["query"]:
        return entry["url"].replace("{query}", quote_plus((role or "").strip()))
    return entry["url"]


def links_for_role(role: str, exclude: tuple[str, ...] = (), limit: int = 8) -> list[dict]:
    """Official careers pages that fit the role, never a live count."""
    clean_role = (role or "").strip()
    if not clean_role:
        return []

    department = job_matching.ROLE_DEPARTMENTS.get(clean_role, "")
    wanted = {department} | set(DEPARTMENT_FALLBACK.get(department, ()))
    excluded = {name.lower() for name in exclude}

    links = []
    for company, entry in CAREERS_PAGES.items():
        if company.lower() in excluded:
            continue
        if department and not (set(entry["departments"]) & wanted):
            continue
        url = link_for(company, clean_role)
        if not url:
            continue
        links.append(
            {
                "company": company,
                "url": url,
                "label": "official careers page",
                "prefilled": bool(entry["query"]),
            }
        )
    return links[:limit]
