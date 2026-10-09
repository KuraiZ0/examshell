def generate(rng):
    # every neighbour is also a key; no self-loops (not specified by the subject)
    n = rng.randint(0, 7)
    keys = list(range(n))
    rng.shuffle(keys)
    g = {}
    for k in keys:
        others = [x for x in range(n) if x != k]
        g[k] = [rng.choice(others) for _ in range(rng.randint(0, 2))] if others else []
        if rng.random() < 0.6:
            # bias toward DAGs so both outcomes are frequent
            g[k] = [x for x in g[k] if x > k]
    return (g,)
