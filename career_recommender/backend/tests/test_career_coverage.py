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
    "Systems Engineer": ("systems", "operating systems"),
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
        for other, skills in ml_ranker.ROLE_SKILL_REQUIREMENTS.items():
            if other != role:
                assert skills != ml_ranker.ROLE_SKILL_REQUIREMENTS[role], f"{role} and {other} share one set"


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


# ---------------------------------------------------------------------------
# Electronics & Communication department coverage (added 2026-12-17)
# ---------------------------------------------------------------------------

ECE_ROLES = {
    "VLSI Design Engineer": ("vlsi", "vhdl"),
    "Physical Design Engineer": ("vlsi", "place and route"),
    "Design Verification Engineer": ("vlsi", "uvm"),
    "VLSI Test / DFT Engineer": ("vlsi", "scan insertion"),
    "Analog / Mixed-Signal Design Engineer": ("vlsi", "cadence virtuoso"),
    "Embedded Systems Engineer": ("embedded_hardware", "freertos"),
    "IoT Engineer": ("embedded_hardware", "mqtt"),
    "Hardware / PCB Design Engineer": ("embedded_hardware", "kicad"),
    "Automotive Electronics / ECU Engineer": ("embedded_hardware", "autosar"),
    "Robotics & Automation Engineer": ("embedded_hardware", "plc"),
    "RF / Antenna Design Engineer": ("telecom", "ads (keysight)"),
    "Signal Processing (DSP) Engineer": ("telecom", "gnuradio"),
    "Telecom / Network Engineer": ("telecom", "optical networks"),
    "Satellite & Space Communication Engineer": ("telecom", "satellite communication"),
    "Power Electronics Engineer": ("embedded_hardware", "dc-dc converters"),
    "Semiconductor Process / Fabrication Engineer": ("semiconductor_fab", "wafer processing"),
}

ECE_FAMILIES = {"vlsi", "embedded_hardware", "telecom", "semiconductor_fab"}


def test_every_ece_role_is_scored():
    for role in ECE_ROLES:
        assert role in ml_ranker.ROLE_SKILL_REQUIREMENTS, f"{role} is not scored"
        assert len(ml_ranker.ROLE_SKILL_REQUIREMENTS[role]) >= 10, f"{role} has too few skills"


def test_ece_role_skills_come_from_the_vocabulary():
    for role, skills in ml_ranker.ROLE_SKILL_REQUIREMENTS.items():
        if role not in ECE_ROLES:
            continue
        unknown = {skill for skill in skills if skill not in ml_ranker.COMMON_SKILLS}
        assert not unknown, f"{role} requires skills outside the vocabulary: {sorted(unknown)}"


def test_each_ece_role_has_its_own_skill_signature():
    for role, (_, signature) in ECE_ROLES.items():
        assert signature in ml_ranker.ROLE_SKILL_REQUIREMENTS[role], f"{role} is missing {signature}"
        for other, skills in ml_ranker.ROLE_SKILL_REQUIREMENTS.items():
            if other != role:
                assert skills != ml_ranker.ROLE_SKILL_REQUIREMENTS[role], f"{role} and {other} share one set"


def test_each_ece_role_reaches_its_own_blueprint():
    for role, (family, _) in ECE_ROLES.items():
        assert rg._detect_family(role, "Electronics & Communication") == family, role


def test_existing_roles_keep_their_families_with_the_ece_keywords():
    # The ECE keyword groups sit first, so prove they do not capture older roles.
    cases = [
        ("Cybersecurity Analyst", "IT & Software", "security"),
        ("Systems Engineer", "IT & Software", "systems"),
        ("Backend Developer", "IT & Software", "backend"),
        ("Data Engineer", "Data & Analytics", "data_engineering"),
        ("Cloud Engineer", "IT & Software", "cloud"),
        ("QA/Test Engineer", "IT & Software", "qa"),
        ("Mobile App Developer", "IT & Software", "mobile"),
        ("Business Analyst", "Data & Analytics", "data"),
        ("Product Support Engineer", "HR & Ops", "product_support"),
    ]
    for role, domain, expected in cases:
        assert rg._detect_family(role, domain) == expected, f"{role} moved to {rg._detect_family(role, domain)}"


def test_ece_blueprints_are_complete():
    for family in ECE_FAMILIES:
        blueprint = rg.FAMILY_BLUEPRINTS.get(family)
        assert blueprint, f"no blueprint for {family}"
        assert BLUEPRINT_KEYS <= set(blueprint), f"{family} blueprint is missing keys"
        assert len(blueprint["route_options"]) == 3, f"{family} needs three route options"
        assert sum(1 for route in blueprint["route_options"] if route.get("recommended")) == 1
        assert len(blueprint["steps"]) >= 5, f"{family} needs at least five steps"
        for step in blueprint["steps"] + [blueprint["target_template"]]:
            assert STEP_KEYS <= set(step), f"{family} step is missing keys"
            assert step["technical_skills"] and step["certifications"], f"{family} step is thin"
            assert step["salary_india"].startswith("INR "), f"{family} step has no India salary band"


