DIGITS = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"


def generate(rng):
    fb = rng.randint(2, 36)
    tb = rng.randint(2, 36)
    r = rng.random()
    if r < 0.1:
        fb = rng.choice([0, 1, 37, 40])
    elif r < 0.2:
        tb = rng.choice([0, 1, 37, 40])
    num = "".join(rng.choice(DIGITS[:max(fb, 2) if fb <= 36 else 2])
                  for _ in range(rng.randint(1, 6)))
    if 0.2 <= r < 0.3 and fb < 36:
        i = rng.randint(0, len(num) - 1)
        num = num[:i] + DIGITS[rng.randint(fb, 35)] + num[i + 1:]
    return (num, fb, tb)
