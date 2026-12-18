"""Rank live openings against the role a person is targeting.

Two ideas, both free and both keyless:

* **Smart matching** - a small TF-IDF index over each opening's title, its
  department and its company, with a dictionary that knows that "SRE" means
  Site Reliability, "VLSI" means chip design and "QA" means quality assurance.
  Light typo tolerance ("Reliabilty") is included. No external call, no model,
  a few hundred titles score in well under a millisecond.
* **Semantic matching** - optionally, sentence embeddings from a free hosted
  API (see semantic_match.py) re-rank the same titles by meaning. It is a
  bonus layer: when the token is missing or the API is down, matching falls
  back to smart matching alone and nothing in the response changes shape.

A title only counts if it carries a *distinctive* word for the role. Generic
words ("design", "engineer", "product") never prove a match on their own, which
is what keeps "product design" out of a VLSI list.
"""

from __future__ import annotations

import math
import re
from collections import Counter
from functools import lru_cache

# ---------------------------------------------------------------------------
# Vocabulary: canonical concepts and the words people actually write for them
# ---------------------------------------------------------------------------

CONCEPTS: dict[str, tuple[str, ...]] = {
    # software
    "reliability": (
        "site reliability", "sre", "reliability", "reliability engineer",
        "production engineering", "observability", "incident response",
        "data reliability",
    ),
    "software": ("software", "sde", "swe", "software development engineer", "programmer", "software engineer"),
    "backend": ("backend", "back end", "back-end", "server side", "api", "microservices", "golang", "java developer"),
    "frontend": ("frontend", "front end", "front-end", "ui developer", "react developer", "web developer", "javascript developer"),
    "fullstack": ("full stack", "fullstack", "full-stack", "mern", "mean stack", "mean"),
    "mobile": ("mobile", "android", "ios", "react native", "flutter", "mobile app", "mobile developer"),
    "qa": (
        "qa", "quality assurance", "test engineer", "testing", "sdet",
        "automation test", "test automation", "manual testing", "quality engineer",
    ),
    "devops": ("devops", "dev ops", "devsecops", "ci/cd", "release engineering", "build and release"),
    "cloud": ("cloud", "aws", "azure", "gcp", "cloud engineer", "cloud infrastructure"),
    "cloud_security": ("cloud security", "cspm", "cloud security engineer", "infra security", "infrastructure security"),
    "security": (
        "security", "cybersecurity", "cyber security", "infosec", "soc", "siem",
        "secops", "appsec", "application security", "product security", "security engineer",
        "security analyst", "penetration testing", "vapt",
    ),
    "platform_engineering": (
        "platform engineering", "platform engineer", "developer experience", "devex",
        "internal developer platform",
    ),
    "systems_engineer": ("systems engineer", "system administrator", "sysadmin", "linux administrator", "systems administration"),
    "support": ("technical support", "product support", "customer support", "support engineer", "application support"),
    "database": ("database administrator", "dba", "postgresql", "database", "db engineer"),
    # data and AI
    "ml": ("machine learning", "ml", "mle", "deep learning", "ml engineer", "machine learning engineer"),
    "ai": ("artificial intelligence", "ai engineer", "ai", "applied scientist", "applied science", "ai developer"),
    "genai": ("generative ai", "genai", "llm", "large language model", "rag", "llm engineer"),
    "prompt": ("prompt engineering", "prompt engineer", "prompt"),
    "mlops": ("mlops", "ml platform", "ml infrastructure", "model deployment", "ml engineering platform", "ml ops"),
    "data_science": ("data scientist", "data science", "decision science", "recommendation systems", "applied science"),
    "data_analysis": ("data analyst", "business intelligence", "bi analyst", "insights", "reporting analyst", "mis executive"),
    "data_engineering": ("data engineer", "data engineering", "etl", "data pipeline", "analytics engineer"),
    # design, product, business
    "ux": ("ux", "user experience", "ux designer", "interaction design", "usability"),
    "ui": ("ui designer", "visual designer", "ui design", "visual design", "graphic designer"),
    "product_design": ("product designer", "product design", "ui/ux", "design system"),
    "product_management": ("product manager", "product management", "product owner", "group product manager", "product lead"),
    "marketing": (
        "marketing", "performance marketing", "growth marketing", "brand marketing",
        "content marketing", "digital marketing", "marketing manager", "branding",
    ),
    "seo": ("seo", "search engine optimization", "search engine optimisation", "organic growth"),
    "sales": ("sales", "inside sales", "sales executive", "sales manager", "account executive", "pre sales"),
    "business_development": ("business development", "bd", "partnerships", "alliances", "strategic partnerships"),
    "account_management": ("account management", "account manager", "client partner", "client growth", "customer success"),
    "finance": ("finance", "financial analyst", "fp&a", "business finance", "financial planning", "treasury", "financial"),
    "accounting": ("accountant", "accounts", "accounting", "audit", "taxation", "gst", "bookkeeping"),
    "risk": ("risk analyst", "risk", "credit risk", "fraud", "decision science", "risk analytics"),
    "hr": (
        "hr", "human resources", "people operations", "people partner", "people experience",
        "talent acquisition", "recruiter", "recruitment", "hrbp", "people and culture",
        "talent management", "compensation", "employer branding", "industrial relations",
    ),
    "project_management": ("project engineer", "project manager", "project management", "program manager", "delivery manager", "program management"),
    "operations": ("operations analyst", "business operations", "operations", "revenue operations", "program ops", "strategy and operations"),
    "coordination": ("project coordinator", "program coordinator", "coordination", "coordinator"),
    "graduate": ("graduate engineer trainee", "graduate trainee", "trainee engineer", "fresher", "campus hire"),
    # electronics and silicon
    "vlsi": (
        "vlsi", "asic", "chip design", "soc design", "rtl design", "digital design",
        "verilog", "systemverilog", "frontend design", "rtl",
    ),
    "physical_design": ("physical design", "place and route", "pnr", "floorplanning", "static timing", "sta", "physical verification"),
    "verification": ("design verification", "dv", "uvm", "functional verification", "verification engineer", "formal verification"),
    "dft": ("dft", "design for test", "atpg", "scan insertion", "test compression"),
    "analog": ("analog", "mixed signal", "mixed-signal", "ams design", "custom layout", "analog layout", "spice"),
    "embedded": ("embedded", "firmware", "embedded c", "rtos", "bare metal", "microcontroller"),
    "iot": ("iot", "internet of things", "connected devices", "smart devices"),
    "hardware": ("hardware", "pcb", "board design", "electronics design", "hardware design", "circuit design"),
    "automotive_electronics": ("automotive electronics", "ecu", "can bus", "vehicle electronics", "adas", "automotive embedded"),
    "robotics": ("robotics", "robot", "ros", "industrial automation", "motion control", "mechatronics"),
    "rf": ("rf", "antenna", "microwave", "rf systems", "radio frequency", "rf design"),
    "dsp": ("dsp", "signal processing", "audio dsp", "digital signal"),
    "telecom": ("telecom", "telecommunications", "network engineer", "noc", "network operations", "5g", "optical network"),
    "satellite": ("satellite", "space communication", "ground station", "gnss", "spacecraft", "space systems"),
    "power_electronics": ("power electronics", "inverter", "smps", "converter design", "motor drive", "charger design"),
    "semiconductor": ("semiconductor", "fabrication", "fab", "wafer", "lithography", "process integration", "yield engineering"),
    "drone": ("drone", "uav", "unmanned aerial", "flight controller", "quadcopter"),
    # electrical
    "electrical_design": ("electrical design", "switchgear", "lv panel", "mep electrical", "electrical engineer", "electrical drafting"),
    "power_systems": ("power systems", "power system", "grid", "substation", "transmission line", "distribution", "load flow", "etap", "protection relay"),
    "control_systems": ("control systems", "control system", "plc", "scada", "dcs", "instrumentation", "control engineer"),
    "renewable": ("solar", "renewable", "renewable energy", "pv", "photovoltaic", "wind energy", "solar pv"),
    "electrical_maintenance": ("maintenance", "plant maintenance", "electrical maintenance", "breakdown maintenance", "preventive maintenance"),
    "ev_battery": ("ev", "electric vehicle", "battery", "bms", "battery management", "energy storage", "charging infrastructure"),
    # mechanical
    "mechanical_design": ("mechanical design", "machine design", "gd&t", "solidworks", "creo", "nx cad", "product design mechanical"),
    "cad_cam": ("cad", "cam", "catia", "autocad", "3d modelling", "3d modeling", "drafting", "cad/cam"),
    "manufacturing": ("manufacturing", "production", "shop floor", "lean manufacturing", "six sigma", "plant operations", "production planning"),
    "thermal": ("thermal", "cfd", "heat transfer", "ansys fluent", "thermal management", "thermal design"),
    "automobile": ("automobile", "automotive", "vehicle engineering", "chassis", "powertrain", "body engineering"),
    "hvac": ("hvac", "air conditioning", "chiller", "hvac design", "mep", "ventilation"),
    # civil
    "site_engineer": ("site engineer", "site execution", "civil site", "site supervisor", "construction site", "execution engineer", "site incharge"),
    "structural": ("structural", "structural design", "staad", "etabs", "rcc", "steel design", "structural analysis"),
    "quantity_surveying": ("quantity surveyor", "quantity surveying", "qs", "boq", "bill of quantities", "rate analysis", "cost estimation", "tendering", "billing engineer"),
    "transportation": ("transportation", "highway", "pavement", "traffic engineering", "roads", "road design"),
    "water_resources": ("water resources", "hydrology", "hydraulics", "drainage", "wastewater", "water supply", "sewage"),
}

