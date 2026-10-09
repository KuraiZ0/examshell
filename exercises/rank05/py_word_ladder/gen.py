def generate(rng):
    # lowercase words of one common length, start != end (start == end is not specified)
    L = rng.randint(2, 3)
    alpha = "abc"
    def w():
        return "".join(rng.choice(alpha) for _ in range(L))
    start = w()
    end = w()
    while end == start:
        end = w()
    sentence = [w() for _ in range(rng.randint(0, 12))]
    if rng.random() < 0.8:
        sentence.insert(rng.randint(0, len(sentence)), end)
    return (start, end, sentence)
