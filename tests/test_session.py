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
