def generate(rng):
    return ([rng.randint(-9, 9) for _ in range(rng.randint(0, 6))],
            rng.randint(0, 15))
