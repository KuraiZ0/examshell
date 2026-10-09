def generate(rng):
    return ("".join(rng.choice("012389a") for _ in range(rng.randint(0, 10))),)
