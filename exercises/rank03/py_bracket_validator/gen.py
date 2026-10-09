def generate(rng):
    return ("".join(rng.choice("()[]{}a") for _ in range(rng.randint(0, 10))),)