# Words that say nothing about which job it is. They still count towards the
# TF-IDF score, but they can never be the reason a title is shown.
GENERIC = {
    "engineer", "engineering", "developer", "development", "manager",
    "management", "senior", "junior", "lead", "principal", "staff",
    "associate", "assistant", "director", "intern", "head", "executive",
    "specialist", "analyst", "consultant", "architect", "officer",
    "scientist", "designer", "product", "design", "data", "test", "testing",
    "quality", "business", "project", "process", "maintenance", "content",
    "growth", "research", "program", "technical", "technology", "general",
    "global", "india", "solutions", "solution", "delivery", "customer",
    "client", "team", "work", "system", "systems", "platform", "service", "services",
}

STOP = {
    "and", "the", "of", "for", "with", "in", "on", "at", "to", "a", "an",
    "sr", "jr", "ii", "iii", "iv", "v", "i", "role", "jobs", "job", "site",
    "internship", "trainee", "graduate", "associate", "level", "it", "gtm",
    "mas", "ads", "b2b", "b2c", "usa", "emea", "apac", "inc", "ltd",
}

# Which department each role sits in. Used to give a posting the department it
# belongs to, so a civil title and a civil role share a word that a software
# title does not.
ROLE_DEPARTMENTS: dict[str, str] = {
    # IT & Software
    "Backend Developer": "IT & Software",
    "Frontend Developer": "IT & Software",
    "Full Stack Developer": "IT & Software",
    "Fullstack Developer": "IT & Software",
    "DevOps Engineer": "IT & Software",
    "Cloud & DevOps Engineer": "IT & Software",
    "Cybersecurity Analyst": "IT & Software",
    "AI/ML Engineer": "IT & Software",
    "QA/Test Engineer": "IT & Software",
    "Mobile App Developer": "IT & Software",
    "Cloud Engineer": "IT & Software",
    "Systems Engineer": "IT & Software",
    "MLOps Engineer": "IT & Software",
    "GenAI / LLM Engineer": "IT & Software",
    "Data Scientist": "IT & Software",
    "Site Reliability Engineer": "IT & Software",
    "Platform Engineer": "IT & Software",
    "Cloud Security Engineer": "IT & Software",
    "Prompt Engineer": "IT & Software",
    "Software Engineer": "Engineering",
    "Graduate Engineer Trainee": "Engineering",
    "Project Engineer": "Engineering",
    # Data & Analytics
    "Data Analyst": "Data & Analytics",
    "Business Analyst": "Data & Analytics",
    "Machine Learning Engineer": "Data & Analytics",
    "AI Engineer": "Data & Analytics",
    "Data Engineer": "Data & Analytics",
    # Electronics & Communication
    "VLSI Design Engineer": "Electronics & Communication",
    "Physical Design Engineer": "Electronics & Communication",
    "Design Verification Engineer": "Electronics & Communication",
    "VLSI Test / DFT Engineer": "Electronics & Communication",
    "Analog / Mixed-Signal Design Engineer": "Electronics & Communication",
    "Embedded Systems Engineer": "Electronics & Communication",
    "IoT Engineer": "Electronics & Communication",
    "Hardware / PCB Design Engineer": "Electronics & Communication",
    "Automotive Electronics / ECU Engineer": "Electronics & Communication",
    "Robotics & Automation Engineer": "Electronics & Communication",
    "RF / Antenna Design Engineer": "Electronics & Communication",
    "Signal Processing (DSP) Engineer": "Electronics & Communication",
    "Telecom / Network Engineer": "Electronics & Communication",
    "Satellite & Space Communication Engineer": "Electronics & Communication",
    "Power Electronics Engineer": "Electronics & Communication",
    "Semiconductor Process / Fabrication Engineer": "Electronics & Communication",
    "Drone / UAV Engineer": "Electronics & Communication",
    # Electrical / EEE
    "Electrical Design Engineer": "Electrical / EEE",
    "Power Systems Engineer": "Electrical / EEE",
    "Control Systems Engineer": "Electrical / EEE",
    "Renewable / Solar Energy Engineer": "Electrical / EEE",
    "Electrical Maintenance Engineer": "Electrical / EEE",
    "EV / Battery Engineer": "Electrical / EEE",
    # Mechanical
    "Mechanical Design Engineer": "Mechanical",
    "CAD/CAM Engineer": "Mechanical",
    "Manufacturing / Production Engineer": "Mechanical",
    "Thermal Engineer": "Mechanical",
    "Automobile Engineer": "Mechanical",
    "HVAC Engineer": "Mechanical",
    # Civil
    "Site Engineer": "Civil",
    "Structural Design Engineer": "Civil",
    "Quantity Surveyor": "Civil",
    "Transportation Engineer": "Civil",
    "Water Resources Engineer": "Civil",
    # Design & UX
    "UX Designer": "Design & UX",
    "Product Designer": "Design & UX",
    "UI Designer": "Design & UX",
    # Marketing
    "Marketing Associate": "Marketing",
    "Digital Marketing Specialist": "Marketing",
    "SEO Specialist": "Marketing",
    # Sales
    "Sales Executive": "Sales",
    "Business Development Executive": "Sales",
    "Account Manager": "Sales",
    # Finance
    "Financial Analyst": "Finance",
    "Accountant": "Finance",
    "Risk Analyst": "Finance",
    # HR & Ops
    "HR Associate": "HR & Ops",
    "HR Specialist": "HR & Ops",
    "Operations Analyst": "HR & Ops",
    "Project Coordinator": "HR & Ops",
}

