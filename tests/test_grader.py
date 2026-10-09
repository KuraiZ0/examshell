import tempfile
import textwrap
import unittest
from pathlib import Path

from examshell.grader import check_forbidden, grade

SUBJECT = {
    "name": "py_demo",
    "file": "py_demo.py",
    "signature": "def demo(xs: list[int]) -> list[int]:",
    "examples": [
        {"input": "demo([3, 1, 2])", "output": "[1, 2, 3]"},
        {"input": "demo([])", "output": "[]"},
    ],
    "forbidden": ["sorted()", ".sort()"],
}

GOOD = """
def demo(xs):
    out = []
    for x in xs:
        i = 0
        while i < len(out) and out[i] < x:
            i += 1
        out.insert(i, x)
    return out
"""

GEN = """
def generate(rng):
    return ([rng.randint(-5, 5) for _ in range(rng.randint(0, 8))],)
"""

REF = "def demo(xs):\n    out = []\n    for x in xs:\n        i = 0\n        while i < len(out) and out[i] < x:\n            i += 1\n        out.insert(i, x)\n    return out\n"


def write(name, body):
    d = Path(tempfile.mkdtemp())
    p = d / name
    p.write_text(textwrap.dedent(body))
    return p


class GraderTest(unittest.TestCase):
    def grade(self, code, **kw):
        return grade(SUBJECT, write("py_demo.py", code), **kw)

    def test_good_solution_passes(self):
        r = self.grade(GOOD)
        self.assertTrue(r.passed, r.details)

    def test_missing_file(self):
        r = grade(SUBJECT, Path(tempfile.mkdtemp()) / "py_demo.py")
        self.assertEqual((r.passed, r.layer), (False, "load"))

    def test_syntax_error(self):
        r = self.grade("def demo(:\n")
        self.assertEqual(r.layer, "load")
        self.assertNotIn("Traceback", "".join(r.details))

    def test_wrong_function_name(self):
        r = self.grade("def other(xs):\n    return xs\n")
        self.assertEqual(r.layer, "examples")
        self.assertIn("demo", "".join(r.details))

    def test_forbidden_call_detected(self):
        r = self.grade("def demo(xs):\n    return sorted(xs)\n")
        self.assertEqual(r.layer, "forbidden")

    def test_forbidden_method_detected(self):
        r = self.grade("def demo(xs):\n    xs.sort()\n    return xs\n")
        self.assertEqual(r.layer, "forbidden")

    def test_wrong_answer_fails_examples(self):
        r = self.grade("def demo(xs):\n    return xs\n")
        self.assertEqual(r.layer, "examples")

    def test_wrong_type_fails(self):
        r = self.grade("def demo(xs):\n    return tuple(xs)\n")
        self.assertFalse(r.passed)

    def test_infinite_loop_times_out(self):
        r = self.grade("def demo(xs):\n    while True: pass\n", timeout=1)
        self.assertFalse(r.passed)
        self.assertIn("timeout", "".join(r.details).lower())

    def test_module_level_print_and_input_do_not_break(self):
        r = self.grade("print('noise')\n" + GOOD)
        self.assertTrue(r.passed, r.details)
        r = self.grade("x = input()\n" + GOOD)
        self.assertFalse(r.passed)

    def test_print_inside_function_does_not_break(self):
        r = self.grade(GOOD.replace("    out = []", "    print('dbg')\n    out = []", 1))
        self.assertTrue(r.passed, r.details)

    def test_differential_catches_hidden_bug(self):
        # passes both examples but drops duplicates
        buggy = GOOD.replace("out.insert(i, x)", "if x not in out: out.insert(i, x)")
        sol = write("solution.py", REF)
        gen = write("gen.py", GEN)
        r = self.grade(buggy, solution=sol, gen=gen)
        self.assertEqual((r.passed, r.layer), (False, "differential"))

    def test_differential_passes_for_correct_and_mutating_user(self):
        sol = write("solution.py", REF)
        gen = write("gen.py", GEN)
        r = self.grade(GOOD, solution=sol, gen=gen)
        self.assertTrue(r.passed, r.details)
        mutating = GOOD.replace("    out = []", "    xs.append(0); xs.pop()\n    out = []", 1)
        self.assertTrue(self.grade(mutating, solution=sol, gen=gen).passed)

    def test_reference_failure_is_internal_error(self):
        sol = write("solution.py", "def demo(xs):\n    raise RuntimeError('ref')\n")
        gen = write("gen.py", GEN)
        r = self.grade(GOOD, solution=sol, gen=gen)
        self.assertEqual(r.layer, "internal")


