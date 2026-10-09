from collections import deque


def package_dependency_resolver(packages: dict[str, list[str]]) -> list[str]:
    indeg = {p: 0 for p in packages}
    users = {p: [] for p in packages}
    for p, deps in packages.items():
        for d in set(deps):
            if d not in packages:
                continue
            users[d].append(p)
            indeg[p] += 1
    queue = deque(sorted(p for p, v in indeg.items() if v == 0))
    order = []
    while queue:
        u = queue.popleft()
        order.append(u)
        for v in sorted(users[u]):
            indeg[v] -= 1
            if indeg[v] == 0:
                queue.append(v)
    return order if len(order) == len(packages) else []
