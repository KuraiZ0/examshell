def generate(rng):
    nums = [rng.randint(-9, 9) for _ in range(rng.randint(1, 12))]
    return (nums, rng.randint(1, len(nums)))
