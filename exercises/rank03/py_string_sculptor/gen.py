def generate(rng):
    return ("".join(rng.choice("abcXYZ12. ") for _ in range(rng.randint(0, 12))),)
