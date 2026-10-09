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
        try:
            self._present()
            while True:
                try:
                    self.cmdloop(intro=None)
                    break
                except KeyboardInterrupt:
                    self.say("")
                    self.say("(type quit to leave)")
        finally:
            self._finish()

    def _present(self):
        ex = self.session.current
        if ex is None:
            return
        text = render_subject(ex.subject, self.lang)
        d = self.workdir / "subject"
        d.mkdir(parents=True, exist_ok=True)
        (d / "subject.txt").write_text(text, encoding="utf-8")
        rendu = self.workdir / "rendu" / ex.name
        rendu.mkdir(parents=True, exist_ok=True)
        stub = rendu / ex.subject["file"]
        if not stub.exists():
            stub.write_text(ex.subject["signature"] + "\n    pass\n", encoding="utf-8")
        self.say(text)
        self.say(f"Work in: rendu/{ex.name}/{ex.subject['file']}")

    def _finish(self):
        if self._ended:
            return
        self._ended = True
        s = self.session
        try:
            if not self.practice:
                self.store.record_session(s.rank, s.passed_levels, len(s.levels), s.elapsed())
            self.store.save()
        except Exception:
            self.say("Warning: could not save progress.")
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
        self.say(f"Rank {s.rank} - Level {ex.level}/{s.levels[-1]} - {ex.name}")
        left = "unlimited" if self.practice else _fmt(s.remaining())
        self.say(f"Time left: {left}")
        rec = self.store.data["exercises"].get(ex.key)
        attempts = rec.get("attempts", 0) if isinstance(rec, dict) else 0
        self.say(f"Attempts: {attempts}")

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
        user_file = self.workdir / "rendu" / ex.name / ex.subject["file"]
        sol = ex.solution_path if ex.solution_path.exists() else None
        gen = ex.gen_path if ex.has_gen else None
        self.say("Grading...")
        try:
            res = grade(ex.subject, user_file, solution=sol, gen=gen)
        except KeyboardInterrupt:
            self.say("")
            self.say("Interrupted.")
            return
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
        if self.session.finished:
            return
        self.session._idx += 1
        self.session._pick()
        self._present()
