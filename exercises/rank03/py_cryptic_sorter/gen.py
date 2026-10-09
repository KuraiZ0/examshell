def generate(rng):
    return ([
        "".join(rng.choice("aAbBeE") for _ in range(rng.randint(0, 4)))
        for _ in range(rng.randint(0, 8))
    ],)
