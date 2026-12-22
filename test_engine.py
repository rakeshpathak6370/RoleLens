import unittest
from engine import analyze, detect


class ReviewTests(unittest.TestCase):
    def test_word_boundaries(self):
        self.assertEqual(detect("JavaScript MySQL"), ["JavaScript", "MySQL"])

    def test_custom(self):
        r = analyze(
            "I used Python and Python again to automate reports",
            "Python, Django",
            "Custom job",
        )
        self.assertEqual(r["current"]["score"], 50)
        self.assertIn("automate", r["evidence"]["Python"])
        self.assertEqual(len(r["ranking"]), 12)

    def test_no_terms(self):
        with self.assertRaises(ValueError):
            analyze(
                "I am a student interested in data science",
                "Friendly atmosphere",
                "Custom job",
            )

    def test_preset(self):
        r = analyze(
            "Python SQL REST APIs Git FastAPI PostgreSQL pytest for project",
            "",
            "Backend Developer",
        )
        self.assertEqual(r["current"]["score"], 70)
        self.assertEqual(r["current"]["missing"], ["Docker", "Linux", "Redis"])

    def test_empty(self):
        with self.assertRaises(ValueError):
            analyze("", "", "Data Analyst")

    def test_prefer_project(self):
        r = analyze(
            "Skills: Python, Git\nBuilt a Python dashboard for my college project.",
            "",
            "Backend Developer",
        )
        self.assertTrue(r["evidence"]["Python"].startswith("Built"))

    def test_coverage(self):
        from engine import roles

        for name, skills in roles.items():
            r = analyze(
                "I built a student project with these tools: " + skills, "", name
            )
            self.assertEqual(r["current"]["score"], 100)
            self.assertEqual(r["tasks"][0][0], "Show depth")

    def test_missing_skill_plan(self):
        r = analyze(
            "I built a Python application for my college students",
            "Python Docker",
            "Custom job",
        )
        self.assertIn("Dockerfile", r["tasks"][0][1])


if __name__ == "__main__":
    unittest.main()
