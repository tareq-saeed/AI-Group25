import math

import sys
from pathlib import Path

# so it can find graph.py in the src folder
sys.path.append(str(Path(__file__).resolve().parent.parent))

import streamlit as st
import plotly.graph_objects as go
from graph import Graph


st.set_page_config(page_title="Graph Colouring Solver", layout="wide")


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


def load_example():
    """Fill the input boxes with the chosen example (you still press Create Graph)."""
    choice = st.session_state["example_box"]
    if choice == NO_EXAMPLE:
        return
    vertices, edges = EXAMPLES[choice]
    st.session_state["name_box"] = choice.split(" (")[0]
    st.session_state["vertices_box"] = vertices
    st.session_state["edges_box"] = "\n".join(edges.split())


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


def draw_graph(my_graph, edges):
    """Draw an interactive graph with scroll zoom and drag-to-pan."""
    vertices = my_graph.vertices
    positions = {}

    for i, vertex in enumerate(vertices):
        angle = 2 * math.pi * i / len(vertices)
        positions[vertex] = (math.cos(angle), math.sin(angle))

    # None ends each line so separate edges don't join together.
    edge_x = []
    edge_y = []
    for u, v in edges:
        x1, y1 = positions[u]
        x2, y2 = positions[v]
        edge_x.extend([x1, x2, None])
        edge_y.extend([y1, y2, None])

    fig = go.Figure()

    fig.add_scatter(
        x=edge_x,
        y=edge_y,
        mode="lines",
        line=dict(color="gray", width=1.5),
        hoverinfo="skip"
    )

    fig.add_scatter(
        x=[positions[v][0] for v in vertices],
        y=[positions[v][1] for v in vertices],
        mode="markers+text",
        marker=dict(size=26, color="steelblue"),
        text=vertices,
        textposition="middle center",
        textfont=dict(size=11, color="white"),
        hovertemplate="%{text}<extra></extra>"
    )

    # range is 1.4 (not 1.2) so the vertices at the edge don't get cut off
    fig.update_layout(
        height=420,
        margin=dict(l=12, r=12, t=12, b=12),
        paper_bgcolor="white",
        plot_bgcolor="white",
        showlegend=False,
        dragmode="pan",
        xaxis=dict(visible=False, range=[-1.4, 1.4]),
        yaxis=dict(visible=False, range=[-1.4, 1.4], scaleanchor="x")
    )

    st.plotly_chart(
        fig,
        theme=None,
        config={"scrollZoom": True, "doubleClick": "reset"}
    )


def reset_graph():
    """Throw away the saved graph and empty the input boxes."""
    for key in ("graph", "graph_name", "edges"):
        st.session_state.pop(key, None)
    st.session_state["name_box"] = ""
    st.session_state["vertices_box"] = ""
    st.session_state["edges_box"] = ""
    st.session_state["example_box"] = NO_EXAMPLE


st.title("Graph Colouring Solver")

graph_created = False

# left side = inputs, right side = graph and its info
left, right = st.columns(2)

with left:
    with st.container(border=True):
        st.subheader("Create your graph")

        # outside the form so picking one fills the boxes straight away
        st.selectbox(
            "Load an example (optional)",
            [NO_EXAMPLE] + list(EXAMPLES),
            key="example_box",
            on_change=load_example
        )

        with st.form("graph_setup", border=False):

            graph_name = st.text_input("Graph name (optional)", key="name_box")

            vertices_input = st.text_input(
                "Vertices",
                placeholder="A, B, C, D, E",
                key="vertices_box"
            )

            edges_input = st.text_area(
                "Connections (one per line)",
                placeholder="A-B\nA-C\nB-C\nC-D",
                height=110,
                key="edges_box"
            )

            # both buttons are form buttons so they can sit on one row
            create_col, delete_col = st.columns(2)
            create_clicked = create_col.form_submit_button(
                "Create Graph", use_container_width=True
            )
            # primary = the red one
            delete_col.form_submit_button(
                "Delete graph", type="primary", on_click=reset_graph,
                use_container_width=True
            )

            if create_clicked:
                try:
                    vertices, edges = parse_graph(vertices_input, edges_input)
                except ValueError as error:
                    st.error(str(error))
                else:
                    my_graph = Graph(vertices)

                    for u, v in edges:
                        my_graph.add_edge(u, v)

                    st.session_state["graph"] = my_graph
                    st.session_state["graph_name"] = graph_name.strip() or "Untitled"
                    st.session_state["edges"] = edges
                    graph_created = True


with right:
    if "graph" in st.session_state:
        my_graph = st.session_state["graph"]
        edges = st.session_state["edges"]

        with st.container(border=True):
            if graph_created:
                st.success("Graph is ready")

            draw_graph(my_graph, edges)

            with st.expander("Graph details"):
                st.text(f"Graph name: {st.session_state['graph_name']}")
                st.write(f"{len(my_graph.vertices)} vertices · {len(edges)} edges")

                st.write("**Adjacency list**")
                for vertex, neighbours in my_graph.adjacency_list.items():
                    connections = ", ".join(sorted(neighbours)) or "—"
                    st.text(f"{vertex}: {connections}")
    else:
        st.info("Your graph will show up here")