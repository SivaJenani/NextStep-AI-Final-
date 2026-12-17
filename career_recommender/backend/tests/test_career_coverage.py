"""Career coverage tests: the roles added on 2026-12-17 are real career paths.

Each new role must have its own skill requirement set drawn from the real skill
vocabulary, its own roadmap blueprint, and its own family, while the eight
original roles keep exactly the requirement sets and families they had before.

Run from career_recommender/backend:
    python -m pytest tests/test_career_coverage.py -q
"""
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))

import ml_ranker
import roadmap_generator as rg

# role -> (expected family, a skill that only that role should require)
NEW_ROLES = {
    "AI/ML Engineer": ("ai_ml", "mlops"),
    "Cybersecurity Analyst": ("security", "owasp"),
    "QA/Test Engineer": ("qa", "test automation"),
    "Mobile App Developer": ("mobile", "flutter"),
    "Data Engineer": ("data_engineering", "airflow"),
    "Cloud Engineer": ("cloud", "terraform"),
    "Systems Engineer": ("systems", "rtos"),
}

# The eight original roles, with the exact requirement sets from the repo.
ORIGINAL_ROLES = {
    "Backend Developer": "backend",
    "Frontend Developer": "frontend",
    "Fullstack Developer": "full_stack",
    "Data Analyst": "data",
    "Machine Learning Engineer": "ai_ml",
    "AI Engineer": "ai_ml",
    "Cloud & DevOps Engineer": "cloud",
    "Digital Marketing Specialist": "marketing",
}

ORIGINAL_REQUIREMENTS = {
    "Backend Developer": {"python", "java", "fastapi", "django", "flask", "spring boot", "node.js", "express", "sql", "postgresql", "mysql", "mongodb", "redis", "api", "jwt", "oauth", "rest api", "c++", "c#", "git", "github", "linux"},
    "Frontend Developer": {"javascript", "typescript", "react", "next.js", "html", "css", "tailwind css", "bootstrap", "figma", "ui/ux", "git", "github"},
    "Fullstack Developer": {"python", "javascript", "typescript", "react", "next.js", "node.js", "express", "fastapi", "sql", "postgresql", "mongodb", "html", "css", "tailwind css", "git", "github"},
    "Data Analyst": {"sql", "excel", "power bi", "tableau", "data analysis", "data visualization", "pandas", "numpy", "python"},
    "Machine Learning Engineer": {"python", "machine learning", "deep learning", "scikit-learn", "tensorflow", "pytorch", "nlp", "llm", "rag", "agents", "pandas", "numpy", "data science"},
    "AI Engineer": {"python", "llm", "rag", "agents", "machine learning", "deep learning", "pytorch", "tensorflow", "nlp", "prompting", "api"},
    "Cloud & DevOps Engineer": {"docker", "kubernetes", "aws", "azure", "gcp", "linux", "git", "github", "deployment"},
    "Digital Marketing Specialist": {"seo", "content marketing", "digital marketing", "google analytics", "salesforce"},
}

BLUEPRINT_KEYS = {"starter_skills", "total_time", "route_options", "steps", "target_template"}
STEP_KEYS = {
    "title", "time_estimate", "timeline", "objective", "technical_skills", "soft_skills",
    "tools", "learning_resources", "certifications", "projects", "salary_india",
}


def test_every_new_role_is_scored():
    for role in NEW_ROLES:
        assert role in ml_ranker.ROLE_SKILL_REQUIREMENTS, f"{role} is not scored"
        assert ml_ranker.ROLE_SKILL_REQUIREMENTS[role], f"{role} has an empty requirement set"


def test_new_role_skills_come_from_the_vocabulary():
    vocabulary = set(ml_ranker.COMMON_SKILLS)
    for role, required in ml_ranker.ROLE_SKILL_REQUIREMENTS.items():
        unknown = set(required) - vocabulary
        assert not unknown, f"{role} requires skills outside the vocabulary: {sorted(unknown)}"


def test_each_new_role_has_its_own_skill_signature():
    for role, (_, unique_skill) in NEW_ROLES.items():
        assert unique_skill in ml_ranker.ROLE_SKILL_REQUIREMENTS[role], f"{role} is missing {unique_skill}"
        others = {
            other: skills
            for other, skills in ml_ranker.ROLE_SKILL_REQUIREMENTS.items()
            if other != role
        }
        assert all(unique_skill not in skills for skills in others.values()), (
            f"{unique_skill} also belongs to another role, so {role} has no signature"
        )