# Extra concepts a role answers to beyond the words in its own name.
ROLE_ALIASES: dict[str, tuple[str, ...]] = {
    "Backend Developer": ("backend",),
    "Frontend Developer": ("frontend",),
    "Full Stack Developer": ("fullstack", "backend", "frontend"),
    "Fullstack Developer": ("fullstack", "backend", "frontend"),
    "DevOps Engineer": ("devops", "cloud", "platform_engineering"),
    "Cloud & DevOps Engineer": ("devops", "cloud", "platform_engineering"),
    "Cybersecurity Analyst": ("security",),
    "AI/ML Engineer": ("ml", "ai", "genai"),
    "QA/Test Engineer": ("qa",),
    "Mobile App Developer": ("mobile",),
    "Cloud Engineer": ("cloud", "devops"),
    "Systems Engineer": ("systems_engineer", "devops"),
    "MLOps Engineer": ("mlops",),
    "GenAI / LLM Engineer": ("genai", "ai", "prompt"),
    "Data Scientist": ("data_science", "ml"),
    "Site Reliability Engineer": ("reliability", "devops", "platform_engineering"),
    "Platform Engineer": ("platform_engineering", "devops", "cloud"),
    "Cloud Security Engineer": ("cloud_security", "security", "cloud"),
    "Prompt Engineer": ("prompt", "genai"),
    "Software Engineer": ("software", "backend", "frontend"),
    "Graduate Engineer Trainee": ("graduate",),
    "Project Engineer": ("project_management", "software"),
    "Data Analyst": ("data_analysis",),
    "Business Analyst": ("data_analysis", "operations"),
    "Machine Learning Engineer": ("ml", "ai"),
    "AI Engineer": ("ai", "ml", "genai"),
    "Data Engineer": ("data_engineering", "database", "data_analysis"),
    "VLSI Design Engineer": ("vlsi", "physical_design", "verification"),
    "Physical Design Engineer": ("physical_design", "vlsi"),
    "Design Verification Engineer": ("verification", "vlsi"),
    "VLSI Test / DFT Engineer": ("dft", "vlsi", "qa"),
    "Analog / Mixed-Signal Design Engineer": ("analog", "vlsi"),
    "Embedded Systems Engineer": ("embedded", "iot"),
    "IoT Engineer": ("iot", "embedded"),
    "Hardware / PCB Design Engineer": ("hardware", "embedded"),
    "Automotive Electronics / ECU Engineer": ("automotive_electronics", "embedded", "automobile"),
    "Robotics & Automation Engineer": ("robotics", "embedded"),
    "RF / Antenna Design Engineer": ("rf",),
    "Signal Processing (DSP) Engineer": ("dsp", "embedded"),
    "Telecom / Network Engineer": ("telecom",),
    "Satellite & Space Communication Engineer": ("satellite", "telecom", "rf"),
    "Power Electronics Engineer": ("power_electronics", "electrical_design", "ev_battery"),
    "Semiconductor Process / Fabrication Engineer": ("semiconductor", "hardware"),
    "Drone / UAV Engineer": ("drone", "embedded", "robotics"),
    "Electrical Design Engineer": ("electrical_design", "power_systems"),
    "Power Systems Engineer": ("power_systems", "electrical_design", "renewable"),
    "Control Systems Engineer": ("control_systems", "electrical_design"),
    "Renewable / Solar Energy Engineer": ("renewable", "power_systems", "electrical_design"),
    "Electrical Maintenance Engineer": ("electrical_maintenance", "electrical_design"),
    "EV / Battery Engineer": ("ev_battery", "power_electronics", "electrical_design"),
    "Mechanical Design Engineer": ("mechanical_design", "cad_cam"),
    "CAD/CAM Engineer": ("cad_cam", "mechanical_design"),
    "Manufacturing / Production Engineer": ("manufacturing", "mechanical_design"),
    "Thermal Engineer": ("thermal", "mechanical_design"),
    "Automobile Engineer": ("automobile", "mechanical_design"),
    "HVAC Engineer": ("hvac", "thermal", "mechanical_design"),
    "Site Engineer": ("site_engineer", "structural"),
    "Structural Design Engineer": ("structural", "site_engineer"),
    "Quantity Surveyor": ("quantity_surveying", "site_engineer"),
    "Transportation Engineer": ("transportation", "site_engineer"),
    "Water Resources Engineer": ("water_resources", "site_engineer"),
    "UX Designer": ("ux",),
    "Product Designer": ("product_design", "ux", "ui"),
    "UI Designer": ("ui", "ux"),
    "Marketing Associate": ("marketing",),
    "Digital Marketing Specialist": ("marketing", "seo"),
    "SEO Specialist": ("seo",),
    "Sales Executive": ("sales",),
    "Business Development Executive": ("business_development", "sales"),
    "Account Manager": ("account_management", "sales"),
    "Financial Analyst": ("finance", "accounting"),
    "Accountant": ("accounting", "finance"),
    "Risk Analyst": ("risk", "data_analysis"),
    "HR Associate": ("hr",),
    "HR Specialist": ("hr",),
    "Operations Analyst": ("operations", "data_analysis"),
    "Project Coordinator": ("coordination", "project_management"),
}

