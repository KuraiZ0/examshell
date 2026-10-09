def cryptic_sorter(strings: list[str]) -> list[str]:
    def key(s):
        return (len(s), s.lower(), sum(1 for c in s.lower() if c in "aeiou"))

    # stable insertion sort (no sorted() / list.sort())
    result = []
    for s in strings:
        k = key(s)
        i = len(result)
        while i > 0 and key(result[i - 1]) > k:
            i -= 1
        result.insert(i, s)
    return result
