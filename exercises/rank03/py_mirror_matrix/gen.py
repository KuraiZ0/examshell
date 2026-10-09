def generate(rng):
    w = rng.randint(1, 5)
    return ([[rng.randint(-9, 9) for _ in range(w)]
             for _ in range(rng.randint(1, 4))],)
