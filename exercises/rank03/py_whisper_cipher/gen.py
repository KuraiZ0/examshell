def generate(rng):
    return ("".join(rng.choice("abxyzAXYZ 1!") for _ in range(rng.randint(0, 8))),
            rng.randint(-60, 60))
