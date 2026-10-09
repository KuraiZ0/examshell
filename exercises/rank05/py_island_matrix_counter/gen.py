def generate(rng):
    # rectangular, non-empty rows; the empty matrix is covered by the subject example
    h, w = rng.randint(1, 6), rng.randint(1, 6)
    p = rng.choice([0.3, 0.5, 0.7])
    return ([["1" if rng.random() < p else "0" for _ in range(w)] for _ in range(h)],)
