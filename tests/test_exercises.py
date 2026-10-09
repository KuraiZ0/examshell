import unittest

from examshell.grader import grade
from examshell.subjects import function_name, load_exercises

REQUIRED = ("level", "difficulty", "name", "file", "description", "signature", "examples", "forbidden")


class ExercisesTest(unittest.TestCase):
    def test_all_exercises(self):
        exercises = load_exercises()
        self.assertGreater(len(exercises), 0)
        for e in exercises:
            with self.subTest(e.key):
                for k in REQUIRED:
                    self.assertIn(k, e.subject)
                self.assertIn("en", e.subject["description"])
                function_name(e.subject["signature"])
                self.assertTrue(e.solution_path.exists(), "missing solution.py")
                r = grade(e.subject, e.solution_path,
                          solution=e.solution_path,
                          gen=e.gen_path if e.has_gen else None)
                self.assertTrue(r.passed, f"{r.layer}: {r.details}")

    def test_expected_counts(self):
        counts = {}
        for e in load_exercises():
            counts[e.rank] = counts.get(e.rank, 0) + 1
        self.assertEqual(counts, {"03": 14, "04": 7, "05": 7})


if __name__ == "__main__":
    unittest.main()
