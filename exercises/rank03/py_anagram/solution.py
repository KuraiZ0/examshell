def anagram(s1: str, s2: str) -> bool:
    def norm(s):
        return sorted(c for c in s.lower() if c != " ")
    return norm(s1) == norm(s2)
