def generate(rng):
    return ([sorted(rng.randint(-3, 6) for _ in range(rng.randint(0, 6)))
             for _ in range(rng.randint(1, 4))],)
