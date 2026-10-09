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
