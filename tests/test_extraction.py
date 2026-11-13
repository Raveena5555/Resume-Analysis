from app.services.extraction_service import ExtractionService
from app.services.job_service import JobService
from app.services.role_service import RoleService
from app.services.skills_catalog import extract_skills, normalize_skill

SAMPLE = """John Doe
john.doe@example.com | +91 98765 43210

SUMMARY
Backend developer with 5+ years of experience building REST APIs.

SKILLS
Python, FastAPI, PostgreSQL, Docker, ReactJS, AWS

EXPERIENCE
Senior Software Engineer at Acme Corp   Jan 2021 - Present
- Built microservices using FastAPI and PostgreSQL
Software Engineer | Beta Ltd   Jun 2018 - Dec 2020
- Developed REST APIs in Python

PROJECTS
Resume Analyzer
- RAG based app using Python and PostgreSQL

EDUCATION
B.Tech in Computer Science, XYZ University, 2018
"""


def test_extraction_basic():
    data, sections = ExtractionService().extract(SAMPLE)
    assert data.full_name == "John Doe"
    assert data.email == "john.doe@example.com"
    assert data.phone and "98765" in data.phone
    assert data.total_exp_years == 5
    assert data.current_company == "Acme Corp"
    assert data.current_title == "Senior Software Engineer"
    assert {"Python", "FastAPI", "PostgreSQL", "Docker", "React", "AWS"} <= set(data.skills)
    assert data.projects and data.projects[0]["name"] == "Resume Analyzer"
    assert data.education and "B.Tech" in data.education[0]
    assert "experience" in sections


def test_skill_normalisation():
    assert normalize_skill("ReactJS") == "React"
    assert "C++" in extract_skills("Worked with C++ and Java")
    assert "JavaScript" not in extract_skills("I know Java")


def test_job_analysis():
    must, nice, exp = JobService.analyze(
        "Need 4+ years experience in Python, FastAPI and PostgreSQL. Nice to have: Docker, Kubernetes.")
    assert {"Python", "FastAPI", "PostgreSQL"} <= set(must)
    assert {"Docker", "Kubernetes"} <= set(nice)
    assert exp == 4


def test_role_suggestion():
    role, req = RoleService().suggest(["Python", "FastAPI", "PostgreSQL", "Docker", "SQL"])
    assert role and req["missing"]
