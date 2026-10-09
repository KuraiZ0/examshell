def generate(rng):
    # letters only: digits in the input would make the output ambiguous to specify
    n = rng.randint(0, 8)
    s = "".join(rng.choice("abc") * rng.randint(1, 14) for _ in range(n))
    return (s,)
