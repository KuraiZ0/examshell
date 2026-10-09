def generate(rng):
    a = "".join(rng.choice("abA !") for _ in range(rng.randint(0, 6)))
    if rng.random() < 0.5:
        l = list(a)
        rng.shuffle(l)
        return (a, "".join(l))
    return (a, "".join(rng.choice("abA !") for _ in range(rng.randint(0, 6))))