MAX_PHRASE_WORDS = 3


# A few role names contain a broader role's phrase ("Embedded Systems
# Engineer" contains "Systems Engineer"), which would let the broader role's
# postings through. These roles name their own anchors instead.
ANCHOR_OVERRIDES: dict[str, tuple[str, ...]] = {
    "Embedded Systems Engineer": ("embedded", "iot"),
    "Systems Engineer": ("systems_engineer",),
}


def _phrase_table() -> dict[str, str]:
    table: dict[str, str] = {}
    for concept, phrases in CONCEPTS.items():
        table[concept.replace("_", " ")] = concept
        table[concept.replace("_", "")] = concept
        for phrase in phrases:
            table[phrase] = concept
    return table


PHRASES = _phrase_table()
_PHRASE_WORDS = {phrase for phrase in PHRASES if " " in phrase}
_MAX_PHRASE_LEN = max(len(phrase.split()) for phrase in PHRASES)


def _singular(word: str) -> str:
    if len(word) > 4 and word.endswith("ies"):
        return word[:-3] + "y"
    if len(word) > 3 and word.endswith("s") and not word.endswith("ss"):
        return word[:-1]
    return word


def _edit_distance(a: str, b: str, limit: int = 2) -> int:
    if abs(len(a) - len(b)) > limit:
        return limit + 1
    previous = list(range(len(b) + 1))
    for i, char_a in enumerate(a, 1):
        current = [i]
        best = i
        for j, char_b in enumerate(b, 1):
            cost = 0 if char_a == char_b else 1
            value = min(previous[j] + 1, current[j - 1] + 1, previous[j - 1] + cost)
            current.append(value)
            best = min(best, value)
        if best > limit:
            return limit + 1
        previous = current
    return previous[-1]