def test_each_new_role_reaches_its_own_blueprint():
    for role, (family, _) in NEW_ROLES.items():
        assert rg._detect_family(role, "IT & Software") == family, f"{role} does not reach {family}"
        assert rg._detect_family(role, "Data & Analytics") == family, f"{role} changes family with the domain"


def test_original_roles_keep_their_requirement_sets():
    for role, expected in ORIGINAL_REQUIREMENTS.items():
        assert ml_ranker.ROLE_SKILL_REQUIREMENTS[role] == expected, f"{role} requirement set changed"


def test_original_roles_keep_their_families():
    cases = [
        ("Backend Developer", "IT & Software", "backend"),
        ("Frontend Developer", "IT & Software", "frontend"),
        ("Full Stack Developer", "IT & Software", "full_stack"),
        ("Data Analyst", "Data & Analytics", "data"),
        ("Business Analyst", "Data & Analytics", "data"),
        ("Digital Marketing Specialist", "Marketing", "marketing"),
        # Pre-existing behaviour: "analyst" reaches the data family before finance.
        ("Financial Analyst", "Finance", "data"),
        ("Product Support Engineer", "HR & Ops", "product_support"),
        ("Software Engineer", "Engineering", "generic"),
        # Deliberate fixes: these four used to fall into data/generic.
        ("Machine Learning Engineer", "Data & Analytics", "ai_ml"),
        ("Cybersecurity Analyst", "IT & Software", "security"),
        ("DevOps Engineer", "IT & Software", "cloud"),
        ("Cloud & DevOps Engineer", "IT & Software", "cloud"),
    ]
    for role, domain, expected in cases:
        assert rg._detect_family(role, domain) == expected, f"{role} + {domain}"


def test_new_blueprints_are_complete():
    for family, _ in NEW_ROLES.values():
        blueprint = rg.FAMILY_BLUEPRINTS.get(family)
        assert blueprint, f"no blueprint for {family}"
        assert BLUEPRINT_KEYS <= set(blueprint), f"{family} blueprint is missing keys"
        assert len(blueprint["route_options"]) == 3, f"{family} needs three route options"
        assert sum(1 for route in blueprint["route_options"] if route.get("recommended")) == 1
        assert len(blueprint["steps"]) == 3, f"{family} needs three steps"
        for step in blueprint["steps"] + [blueprint["target_template"]]:
            assert STEP_KEYS <= set(step), f"{family} step is missing keys"
            assert step["technical_skills"] and step["salary_india"], f"{family} step is thin"


def test_new_roles_are_suggested_from_their_skills():
    cases = {
        "Cybersecurity Analyst": ["owasp", "networking", "linux", "incident response"],
        "QA/Test Engineer": ["test automation", "selenium", "api testing"],
        "Mobile App Developer": ["flutter", "android", "firebase"],
        "Data Engineer": ["airflow", "spark", "sql"],
        "Cloud Engineer": ["terraform", "kubernetes", "aws"],
        "Systems Engineer": ["embedded c", "rtos", "microcontrollers"],
        "AI/ML Engineer": ["pytorch", "transformers", "mlops"],
    }
    for role, skills in cases.items():
        ranked = ml_ranker.suggest_roles_by_skills(skills)
        assert ranked, f"no role suggested for {role} skills"
        assert ranked[0]["role"] == role, f"{role} skills suggested {ranked[0]['role']} instead"


def test_domain_fallback_covers_new_domains():
    cases = {
        "Cyber Security": "Cybersecurity Analyst",
        "QA & Testing": "QA/Test Engineer",
        "Mobile Application Development": "Mobile App Developer",
        "Data Engineering": "Data Engineer",
        "Embedded Systems": "Systems Engineer",
    }
    for domain, role in cases.items():
        ranked = ml_ranker.suggest_roles_by_skills([], domain=domain)
        assert ranked and ranked[0]["role"] == role, f"{domain} fell back to {ranked[0]['role'] if ranked else None}"
