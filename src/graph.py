class Graph:

    def __init__(self, vertices):
        self.vertices = vertices
        self.adjacency_list = {v: set() for v in vertices}

    def add_edge(self, u, v):
        self.adjacency_list[u].add(v)
        self.adjacency_list[v].add(u)