@lru_cache(maxsize=4096)
def _fuzzy_word(word: str) -> str | None:
    """One-word typo tolerance: "reliabilty" -> "reliability".

    Deliberately conservative: the word has to be long enough for one letter to
    be a slip, and the first letter has to agree. Without that, "audio" would
    become "audit" and an audio engineer would read as an accountant.
    """
    if len(word) < 6 or word in PHRASES:
        return None
    limit = 1 if len(word) < 9 else 2
    best: str | None = None
    best_distance = limit + 1
    for phrase, concept in PHRASES.items():
        if " " in phrase or abs(len(phrase) - len(word)) > limit:
            continue
        if phrase[0] != word[0]:
            continue
        distance = _edit_distance(word, phrase, limit)
        if distance < best_distance:
            best_distance = distance
            best = concept
            if distance == 1:
                break
    return best


def canonical_tokens(text: str, fuzzy: bool = True) -> list[str]:
    """Normalise text into canonical concepts plus leftover words."""
    words = [
        word for word in re.split(r"[^a-z0-9+#&]+", (text or "").lower())
        if word and re.search(r"[a-z0-9]", word)
    ]
    tokens: list[str] = []
    index = 0
    while index < len(words):
        matched = False
        for size in range(min(_MAX_PHRASE_LEN, len(words) - index), 0, -1):
            phrase = " ".join(words[index:index + size])
            concept = PHRASES.get(phrase)
            if concept is None and size == 1:
                singular = _singular(phrase)
                concept = PHRASES.get(singular)
                if concept is None and fuzzy:
                    concept = _fuzzy_word(singular)
            if concept:
                tokens.append(concept)
                index += size
                matched = True
                break
        if not matched:
            word = _singular(words[index])
            if word not in STOP:
                tokens.append(word)
            index += 1
    return tokens