def test_ece_roadmap_builds_end_to_end():
    roadmap = rg.generate_learning_roadmap(
        "VLSI Design Engineer",
        ["uvm", "static timing analysis"],
        "Electronics & Communication",
        "job",
        ["verilog", "c"],
    )
    assert roadmap["target_role"]
    assert len(roadmap["steps"]) == len(rg.FAMILY_BLUEPRINTS["vlsi"]["steps"]) + 1
    assert len(roadmap["route_options"]) == 3
    assert roadmap["steps"][0]["technical_skills"]


def test_ece_roles_are_suggested_from_their_skills():
    cases = {
        "VLSI Design Engineer": ["verilog", "systemverilog", "synthesis", "static timing analysis"],
        "Design Verification Engineer": ["systemverilog", "uvm", "testbench"],
        "Embedded Systems Engineer": ["freertos", "embedded linux", "can bus", "embedded c"],
        "IoT Engineer": ["mqtt", "lorawan", "bluetooth low energy"],
        "Hardware / PCB Design Engineer": ["pcb design", "kicad", "schematic capture"],
        "RF / Antenna Design Engineer": ["antenna design", "hfss", "rf design"],
        "Telecom / Network Engineer": ["telecom networks", "tcp/ip", "5g"],
        "Power Electronics Engineer": ["power electronics", "dc-dc converters", "motor control"],
    }
    for role, skills in cases.items():
        ranked = ml_ranker.suggest_roles_by_skills(skills)
        assert ranked, f"no role suggested for {role} skills"
        assert ranked[0]["role"] == role, f"{role} skills suggested {ranked[0]['role']} instead"


def test_ece_domain_fallback():
    ranked = ml_ranker.suggest_roles_by_skills([], domain="Electronics & Communication")
    assert ranked, "an ECE profile with no skills got no suggestions"
    assert ranked[0]["role"] in ECE_ROLES, ranked[0]["role"]


def test_ece_companies_point_at_real_careers_pages():
    import job_api

    by_name = {company["name"]: company for company in job_api.CURATED_COMPANIES}
    for name in ["Bosch India", "Analog Devices India", "Nokia India", "Ericsson India"]:
        assert name in by_name, f"{name} is missing"
        assert by_name[name]["careers_url"].startswith("https://"), name
        assert by_name[name]["role_keywords"], f"{name} has no hiring keywords"
    urls = [company["careers_url"] for company in job_api.CURATED_COMPANIES]
    assert len(urls) == len(set(urls)), "duplicate careers URL"
    assert all(url.startswith("https://") for url in urls)


def test_ece_job_titles_keep_their_acronyms():
    import job_api

    assert job_api._title_case_role("VLSI Test / DFT Engineer") == "VLSI Test / DFT Engineer"
    assert job_api._title_case_role("IoT Engineer") == "IoT Engineer"
    assert job_api._title_case_role("RF / Antenna Design Engineer") == "RF / Antenna Design Engineer"


# ---------------------------------------------------------------------------
# Electrical, mechanical, civil and the newer software roles (2026-12-17 stage 1)
# ---------------------------------------------------------------------------

STAGE1_ROLES = {
    # Electrical / EEE
    "Electrical Design Engineer": ("electrical", "Electrical / EEE"),
    "Power Systems Engineer": ("electrical", "Electrical / EEE"),
    "Control Systems Engineer": ("electrical", "Electrical / EEE"),
    "Renewable / Solar Energy Engineer": ("electrical", "Electrical / EEE"),
    "Electrical Maintenance Engineer": ("electrical", "Electrical / EEE"),
    "EV / Battery Engineer": ("electrical", "Electrical / EEE"),
    # Mechanical
    "Mechanical Design Engineer": ("mechanical", "Mechanical"),
    "CAD/CAM Engineer": ("mechanical", "Mechanical"),
    "Manufacturing / Production Engineer": ("mechanical", "Mechanical"),
    "Thermal Engineer": ("mechanical", "Mechanical"),
    "Automobile Engineer": ("mechanical", "Mechanical"),
    "HVAC Engineer": ("mechanical", "Mechanical"),
    # Civil
    "Site Engineer": ("civil", "Civil"),
    "Structural Design Engineer": ("civil", "Civil"),
    "Quantity Surveyor": ("civil", "Civil"),
    "Transportation Engineer": ("civil", "Civil"),
    "Water Resources Engineer": ("civil", "Civil"),
    # IT & Software additions
    "MLOps Engineer": ("ai_ml", "IT & Software"),
    "GenAI / LLM Engineer": ("ai_ml", "IT & Software"),
    "Data Scientist": ("ai_ml", "IT & Software"),
    "Site Reliability Engineer": ("cloud", "IT & Software"),
    "Platform Engineer": ("cloud", "IT & Software"),
    "Cloud Security Engineer": ("security", "IT & Software"),
    "Prompt Engineer": ("ai_ml", "IT & Software"),
    # Electronics & Communication addition
    "Drone / UAV Engineer": ("embedded_hardware", "Electronics & Communication"),
}

