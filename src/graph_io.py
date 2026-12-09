def queen_graph(n):
    """Queens graph: every square is a vertex, two squares are connected
    if a chess queen could move between them."""
    names = [f"{'ABCDEFGH'[r]}{c + 1}" for r in range(n) for c in range(n)]
    pairs = []
    for i in range(len(names)):
        for j in range(i + 1, len(names)):
            r1, c1 = divmod(i, n)
            r2, c2 = divmod(j, n)
            if r1 == r2 or c1 == c2 or abs(r1 - r2) == abs(c1 - c2):
                pairs.append(f"{names[i]}-{names[j]}")
    return ", ".join(names), " ".join(pairs)


# name -> (vertices, connections separated by spaces)
EXAMPLES = {
    "Australia map (7 vertices, needs 3 colours)": (
        "WA, NT, SA, Q, NSW, V, T",
        "WA-NT WA-SA NT-SA NT-Q SA-Q SA-NSW SA-V Q-NSW NSW-V"
    ),
    "Wheel (6 vertices, needs 4 colours)": (
        "H, R1, R2, R3, R4, R5",
        "R1-R2 R2-R3 R3-R4 R4-R5 R5-R1 H-R1 H-R2 H-R3 H-R4 H-R5"
    ),
    "Complete graph K5 (5 vertices, needs 5 colours)": (
        "A, B, C, D, E",
        "A-B A-C A-D A-E B-C B-D B-E C-D C-E D-E"
    ),
    "Petersen graph (10 vertices, needs 3 colours)": (
        "A1, A2, A3, A4, A5, B1, B2, B3, B4, B5",
        "A1-A2 A2-A3 A3-A4 A4-A5 A5-A1 A1-B1 A2-B2 A3-B3 A4-B4 A5-B5 "
        "B1-B3 B3-B5 B5-B2 B2-B4 B4-B1"
    ),
    "Grotzsch graph (11 vertices, needs 4 colours, no triangles)": (
        "A1, A2, A3, A4, A5, B1, B2, B3, B4, B5, W",
        "A1-A2 A2-A3 A3-A4 A4-A5 A5-A1 B1-A2 B1-A5 B2-A3 B2-A1 B3-A4 B3-A2 "
        "B4-A5 B4-A3 B5-A1 B5-A4 W-B1 W-B2 W-B3 W-B4 W-B5"
    ),
    "Queens 5x5 (25 vertices, 160 connections, needs 5 colours)": queen_graph(5),
}
NO_EXAMPLE = "Pick an example..."


def parse_graph(vertices_input, edges_input):
    """Read the text boxes and check every connection is ok."""
    if not vertices_input.strip():
        raise ValueError("Put at least one vertex.")

    vertices = [v.strip() for v in vertices_input.split(",")]

    if "" in vertices:
        raise ValueError("A vertex name is empty, use something like A, B, C")

    if len(vertices) != len(set(vertices)):
        raise ValueError("You have the same vertex twice.")

    if any("-" in vertex for vertex in vertices):
        raise ValueError("No hyphens in vertex names please.")

    edges = []
    seen_edges = set()

    for line in edges_input.splitlines():
        if not line.strip():
            continue

        parts = line.split("-")
        if len(parts) != 2:
            raise ValueError(f"Write it like A-B, this one is wrong: {line}")

        u, v = (part.strip() for part in parts)

        if u not in vertices or v not in vertices:
            raise ValueError(f"This connection has a vertex that doesn't exist: {line}")

        if u == v:
            raise ValueError(f"A vertex can't connect to itself: {line}")

        # A-B and B-A are the same connection
        edge_key = frozenset((u, v))
        if edge_key in seen_edges:
            raise ValueError(f"You already entered this connection: {line}")

        seen_edges.add(edge_key)
        edges.append((u, v))

    return vertices, edges


def parse_dimacs(text):
    """Read an undirected DIMACS .col file, retaining numbered isolated vertices."""
    n = None
    edges, seen = [], set()
    for number, line in enumerate(text.splitlines(), 1):
        fields = line.split()
        if not fields or fields[0] == "c":
            continue
        try:
            if fields[:2] in (["p", "edge"], ["p", "col"]) and len(fields) == 4 and n is None:
                n, expected = map(int, fields[2:])
                if n < 1 or expected < 0:
                    raise ValueError
            elif fields[0] == "e" and len(fields) == 3 and n is not None:
                a, b = sorted(map(int, fields[1:]))
                if not 1 <= a < b <= n or (a, b) in seen:
                    raise ValueError
                seen.add((a, b))
                edges.append((str(a), str(b)))
            else:
                raise ValueError
        except ValueError:
            raise ValueError(f"Invalid DIMACS line {number}: {line}") from None
    if n is None or len(edges) != expected:
        raise ValueError("Check the DIMACS header and declared edge count.")
    return [str(i) for i in range(1, n + 1)], edges
