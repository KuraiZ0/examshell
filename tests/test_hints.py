import unittest

from examshell.hints import build_hints

SOL = """def f(xs: list) -> int:
    if not xs:
        return 0
    total = 0
    for x in xs:
        total += x
    return total
"""


class HintsTest(unittest.TestCase):
    def test_levels(self):
        h = build_hints({}, SOL)
        self.assertEqual(len(h), 3)
        self.assertIn("loop", h[0])
        self.assertIn("not xs", h[1])
        self.assertIn("for x in <iterable>", h[2])
        self.assertNotIn("total += x", h[2])

    def test_custom_hints_first(self):
        h = build_hints({"hints": {"fr": ["pense au cas vide"]}}, SOL, "fr")
        self.assertEqual(h[0], "pense au cas vide")

    def test_no_solution(self):
        self.assertEqual(build_hints({"hints": ["a"]}, ""), ["a"])
        self.assertEqual(build_hints({}, "def ("), [])
