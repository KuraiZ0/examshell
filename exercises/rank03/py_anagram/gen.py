def generate(rng):
    def s():
        return "".join(rng.choice("abAB  ") for _ in range(rng.randint(0, 7)))
    a = s()
    if rng.random() < 0.5:
        l = list(a.swapcase())
        rng.shuffle(l)
        return (a, "".join(l))
    return (a, s())
