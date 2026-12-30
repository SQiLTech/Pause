"""Domain skill aliases, ATS section headers, and impact verb rules for Pause.

Centralising these dictionaries keeps the scoring engine deterministic and
traceable to explicit terms. Industry shorthand maps to canonical names so
candidates are not penalised for standard abbreviations.
"""

import re
from typing import Dict, Pattern, Set

SKILL_ALIASES: Dict[str, str] = {
    "python": "Python",
    "sql": "SQL",
    "postgresql": "PostgreSQL",
    "postgres": "PostgreSQL",
    "mysql": "MySQL",
    "sqlite": "SQLite",
    "mongodb": "MongoDB",
    "redis": "Redis",
    "snowflake": "Snowflake",
    "bigquery": "BigQuery",
    "pandas": "Pandas",
    "numpy": "NumPy",
    "scikit-learn": "scikit-learn",
    "sklearn": "scikit-learn",
    "pytorch": "PyTorch",
    "tensorflow": "TensorFlow",
    "spark": "Apache Spark",
    "pyspark": "Apache Spark",
    "airflow": "Apache Airflow",
    "dbt": "dbt",
    "kafka": "Apache Kafka",
    "javascript": "JavaScript",
    "js": "JavaScript",
    "typescript": "TypeScript",
    "ts": "TypeScript",
    "react": "React",
    "node.js": "Node.js",
    "nodejs": "Node.js",
    "fastapi": "FastAPI",
    "django": "Django",
    "flask": "Flask",
    "java": "Java",
    "c++": "C++",
    "c#": "C#",
    "go": "Go",
    "golang": "Go",
    "rust": "Rust",
    "r": "R",
    "aws": "AWS",
    "amazon web services": "AWS",
    "azure": "Azure",
    "gcp": "GCP",
    "google cloud": "GCP",
    "docker": "Docker",
    "kubernetes": "Kubernetes",
    "k8s": "Kubernetes",
    "terraform": "Terraform",
    "ci/cd": "CI/CD",
    "github actions": "GitHub Actions",
    "git": "Git",
    "linux": "Linux",
    "bash": "Bash",
    "power bi": "Power BI",
    "tableau": "Tableau",
    "excel": "Excel",
    "rest api": "REST APIs",
    "rest apis": "REST APIs",
    "restful": "REST APIs",
    "graphql": "GraphQL",
    "etl": "ETL Pipelines",
    "data modeling": "Data Modeling",
    "data modelling": "Data Modeling",
    "unit testing": "Unit Testing",
    "pytest": "Unit Testing",
    "unittest": "Unit Testing",
}

STRONG_ACTION_VERBS = {
    "architected", "automated", "built", "collaborated", "consolidated", "created", "debugged",
    "decreased", "deployed", "designed", "developed", "engineered", "eliminated",
    "enhanced", "established", "evaluated", "executed", "extracted", "implemented",
    "improved", "increased", "integrated", "launched", "led", "migrated",
    "modeled", "modelled", "normalised", "normalized", "optimised", "optimized",
    "orchestrated", "performed", "processed", "published", "reduced", "refactored", "scaled",
    "shipped", "streamlined", "structured", "tested", "trained", "validated",
}

STANDARD_SECTION_HEADERS = {
    "experience", "work experience", "employment", "projects", "technical projects",
    "education", "skills", "technical skills", "summary", "certifications",
}

# These are also everyday words, so capitalisation has to match.
# Known limitations:
# - Sentence-initial "Go" or "Excel" can still false-match.
# - Words like "react", "spark", and "flask" can still match ordinary English prose.
# - Middle initials such as "John R. Smith" will match as R.
CASE_SENSITIVE = {"r": "R", "go": "Go", "excel": "Excel"}


def build_skill_patterns() -> Dict[str, Pattern[str]]:
    """Compile one bounded regex for each skill alias."""
    compiled: Dict[str, Pattern[str]] = {}
    for alias in SKILL_ALIASES:
        exact = CASE_SENSITIVE.get(alias)
        token = re.escape(exact or alias)
        flags = 0 if exact else re.IGNORECASE
        # A full stop may end a sentence, but not sit inside a name
        pattern = (
            r"(?<![A-Za-z0-9_+#.&])"
            + token
            + r"(?![A-Za-z0-9_+#&]|\.[A-Za-z0-9])"
        )
        compiled[alias] = re.compile(pattern, flags)
    return compiled


SKILL_PATTERNS = build_skill_patterns()


def extract_skills(text: str) -> Set[str]:
    """Return the canonical names of all skills found in the text."""
    return {
        SKILL_ALIASES[alias]
        for alias, pattern in SKILL_PATTERNS.items()
        if pattern.search(text)
    }

