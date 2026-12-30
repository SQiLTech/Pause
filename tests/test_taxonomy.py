import unittest
from src.taxonomy import extract_skills

class ExtractSkillsTest(unittest.TestCase):
    def test_sentence_final_and_plural_skills(self):
        self.assertEqual(extract_skills("I use Python."), {"Python"})
        self.assertEqual(extract_skills("Designed REST APIs for internal tools."), {"REST APIs"})

    def test_false_positive_ordinary_words_and_rd(self):
        prose = "We help teams go above and beyond and excel at teamwork in R&D."
        self.assertEqual(extract_skills(prose), set())
        self.assertEqual(extract_skills("Built microservices in Go and dashboards in Excel and R."), {"Go", "Excel", "R"})

if __name__ == "__main__":
    unittest.main()
