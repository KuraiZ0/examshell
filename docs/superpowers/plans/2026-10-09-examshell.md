# Examshell Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Un simulateur d'examshell 42 en terminal (Python, Rank 03/04/05, 28 exos) avec session chronométrée, `grademe` en 3 couches, et mode entraînement.

**Architecture:** Package Python stdlib `examshell/` (cli → shell → session ; grader → sandbox/harness ; subjects ; state). Chaque exo est un dossier de données `exercises/rankNN/<exo>/` (`subject.json` généré depuis 42exam.net, `solution.py`, `gen.py` optionnel). Le code utilisateur n'est jamais importé dans le processus principal : il tourne dans un sous-processus `python -I` avec timeout.

**Tech Stack:** Python 3.10+ stdlib uniquement (`unittest`, `subprocess`, `ast`, `cmd`, `argparse`, `urllib`, `json`).

**Spec:** `docs/superpowers/specs/2026-10-09-examshell-design.md`

## Global Constraints

- Python stdlib uniquement, aucune dépendance à installer ; tests avec `python3 -m unittest discover -s tests -t .` lancé depuis la racine du dépôt.
- Texte des sujets inchangé (copié tel quel de `https://rankNN.42exam.net/js/data.js`, NN ∈ 03, 04, 05) ; langues `en` (défaut) et `fr`.
- Nom de la fonction à tester = celui de la signature du sujet (`def (\w+)\(`), pas le nom du fichier.
- Timeout 5 s par exécution de couche (10 s pour la couche différentielle) ; chrono d'examen 4 h.
- Dépôt anonyme : identité git locale `anonymous <anonymous@example.invalid>`, toutes les commandes git lancées avec `TZ=UTC`, aucun chemin absolu, nom d'utilisateur ou pseudo dans les fichiers ou messages de commit, aucune ligne d'attribution (`Co-Authored-By`, etc.) dans les commits.
- Les dossiers `rendu/`, `subjects/` (créés à l'exécution) et `__pycache__/` sont ignorés par git.
- L'état est stocké dans `$EXAMSHELL_HOME/state.json` (défaut `~/.examshell/`).

## Review Focus

- Code utilisateur avec boucle infinie ou `input()` au niveau module : doit finir en échec « timeout » sans bloquer le terminal (stdin fermé). Testé Task 2/4.
- Code utilisateur qui `print` au niveau module ou dans la fonction : ne doit pas corrompre la lecture du résultat. Testé Task 4.
- Fonction utilisateur qui modifie ses arguments en place : la couche différentielle passe des copies profondes et ne doit pas fausser la référence. Testé Task 4.
- Fichier absent, erreur de syntaxe, fonction au mauvais nom : message clair, jamais de traceback brut. Testé Task 4.
- `state.json` corrompu, vide ou dossier non inscriptible : l'examshell démarre quand même. Testé Task 5.
- Fin de chrono pendant la session et Ctrl-D (EOF) : note finale affichée, sortie propre. Testé Task 6.

---

### Task 1: Dépôt anonyme et squelette

**Files:**
- Create: `.gitignore`, `README.md`, `tests/__init__.py`, `bin/examshell`, `examshell/__init__.py`, `examshell/__main__.py`

**Interfaces:**
- Produces: `python3 -m examshell` appelle `examshell.cli.main(argv) -> int` (défini Task 7 ; stub ici).

- [ ] **Step 1: Initialiser git avec une identité anonyme**

```bash
git init -b main
git config user.name "anonymous"
git config user.email "anonymous@example.invalid"
git config commit.gpgsign false
```

- [ ] **Step 2: Écrire `.gitignore`**

```
__pycache__/
*.pyc
rendu/
subjects/
.examshell/
```

- [ ] **Step 3: Écrire le squelette**

`examshell/__init__.py` : fichier vide.

`examshell/__main__.py` :
```python
import sys

from examshell.cli import main

if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
```

`examshell/cli.py` (stub, remplacé Task 7) :
```python
def main(argv):
    print("examshell: not implemented yet")
    return 1
```

`bin/examshell` (puis `chmod +x bin/examshell`) :
```sh
#!/bin/sh
ROOT="$(cd "$(dirname "$(readlink -f "$0")")/.." && pwd)"
PYTHONPATH="$ROOT${PYTHONPATH:+:$PYTHONPATH}" exec python3 -m examshell "$@"
```

`tests/__init__.py` : fichier vide.

`README.md` :
```markdown
# examshell

Simulateur d'examshell 42 (Python, Rank 03 / 04 / 05) en terminal.

    bin/examshell              # session d'examen (chrono 4 h)
    bin/examshell practice     # mode entraînement
    bin/examshell list         # liste des exos

Dans une session : `subject`, `grademe`, `status`, `quit`.
Ton code va dans `rendu/<exo>/<exo>.py`. Tests : `python3 -m unittest discover -s tests -t .`
```

- [ ] **Step 4: Vérifier le lanceur**

Run: `bin/examshell`
Expected: affiche `examshell: not implemented yet`, code retour 1.

- [ ] **Step 5: Commit**

```bash
git add -A
TZ=UTC git commit -m "chore: project skeleton"
```

---

### Task 2: Sandbox (exécution en sous-processus)

**Files:**
- Create: `examshell/sandbox.py`
- Test: `tests/test_sandbox.py`

**Interfaces:**
- Produces: `run_script(script: str | Path, args: list[str], timeout: float = 5.0) -> SandboxResult` ; `SandboxResult(ok: bool, stdout: str, stderr: str, timed_out: bool)`. `ok` = code retour 0 et pas de timeout. Le sous-processus a stdin fermé (`DEVNULL`) et tourne avec `python -I`.

- [ ] **Step 1: Écrire les tests**

```python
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
```

- [ ] **Step 2: Lancer pour voir l'échec**

Run: `python3 -m unittest tests.test_sandbox -v`
Expected: FAIL / ImportError (`examshell.sandbox` n'existe pas).

- [ ] **Step 3: Implémenter**

```python
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path


@dataclass
class SandboxResult:
    ok: bool
    stdout: str
    stderr: str
    timed_out: bool


def run_script(script, args, timeout=5.0):
    cmd = [sys.executable, "-I", str(Path(script)), *[str(a) for a in args]]
    try:
        p = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            errors="replace",
            timeout=timeout,
            stdin=subprocess.DEVNULL,
        )
    except subprocess.TimeoutExpired:
        return SandboxResult(False, "", "", True)
    return SandboxResult(p.returncode == 0, p.stdout, p.stderr, False)
```

- [ ] **Step 4: Lancer les tests**

Run: `python3 -m unittest tests.test_sandbox -v`
Expected: 4 tests PASS.

- [ ] **Step 5: Commit**

```bash
git add examshell/sandbox.py tests/test_sandbox.py
TZ=UTC git commit -m "feat: subprocess sandbox with timeout"
```

---

### Task 3: Sujets (parsing, build, chargement, affichage)

**Files:**
- Create: `examshell/subjects.py`, `scripts/build_subjects.py`
- Test: `tests/test_subjects.py`

**Interfaces:**
- Produces:
  - `parse_data_js(text: str) -> list[dict]` : convertit le littéral `var SUBJECTS = [...]` en liste de dicts.
  - `Exercise` dataclass : `rank: str` (`"03"`), `name: str`, `dir: Path`, `subject: dict`, propriétés `key -> str` (`"04/py_merge_sorted_lists"`), `has_gen -> bool`, `solution_path -> Path`, `gen_path -> Path`.
  - `EXERCISES_ROOT: Path` (= `<racine>/exercises`).
  - `load_exercises(root: Path = EXERCISES_ROOT) -> list[Exercise]`, triés par (rank, level, name).
  - `render_subject(subject: dict, lang: str = "en") -> str`.
  - `function_name(signature: str) -> str`.
- `subject.json` : mêmes clés que `data.js` (`id, level, difficulty, name, file, description{lang: str}, signature, examples[{input, output}], forbidden[]` — `forbidden` toujours présent, liste vide par défaut).

- [ ] **Step 1: Écrire les tests**

```python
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


class SubjectsTest(unittest.TestCase):
    def test_parse_data_js(self):
        subs = parse_data_js(SAMPLE_JS)
        self.assertEqual(len(subs), 1)
        s = subs[0]
        self.assertEqual(s["name"], "py_demo")
        self.assertEqual(s["description"]["en"], "Do the thing.\n\nSecond line.")
        self.assertEqual(s["examples"][0]["output"], "2")
        self.assertEqual(s["forbidden"], ["sorted()"])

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
```

- [ ] **Step 2: Lancer pour voir l'échec**

Run: `python3 -m unittest tests.test_subjects -v`
Expected: ImportError.

- [ ] **Step 3: Implémenter `examshell/subjects.py`**

```python
import json
import re
from dataclasses import dataclass
from pathlib import Path

EXERCISES_ROOT = Path(__file__).resolve().parent.parent / "exercises"


def parse_data_js(text):
    text = re.sub(r"/\*.*?\*/", "", text, flags=re.S)
    text = re.sub(r"(?m)^\s*//.*$", "", text)
    m = re.search(r"var\s+SUBJECTS\s*=\s*(\[.*\])\s*;?\s*$", text, flags=re.S)
    if not m:
        raise ValueError("SUBJECTS literal not found")
    body = m.group(1)
    body = re.sub(r"(?m)^(\s*)([A-Za-z_]\w*)\s*:", r'\1"\2":', body)
    body = re.sub(r",(\s*[}\]])", r"\1", body)
    # inline objects such as { input: "x", output: "y" }
    body = re.sub(r"([{,]\s*)([A-Za-z_]\w*)\s*:", r'\1"\2":', body)
    return json.loads(body)


def function_name(signature):
    m = re.match(r"\s*def\s+(\w+)\s*\(", signature)
    if not m:
        raise ValueError(f"bad signature: {signature!r}")
    return m.group(1)


@dataclass
class Exercise:
    rank: str
    name: str
    dir: Path
    subject: dict

    @property
    def key(self):
        return f"{self.rank}/{self.name}"

    @property
    def level(self):
        return self.subject["level"]

    @property
    def solution_path(self):
        return self.dir / "solution.py"

    @property
    def gen_path(self):
        return self.dir / "gen.py"

    @property
    def has_gen(self):
        return self.gen_path.exists()


def load_exercises(root=EXERCISES_ROOT):
    out = []
    for subject_file in sorted(Path(root).glob("rank*/*/subject.json")):
        d = subject_file.parent
        subject = json.loads(subject_file.read_text(encoding="utf-8"))
        out.append(Exercise(d.parent.name[len("rank"):], d.name, d, subject))
    out.sort(key=lambda e: (e.rank, e.level, e.name))
    return out


def render_subject(subject, lang="en"):
    desc = subject["description"]
    text = desc.get(lang) or desc["en"]
    lines = [
        f"Assignment name  : {subject['name']}",
        f"Expected files   : {subject['file']}",
        "-" * 64,
        "",
        text,
        "",
        "Function signature:",
        f"    {subject['signature']}",
    ]
    if subject.get("examples"):
        lines += ["", "Examples:"]
        for ex in subject["examples"]:
            lines.append(f"    {ex['input']}  ->  {ex['output']}")
    if subject.get("forbidden"):
        lines += ["", "Forbidden:"]
        lines += [f"    - {f}" for f in subject["forbidden"]]
    return "\n".join(lines) + "\n"
```

Note : la 3e regex (clés dans les objets sur une ligne) ne doit pas toucher les chaînes — les chaînes de `data.js` sont sur une seule ligne et n'y contiennent pas `{x:` ; si un test réel échoue à cause de ça, restreindre la regex aux lignes sans guillemet ouvrant avant le motif.

- [ ] **Step 4: Écrire `scripts/build_subjects.py`**

```python
#!/usr/bin/env python3
"""Download subjects from rankNN.42exam.net and write exercises/rankNN/<exo>/subject.json.

Usage: python3 scripts/build_subjects.py [--from-dir DIR]
  --from-dir DIR  read DIR/dataNN.js instead of downloading (offline use).
"""
import argparse
import json
import sys
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from examshell.subjects import EXERCISES_ROOT, function_name, parse_data_js  # noqa: E402

RANKS = ("03", "04", "05")


def fetch(rank, from_dir):
    if from_dir:
        return (Path(from_dir) / f"data{rank}.js").read_text(encoding="utf-8")
    url = f"https://rank{rank}.42exam.net/js/data.js"
    with urllib.request.urlopen(url, timeout=30) as r:
        return r.read().decode("utf-8")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--from-dir")
    args = ap.parse_args()
    for rank in RANKS:
        subjects = parse_data_js(fetch(rank, args.from_dir))
        for s in subjects:
            function_name(s["signature"])  # validates
            s.setdefault("forbidden", [])
            d = EXERCISES_ROOT / f"rank{rank}" / s["name"]
            d.mkdir(parents=True, exist_ok=True)
            (d / "subject.json").write_text(
                json.dumps(s, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
            )
        print(f"rank{rank}: {len(subjects)} subjects")


if __name__ == "__main__":
    main()
```

- [ ] **Step 5: Lancer les tests**

Run: `python3 -m unittest tests.test_subjects -v`
Expected: 5 tests PASS.

- [ ] **Step 6: Générer les vrais sujets**

Run: `python3 scripts/build_subjects.py`
Expected: `rank03: 14 subjects`, `rank04: 7 subjects`, `rank05: 7 subjects` ; 28 fichiers `exercises/rank*/*/subject.json`. Vérifier : `python3 -c "from examshell.subjects import load_exercises; print(len(load_exercises()))"` → `28`.

- [ ] **Step 7: Commit**

```bash
git add examshell/subjects.py scripts/build_subjects.py tests/test_subjects.py exercises
TZ=UTC git commit -m "feat: subjects parsing, rendering and generated subject data"
```

---

### Task 4: Grader (harness + 3 couches)

**Files:**
- Create: `examshell/harness.py`, `examshell/grader.py`
- Test: `tests/test_grader.py`

**Interfaces:**
- Consumes: `run_script`, `SandboxResult` (Task 2) ; `function_name` (Task 3).
- Produces:
  - `GradeResult(passed: bool, layer: str | None, details: list[str])` ; `layer` ∈ `"load"`, `"forbidden"`, `"examples"`, `"differential"`, `"internal"`, ou `None` si passé.
  - `check_forbidden(source: str, forbidden: list[str]) -> list[str]` : entrées de `forbidden` violées.
  - `grade(subject: dict, user_file: Path, solution: Path | None = None, gen: Path | None = None, timeout: float = 5.0, diff_cases: int = 200) -> GradeResult`. La couche différentielle ne tourne que si `solution` et `gen` sont fournis. Ordre : load/syntaxe → forbidden → examples → differential.
- `gen.py` contract : expose `generate(rng: random.Random) -> tuple` (les arguments positionnels de la fonction).
- `harness.py` (script lancé via sandbox) : `harness.py examples USER FUNC EXAMPLES_JSON` et `harness.py diff USER SOLUTION FUNC GEN N SEED`. Il écrit **une seule ligne JSON** sur le vrai stdout ; le stdout du code utilisateur est redirigé vers `os.devnull` pendant son exécution.

- [ ] **Step 1: Écrire les tests**

```python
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


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Lancer pour voir l'échec**

Run: `python3 -m unittest tests.test_grader -v`
Expected: ImportError.

- [ ] **Step 3: Implémenter `examshell/harness.py`**

```python
"""Runs inside the sandbox. Prints exactly one JSON line on the real stdout."""
import copy
import importlib.util
import json
import os
import random
import sys

REAL_STDOUT = sys.stdout


def emit(obj):
    REAL_STDOUT.write(json.dumps(obj) + "\n")
    REAL_STDOUT.flush()


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def short(v, n=200):
    s = repr(v)
    return s if len(s) <= n else s[: n - 3] + "..."


def mode_examples(user, func, examples_json):
    examples = json.loads(examples_json)
    mod = load(user, "user_mod")
    if not hasattr(mod, func):
        return emit({"error": f"function '{func}' not found in your file"})
    fn = getattr(mod, func)
    results = []
    for ex in examples:
        try:
            got = eval(ex["input"], {"__builtins__": __builtins__}, {func: fn})
        except Exception as e:
            results.append({"ok": False, "input": ex["input"],
                            "want": ex["output"], "got": f"{type(e).__name__}: {e}"})
            continue
        try:
            want = eval(ex["output"], {}, {})
            ok = got == want and type(got) is type(want)
        except Exception:
            ok = str(got) == ex["output"]
        results.append({"ok": ok, "input": ex["input"],
                        "want": ex["output"], "got": short(got)})
    emit({"results": results})


def mode_diff(user, solution, func, gen_path, n, seed):
    gen = load(gen_path, "gen_mod")
    ufn = getattr(load(user, "user_mod"), func, None)
    if ufn is None:
        return emit({"error": f"function '{func}' not found in your file"})
    rfn = getattr(load(solution, "ref_mod"), func)
    rng = random.Random(seed)
    for _ in range(n):
        args = gen.generate(rng)
        try:
            want = rfn(*copy.deepcopy(args))
        except Exception as e:
            return emit({"internal": f"reference failed on {short(args)}: {e!r}"})
        try:
            got = ufn(*copy.deepcopy(args))
        except Exception as e:
            return emit({"mismatch": {"args": short(args), "want": short(want),
                                      "got": f"{type(e).__name__}: {e}"}})
        if not (got == want and type(got) is type(want)):
            return emit({"mismatch": {"args": short(args), "want": short(want),
                                      "got": short(got)}})
    emit({"ok": True})


def main(argv):
    devnull = open(os.devnull, "w")
    sys.stdout = devnull
    try:
        if argv[0] == "examples":
            mode_examples(argv[1], argv[2], argv[3])
        else:
            mode_diff(argv[1], argv[2], argv[3], argv[4], int(argv[5]), int(argv[6]))
    finally:
        sys.stdout = REAL_STDOUT


if __name__ == "__main__":
    main(sys.argv[1:])
```

- [ ] **Step 4: Implémenter `examshell/grader.py`**

```python
import ast
import json
from dataclasses import dataclass, field
from pathlib import Path

from examshell.sandbox import run_script
from examshell.subjects import function_name

HARNESS = Path(__file__).with_name("harness.py")


@dataclass
class GradeResult:
    passed: bool
    layer: str | None = None
    details: list[str] = field(default_factory=list)


def check_forbidden(source, forbidden):
    tree = ast.parse(source)
    names = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Name):
            names.add(node.id)
        elif isinstance(node, ast.Attribute):
            names.add(node.attr)
        elif isinstance(node, (ast.Import, ast.ImportFrom)):
            names.update(a.name.split(".")[-1] for a in node.names)
    hits = []
    for entry in forbidden:
        last = entry.replace("()", "").split(".")[-1]
        if last and last in names:
            hits.append(entry)
    return hits


def _last_line(text):
    lines = [l for l in text.strip().splitlines() if l.strip()]
    return lines[-1] if lines else ""


def _run(args, timeout):
    """Returns (payload_dict | None, error_message | None)."""
    r = run_script(HARNESS, args, timeout=timeout)
    if r.timed_out:
        return None, "timeout: your program took too long (infinite loop?)"
    if not r.ok:
        return None, f"runtime error: {_last_line(r.stderr) or 'program crashed'}"
    try:
        return json.loads(_last_line(r.stdout)), None
    except json.JSONDecodeError:
        return None, "runtime error: no result produced"


def grade(subject, user_file, solution=None, gen=None, timeout=5.0, diff_cases=200):
    user_file = Path(user_file)
    func = function_name(subject["signature"])
    if not user_file.is_file():
        return GradeResult(False, "load", [f"file not found: {subject['file']}"])
    source = user_file.read_text(encoding="utf-8", errors="replace")
    try:
        hits = check_forbidden(source, subject.get("forbidden", []))
    except SyntaxError as e:
        return GradeResult(False, "load", [f"syntax error line {e.lineno}: {e.msg}"])
    if hits:
        return GradeResult(False, "forbidden", [f"forbidden: {h}" for h in hits])

    payload, err = _run(["examples", user_file, func, json.dumps(subject["examples"])], timeout)
    if err:
        return GradeResult(False, "examples", [err])
    if "error" in payload:
        return GradeResult(False, "examples", [payload["error"]])
    bad = [r for r in payload["results"] if not r["ok"]]
    if bad:
        return GradeResult(False, "examples", [
            f"{r['input']}: expected {r['want']}, got {r['got']}" for r in bad])

    if solution and gen:
        payload, err = _run(["diff", user_file, solution, func, gen, diff_cases, 42],
                            max(timeout, 10.0))
        if err:
            return GradeResult(False, "differential", [err])
        if "internal" in payload:
            return GradeResult(False, "internal", [payload["internal"]])
        if "error" in payload:
            return GradeResult(False, "differential", [payload["error"]])
        if "mismatch" in payload:
            m = payload["mismatch"]
            return GradeResult(False, "differential", [
                f"input {m['args']}: expected {m['want']}, got {m['got']}"])
    return GradeResult(True)
```

- [ ] **Step 5: Lancer les tests**

Run: `python3 -m unittest tests.test_grader -v`
Expected: tous PASS. Si `test_forbidden_*` ou `ForbiddenTest` échoue, corriger `check_forbidden` (pas les tests) : la règle est « le dernier segment du nom interdit apparaît comme `Name`, `Attribute` ou alias d'import ».

- [ ] **Step 6: Commit**

```bash
git add examshell/harness.py examshell/grader.py tests/test_grader.py
TZ=UTC git commit -m "feat: 3-layer grader with sandboxed harness"
```

---

### Task 5: État persistant

**Files:**
- Create: `examshell/state.py`
- Test: `tests/test_state.py`

**Interfaces:**
- Produces: `default_state_path() -> Path` ; `Store(path)` avec `.data` (dict `{"sessions": [...], "exercises": {key: {"attempts": int, "passed": int}}}`), `.save() -> bool` (False si écriture impossible, jamais d'exception), `.record_attempt(key: str, passed: bool)`, `.record_session(rank: str, score: int, total: int, seconds: int)`, `.never_passed(keys: list[str]) -> list[str]`.

- [ ] **Step 1: Écrire les tests**

```python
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
```

- [ ] **Step 2: Lancer pour voir l'échec**

Run: `python3 -m unittest tests.test_state -v`
Expected: ImportError.

- [ ] **Step 3: Implémenter**

```python
import json
import os
import time
from pathlib import Path


def default_state_path():
    home = os.environ.get("EXAMSHELL_HOME")
    base = Path(home) if home else Path.home() / ".examshell"
    return base / "state.json"


def _empty():
    return {"sessions": [], "exercises": {}}


class Store:
    def __init__(self, path):
        self.path = Path(path)
        self.data = self._load()

    def _load(self):
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return _empty()
        if (not isinstance(data, dict)
                or not isinstance(data.get("sessions"), list)
                or not isinstance(data.get("exercises"), dict)):
            return _empty()
        return data

    def save(self):
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            tmp = self.path.with_suffix(".tmp")
            tmp.write_text(json.dumps(self.data, indent=2), encoding="utf-8")
            os.replace(tmp, self.path)
            return True
        except OSError:
            return False

    def record_attempt(self, key, passed):
        ex = self.data["exercises"].setdefault(key, {"attempts": 0, "passed": 0})
        ex["attempts"] += 1
        if passed:
            ex["passed"] += 1

    def record_session(self, rank, score, total, seconds):
        self.data["sessions"].append({
            "rank": rank, "score": score, "total": total,
            "seconds": int(seconds), "ts": int(time.time()),
        })

    def never_passed(self, keys):
        return [k for k in keys
                if self.data["exercises"].get(k, {}).get("passed", 0) == 0]
```

- [ ] **Step 4: Lancer les tests**

Run: `python3 -m unittest tests.test_state -v`
Expected: 7 tests PASS.

- [ ] **Step 5: Commit**

```bash
git add examshell/state.py tests/test_state.py
TZ=UTC git commit -m "feat: persistent state store"
```

---

### Task 6: Session et shell interactif

**Files:**
- Create: `examshell/session.py`, `examshell/shell.py`
- Test: `tests/test_session.py`, `tests/test_shell.py`

**Interfaces:**
- Consumes: `Exercise`, `render_subject`, `load_exercises` (Task 3) ; `grade`, `GradeResult` (Task 4) ; `Store` (Task 5).
- Produces:
  - `Session(exercises: list[Exercise], rank: str, rng: random.Random, clock=time.monotonic, duration: float = 14400)` : `.levels -> list[int]`, `.current -> Exercise | None`, `.finished -> bool`, `.passed_levels -> int`, `.remaining() -> float`, `.expired() -> bool`, `.elapsed() -> float`, `.submit(passed: bool) -> None` (passed → niveau suivant), `.score() -> int` (= `passed_levels * 100 // len(levels)`).
  - `ExamShell(session, workdir: Path, store: Store, lang="en", practice=False, stdin=None, stdout=None)` (sous-classe de `cmd.Cmd`, `use_rawinput=False` si `stdin` fourni) : commandes `subject`, `grademe`, `status`, `quit` ; en `practice` en plus `solution`, `skip`. `ExamShell.run() -> None` écrit le sujet courant puis `cmdloop()`.
  - Fichiers : le code utilisateur est dans `workdir/rendu/<name>/<file>` ; le sujet est écrit dans `workdir/subjects/<name>/subject.txt`.

- [ ] **Step 1: Écrire `tests/test_session.py`**

```python
import random
import unittest
from pathlib import Path

from examshell.session import Session
from examshell.subjects import Exercise


def ex(rank, name, level):
    return Exercise(rank, name, Path("."), {"level": level, "name": name})


EXOS = [ex("04", "a", 1), ex("04", "b", 1), ex("04", "c", 2), ex("03", "z", 1)]


class FakeClock:
    def __init__(self):
        self.t = 0.0

    def __call__(self):
        return self.t


class SessionTest(unittest.TestCase):
    def make(self, **kw):
        return Session(EXOS, "04", random.Random(1), **kw)

    def test_only_rank_exercises_and_levels(self):
        s = self.make()
        self.assertEqual(s.levels, [1, 2])
        self.assertIn(s.current.name, ("a", "b"))

    def test_progress_and_score(self):
        s = self.make()
        s.submit(False)
        self.assertEqual(s.current.level, 1)
        s.submit(True)
        self.assertEqual(s.current.name, "c")
        s.submit(True)
        self.assertTrue(s.finished)
        self.assertIsNone(s.current)
        self.assertEqual(s.score(), 100)

    def test_partial_score(self):
        s = self.make()
        s.submit(True)
        self.assertEqual(s.score(), 50)

    def test_timer(self):
        clock = FakeClock()
        s = self.make(clock=clock, duration=100)
        self.assertEqual(s.remaining(), 100)
        clock.t = 60
        self.assertEqual(s.remaining(), 40)
        self.assertFalse(s.expired())
        clock.t = 101
        self.assertTrue(s.expired())
        self.assertEqual(s.remaining(), 0)


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Implémenter `examshell/session.py`**

```python
import time


class Session:
    def __init__(self, exercises, rank, rng, clock=time.monotonic, duration=4 * 3600):
        self.exercises = [e for e in exercises if e.rank == rank]
        self.rank = rank
        self.rng = rng
        self.clock = clock
        self.duration = duration
        self.levels = sorted({e.level for e in self.exercises})
        self.passed_levels = 0
        self._start = clock()
        self._idx = 0
        self.current = None
        self._pick()

    @property
    def finished(self):
        return self.current is None

    def _pick(self):
        if self._idx >= len(self.levels):
            self.current = None
            return
        level = self.levels[self._idx]
        self.current = self.rng.choice([e for e in self.exercises if e.level == level])

    def elapsed(self):
        return self.clock() - self._start

    def remaining(self):
        return max(0.0, self.duration - self.elapsed())

    def expired(self):
        return self.elapsed() > self.duration

    def submit(self, passed):
        if passed and self.current is not None:
            self.passed_levels += 1
            self._idx += 1
            self._pick()

    def score(self):
        return self.passed_levels * 100 // max(1, len(self.levels))
```

- [ ] **Step 3: Lancer `tests.test_session`**

Run: `python3 -m unittest tests.test_session -v`
Expected: 4 tests PASS.

- [ ] **Step 4: Écrire `tests/test_shell.py`**

```python
import io
import json
import random
import tempfile
import unittest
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
        out, s = self.run_shell("quit\n")
        self.assertIn("Assignment name  : one", out)
        self.assertTrue((self.work / "subjects" / "one" / "subject.txt").exists())
        self.assertTrue((self.work / "rendu" / "one").is_dir())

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
        self.clock.t = 99999
        out, _ = self.run_shell("status\n")
        self.assertIn("Time is up", out)
        self.assertIn("Final score", out)

    def test_finishing_all_levels_ends(self):
        out, s = self.run_shell(
            "grademe\ngrademe\n",
            writes={"one": "def inc(x): return x + 1\n", "two": "def inc(x): return x + 1\n"})
        self.assertTrue(s.finished)
        self.assertIn("Final score: 100", out)
        self.assertEqual(self.store.data["sessions"][-1]["score"], 2)


if __name__ == "__main__":
    unittest.main()
```

Note : `record_session(rank, score, total, ...)` reçoit `passed_levels` et `len(levels)` ; le test ci-dessus vérifie `score == 2` (niveaux réussis).

- [ ] **Step 5: Implémenter `examshell/shell.py`**

```python
import cmd
import sys

from examshell.grader import grade
from examshell.subjects import render_subject


def _fmt(seconds):
    s = int(seconds)
    return f"{s // 3600:02d}:{s % 3600 // 60:02d}:{s % 60:02d}"


class ExamShell(cmd.Cmd):
    prompt = "examshell> "

    def __init__(self, session, workdir, store, lang="en", practice=False,
                 stdin=None, stdout=None):
        super().__init__(stdin=stdin, stdout=stdout or sys.stdout)
        if stdin is not None:
            self.use_rawinput = False
        self.session = session
        self.workdir = workdir
        self.store = store
        self.lang = lang
        self.practice = practice
        self._ended = False

    def say(self, text=""):
        self.stdout.write(text + "\n")

    # --- lifecycle -------------------------------------------------
    def run(self):
        self._present()
        self.cmdloop(intro=None)
        self._finish()

    def _present(self):
        ex = self.session.current
        if ex is None:
            return
        text = render_subject(ex.subject, self.lang)
        d = self.workdir / "subjects" / ex.name
        d.mkdir(parents=True, exist_ok=True)
        (d / "subject.txt").write_text(text, encoding="utf-8")
        (self.workdir / "rendu" / ex.name).mkdir(parents=True, exist_ok=True)
        self.say(text)
        self.say(f"Work in: rendu/{ex.name}/{ex.subject['file']}")

    def _finish(self):
        if self._ended:
            return
        self._ended = True
        s = self.session
        if not self.practice:
            self.store.record_session(s.rank, s.passed_levels, len(s.levels), s.elapsed())
        self.store.save()
        self.say(f"Final score: {s.score()}  ({s.passed_levels}/{len(s.levels)} levels)")

    def precmd(self, line):
        if self.session.expired() and not self.practice:
            self.say("Time is up!")
            return "quit"
        return line

    def postcmd(self, stop, line):
        return stop or self.session.finished

    def emptyline(self):
        pass

    def default(self, line):
        self.say(f"Unknown command: {line}")

    def do_EOF(self, arg):
        return True

    # --- commands --------------------------------------------------
    def do_quit(self, arg):
        """Leave the session."""
        return True

    def do_status(self, arg):
        """Show level, time left and attempts."""
        s = self.session
        ex = s.current
        if ex is None:
            self.say("No current exercise.")
            return
        self.say(f"Rank {s.rank} - Level {ex.level}/{s.levels[-1]} - {ex.name}")
        left = "unlimited" if self.practice else _fmt(s.remaining())
        self.say(f"Time left: {left}")

    def do_subject(self, arg):
        """Show the current subject again."""
        ex = self.session.current
        if ex:
            self.say(render_subject(ex.subject, self.lang))

    def do_grademe(self, arg):
        """Grade the current exercise."""
        ex = self.session.current
        user_file = self.workdir / "rendu" / ex.name / ex.subject["file"]
        sol = ex.solution_path if ex.solution_path.exists() else None
        gen = ex.gen_path if ex.has_gen else None
        self.say("Grading...")
        res = grade(ex.subject, user_file, solution=sol, gen=gen)
        self.store.record_attempt(ex.key, res.passed)
        self.store.save()
        if res.passed:
            self.say("Success!")
            self.session.submit(True)
            if not self.session.finished:
                self._present()
            return
        self.say("Failure!")
        if self.practice:
            for line in res.details:
                self.say(f"  [{res.layer}] {line}")
        else:
            self.say(f"  ({res.layer} check failed)")

    def do_solution(self, arg):
        """(practice) Show the reference solution."""
        if not self.practice:
            self.say("Unknown command: solution")
            return
        ex = self.session.current
        if ex and ex.solution_path.exists():
            self.say(ex.solution_path.read_text(encoding="utf-8"))

    def do_skip(self, arg):
        """(practice) Move on without passing."""
        if not self.practice:
            self.say("Unknown command: skip")
            return
        self.session._idx += 1
        self.session._pick()
        self._present()
```

- [ ] **Step 6: Lancer les tests**

Run: `python3 -m unittest tests.test_session tests.test_shell -v`
Expected: PASS. Points d'attention si un test échoue : (a) en mode examen le message d'échec ne doit pas contenir `expected` ; (b) `postcmd` arrête la boucle dès que la session est finie, `_finish` est alors appelé par `run()` ; (c) `test_eof` : `cmdloop` appelle `do_EOF` sur fin de flux.

- [ ] **Step 7: Commit**

```bash
git add examshell/session.py examshell/shell.py tests/test_session.py tests/test_shell.py
TZ=UTC git commit -m "feat: exam session and interactive shell"
```

---

### Task 7: CLI (examen, practice, list)

**Files:**
- Modify: `examshell/cli.py` (remplace le stub)
- Test: `tests/test_cli.py`

**Interfaces:**
- Consumes: tout ce qui précède.
- Produces: `main(argv: list[str], stdin=None, stdout=None) -> int`. Sous-commandes : (aucune) → examen ; `practice [exo]` ; `list`. Options : `--rank {03,04,05}`, `--lang {en,fr}`, `--workdir DIR` (défaut : dossier courant), `--seed N`. Sans `--rank` en examen, demande le rank sur stdin. `practice` sans exo choisit en priorité parmi les exos jamais réussis du rank (tous les exos du rank sinon).

- [ ] **Step 1: Écrire les tests**

```python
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

    def test_practice_named_exercise_and_french(self):
        code, out = self.call(["practice", "py_merge_sorted_lists", "--lang", "fr"], "quit\n")
        self.assertEqual(code, 0)
        self.assertIn("py_merge_sorted_lists", out)

    def test_practice_unknown_exercise(self):
        code, out = self.call(["practice", "nope"])
        self.assertEqual(code, 2)
        self.assertIn("Unknown exercise", out)


if __name__ == "__main__":
    unittest.main()
```

Ce test dépend des 28 `subject.json` générés Task 3.

- [ ] **Step 2: Lancer pour voir l'échec**

Run: `python3 -m unittest tests.test_cli -v`
Expected: FAIL (stub).

- [ ] **Step 3: Implémenter `examshell/cli.py`**

```python
import argparse
import random
import sys
from pathlib import Path

from examshell.session import Session
from examshell.shell import ExamShell
from examshell.state import Store, default_state_path
from examshell.subjects import load_exercises

RANKS = ("03", "04", "05")


def _parser():
    ap = argparse.ArgumentParser(prog="examshell")
    ap.add_argument("command", nargs="?", choices=["practice", "list"])
    ap.add_argument("exercise", nargs="?")
    ap.add_argument("--rank", choices=RANKS)
    ap.add_argument("--lang", choices=["en", "fr"], default="en")
    ap.add_argument("--workdir", default=".")
    ap.add_argument("--seed", type=int)
    return ap


def _list(exercises, out):
    cur = None
    for e in exercises:
        if e.rank != cur:
            cur = e.rank
            out.write(f"rank{cur}\n")
        out.write(f"  L{e.level} {e.name}\n")


def main(argv, stdin=None, stdout=None):
    out = stdout or sys.stdout
    inp = stdin or sys.stdin
    args = _parser().parse_args(argv)
    exercises = load_exercises()
    if args.command == "list":
        _list(exercises, out)
        return 0

    rng = random.Random(args.seed)
    store = Store(default_state_path())
    workdir = Path(args.workdir).resolve()

    if args.command == "practice":
        return _practice(args, exercises, rng, store, workdir, inp, out)

    rank = args.rank
    if not rank:
        out.write("Rank (03/04/05): ")
        out.flush()
        rank = inp.readline().strip()
    if rank not in RANKS:
        out.write(f"Invalid rank: {rank!r}\n")
        return 2
    session = Session(exercises, rank, rng)
    ExamShell(session, workdir, store, lang=args.lang, stdin=inp, stdout=out).run()
    return 0


def _practice(args, exercises, rng, store, workdir, inp, out):
    if args.exercise:
        pool = [e for e in exercises if e.name == args.exercise
                or e.key == args.exercise or e.name == f"py_{args.exercise}"]
        if not pool:
            out.write(f"Unknown exercise: {args.exercise}\n")
            return 2
        chosen = pool[0]
    else:
        pool = [e for e in exercises if not args.rank or e.rank == args.rank]
        fresh = set(store.never_passed([e.key for e in pool]))
        pool = [e for e in pool if e.key in fresh] or pool
        chosen = rng.choice(pool)
    # a one-exercise "session": same rank/level, no timer
    session = Session([chosen], chosen.rank, rng, duration=float("inf"))
    ExamShell(session, workdir, store, lang=args.lang, practice=True,
              stdin=inp, stdout=out).run()
    return 0
```

- [ ] **Step 4: Lancer les tests**

Run: `python3 -m unittest tests.test_cli -v`
Expected: 6 tests PASS.

- [ ] **Step 5: Essai manuel**

Run: `printf 'quit\n' | bin/examshell --rank 04 --seed 1`
Expected: sujet affiché au format 42, puis `Final score: 0  (0/4 levels)`.

- [ ] **Step 6: Commit**

```bash
git add examshell/cli.py tests/test_cli.py
TZ=UTC git commit -m "feat: command line (exam, practice, list)"
```

---

### Task 8: Solutions et générateurs — Rank 04 (7 exos)

**Files:**
- Create: `exercises/rank04/<exo>/solution.py` (7), `gen.py` pour 5 d'entre eux
- Test: `tests/test_exercises.py`

**Interfaces:**
- Consumes: `load_exercises`, `grade` ; contrat `gen.generate(rng) -> tuple`.
- Produces: `tests/test_exercises.py` — test paramétré sur **tous** les exos présents sous `exercises/` : (a) `subject.json` complet, (b) `solution.py` existe et passe `grade` avec ses propres `solution`/`gen`, (c) pour chaque exo avec `gen.py`, la couche différentielle exécute 200 cas sans `internal`.

- [ ] **Step 1: Écrire `tests/test_exercises.py`**

```python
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
```

Le contrôle de comptage échouera tant que Rank 03 et 05 n'ont pas leurs `solution.py` ; le test principal échoue aussi sur chaque exo sans solution. C'est le suivi d'avancement des Tasks 8-10.

- [ ] **Step 2: Lancer pour voir l'échec**

Run: `python3 -m unittest tests.test_exercises -v`
Expected: FAIL (`missing solution.py` pour les 28 exos).

- [ ] **Step 3: Écrire les 7 solutions** (`exercises/rank04/<exo>/solution.py`), chacune respectant les interdits de son sujet :

`py_array_rotation_detector/solution.py`
```python
def array_rotation_detector(arr1: list, arr2: list) -> bool:
    if len(arr1) != len(arr2):
        return False
    if not arr1:
        return True
    doubled = arr1 + arr1
    n = len(arr1)
    return any(doubled[i:i + n] == arr2 for i in range(n))
```

`py_constellation_mapper/solution.py`
```python
def constellation_mapper(stars: list[tuple[int, int]], dim: int) -> list[str]:
    grid = [["."] * dim for _ in range(dim)]
    for r, c in stars:
        if 0 <= r < dim and 0 <= c < dim:
            grid[r][c] = "*"
    return ["".join(row) for row in grid]
```
Vérifier les 6 exemples du sujet : si l'un contredit (ordre `(row, col)`, hors-limites), ajuster la solution pour que tous les exemples passent — le sujet fait foi.

`py_list_intersection_finder/solution.py`
```python
def list_intersection_finder(lists: list[list[int]]) -> list[int]:
    if not lists:
        return []
    common = set(lists[0])
    for sub in lists[1:]:
        common &= set(sub)
    return sorted(common)
```

`py_merge_sorted_lists/solution.py` (sans `sorted`, `.sort`, `heapq.merge`)
```python
import heapq


def merge_sorted_lists(lists: list[list[int]]) -> list[int]:
    heap = [(lst[0], i, 0) for i, lst in enumerate(lists) if lst]
    heapq.heapify(heap)
    out = []
    while heap:
        val, i, j = heapq.heappop(heap)
        out.append(val)
        if j + 1 < len(lists[i]):
            heapq.heappush(heap, (lists[i][j + 1], i, j + 1))
    return out
```

`py_palindrome_partitioner/solution.py`
```python
def palindrome_partitioner(s: str) -> int:
    n = len(s)
    if n == 0:
        return 0
    pal = [[False] * n for _ in range(n)]
    cuts = [0] * n
    for i in range(n):
        best = i
        for j in range(i + 1):
            if s[j] == s[i] and (i - j < 2 or pal[j + 1][i - 1]):
                pal[j][i] = True
                best = 0 if j == 0 else min(best, cuts[j - 1] + 1)
        cuts[i] = best
    return cuts[-1]
```

`py_package_dependency_resolver/solution.py` (sans `graphlib.TopologicalSorter`) — **lire le sujet** pour l'ordre de départage et le résultat en cas de cycle ; point de départ :
```python
from collections import deque


def package_dependency_resolver(packages: dict[str, list[str]]) -> list[str]:
    indeg = {p: 0 for p in packages}
    users = {}
    for p, deps in packages.items():
        for d in deps:
            indeg.setdefault(d, 0)
            users.setdefault(d, []).append(p)
            indeg[p] += 1
    queue = deque(sorted(k for k, v in indeg.items() if v == 0))
    order = []
    while queue:
        u = queue.popleft()
        order.append(u)
        for v in sorted(users.get(u, [])):
            indeg[v] -= 1
            if indeg[v] == 0:
                queue.append(v)
    return order if len(order) == len(indeg) else []
```
Ajuster (cycle → `[]` ou exception, ordre) jusqu'à ce que les 5 exemples du sujet passent.

`py_sliding_window_maximum/solution.py`
```python
from collections import deque


def sliding_window_maximum(nums: list[int], k: int) -> list[int]:
    if not nums or k <= 0:
        return []
    q = deque()
    out = []
    for i, v in enumerate(nums):
        while q and q[0] <= i - k:
            q.popleft()
        while q and nums[q[-1]] < v:
            q.pop()
        q.append(i)
        if i >= k - 1:
            out.append(nums[q[0]])
    return out
```

- [ ] **Step 4: Écrire les 5 générateurs** (`gen.py`) — uniquement des entrées respectant les préconditions du sujet :

`py_array_rotation_detector/gen.py`
```python
def generate(rng):
    n = rng.randint(0, 6)
    a = [rng.randint(0, 3) for _ in range(n)]
    if rng.random() < 0.5 and n:
        k = rng.randint(0, n - 1)
        return (a, a[k:] + a[:k])
    return (a, [rng.randint(0, 3) for _ in range(rng.randint(0, 6))])
```

`py_list_intersection_finder/gen.py`
```python
def generate(rng):
    return ([[rng.randint(-3, 6) for _ in range(rng.randint(0, 6))]
             for _ in range(rng.randint(1, 4))],)
```

`py_merge_sorted_lists/gen.py` (listes déjà triées — précondition du sujet ; doublons et négatifs inclus)
```python
def generate(rng):
    return ([sorted(rng.randint(-5, 5) for _ in range(rng.randint(0, 6)))
             for _ in range(rng.randint(0, 5))],)
```

`py_palindrome_partitioner/gen.py`
```python
def generate(rng):
    return ("".join(rng.choice("abc") for _ in range(rng.randint(0, 10))),)
```

`py_sliding_window_maximum/gen.py`
```python
def generate(rng):
    nums = [rng.randint(-9, 9) for _ in range(rng.randint(1, 12))]
    return (nums, rng.randint(1, len(nums)))
```

Pas de `gen.py` pour `py_constellation_mapper` (comportement hors limites non garanti par le sujet) ni `py_package_dependency_resolver` (ordre de départage non garanti par le sujet) : ces deux exos sont corrigés par exemples + interdits seulement.

- [ ] **Step 5: Vérifier Rank 04**

Run: `python3 -m unittest tests.test_exercises -v 2>&1 | grep -E "rank04|04/" | head -20`
Expected: aucun échec pour les 7 clés `04/...` (les échecs `03/` et `05/` restent attendus jusqu'aux Tasks 9-10). Pour isoler : `python3 - <<'EOF'` avec `load_exercises()` filtré sur `rank == "04"` et `grade(...)` ; tous `passed`.

- [ ] **Step 6: Commit**

```bash
git add exercises/rank04 tests/test_exercises.py
TZ=UTC git commit -m "feat: rank 04 reference solutions and generators"
```

---

### Task 9: Solutions et générateurs — Rank 03 (14 exos)

**Files:**
- Create: `exercises/rank03/<exo>/solution.py` (14), `gen.py` pour ceux dont le sujet détermine entièrement la sortie

**Interfaces:**
- Consumes: `exercises/rank03/*/subject.json` (signature, description, exemples, interdits), contrat `gen.generate(rng) -> tuple`, `tests/test_exercises.py`.

Procédure pour **chaque** exo de `exercises/rank03/` (lister avec `python3 -c "from examshell.subjects import load_exercises as l; [print(e.key, e.subject['signature']) for e in l() if e.rank=='03']"`) :

- [ ] **Step 1:** Lire `subject.json` : description `en`, signature, exemples, `forbidden`.
- [ ] **Step 2:** Écrire `solution.py` définissant exactement la fonction de la signature (nom, paramètres), respectant `forbidden` (ex. `py_cryptic_sorter` : ni `sorted()` ni `list.sort()` → écrire un tri à la main). Si la description est ambiguë, le comportement fixé par les exemples fait foi.
- [ ] **Step 3:** Si la description (règles + cas limites) détermine entièrement la sortie pour toute entrée valide, écrire `gen.py` avec `generate(rng) -> tuple` produisant des entrées valides (courtes, alphabet réduit pour provoquer des collisions). Sinon, ne pas écrire de `gen.py` et le noter dans le message de commit.
- [ ] **Step 4:** Lancer `python3 -m unittest tests.test_exercises -v` et ne passer à l'exo suivant que lorsque la clé `03/<exo>` passe.

Contrôles propres à ce rank :
- `py_cryptic_sorter` a des interdits : vérifier que la solution ne contient ni `sorted` ni `.sort` (la couche `forbidden` le détecte).
- `py_number_base_converter` : si le sujet précise bases 2-36, casse et valeurs invalides, le `gen.py` ne produit que des entrées valides.
- `py_whisper_cipher` / `py_twist_sequence` : `gen.py` inclut décalages négatifs et supérieurs à la longueur/26 uniquement si le sujet les autorise.

- [ ] **Step 5: Vérification finale du rank**

Run: `python3 -m unittest tests.test_exercises -v`
Expected: aucun échec pour les 14 clés `03/...`.

- [ ] **Step 6: Commit**

```bash
git add exercises/rank03
TZ=UTC git commit -m "feat: rank 03 reference solutions and generators"
```

---

### Task 10: Solutions et générateurs — Rank 05 (7 exos)

**Files:**
- Create: `exercises/rank05/<exo>/solution.py` (7), `gen.py` si le sujet le permet

**Interfaces:** identiques à la Task 9.

- [ ] **Step 1:** Appliquer la procédure de la Task 9 (Steps 1-4) aux 7 exos de `exercises/rank05/`. Particularités :
  - Les noms de fonction ne suivent pas le nom du fichier : `py_compress_decompress` → `compress`, `py_spiral_matrix` → `generate_spiral`, `py_graph_cycle_detector` → `py_graph_cycle_detector`, `py_room_scheduler` → `py_room_scheduler`. La signature fait foi (`function_name`).
  - `py_room_scheduler` retourne `dict[str, Any]` et `py_prism_detector` n'a pas d'annotation de retour : se calquer strictement sur les exemples (clés, types exacts) ; pas de `gen.py` si la forme du résultat n'est pas entièrement spécifiée.
  - `py_graph_cycle_detector` interdit `graphlib.TopologicalSorter`.
  - Les sujets de ce rank n'ont que 2-3 exemples : n'écrire un `gen.py` que si les règles écrites déterminent la sortie sans ambiguïté (candidats probables : `py_compress_decompress`, `py_spiral_matrix`, `py_graph_cycle_detector`, `py_island_matrix_counter`).

- [ ] **Step 2: Vérification complète**

Run: `python3 -m unittest discover -s tests -t . -v`
Expected: toute la suite PASS, y compris `test_all_exercises` (28 exos) et `test_expected_counts`.

- [ ] **Step 3: Commit**

```bash
git add exercises/rank05
TZ=UTC git commit -m "feat: rank 05 reference solutions and generators"
```

---

### Task 11: Test de bout en bout, README, audit d'anonymat

**Files:**
- Create: `tests/test_e2e.py`
- Modify: `README.md`

**Interfaces:**
- Consumes: `bin/examshell`, `exercises/` complets.

- [ ] **Step 1: Écrire le test de bout en bout** — une session Rank 04 réelle, scriptée, où le « candidat » recopie `solution.py` pour chaque exo tiré

```python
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
        work = Path(tempfile.mkdtemp())
        env = dict(os.environ, EXAMSHELL_HOME=str(work / "home"), PYTHONPATH=str(ROOT))
        rank = [e for e in load_exercises() if e.rank == "04"]
        levels = sorted({e.level for e in rank})
        # Pre-place every candidate file: only the drawn exercise is ever graded.
        for e in rank:
            d = work / "rendu" / e.name
            d.mkdir(parents=True)
            shutil.copy(e.solution_path, d / e.subject["file"])
        p = subprocess.run(
            [sys.executable, "-m", "examshell", "--rank", "04", "--seed", "3",
             "--workdir", str(work)],
            input="grademe\n" * len(levels), capture_output=True, text=True,
            env=env, timeout=120)
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(p.stdout.count("Success!"), len(levels))
        self.assertIn("Final score: 100", p.stdout)
        self.assertTrue((work / "home" / "state.json").exists())


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Lancer toute la suite**

Run: `python3 -m unittest discover -s tests -t . -v`
Expected: tout PASS.

- [ ] **Step 3: Compléter `README.md`** : prérequis (Python 3.10+), `bin/examshell`, `practice`, `list`, options (`--rank`, `--lang`, `--workdir`, `--seed`), chemin du code (`rendu/<exo>/<fichier>`), régénération des sujets (`python3 scripts/build_subjects.py`), mention que les sujets proviennent de 42exam.net (site non officiel) et que les `solution.py` sont des solutions de référence de ce dépôt.

- [ ] **Step 4: Audit d'anonymat** (le motif est fourni par l'utilisateur via la variable d'environnement, jamais écrit dans le dépôt)

```bash
git log --all --format='%an | %ae | %cn | %ce | %ad'
grep -rIniE "$ANON_PATTERNS|/home/|/Users/|@gmail" . --exclude-dir=.git
git status --short
```
Expected: l'historique n'affiche que `anonymous | anonymous@example.invalid` avec dates en `+0000` ; le `grep` ne retourne rien (si `$ANON_PATTERNS` est vide, utiliser un motif qui ne matche rien, ex. `ZZZZ`) ; `git status` propre. Corriger toute fuite avant de continuer, avec `git commit --amend` / nouveau commit — jamais de push avant que ce contrôle passe.

- [ ] **Step 5: Commit**

```bash
git add tests/test_e2e.py README.md
TZ=UTC git commit -m "test: end-to-end session; docs"
```

- [ ] **Step 6: Publication (confirmation requise)** — ne pas pousser sans accord explicite de l'utilisateur : le propriétaire du dépôt distant est visible publiquement sur GitHub et peut révéler son identité. Une fois confirmé :

```bash
git remote add origin <URL fournie par l'utilisateur>
git push -u origin main
```
