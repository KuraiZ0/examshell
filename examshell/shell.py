import cmd
import re
import shutil
import sys

from examshell.banner import LINES
from examshell.grader import grade
from examshell.hints import build_hints
from examshell.subjects import render_subject


BAR = "=" * 50
G, R, Y, C, B, D, X = ("\033[32m", "\033[31m", "\033[33m", "\033[36m",
                       "\033[1m", "\033[2m", "\033[0m")


def _fmt(seconds):
    s = int(seconds)
    return f"{s // 3600}:{s % 3600 // 60:02d}:{s % 60:02d}"


def _crop(line, cols):
    out, seen = [], 0
    for tok in re.split(r"(\033\[[0-9;]*m)", line):
        if tok.startswith("\033["):
            out.append(tok)
        else:
            out.append(tok[:max(0, cols - seen)])
            seen += len(tok)
    return "".join(out) + X


class ExamShell(cmd.Cmd):
    prompt = "  exam > "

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
        self.cheat = False
        self._ended = False
        self._hints = []
        self._hint_idx = 0
        self.tty = bool(getattr(self.stdout, "isatty", lambda: False)()
                        and getattr(self.stdin, "isatty", lambda: False)())
        if practice:
            self.prompt = "  practice > "
        if not self.tty:
            self.prompt = self.prompt.strip() + " "

    def c(self, code, text):
        return f"{code}{text}{X}" if self.tty else text

    def _clear(self):
        if self.tty:
            self.stdout.write("\033[2J\033[H")

    def _banner(self):
        if not self.tty:
            return
        cols = shutil.get_terminal_size().columns
        self.say("\n".join(_crop(l, cols) for l in LINES) + "\n")

    def say(self, text=""):
        self.stdout.write(text + "\n")

    # --- lifecycle -------------------------------------------------
    def run(self):
        try:
            if self.tty and not self.practice and not self._greet():
                self._ended = True
                return
            self._present()
            while True:
                try:
                    self.cmdloop(intro=None)
                    break
                except KeyboardInterrupt:
                    self.say("")
                    break
        finally:
            self._finish()

    def _greet(self):
        self._clear()
        self._banner()
        self.say(f"{BAR}\n        EXAM TRAINER  (Python)\n{BAR}\n")
        self.say("   Type 'start' to begin the exam")
        self.say("   Type 'quit'  to exit\n" + BAR + "\n")
        while True:
            try:
                cmd = input("  > ").strip().lower()
            except (EOFError, KeyboardInterrupt):
                self.say("\n  Goodbye!")
                return False
            if cmd == "start":
                self.session._start = self.session.clock()
                return True
            if cmd in ("quit", "exit"):
                self.say("\n  Goodbye!")
                return False
            self.say("  Invalid command. Type 'start' or 'quit'.")

    def _present(self):
        ex = self.session.current
        if ex is None:
            return
        s = self.session
        self._hints, self._hint_idx = [], 0
        text = render_subject(ex.subject, self.lang)
        d = self.workdir / "subjects"
        d.mkdir(parents=True, exist_ok=True)
        (d / f"{ex.name}.txt").write_text(text, encoding="utf-8")
        rendu = self.workdir / "rendu" / ex.name
        rendu.mkdir(parents=True, exist_ok=True)
        stub = rendu / ex.subject["file"]
        if not stub.exists():
            stub.write_text(ex.subject["signature"] + "\n    pass\n", encoding="utf-8")
        self._clear()
        self._banner()
        left = "unlimited" if self.practice else _fmt(s.remaining())
        self.say(BAR)
        self.say(f"  Level {s.stage}/{s.levels[-1]}  |  {self.c(C, ex.name)}")
        self.say(f"  Score: {self.c(G, str(s.score()) + '/100')}  |  Time left: {left}")
        self.say(BAR + "\n")
        self.say(f"  Subject: {self.c(G, f'subjects/{ex.name}.txt')}")
        self.say(f"  Turn in: {self.c(G, f'rendu/{ex.name}/{ex.subject['file']}')}\n")
        cmds = "grademe  status  subject  help  quit"
        if self.practice:
            cmds += "  hint  solution  skip"
        if self.cheat:
            cmds += "  nocd"
        self.say(f"  Commands: {cmds}\n")

    def _finish(self):
        if self._ended:
            return
        self._ended = True
        s = self.session
        for sub in ("rendu", "subjects"):
            shutil.rmtree(self.workdir / sub, ignore_errors=True)
        try:
            if not self.practice:
                self.store.record_session(s.rank, s.passed_levels, len(s.levels), s.elapsed())
            self.store.save()
        except Exception:
            self.say("Warning: could not save progress.")
        self.say(BAR)
        self.say(f"   Final score: {s.score()}/100")
        self.say(f"   Levels done: {s.passed_levels}/{len(s.levels)}")
        if not self.practice:
            self.say(f"   Time used  : {_fmt(s.elapsed())}")
        self.say(BAR)

    def precmd(self, line):
        if self.session.expired() and not self.practice:
            self.say("  TIME IS UP!")
            return "quit"
        return line

    def postcmd(self, stop, line):
        return stop or self.session.finished

    def emptyline(self):
        pass

    def default(self, line):
        self.say(f"Unknown command: {line}")

    def do_EOF(self, arg):
        self.say("")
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
        left = "unlimited" if self.practice else _fmt(s.remaining())
        self.say(f"\n  -- Status ----------------------------")
        self.say(f"  Score : {s.score()}/100")
        self.say(f"  Level : {s.stage}/{s.levels[-1]}  (rank {s.rank})")
        self.say(f"  Task  : {ex.name}")
        self.say(f"  Time  : {left}")
        cd = 0 if self.practice else s.cooldown_remaining()
        if cd > 0:
            self.say(f"  Cooldown : {_fmt(cd)}")
        rec = self.store.data["exercises"].get(ex.key)
        attempts = rec.get("attempts", 0) if isinstance(rec, dict) else 0
        self.say(f"  Attempts: {attempts}\n")

    def do_help(self, arg):
        """Show commands."""
        self.say("\n  grademe   grade your current solution")
        self.say("  status    score, level, time, cooldown, attempts")
        self.say("  subject   show the current subject")
        self.say("  quit      abort and show final score")
        if self.practice:
            self.say("  hint      next progressive hint (approach, edge cases, skeleton)")
            self.say("  solution  show the reference solution\n  skip      next exercise")
        if self.cheat:
            self.say("  nocd      (cheat) remove the grademe cooldown")
        self.say("")

    def do_subject(self, arg):
        """Show the current subject again."""
        ex = self.session.current
        if ex:
            self.say(render_subject(ex.subject, self.lang))

    def do_grademe(self, arg):
        """Grade the current exercise."""
        ex = self.session.current
        if ex is None:
            self.say("No current exercise.")
            return
        if not self.practice:
            cd = self.session.cooldown_remaining()
            if cd > 0:
                self.say(self.c(Y, f"\n  Cooldown active! Wait {_fmt(cd)} before grading again.\n"))
                return
        user_file = self.workdir / "rendu" / ex.name / ex.subject["file"]
        sol = ex.solution_path if ex.solution_path.exists() else None
        gen = ex.gen_path if ex.has_gen else None
        self.say(f"\n  Running checks on {ex.name}...")
        try:
            res = grade(ex.subject, user_file, solution=sol, gen=gen)
        except KeyboardInterrupt:
            self.say("")
            self.say("Interrupted.")
            return
        self.store.record_attempt(ex.key, res.passed)
        self.store.save()
        if res.passed:
            self.say(self.c(G, "\n  Success! All checks passed."))
            self.session.submit(True)
            if not self.session.finished:
                if self.tty:
                    try:
                        input("  Press Enter to continue to the next level...")
                    except (EOFError, KeyboardInterrupt):
                        pass
                self._present()
            return
        self.say(self.c(R, "\n  Failure!"))
        if not self.practice:
            self.session.register_failure()
            self.say(self.c(Y, f"  Next grademe available in: {_fmt(self.session.cooldown())}"))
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
        if self.session.finished:
            return
        self.session.skip()
        self._present()

    def do_cheat(self, arg):
        """(hidden) Toggle cheat mode in the exam."""
        if self.practice:
            self.say("Unknown command: cheat")
            return
        self.cheat = not self.cheat
        self.say(self.c(Y, f"  Cheat mode {'ON  (nocd available)' if self.cheat else 'OFF'}."))

    def do_nocd(self, arg):
        """(cheat) Remove the grademe cooldown."""
        if not self.cheat:
            self.say("Unknown command: nocd")
            return
        self.session.clear_cooldown()
        self.say(self.c(Y, "  Cooldown removed."))

    def do_hint(self, arg):
        """(practice) Reveal the next hint for the current exercise."""
        if not self.practice:
            self.say("Unknown command: hint")
            return
        ex = self.session.current
        if ex is None:
            return
        if not self._hints:
            src = (ex.solution_path.read_text(encoding="utf-8")
                   if ex.solution_path.exists() else "")
            self._hints = build_hints(ex.subject, src, self.lang)
        if not self._hints:
            self.say("No hint available for this exercise.")
            return
        if self._hint_idx >= len(self._hints):
            self.say(self.c(Y, "  No more hints. Type 'solution' if you really are stuck."))
            return
        self._hint_idx += 1
        self.say(self.c(Y, f"\n  Hint {self._hint_idx}/{len(self._hints)}"))
        for line in self._hints[self._hint_idx - 1].splitlines():
            self.say(f"  {line}")
        self.say("")