def canonical_surfaces(text: str, fuzzy: bool = True) -> list[tuple[str, str]]:
    """Like canonical_tokens but keeps the words that produced each concept."""
    words = [
        word for word in re.split(r"[^a-z0-9+#&]+", (text or "").lower())
        if word and re.search(r"[a-z0-9]", word)
    ]
    out: list[tuple[str, str]] = []
    index = 0
    while index < len(words):
        matched = False
        for size in range(min(_MAX_PHRASE_LEN, len(words) - index), 0, -1):
            phrase = " ".join(words[index:index + size])
            concept = PHRASES.get(phrase)
            if concept is None and size == 1:
                singular = _singular(phrase)
                concept = PHRASES.get(singular)
                if concept is None and fuzzy:
                    concept = _fuzzy_word(singular)
            if concept:
                out.append((concept, phrase))
                index += size
                matched = True
                break
        if not matched:
            word = _singular(words[index])
            if word not in STOP:
                out.append((word, words[index]))
            index += 1
    return out


# ---------------------------------------------------------------------------
# Role profile: what the role is looking for
# ---------------------------------------------------------------------------

@lru_cache(maxsize=512)
def role_profile(role: str) -> tuple[tuple[str, ...], tuple[str, ...]]:
    """(all canonical tokens for the role, the distinctive ones)."""
    name = (role or "").strip()
    if not name:
        return (), ()

    own: list[str] = []
    for concept, _surface in canonical_surfaces(name):
        own.append(concept)
    for concept in ROLE_ALIASES.get(name, ()):
        own.append(concept)

    department = ROLE_DEPARTMENTS.get(name, "")
    tokens = list(own)
    if department:
        tokens.extend(canonical_tokens(department))

    every = tuple(dict.fromkeys(tokens))

    # A department word ("communication") can never be what makes a title a
    # match; only the role's own words and its synonyms can.
    if name in ANCHOR_OVERRIDES:
        return every, ANCHOR_OVERRIDES[name]

    anchors = tuple(dict.fromkeys(token for token in own if token not in GENERIC))
    if not anchors:
        # "Software Engineer" is built only from broad words; fall back to the
        # whole set so the role still matches, on the weaker floor below.
        anchors = tuple(dict.fromkeys(token for token in own if token not in STOP))
    return every, anchors


