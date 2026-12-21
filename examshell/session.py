import time

INITIAL_COOLDOWN = 120
STAGES = 4


class Session:
    def __init__(self, exercises, rank, rng, clock=time.monotonic, duration=4 * 3600):
        self.exercises = [e for e in exercises if e.rank == rank]
        self.rank = rank
        self.rng = rng
        self.clock = clock
        self.duration = duration
        pool = sorted(self.exercises, key=lambda e: (e.level, e.name))
        n = min(STAGES, len(pool))
        self._groups = [pool[i * len(pool) // n:(i + 1) * len(pool) // n] for i in range(n)] if n else []
        self.levels = list(range(1, n + 1))
        self.passed_levels = 0
        self._start = clock()
        self.fail_count = 0
        self._last_fail = None
        self._idx = 0
        self.current = None
        self._pick()

    @property
    def stage(self):
        return self._idx + 1

    @property
    def finished(self):
        return self.current is None

    def _pick(self):
        if self._idx >= len(self.levels):
            self.current = None
            return
        self.current = self.rng.choice(self._groups[self._idx])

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

    def skip(self):
        if self.current is not None:
            self._idx += 1
            self._pick()

    def points_for_level(self, i):
        n = max(1, len(self.levels))
        return 100 // n + (1 if i < 100 % n else 0)

    def score(self):
        return sum(self.points_for_level(i) for i in range(self.passed_levels))

    def register_failure(self):
        self.fail_count += 1
        self._last_fail = self.clock()

    def clear_cooldown(self):
        self._last_fail = None

    def cooldown(self):
        return INITIAL_COOLDOWN * 2 ** max(0, self.fail_count - 1)

    def cooldown_remaining(self):
        if self._last_fail is None:
            return 0.0
        return max(0.0, self.cooldown() - (self.clock() - self._last_fail))
