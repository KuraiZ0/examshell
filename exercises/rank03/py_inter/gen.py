def generate(rng):
    return tuple("".join(rng.choice("abcdA") for _ in range(rng.randint(0, 7)))
                 for _ in range(2))
