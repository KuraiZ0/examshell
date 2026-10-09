import json
import re
from dataclasses import dataclass
from pathlib import Path

EXERCISES_ROOT = Path(__file__).resolve().parent.parent / "exercises"

_IDENT = re.compile(r"[A-Za-z_$][\w$]*")


def _js_to_json(src):
    """Turn a JS literal into JSON text, string-aware.

    Strips comments, quotes bare keys and drops trailing commas, all only
    outside of double-quoted strings (which are copied verbatim).
    """
    out = []
    comma_at = None  # index in out of a pending comma
    i, n = 0, len(src)
    while i < n:
        c = src[i]
        if c == '"':
            j = i + 1
            while j < n and src[j] != '"':
                j += 2 if src[j] == "\\" else 1
            out.append(src[i:j + 1])
            comma_at = None
            i = j + 1
        elif src.startswith("//", i):
            j = src.find("\n", i)
            i = n if j < 0 else j
        elif src.startswith("/*", i):
            j = src.find("*/", i + 2)
            i = n if j < 0 else j + 2
        elif c.isspace():
            out.append(c)
            i += 1
        elif c in "}]":
            if comma_at is not None:
                out[comma_at] = ""
                comma_at = None
            out.append(c)
            i += 1
        elif c == ",":
            comma_at = len(out)
            out.append(c)
            i += 1
        else:
            m = _IDENT.match(src, i)
            if m:
                rest = src[m.end():].lstrip()
                if rest.startswith(":"):
                    out.append(f'"{m.group(0)}"')
                else:
                    out.append(m.group(0))
                i = m.end()
            else:
                out.append(c)
                i += 1
            comma_at = None
    return "".join(out)


def parse_data_js(text):
    m = re.search(r"var\s+SUBJECTS\s*=\s*", text)
    if not m:
        raise ValueError("SUBJECTS literal not found")
    body = _js_to_json(text[m.end():]).strip()
    if body.endswith(";"):
        body = body[:-1]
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