class ForbiddenTest(unittest.TestCase):
    def test_entries(self):
        src = "import heapq\nx = heapq.merge(a)\n"
        self.assertEqual(check_forbidden(src, ["heapq.merge()"]), ["heapq.merge()"])
        self.assertEqual(check_forbidden("import heapq\nheapq.heappush(h, 1)\n", ["heapq.merge()"]), [])
        src = "from graphlib import TopologicalSorter as T\n"
        self.assertEqual(check_forbidden(src, ["graphlib.TopologicalSorter"]),
                         ["graphlib.TopologicalSorter"])
        src = "d.rotate(1)\n"
        self.assertEqual(check_forbidden(src, ["collections.deque.rotate()"]),
                         ["collections.deque.rotate()"])

    def test_user_defined_merge_not_flagged(self):
        src = "def merge(a, b):\n    return a + b\nmerge(x, y)\n"
        self.assertEqual(check_forbidden(src, ["heapq.merge()"]), [])

    def test_attribute_merge_flagged(self):
        self.assertEqual(check_forbidden("heapq.merge(a)\n", ["heapq.merge()"]), ["heapq.merge()"])

    def test_from_import_flagged(self):
        self.assertEqual(check_forbidden("from heapq import merge\n", ["heapq.merge()"]),
                         ["heapq.merge()"])

    def test_import_dotted_flagged(self):
        self.assertEqual(check_forbidden("import heapq.merge\n", ["heapq.merge()"]),
                         ["heapq.merge()"])

    def test_bare_name_entry_matches_name_and_import(self):
        self.assertEqual(check_forbidden("y = sorted(x)\n", ["sorted()"]), ["sorted()"])
        self.assertEqual(check_forbidden("from builtins import sorted\n", ["sorted()"]), ["sorted()"])

    def test_lookalikes_not_flagged(self):
        src = "sort = 1\ndef sorted_list(x):\n    return x\nsorted_list(sort)\n"
        self.assertEqual(check_forbidden(src, ["sorted()", ".sort()"]), [])
        self.assertEqual(check_forbidden("d.sort()\n", [".sort()"]), [".sort()"])
        self.assertEqual(check_forbidden("sort(x)\n", ["list.sort()"]), [])


class HelperExampleTest(unittest.TestCase):
    SUBJ = {
        "name": "py_pair", "file": "py_pair.py",
        "signature": "def compress(s: str) -> str:",
        "examples": [
            {"input": 'compress("aab")', "output": '"a2b"'},
            {"input": 'decompress("a2b")', "output": '"aab"'},
        ],
        "forbidden": [],
    }

    def test_helper_defined_passes(self):
        src = ('def compress(s):\n    return "a2b"\n'
               'def decompress(s):\n    return "aab"\n')
        r = grade(self.SUBJ, write("py_pair.py", src))
        self.assertTrue(r.passed, r)

    def test_helper_missing_fails_examples_layer(self):
        r = grade(self.SUBJ, write("py_pair.py", 'def compress(s):\n    return "a2b"\n'))
        self.assertFalse(r.passed)
        self.assertEqual(r.layer, "examples")
        self.assertNotIn("Traceback", " ".join(r.details))

    def test_bom_file_passes(self):
        p = write("py_demo.py", GOOD)
        p.write_bytes(b"\xef\xbb\xbf" + p.read_bytes())
        r = grade(SUBJECT, p)
        self.assertTrue(r.passed, r)

    def test_nul_byte_is_clean_load_failure(self):
        p = write("py_demo.py", GOOD)
        p.write_bytes(b"x = 1\x00\n" + p.read_bytes())
        r = grade(SUBJECT, p)
        self.assertFalse(r.passed)
        self.assertEqual(r.layer, "load")
        self.assertNotIn("Traceback", " ".join(r.details))


if __name__ == "__main__":
    unittest.main()
