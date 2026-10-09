def py_graph_cycle_detector(graph: dict[int, list[int]]) -> bool:
    state = {}  # 1 = on stack, 2 = done
    for root in graph:
        if root in state:
            continue
        state[root] = 1
        stack = [(root, iter(graph.get(root, [])))]
        while stack:
            node, it = stack[-1]
            for nxt in it:
                st = state.get(nxt)
                if st == 1:
                    return True
                if st is None:
                    state[nxt] = 1
                    stack.append((nxt, iter(graph.get(nxt, []))))
                    break
            else:
                state[node] = 2
                stack.pop()
    return False
