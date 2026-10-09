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
    names, attrs, imported = set(), set(), set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Name):
            names.add(node.id)
        elif isinstance(node, ast.Attribute):
            attrs.add(node.attr)
        elif isinstance(node, (ast.Import, ast.ImportFrom)):
            for a in node.names:
                imported.add(a.name.split(".")[-1])
    hits = []
    for entry in forbidden:
        bare = entry.replace("()", "")
        last = bare.split(".")[-1]
        if not last:
            continue
        if "." in bare:
            found = last in attrs or last in imported
        else:
            found = last in names or last in imported
        if found:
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
    source = user_file.read_text(encoding="utf-8-sig", errors="replace")
    try:
        hits = check_forbidden(source, subject.get("forbidden", []))
    except SyntaxError as e:
        return GradeResult(False, "load", [f"syntax error line {e.lineno}: {e.msg}"])
    except ValueError as e:
        return GradeResult(False, "load", [f"cannot parse file: {e}"])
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
