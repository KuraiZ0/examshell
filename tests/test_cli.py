import io
import os
import tempfile
import unittest
from pathlib import Path

from examshell.cli import main


class CliTest(unittest.TestCase):
    def setUp(self):
        self.home = tempfile.mkdtemp()
        os.environ["EXAMSHELL_HOME"] = self.home
        self.work = tempfile.mkdtemp()

    def tearDown(self):
        del os.environ["EXAMSHELL_HOME"]

    def call(self, argv, stdin=""):
        out = io.StringIO()
        code = main(argv + ["--workdir", self.work], stdin=io.StringIO(stdin), stdout=out)
        return code, out.getvalue()

    def test_list_shows_all_ranks(self):
        code, out = self.call(["list"])
        self.assertEqual(code, 0)
        for rank in ("03", "04", "05"):
            self.assertIn(f"rank{rank}", out)

    def test_exam_with_rank_option(self):
        code, out = self.call(["--rank", "04", "--seed", "1"], "quit\n")
        self.assertEqual(code, 0)
        self.assertIn("Assignment name", out)
        self.assertIn("Final score", out)

    def test_exam_asks_for_rank(self):
        code, out = self.call(["--seed", "1"], "04\nquit\n")
        self.assertEqual(code, 0)
        self.assertIn("Assignment name", out)

    def test_invalid_rank_input(self):
        code, out = self.call([], "99\n")
        self.assertEqual(code, 2)
        self.assertIn("Invalid rank", out)

    def test_eof_on_rank_prompt(self):
        code, out = self.call([], "")
        self.assertEqual(code, 2)
        self.assertIn("Invalid rank", out)

    def test_practice_named_exercise_and_french(self):
        code, out = self.call(["practice", "py_merge_sorted_lists", "--lang", "fr"], "quit\n")
        self.assertEqual(code, 0)
        self.assertIn("py_merge_sorted_lists", out)

    def test_practice_without_prefix(self):
        code, out = self.call(["practice", "merge_sorted_lists"], "quit\n")
        self.assertEqual(code, 0)
        self.assertIn("py_merge_sorted_lists", out)

    def test_practice_random_in_rank(self):
        code, out = self.call(["practice", "--rank", "03", "--seed", "2"], "quit\n")
        self.assertEqual(code, 0)
        self.assertIn("Assignment name", out)

    def test_practice_unknown_exercise(self):
        code, out = self.call(["practice", "nope"])
        self.assertEqual(code, 2)
        self.assertIn("Unknown exercise", out)

    def test_list_count(self):
        code, out = self.call(["list"])
        self.assertEqual(sum(1 for l in out.splitlines() if l.startswith("  L")), 28)


if __name__ == "__main__":
    unittest.main()
