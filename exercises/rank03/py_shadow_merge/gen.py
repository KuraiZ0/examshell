def generate(rng):
    return tuple(sorted(rng.randint(-4, 6) for _ in range(rng.randint(0, 6)))
                 for _ in range(2))
