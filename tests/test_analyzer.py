"""Unit tests for Pause's deterministic ATS and bullet-pruning analyzer."""

import unittest
from src.analyzer import analyze_compatibility, extract_skills, split_jd_priority

SAMPLE_JD = (
    "Data Engineer\n"
    "Required Qualifications:\n"
    "- Strong experience with Python, SQL, and PostgreSQL.\n"
    "- Experience building ETL pipelines and Docker containers.\n"
    "Preferred Qualifications:\n"
    "- Familiarity with AWS and Apache Airflow is a plus."
)

SAMPLE_CV = (
    "Saschia Mutongoza | melbourne@example.com | https://github.com"
    "Technical Skills\n"
    "Python, Postgres, SQL, Docker, Git\n"
    "Experience\n"
    "- Engineered automated ETL pipelines in Python and PostgreSQL ingesting 780 postings daily.\n"
    "- Containerised backend services with Docker and tested endpoints via pytest.\n"
    "- Served coffee and managed cash register shifts during weekend cafe rush."
)

class TestPauseAnalyzer(unittest.TestCase):
    def test_alias_canonicalisation(self):
        self.assertEqual(extract_skills("Built services with Postgres, K8s, and PySpark."), {"PostgreSQL", "Kubernetes", "Apache Spark"})

    def test_required_vs_preferred_split(self):
        req, pref = split_jd_priority(SAMPLE_JD)
        self.assertIn("PostgreSQL", req)
        self.assertIn("AWS", pref)
        self.assertNotIn("AWS", req)

    def test_bullet_pruning_flags_irrelevant_experience(self):
        res = analyze_compatibility(SAMPLE_CV, SAMPLE_JD)
        self.assertGreater(res["overall_score"], 50.0)
        pruned = [b["bullet"] for b in res["bullets"] if b["verdict"] == "Prune / Condense"]
        self.assertTrue(any("coffee" in b.lower() for b in pruned))

if __name__ == "__main__":
    unittest.main()
