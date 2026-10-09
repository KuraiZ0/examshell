import argparse
import random
import sys
from pathlib import Path

from examshell.session import Session
from examshell.shell import ExamShell
from examshell.state import Store, default_state_path
from examshell.subjects import load_exercises

RANKS = ("03", "04", "05")


def _rank(value):
    return value.strip().zfill(2)


def _parser():
    ap = argparse.ArgumentParser(prog="examshell")
    ap.add_argument("command", nargs="?", choices=["practice", "list"])
    ap.add_argument("exercise", nargs="?")
    ap.add_argument("--rank", type=_rank, choices=RANKS)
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
    args = _parser().parse_intermixed_args(argv)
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
        try:
            rank = _rank(inp.readline())
        except KeyboardInterrupt:
            out.write("\nAborted.\n")
            return 2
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
