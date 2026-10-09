def generate(rng):
    if rng.random() < 0.1:
        return ("",)
    n = rng.randint(1, 4)
    half = [rng.choice("abAB") for _ in range(n)]
    if rng.random() < 0.5:
        half = half + ([rng.choice("ab")] if rng.random() < 0.5 else []) + half[::-1]
    else:
        half = half + [rng.choice("abAB") for _ in range(rng.randint(0, 3))]
    out = []
    for c in half:
        out.append(c)
        if rng.random() < 0.3:
            out.append(rng.choice(" ,1"))
    return ("".join(out),)
