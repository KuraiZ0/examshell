DIRECTIONS = [
    ((1, 0), "H"), ((-1, 0), "H-"),
    ((0, 1), "V"), ((0, -1), "V-"),
    ((1, 1), "D1"), ((-1, -1), "D1-"),
    ((-1, 1), "D2"), ((1, -1), "D2-"),
]


def prism_detector(grid: list[str], pattern: str):
    if not grid or not pattern:
        return []
    res = []
    for y in range(len(grid)):
        for x in range(len(grid[y])):
            for (dx, dy), code in DIRECTIONS:
                ok = True
                for k, ch in enumerate(pattern):
                    ny, nx = y + dy * k, x + dx * k
                    if not (0 <= ny < len(grid) and 0 <= nx < len(grid[ny])
                            and grid[ny][nx] == ch):
                        ok = False
                        break
                if ok:
                    res.append((x, y, code))
    return res
