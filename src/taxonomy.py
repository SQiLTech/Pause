"""Domain skill aliases, ATS section headers, and impact verb rules for Pause.

Why centralise these dictionaries?
When a recruiter or candidate inspects a compatibility score, every point must be
traceable to an explicit rule rather than an opaque model weight. Mapping shorthand
like Postgres or K8s to canonical tokens prevents false-negative skill gaps.
"""

import re
from typing import Dict, Pattern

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
    "architected", "automated", "built", "consolidated", "created", "debugged",
    "decreased", "deployed", "designed", "developed", "engineered", "eliminated",
    "enhanced", "established", "evaluated", "executed", "extracted", "implemented",
    "improved", "increased", "integrated", "launched", "led", "migrated",
    "modeled", "modelled", "normalised", "normalized", "optimised", "optimized",
    "orchestrated", "processed", "published", "reduced", "refactored", "scaled",
    "shipped", "streamlined", "structured", "tested", "trained", "validated",
}

STANDARD_SECTION_HEADERS = {
    "experience", "work experience", "employment", "projects", "technical projects",
    "education", "skills", "technical skills", "summary", "certifications",
}

def build_skill_patterns() -> Dict[str, Pattern[str]]:
    """Compile boundary-safe regular expressions for all canonical skill aliases."""
    compiled: Dict[str, Pattern[str]] = {}
    for raw_alias in sorted(SKILL_ALIASES.keys(), key=len, reverse=True):
        escaped = re.escape(raw_alias)
        # Enforce uppercase R so common English prose does not trigger false matches
        flags = 0 if raw_alias == "r" else re.IGNORECASE
        token = "R" if raw_alias == "r" else escaped
        pattern_str = r"(?<![A-Za-z0-9_+#.])" + token + r"(?![A-Za-z0-9_+#.])"
        compiled[raw_alias] = re.compile(pattern_str, flags)
    return compiled
