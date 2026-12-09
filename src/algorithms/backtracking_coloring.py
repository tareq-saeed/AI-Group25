import sys
import time

from coloring_solution import ColoringSolution


def backtracking_coloring(graph, on_step=None):
    start = time.perf_counter()

    order = list(graph.vertices)
    n = len(order)
    adj = graph.adjacency_list

    old_limit = sys.getrecursionlimit()
    sys.setrecursionlimit(max(old_limit, n + 100))

    state = {"recursions": 0, "found": False, "max_colors": 0}
    color = {}

    def emit(kind, vertex=None, c=None, other=None):
        if on_step is not None:
            on_step({
                "kind": kind,
                "k": state["max_colors"],
                "vertex": vertex,
                "color": c,
                "other": other,
                "coloring": dict(color),
                "recursions": state["recursions"],
            })

    def test_new_color(v):
        state["recursions"] += 1

        if v == n:
            state["found"] = True
            emit("found")
            return

        vertex = order[v]
        for c in range(1, state["max_colors"] + 1):
            conflict = next((u for u in adj[vertex] if color[u] == c), None)
            if conflict is not None:
                emit("conflict", vertex, c, conflict)
                continue
            color[vertex] = c
            emit("assign", vertex, c)
            test_new_color(v + 1)
            if state["found"]:
                return
            color[vertex] = 0
            emit("backtrack", vertex, c)
        emit("dead_end", vertex)

    k = 1
    try:
        while True:
            state["max_colors"] = k
            color.clear()
            color.update({v: 0 for v in order})
            emit("new_k")
            test_new_color(0)
            if state["found"]:
                break
            emit("k_failed")
            k += 1
    finally:
        sys.setrecursionlimit(old_limit)

    elapsed = time.perf_counter() - start

    return ColoringSolution(
        coloring=dict(color),
        recursions=state["recursions"],
        elapsed=elapsed,
    )
