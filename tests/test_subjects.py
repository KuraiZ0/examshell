import json
import tempfile
import unittest
from pathlib import Path

from examshell.subjects import (
    function_name, load_exercises, parse_data_js, render_subject,
)

SAMPLE_JS = '''/* global SUBJECTS */
// generated
var SUBJECTS = [
  {
    id: 1,
    level: 1,
    difficulty: "easy",
    name: "py_demo",
    file: "py_demo.py",
    description: {
      "en": "Do the thing.\\n\\nSecond line.",
      "fr": "Fais le truc."
    },
    signature: "def demo(x: int) -> int:",
    examples: [
      { input: "demo(1)", output: "2" },
    ],
    forbidden: ["sorted()"],
  },
];
'''

TRICKY_JS = '''var SUBJECTS = [
  {
    id: 2, level: 1, name: "t", file: "t.py",
    description: { "en": "a, output: x and b, Rules: y see http://x.y/*z*/ \\"q\\" end, ]" },
    signature: "def t() -> int:",
    examples: [ { input: "t()", output: "1, input: 2" }, ],
  },
];
'''


class SubjectsTest(unittest.TestCase):
    def test_parse_data_js(self):
        subs = parse_data_js(SAMPLE_JS)
        self.assertEqual(len(subs), 1)
        s = subs[0]
        self.assertEqual(s["name"], "py_demo")
        self.assertEqual(s["description"]["en"], "Do the thing.\n\nSecond line.")
        self.assertEqual(s["examples"][0]["output"], "2")
        self.assertEqual(s["forbidden"], ["sorted()"])

    def test_parse_keeps_string_content_unchanged(self):
        s = parse_data_js(TRICKY_JS)[0]
        self.assertEqual(
            s["description"]["en"],
            'a, output: x and b, Rules: y see http://x.y/*z*/ "q" end, ]',
        )
        self.assertEqual(s["examples"][0]["output"], "1, input: 2")

    def test_function_name(self):
        self.assertEqual(function_name("def compress(s: str) -> str:"), "compress")

    def test_render_contains_all_parts(self):
        s = parse_data_js(SAMPLE_JS)[0]
        out = render_subject(s, "en")
        for part in ("py_demo", "py_demo.py", "Do the thing.",
                     "def demo(x: int) -> int:", "demo(1)", "sorted()"):
            self.assertIn(part, out)
        self.assertIn("Fais le truc.", render_subject(s, "fr"))

    def test_render_falls_back_to_english(self):
        s = parse_data_js(SAMPLE_JS)[0]
        del s["description"]["fr"]
        self.assertIn("Do the thing.", render_subject(s, "fr"))

    def test_load_exercises(self):
        s = parse_data_js(SAMPLE_JS)[0]
        s.setdefault("forbidden", [])
        root = Path(tempfile.mkdtemp())
        d = root / "rank04" / "py_demo"
        d.mkdir(parents=True)
        (d / "subject.json").write_text(json.dumps(s))
        (d / "solution.py").write_text("def demo(x): return x + 1\n")
        ex = load_exercises(root)
        self.assertEqual([e.key for e in ex], ["04/py_demo"])
        self.assertFalse(ex[0].has_gen)


if __name__ == "__main__":
    unittest.main()
