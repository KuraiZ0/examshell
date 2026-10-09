import json
import os
import tempfile
import unittest
from pathlib import Path

from examshell.state import Store, default_state_path


class StateTest(unittest.TestCase):
    def path(self):
        return Path(tempfile.mkdtemp()) / "sub" / "state.json"

    def test_missing_file_gives_empty_state(self):
        s = Store(self.path())
        self.assertEqual(s.data, {"sessions": [], "exercises": {}})

    def test_roundtrip(self):
        p = self.path()
        s = Store(p)
        s.record_attempt("04/a", False)
        s.record_attempt("04/a", True)
        s.record_session("04", 3, 4, 120)
        self.assertTrue(s.save())
        s2 = Store(p)
        self.assertEqual(s2.data["exercises"]["04/a"], {"attempts": 2, "passed": 1})
        self.assertEqual(s2.data["sessions"][0]["score"], 3)

    def test_corrupt_file_is_replaced(self):
        p = self.path()
        p.parent.mkdir(parents=True)
        p.write_text("{not json")
        s = Store(p)
        self.assertEqual(s.data["exercises"], {})
        self.assertTrue(s.save())
        json.loads(p.read_text())

    def test_wrong_shape_is_replaced(self):
        p = self.path()
        p.parent.mkdir(parents=True)
        p.write_text("[1, 2]")
        self.assertEqual(Store(p).data, {"sessions": [], "exercises": {}})

    def test_unwritable_dir_does_not_raise(self):
        s = Store("/proc/nope/state.json")
        s.record_attempt("04/a", True)
        self.assertFalse(s.save())

    def test_never_passed(self):
        s = Store(self.path())
        s.record_attempt("04/a", True)
        s.record_attempt("04/b", False)
        self.assertEqual(s.never_passed(["04/a", "04/b", "04/c"]), ["04/b", "04/c"])

    def test_default_path_uses_env(self):
        os.environ["EXAMSHELL_HOME"] = "/tmp/xyz"
        try:
            self.assertEqual(default_state_path(), Path("/tmp/xyz/state.json"))
        finally:
            del os.environ["EXAMSHELL_HOME"]


if __name__ == "__main__":
    unittest.main()
