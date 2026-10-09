import sys
import tempfile
import textwrap
import unittest
from pathlib import Path

from examshell.sandbox import run_script


def script(body):
    d = tempfile.mkdtemp()
    p = Path(d) / "s.py"
    p.write_text(textwrap.dedent(body))
    return p


class SandboxTest(unittest.TestCase):
    def test_success_captures_stdout_and_args(self):
        p = script("import sys; print('hi', sys.argv[1])")
        r = run_script(p, ["x"])
        self.assertTrue(r.ok)
        self.assertEqual(r.stdout.strip(), "hi x")

    def test_exception_is_not_ok(self):
        r = run_script(script("raise ValueError('boom')"), [])
        self.assertFalse(r.ok)
        self.assertIn("boom", r.stderr)

    def test_infinite_loop_times_out(self):
        r = run_script(script("while True: pass"), [], timeout=0.5)
        self.assertTrue(r.timed_out)
        self.assertFalse(r.ok)

    def test_stdin_is_closed(self):
        r = run_script(script("print(input())"), [], timeout=2)
        self.assertFalse(r.ok)
        self.assertFalse(r.timed_out)


if __name__ == "__main__":
    unittest.main()
