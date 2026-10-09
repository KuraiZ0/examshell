import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from examshell.subjects import load_exercises

ROOT = Path(__file__).resolve().parent.parent


class EndToEndTest(unittest.TestCase):
    def test_full_rank04_session_with_reference_solutions(self):
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            env = dict(os.environ, EXAMSHELL_HOME=str(work / "home"),
                       PYTHONPATH=str(ROOT))
            rank = [e for e in load_exercises() if e.rank == "04"]
            levels = sorted({e.level for e in rank})
            # Pre-place every candidate file: only the drawn exercise is graded.
            for e in rank:
                d = work / "rendu" / e.name
                d.mkdir(parents=True)
                shutil.copy(e.solution_path, d / e.subject["file"])
            p = subprocess.run(
                [sys.executable, "-m", "examshell", "--rank", "04", "--seed", "3",
                 "--workdir", str(work)],
                input="grademe\n" * len(levels), capture_output=True, text=True,
                env=env, timeout=120, cwd=str(work))
            self.assertEqual(p.returncode, 0, p.stderr)
            self.assertEqual(p.stdout.count("Success!"), len(levels), p.stdout)
            self.assertIn("Final score: 100", p.stdout)
            self.assertTrue((work / "home" / "state.json").exists())


if __name__ == "__main__":
    unittest.main()
