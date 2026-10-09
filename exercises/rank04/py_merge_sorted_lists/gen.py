def generate(rng):
    return ([sorted(rng.randint(-5, 5) for _ in range(rng.randint(0, 6)))
             for _ in range(rng.randint(0, 5))],)