def department_for_title(title: str) -> str:
    """The department a posting looks like it belongs to."""
    tokens = {token for token, _surface in canonical_surfaces(title)}
    best_department = ""
    best_hits = 0
    for role, department in ROLE_DEPARTMENTS.items():
        _every, anchors = role_profile(role)
        hits = len(tokens.intersection(anchors))
        if hits > best_hits:
            best_hits = hits
            best_department = department
    return best_department


# ---------------------------------------------------------------------------
# TF-IDF index
# ---------------------------------------------------------------------------

TITLE_WEIGHT = 3
DEPARTMENT_WEIGHT = 1
COMPANY_WEIGHT = 1
LEXICAL_FLOOR = 0.08


def _job_document(job: dict) -> tuple[list[str], dict[str, str]]:
    title = (job.get("title") or "").strip()
    company = (job.get("company") or "").strip()
    surfaces = canonical_surfaces(title)
    title_tokens = [concept for concept, _surface in surfaces]
    department = department_for_title(title)
    document = (
        title_tokens * TITLE_WEIGHT
        + canonical_tokens(department) * DEPARTMENT_WEIGHT
        + canonical_tokens(company) * COMPANY_WEIGHT
    )
    return document, {concept: surface for concept, surface in surfaces}


def _l2_normalise(weights: dict[str, float]) -> dict[str, float]:
    norm = math.sqrt(sum(value * value for value in weights.values()))
    if not norm:
        return {}
    return {token: value / norm for token, value in weights.items()}


