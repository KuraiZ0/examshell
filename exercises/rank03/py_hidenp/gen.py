def generate(rng):
    big = "".join(rng.choice("abA") for _ in range(rng.randint(0, 8)))
    if big and rng.random() < 0.5:
        small = "".join(c for c in big if rng.random() < 0.5)
    else:
        small = "".join(rng.choice("abA") for _ in range(rng.randint(0, 4)))
    return (small, big)