STAGE1_FAMILIES = {"electrical", "mechanical", "civil"}


def test_stage1_roles_are_scored_with_real_skills():
    for role in STAGE1_ROLES:
        assert role in ml_ranker.ROLE_SKILL_REQUIREMENTS, f"{role} is not scored"
        skills = ml_ranker.ROLE_SKILL_REQUIREMENTS[role]
        assert len(skills) >= 10, f"{role} has too few skills"
        unknown = {skill for skill in skills if skill not in ml_ranker.COMMON_SKILLS}
        assert not unknown, f"{role} requires skills outside the vocabulary: {sorted(unknown)}"


def test_stage1_roles_reach_a_working_blueprint():
    for role, (family, domain) in STAGE1_ROLES.items():
        assert rg._detect_family(role, domain) == family, f"{role} routed to {rg._detect_family(role, domain)}"
        assert family in rg.FAMILY_BLUEPRINTS, f"no blueprint for {family}"
        roadmap = rg.generate_learning_roadmap(role, ["communication"], domain, "job", ["python"])
        assert roadmap["steps"], f"{role} produced an empty roadmap"
        assert roadmap["target_role"] == role


def test_stage1_blueprints_are_complete():
    for family in STAGE1_FAMILIES:
        blueprint = rg.FAMILY_BLUEPRINTS[family]
        assert BLUEPRINT_KEYS <= set(blueprint), f"{family} blueprint is missing keys"
        assert len(blueprint["route_options"]) == 3, f"{family} needs three routes"
        assert sum(1 for route in blueprint["route_options"] if route.get("recommended")) == 1
        assert len(blueprint["steps"]) >= 5, f"{family} needs at least five steps"
        for step in blueprint["steps"] + [blueprint["target_template"]]:
            assert STEP_KEYS <= set(step), f"{family} step is missing keys"
            assert step["technical_skills"] and step["certifications"] and step["projects"]
            assert step["salary_india"].startswith("INR "), f"{family} step has no India salary band"


def test_stage1_skill_families_exist_for_gap_analysis():
    names = {group["name"] for group in ml_ranker.SKILL_FAMILY_GROUPS}
    for expected in ["Electrical & Energy", "Mechanical & Manufacturing", "Civil & Construction"]:
        assert expected in names, f"{expected} skill family is missing"
    for role in STAGE1_ROLES:
        for skill in ml_ranker.ROLE_SKILL_REQUIREMENTS[role]:
            assert skill in ml_ranker.SKILL_TO_FAMILY, f"{skill} from {role} has no skill family"


def test_stage1_domain_fallbacks():
    cases = {
        "Electrical / EEE": "electrical",
        "Mechanical": "mechanical",
        "Civil": "civil",
    }
    for domain, family in cases.items():
        ranked = ml_ranker.suggest_roles_by_skills([], domain=domain)
        assert ranked, f"{domain} returned no suggestions"
        assert rg._detect_family(ranked[0]["role"], domain) == family, f"{domain} fell back to {ranked[0]['role']}"


def test_stage1_roles_are_suggested_from_their_skills():
    cases = {
        "Electrical Design Engineer": ["electrical design", "etap", "switchgear"],
        "Power Systems Engineer": ["power systems", "load flow analysis", "fault analysis"],
        "Renewable / Solar Energy Engineer": ["solar pv", "pv system design", "inverter"],
        "Mechanical Design Engineer": ["mechanical design", "solidworks", "gd&t"],
        "HVAC Engineer": ["hvac design", "heat load calculation", "chillers"],
        "Structural Design Engineer": ["structural design", "staad pro", "etabs"],
        "Quantity Surveyor": ["quantity surveying", "boq preparation", "rate analysis"],
        "MLOps Engineer": ["mlops", "mlflow", "model deployment"],
        "Prompt Engineer": ["prompt engineering", "guardrails", "evaluation"],
        "Drone / UAV Engineer": ["uav", "flight controller", "propulsion"],
    }
    for role, skills in cases.items():
        ranked = ml_ranker.suggest_roles_by_skills(skills)
        assert ranked and ranked[0]["role"] == role, f"{role} skills suggested {ranked[0]['role'] if ranked else None}"
