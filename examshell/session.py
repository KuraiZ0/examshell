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
