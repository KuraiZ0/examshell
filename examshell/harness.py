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
    # examples may call sibling functions (e.g. compress/decompress)
    scope = {k: v for k, v in vars(mod).items() if callable(v) and not k.startswith("_")}
    scope[func] = fn
    results = []
    for ex in examples:
        try:
            got = eval(ex["input"], {"__builtins__": __builtins__}, scope)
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
