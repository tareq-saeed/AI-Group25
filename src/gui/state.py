from graph import Graph
from graph_io import NO_EXAMPLE


def clear_solver(state):
    """Discard configurations and results attached to the previous graph."""
    for key in ("solver_config", "solver_results", "solver_preferences"):
        state.pop(key, None)


def save_graph(state, name, vertices, edges):
    """Commit a validated graph and give its settings a new widget namespace."""
    graph = Graph(vertices)
    for u, v in edges:
        graph.add_edge(u, v)
    clear_solver(state)
    state.update(graph=graph, graph_name=name.strip() or "Untitled", edges=edges,
                 graph_revision=state.get("graph_revision", 0) + 1)


def reset_graph(state):
    """Clear the graph and the editor on Delete."""
    clear_solver(state)
    for key in ("graph", "graph_name", "edges", "dimacs_file"):
        state.pop(key, None)
    state.update(name_box="", vertices_box="", edges_box="", example_box=NO_EXAMPLE)
