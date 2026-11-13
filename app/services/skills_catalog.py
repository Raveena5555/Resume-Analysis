"""Skill dictionary used for normalisation (ReactJS -> React) and keyword matching."""
import re

_CATALOG: dict[str, list[str]] = {
    "Python": ["python"], "Java": ["java"], "JavaScript": ["javascript", "ecmascript", "es6"],
    "TypeScript": ["typescript"], "C#": ["c#"], "C++": ["c++"], "Go": ["golang"], "PHP": ["php"],
    "SQL": ["sql"], "PostgreSQL": ["postgresql", "postgres"], "MySQL": ["mysql"], "MongoDB": ["mongodb", "mongo db"],
    "Redis": ["redis"], "Elasticsearch": ["elasticsearch"], "SQLAlchemy": ["sqlalchemy"], "Hibernate": ["hibernate"],
    "React": ["react", "reactjs", "react.js", "react js"], "Next.js": ["next.js", "nextjs"],
    "Angular": ["angular", "angularjs"], "Vue": ["vue", "vuejs", "vue.js"], "Redux": ["redux"],
    "HTML": ["html", "html5"], "CSS": ["css", "css3"], "Tailwind CSS": ["tailwind", "tailwindcss", "tailwind css"],
    "Node.js": ["node.js", "nodejs", "node js"], "Express": ["express.js", "expressjs"],
    "FastAPI": ["fastapi", "fast api"], "Django": ["django"], "Flask": ["flask"],
    "Spring Boot": ["spring boot", "springboot"], "Spring": ["spring framework"], ".NET": [".net", "dotnet", "asp.net"],
    "REST API": ["rest api", "rest apis", "restful", "restful api", "restful apis", "rest-api"],
    "GraphQL": ["graphql"], "Microservices": ["microservices", "microservice"],
    "Kafka": ["kafka"], "RabbitMQ": ["rabbitmq"],
    "Docker": ["docker"], "Kubernetes": ["kubernetes", "k8s"], "AWS": ["aws", "amazon web services"],
    "Azure": ["azure"], "GCP": ["gcp", "google cloud"], "Terraform": ["terraform"], "Jenkins": ["jenkins"],
    "Git": ["git"], "GitHub Actions": ["github actions"], "CI/CD": ["ci/cd", "cicd", "ci cd"], "Linux": ["linux"],
    "Pandas": ["pandas"], "NumPy": ["numpy"], "Scikit-learn": ["scikit-learn", "sklearn", "scikit learn"],
    "TensorFlow": ["tensorflow"], "PyTorch": ["pytorch"], "Machine Learning": ["machine learning"],
    "Deep Learning": ["deep learning"], "NLP": ["nlp", "natural language processing"],
    "LLM": ["llm", "llms", "large language models"], "RAG": ["rag", "retrieval augmented generation", "retrieval-augmented generation"],
    "LangChain": ["langchain"], "Spark": ["apache spark", "pyspark"], "Hadoop": ["hadoop"], "Airflow": ["airflow"],
    "Power BI": ["power bi", "powerbi"], "Tableau": ["tableau"], "Excel": ["ms excel", "microsoft excel", "advanced excel"],
    "Selenium": ["selenium"], "Pytest": ["pytest"], "JUnit": ["junit"], "Cypress": ["cypress"], "Playwright": ["playwright"],
    "Postman": ["postman"], "Agile": ["agile"], "Scrum": ["scrum"], "JIRA": ["jira"],
}

_LB, _LA = r"(?<![A-Za-z0-9+#])", r"(?![A-Za-z0-9+#])"

_PATTERNS: list[tuple[str, re.Pattern]] = []
_ALIAS_TO_CANON: dict[str, str] = {}
for canon, aliases in _CATALOG.items():
    all_aliases = {canon.lower(), *aliases}
    for a in all_aliases:
        _ALIAS_TO_CANON[a] = canon
    pattern = "|".join(re.escape(a) for a in sorted(all_aliases, key=len, reverse=True))
    _PATTERNS.append((canon, re.compile(f"{_LB}(?:{pattern}){_LA}", re.IGNORECASE)))


def extract_skills(text: str) -> list[str]:
    """Return canonical skills found in text (catalog order)."""
    return [canon for canon, pat in _PATTERNS if pat.search(text or "")]


def normalize_skill(skill: str) -> str:
    s = (skill or "").strip()
    return _ALIAS_TO_CANON.get(s.lower(), s)


def normalize_skills(skills: list[str]) -> list[str]:
    seen, out = set(), []
    for s in skills or []:
        n = normalize_skill(s)
        if n and n.lower() not in seen:
            seen.add(n.lower())
            out.append(n)
    return out


# "Current major requirements" per target role (used for suggested role + gap analysis)
ROLE_REQUIREMENTS: dict[str, list[str]] = {
    "Backend Developer": ["Python", "Java", "Node.js", "SQL", "PostgreSQL", "REST API", "Docker", "Git", "Microservices", "Redis"],
    "Full Stack Developer": ["JavaScript", "TypeScript", "React", "Node.js", "HTML", "CSS", "SQL", "REST API", "Git", "Docker"],
    "Frontend Developer": ["JavaScript", "TypeScript", "React", "HTML", "CSS", "Redux", "Git", "REST API", "Tailwind CSS", "Next.js"],
    "Data Scientist": ["Python", "Pandas", "NumPy", "Scikit-learn", "Machine Learning", "SQL", "TensorFlow", "PyTorch", "Deep Learning", "Tableau"],
    "AI / ML Engineer": ["Python", "PyTorch", "TensorFlow", "Machine Learning", "Deep Learning", "NLP", "LLM", "RAG", "Docker", "FastAPI"],
    "Data Engineer": ["Python", "SQL", "Spark", "Airflow", "Kafka", "AWS", "PostgreSQL", "Docker", "Hadoop", "Git"],
    "DevOps Engineer": ["Docker", "Kubernetes", "AWS", "Terraform", "Jenkins", "CI/CD", "Linux", "Git", "GitHub Actions", "Python"],
    "QA / Test Engineer": ["Selenium", "Pytest", "JUnit", "Cypress", "Playwright", "Postman", "SQL", "Agile", "JIRA", "REST API"],
}
