import io
import json
import random
import tempfile
import unittest
from unittest import mock
from pathlib import Path

from examshell.session import Session
from examshell.shell import ExamShell
from examshell.state import Store
from examshell.subjects import Exercise


def make_exercise(root, name, level, solution_body):
    d = Path(root) / "ex" / name
    d.mkdir(parents=True)
    subject = {
        "level": level, "name": name, "file": f"{name}.py",
        "signature": "def inc(x: int) -> int:",
        "description": {"en": f"Increment ({name})."},
        "examples": [{"input": "inc(1)", "output": "2"}],
        "forbidden": [],
    }
    (d / "subject.json").write_text(json.dumps(subject))
    (d / "solution.py").write_text(solution_body)
    return Exercise("04", name, d, subject)


class FakeClock:
    t = 0.0

    def __call__(self):
        return self.t


class ExpiringClock:
    """0.0 on the first call (Session start), 99999 afterwards."""

    def __init__(self):
        self.calls = 0

    def __call__(self):
        self.calls += 1
        return 0.0 if self.calls == 1 else 99999.0


class ShellTest(unittest.TestCase):
    def setUp(self):
        self.work = Path(tempfile.mkdtemp())
        self.exos = [make_exercise(self.work, "one", 1, "def inc(x): return x + 1\n"),
                     make_exercise(self.work, "two", 2, "def inc(x): return x + 1\n")]
        self.store = Store(self.work / "state.json")
        self.clock = FakeClock()

    def run_shell(self, commands, practice=False, writes=None):
        session = Session(self.exos, "04", random.Random(0), clock=self.clock)
        for name, body in (writes or {}).items():
            p = self.work / "rendu" / name
            p.mkdir(parents=True, exist_ok=True)
            (p / f"{name}.py").write_text(body)
        out = io.StringIO()
        sh = ExamShell(session, self.work, self.store, practice=practice,
                       stdin=io.StringIO(commands), stdout=out)
        sh.run()
        return out.getvalue(), session

    def test_subject_file_written_and_displayed(self):
        out, s = self.run_shell("subject\nquit\n")
        self.assertIn("Assignment name  : one", out)

    def test_work_files_removed_after_session(self):
        self.run_shell("quit\n", writes={"one": "x = 1\n"})
        self.assertFalse((self.work / "rendu").exists())
        self.assertFalse((self.work / "subjects").exists())

    def test_nocd_requires_cheat(self):
        out, s = self.run_shell("nocd\nquit\n")
        self.assertIn("Unknown command: nocd", out)

    def test_nocd_removes_cooldown(self):
        bad = {"one": "def inc(x): return x\n"}
        out, s = self.run_shell("grademe\ngrademe\nquit\n", writes=bad)
        self.assertIn("Cooldown active", out)
        self.assertNotIn("Cheat mode", out)
        out, s = self.run_shell("cheat\ngrademe\nnocd\ngrademe\nquit\n", writes=bad)
        self.assertIn("Cooldown removed", out)
        self.assertNotIn("Cooldown active", out)

    def test_grademe_fail_then_pass_advances(self):
        out, s = self.run_shell("grademe\n", writes={"one": "def inc(x): return x\n"})
        self.assertIn("Failure", out)
        self.assertNotIn("expected", out)  # exam mode stays vague
        self.assertEqual(s.current.name, "one")
        out, s = self.run_shell("grademe\nquit\n", writes={"one": "def inc(x): return x + 1\n"})
        self.assertIn("Success", out)
        self.assertEqual(s.current.name, "two")

    def test_practice_shows_details_and_solution(self):
        out, _ = self.run_shell("grademe\nsolution\nquit\n", practice=True,
                                writes={"one": "def inc(x): return x\n"})
        self.assertIn("expected 2", out)
        self.assertIn("def inc(x): return x + 1", out)

    def test_status_and_unknown_command(self):
        out, _ = self.run_shell("status\nbogus\nquit\n")
        self.assertIn("Level", out)
        self.assertIn("Unknown command", out)

    def test_eof_ends_cleanly_with_final_score(self):
        out, _ = self.run_shell("")
        self.assertIn("Final score", out)

    def test_expired_clock_ends_session(self):
        self.clock = ExpiringClock()
        out, _ = self.run_shell("status\n")
        self.assertIn("TIME IS UP", out)
        self.assertIn("Final score", out)

    def test_skip_past_last_in_practice_ends_cleanly(self):
        out, s = self.run_shell("skip\nskip\n", practice=True)
        self.assertTrue(s.finished)
        self.assertEqual(out.count("Final score"), 1)

    def test_practice_status_unlimited(self):
        out, _ = self.run_shell("status\nquit\n", practice=True)
        self.assertIn("unlimited", out)

    def test_grademe_without_current_exercise_does_not_crash(self):
        session = Session(self.exos, "04", random.Random(0), clock=self.clock)
        out = io.StringIO()
        sh = ExamShell(session, self.work, self.store, stdin=io.StringIO(""), stdout=out)
        session.submit(True)
        session.submit(True)
        sh.do_grademe("")
        self.assertIn("No current exercise", out.getvalue())

    def test_ctrl_c_during_grademe_returns_to_prompt(self):
        with mock.patch("examshell.shell.grade", side_effect=KeyboardInterrupt):
            out, s = self.run_shell("grademe\nstatus\nquit\n")
        self.assertIn("Interrupted.", out)
        self.assertIn("Level", out)  # session continued
        self.assertEqual(s.current.name, "one")
        self.assertEqual(out.count("Final score"), 1)
        self.assertEqual(len(self.store.data["sessions"]), 1)

    def test_ctrl_c_at_prompt_quits(self):
        def fake(self_, intro=None):
            raise KeyboardInterrupt
        with mock.patch.object(ExamShell, "cmdloop", fake):
            out, _ = self.run_shell("")
        self.assertEqual(out.count("Final score"), 1)
        self.assertEqual(len(self.store.data["sessions"]), 1)

    def test_eof_prints_newline_before_final_score(self):
        out, _ = self.run_shell("")
        self.assertIn("Final score", out)
        self.assertTrue(out.rstrip().endswith("=" * 50))
        self.assertIn("exam > \n", out)

    def test_status_shows_attempts(self):
        out, _ = self.run_shell("status\nquit\n")
        self.assertIn("Attempts: 0", out)
        self.store.record_attempt("04/one", False)
        self.store.record_attempt("04/one", False)
        out, _ = self.run_shell("status\nquit\n")
        self.assertIn("Attempts: 2", out)

    def test_exception_propagates_after_finish(self):
        with mock.patch("examshell.shell.grade", side_effect=RuntimeError("boom")):
            with self.assertRaises(RuntimeError):
                self.run_shell("grademe\n")
        self.assertEqual(len(self.store.data["sessions"]), 1)

    def test_grademe_after_rendu_deleted_fails_cleanly(self):
        import shutil
        session = Session(self.exos, "04", random.Random(0), clock=self.clock)
        out = io.StringIO()
        sh = ExamShell(session, self.work, self.store, stdin=io.StringIO(""), stdout=out)
        sh._present()
        shutil.rmtree(self.work / "rendu")
        sh.do_grademe("")
        self.assertIn("Failure", out.getvalue())

    def test_save_failure_still_prints_score(self):
        with mock.patch.object(self.store, "save", side_effect=OSError("disk")):
            out, _ = self.run_shell("quit\n")
        self.assertIn("Warning", out)
        self.assertEqual(out.count("Final score"), 1)

    def test_save_failure_does_not_replace_original_exception(self):
        with mock.patch.object(self.store, "save", side_effect=OSError("disk")), \
                mock.patch("examshell.shell.grade", side_effect=RuntimeError("boom")):
            with self.assertRaises(RuntimeError):
                self.run_shell("grademe\n")

    def test_quit_prints_final_score_once(self):
        out, _ = self.run_shell("quit\n")
        self.assertEqual(out.count("Final score"), 1)

    def test_finishing_all_levels_ends(self):
        out, s = self.run_shell(
            "grademe\ngrademe\n",
            writes={"one": "def inc(x): return x + 1\n", "two": "def inc(x): return x + 1\n"})
        self.assertTrue(s.finished)
        self.assertIn("Final score: 100", out)
        self.assertEqual(self.store.data["sessions"][-1]["score"], 2)


if __name__ == "__main__":
    unittest.main()