class Index:
    """A TF-IDF index over one snapshot of live openings."""

    def __init__(self, jobs: list[dict]):
        self.jobs = jobs
        self.surfaces: list[dict[str, str]] = []
        documents: list[list[str]] = []
        for job in jobs:
            document, surfaces = _job_document(job)
            documents.append(document)
            self.surfaces.append(surfaces)

        document_frequency: Counter[str] = Counter()
        for document in documents:
            document_frequency.update(set(document))
        total = max(len(documents), 1)
        self.idf = {
            token: math.log((1 + total) / (1 + frequency)) + 1.0
            for token, frequency in document_frequency.items()
        }
        self.vectors = [self._vector(document) for document in documents]

    def _vector(self, tokens: list[str]) -> dict[str, float]:
        counts = Counter(tokens)
        weights = {
            token: (1 + math.log(count)) * self.idf.get(token, math.log(1 + len(self.jobs)) + 1.0)
            for token, count in counts.items()
        }
        return _l2_normalise(weights)

    def query_vector(self, role: str) -> dict[str, float]:
        tokens = [concept for concept, _surface in canonical_surfaces(role)] * 2
        for concept in ROLE_ALIASES.get((role or "").strip(), ()):
            tokens.append(concept)
        department = ROLE_DEPARTMENTS.get((role or "").strip(), "")
        if department:
            tokens.extend(canonical_tokens(department))
        return self._vector(tokens)

    def score(self, query: dict[str, float], index: int) -> float:
        vector = self.vectors[index]
        if not query or not vector:
            return 0.0
        smaller, larger = (query, vector) if len(query) <= len(vector) else (vector, query)
        return sum(weight * larger.get(token, 0.0) for token, weight in smaller.items())


def _cosine(query: list[float], other: list[float]) -> float:
    dot = sum(a * b for a, b in zip(query, other))
    norm_query = math.sqrt(sum(a * a for a in query))
    norm_other = math.sqrt(sum(b * b for b in other))
    if not norm_query or not norm_other:
        return 0.0
    return dot / (norm_query * norm_other)


# How much a semantic similarity has to beat to rescue a title that smart
# matching could not place. MiniLM puts unrelated pairs near 0.2 and
# paraphrases above 0.7, so this only lets through near-paraphrases.
SEMANTIC_RESCUE = 0.82
SEMANTIC_WEIGHT = 0.35


def _semantic_component(similarity: float | None) -> float:
    if similarity is None:
        return 0.0
    return max(0.0, min(1.0, (similarity - 0.25) / 0.5))


def rank(
    role: str,
    jobs: list[dict],
    index: Index | None = None,
    similarities: list[float] | None = None,
    limit: int = 12,
) -> list[dict]:
    """Rank openings for a role, best first.

    ``similarities`` is an optional per-job semantic similarity list; when it is
    missing or the wrong length, ranking is smart matching only.
    """
    clean_role = (role or "").strip()
    if not clean_role or not jobs:
        return []

    index = index or Index(jobs)
    query = index.query_vector(clean_role)
    _every, anchors = role_profile(clean_role)
    anchor_set = set(anchors)

    use_semantic = bool(similarities) and len(similarities) == len(jobs)

    scored: list[tuple[float, int]] = []
    for position, job in enumerate(jobs):
        title_tokens = {token for token, _surface in canonical_surfaces(job.get("title") or "")}
        anchor_hits = title_tokens.intersection(anchor_set)
        lexical = index.score(query, position)
        similarity = similarities[position] if use_semantic else None

        passed = bool(anchor_hits) and lexical >= LEXICAL_FLOOR
        if not passed and similarity is not None and similarity >= SEMANTIC_RESCUE:
            passed = True
        if not passed:
            continue

        if similarity is None:
            final = lexical
        else:
            final = (1 - SEMANTIC_WEIGHT) * lexical + SEMANTIC_WEIGHT * _semantic_component(similarity) * 0.5
        scored.append((final, position))

    scored.sort(key=lambda item: (-item[0], jobs[item[1]].get("company") or ""))

    picked = []
    seen_postings: set[tuple[str, str]] = set()
    for final, position in scored:
        if len(picked) >= limit:
            break
        job = jobs[position]
        posting = (
            (job.get("company") or "").lower(),
            re.sub(r"[^a-z0-9]+", "", (job.get("title") or "").lower()),
        )
        if posting in seen_postings:
            continue
        seen_postings.add(posting)
        surfaces = index.surfaces[position]
        matched = sorted({surfaces[token] for token in anchor_set if token in surfaces})
        entry = dict(job)
        entry["score"] = round(min(1.0, final / 0.5), 3)
        entry["matched_on"] = matched
        picked.append(entry)
    return picked


def rank_jobs(role: str, jobs: list[dict], limit: int = 12) -> list[dict]:
    """Smart matching only - no network, no model."""
    return rank(role, jobs, limit=limit)
