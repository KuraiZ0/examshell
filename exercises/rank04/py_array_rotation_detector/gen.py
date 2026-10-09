def generate(rng):
    n = rng.randint(0, 6)
    a = [rng.randint(0, 3) for _ in range(n)]
    if rng.random() < 0.5 and n:
        k = rng.randint(0, n - 1)
        return (a, a[k:] + a[:k])
    return (a, [rng.randint(0, 3) for _ in range(rng.randint(0, 6))])
