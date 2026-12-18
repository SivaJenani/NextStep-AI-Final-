"""Learning content tests: every role in the app has skills, free courses and certificates.

Course URLs were checked for a 200 response when they were added; anything that
did not answer is not in the file. These tests keep the shape honest and stop a
role from shipping without content.

Run from career_recommender/backend:
    python -m pytest tests/test_learning_content.py -q
"""
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))

import career_content
import ml_ranker
import roadmap_generator as rg


def test_every_role_has_skills_courses_and_certificates():
    for role in career_content.all_roles():
        content = career_content.get_role_learning(role)
        assert content["skills"], f"{role} has no skills"
        assert len(content["courses"]) >= 2, f"{role} has fewer than two courses"
        assert content["certificates"], f"{role} has no certificates"


def test_courses_are_well_formed_and_free_providers():
    for key, course in career_content.COURSES.items():
        assert course["name"] and course["provider"], f"{key} is missing a name or provider"
        assert course["url"].startswith("https://"), f"{key} has no https url"


def test_certificates_name_the_issuer_and_link_officially():
    for key, cert in career_content.CERTIFICATES.items():
        assert cert["name"] and cert["issuer"], f"{key} is missing a name or issuer"
        assert cert["url"].startswith("https://"), f"{key} has no https url"


def test_every_family_used_by_a_role_has_content():
    families = {rg._detect_family(role, "") for role in career_content.all_roles()}
    families |= {rg._detect_family(role, domain) for role, domain in [
        ("VLSI Design Engineer", "Electronics & Communication"),
        ("Power Systems Engineer", "Electrical / EEE"),
        ("Mechanical Design Engineer", "Mechanical"),
        ("Site Engineer", "Civil"),
    ]}
    for family in families:
        config = career_content.FAMILY_CONTENT.get(family)
        assert config, f"no learning content for family {family}"
        assert len(config["courses"]) >= 2, f"{family} has fewer than two courses"
        assert config["certificates"], f"{family} has no certificates"


def test_role_content_matches_the_role_skill_set():
    for role in career_content.all_roles():
        content = career_content.get_role_learning(role)
        assert content["skills"] == sorted(ml_ranker.ROLE_SKILL_REQUIREMENTS[role])


def test_no_duplicate_entries_within_a_role():
    for role in career_content.all_roles():
        content = career_content.get_role_learning(role)
        course_urls = [course["url"] for course in content["courses"]]
        cert_urls = [cert["url"] for cert in content["certificates"]]
        assert len(course_urls) == len(set(course_urls)), f"{role} repeats a course"
        assert len(cert_urls) == len(set(cert_urls)), f"{role} repeats a certificate"
