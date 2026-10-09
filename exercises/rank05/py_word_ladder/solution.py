from collections import deque


def word_ladder(start: str, end: str, sentence: list[str]) -> int:
    words = set(sentence)
    if end not in words:
        return 0
    if start == end:
        return 1
    q = deque([(start, 1)])
    seen = {start}
    while q:
        w, d = q.popleft()
        for i in range(len(w)):
            for c in "abcdefghijklmnopqrstuvwxyz":
                n = w[:i] + c + w[i + 1:]
                if n == end:
                    return d + 1
                if n in words and n not in seen:
                    seen.add(n)
                    q.append((n, d + 1))
    return 0
