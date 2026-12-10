import random
import time

from coloring_solution import ColoringSolution


def count_conflicts(graph, colouring):
    total = 0
    for u in graph.vertices:
        for v in graph.adjacency_list[u]:
            if colouring[u] == colouring[v]:
                total += 1
    return total // 2


def greedy_colouring(graph):
    colouring = {}
    order = sorted(graph.vertices, key=lambda v: len(graph.adjacency_list[v]), reverse=True)
    for v in order:
        used = {colouring[u] for u in graph.adjacency_list[v] if u in colouring}
        colour = 0
        while colour in used:
            colour += 1
        colouring[v] = colour
    return colouring


def random_colouring(graph, k, rng):
    return {v: rng.randrange(k) for v in graph.vertices}


def colour_classes(colouring, k):
    classes = [set() for _ in range(k)]
    for v, c in colouring.items():
        classes[c].add(v)
    return classes


def compact(colouring):
    names = {}
    result = {}
    for v in colouring:
        if colouring[v] not in names:
            names[colouring[v]] = len(names)
        result[v] = names[colouring[v]]
    return result


def number_of_colours(colouring):
    return len(set(colouring.values()))


def distance(a, b):
    overlap = {}
    for v in a:
        pair = (a[v], b[v])
        overlap[pair] = overlap.get(pair, 0) + 1
    matched, used_a, used_b = 0, set(), set()
    for (ca, cb), size in sorted(overlap.items(), key=lambda item: -item[1]):
        if ca not in used_a and cb not in used_b:
            used_a.add(ca)
            used_b.add(cb)
            matched += size
    return len(a) - matched


def class_transfer(graph, parents, k, rng):
    classes = [colour_classes(p, k) for p in parents]
    child = {}
    last = None
    for i in range(k):
        best = None
        for p in range(len(parents)):
            if p == last:
                continue
            for j in range(k):
                key = (len(classes[p][j]), rng.random())
                if best is None or key > best[0]:
                    best = (key, p, j)
        _, p, j = best
        chosen = set(classes[p][j])
        for v in chosen:
            child[v] = i
        for parent_classes in classes:
            for group in parent_classes:
                group -= chosen
        last = p
    for v in graph.vertices:
        if v not in child:
            child[v] = rng.randrange(k)
    return child


def tabu_repair(graph, colouring, k, alpha, rng, deadline):
    colouring = dict(colouring)

    gamma = {v: [0] * k for v in graph.vertices}
    for v in graph.vertices:
        for u in graph.adjacency_list[v]:
            gamma[v][colouring[u]] += 1

    f = sum(gamma[v][colouring[v]] for v in graph.vertices) // 2
    best, best_f = dict(colouring), f
    tabu_until = {}
    stale = 0
    step = 0

    while f > 0 and stale < alpha and time.time() < deadline:
        step += 1
        best_delta, candidates = None, []
        for v in graph.vertices:
            if gamma[v][colouring[v]] == 0:
                continue
            for c in range(k):
                if c == colouring[v]:
                    continue
                delta = gamma[v][c] - gamma[v][colouring[v]]
                forbidden = tabu_until.get((v, c), 0) > step
                if forbidden and f + delta >= best_f:
                    continue
                if best_delta is None or delta < best_delta:
                    best_delta, candidates = delta, [(v, c)]
                elif delta == best_delta:
                    candidates.append((v, c))
        if not candidates:
            break

        v, c = rng.choice(candidates)
        old = colouring[v]
        tabu_until[(v, old)] = step + int(0.6 * f) + rng.randint(1, 10)
        colouring[v] = c
        for u in graph.adjacency_list[v]:
            gamma[u][old] -= 1
            gamma[u][c] += 1
        f += best_delta

        if f < best_f:
            best, best_f, stale = dict(colouring), f, 0
        else:
            stale += 1
    return best, best_f


def pool_update(pool, child, child_f, d_min):
    distances = [distance(child, member) for _, member in pool]
    nearest = distances.index(min(distances))
    if distances[nearest] < d_min:
        if child_f <= pool[nearest][0]:
            pool[nearest] = (child_f, child)
    else:
        worst = max(range(len(pool)), key=lambda i: pool[i][0])
        if child_f < pool[worst][0]:
            pool[worst] = (child_f, child)


def solve_fixed_k(graph, k, pop_size, d_min, alpha, deadline, rng, stats):
    pool = []
    for _ in range(pop_size):
        if time.time() > deadline:
            return None
        colouring, f = tabu_repair(graph, random_colouring(graph, k, rng), k, alpha, rng, deadline)
        stats["repairs"] += 1
        if f == 0:
            return colouring
        pool.append((f, colouring))

    while time.time() < deadline:
        m = rng.randint(2, min(6, len(pool)))
        parents = [colouring for _, colouring in rng.sample(pool, m)]
        child = class_transfer(graph, parents, k, rng)
        child, f = tabu_repair(graph, child, k, alpha, rng, deadline)
        stats["repairs"] += 1
        if f == 0:
            return child
        pool_update(pool, child, f, d_min)
    return None


def check_graph(graph):
    if not graph.vertices:
        raise ValueError("the graph has no vertices")
    for v in graph.vertices:
        if v in graph.adjacency_list[v]:
            raise ValueError(f"vertex {v} has an edge to itself, so no colouring exists")


def memetic_colouring(graph, k=None, initial=None, pop_size=10, d_min=None,
                      alpha=1000, time_limit=60, seed=None, verbose=False):
    start = time.time()
    check_graph(graph)
    if pop_size < 2:
        raise ValueError("pop_size must be at least 2")
    if time_limit <= 0:
        raise ValueError("time_limit must be positive")
    if k is not None and (not isinstance(k, int) or k < 1):
        raise ValueError("k must be a whole number of at least 1")

    rng = random.Random(seed)
    if d_min is None:
        d_min = max(1, len(graph.vertices) // 20)
    deadline = start + time_limit
    stats = {"repairs": 0}

    if initial is None:
        best = greedy_colouring(graph)
    else:
        missing = [v for v in graph.vertices if v not in initial]
        if missing:
            raise ValueError(f"the initial colouring has no colour for vertices {missing[:5]}")
        best = compact({v: initial[v] for v in graph.vertices})
        if count_conflicts(graph, best) != 0:
            raise ValueError("the initial colouring is not legal (two neighbours share a colour)")
    if verbose:
        print(f"start: {number_of_colours(best)} colours")

    if k is not None:
        if number_of_colours(best) > k:
            if k == 1:
                return None
            found = solve_fixed_k(graph, k, pop_size, d_min, alpha, deadline, rng, stats)
            if found is None:
                return None
            best = found
    else:
        has_edges = any(graph.adjacency_list[v] for v in graph.vertices)
        target = number_of_colours(best) - 1
        while target >= 1 and time.time() < deadline:
            if target == 1 and has_edges:
                break
            found = solve_fixed_k(graph, target, pop_size, d_min, alpha, deadline, rng, stats)
            if found is None:
                break
            best = found
            target = number_of_colours(best) - 1
            if verbose:
                print(f"legal colouring with {target + 1} colours found")

    if count_conflicts(graph, best) != 0:
        raise RuntimeError("internal error: the colouring returned is not legal")

    coloring = {v: c + 1 for v, c in best.items()}
    return ColoringSolution(coloring, stats["repairs"], time.time() - start)