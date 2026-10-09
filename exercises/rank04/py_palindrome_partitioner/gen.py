def generate(rng):
    return ("".join(rng.choice("abc") for _ in range(rng.randint(0, 10))),)
