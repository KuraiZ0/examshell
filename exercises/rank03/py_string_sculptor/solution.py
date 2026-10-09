def string_sculptor(text: str) -> str:
    out = []
    idx = 0
    for c in text:
        if c == " ":
            idx = 0
            out.append(c)
        elif c.isalpha():
            out.append(c.upper() if idx % 2 else c.lower())
            idx += 1
        else:
            out.append(c)
    return "".join(out)
