import math


def circular_positions(vertices):
    """Use the same coordinates for previews, search replays and final answers."""
    return {v: (math.cos(2 * math.pi * i / len(vertices)), math.sin(2 * math.pi * i / len(vertices)))
            for i, v in enumerate(vertices)}


def colour_css(number):
    """Map each colour label to the same fill in every view; zero is unassigned."""
    return f"hsl({(number * 137.508) % 360:.2f},57%,76%)" if number else "#ffffff"


def draw_graph(my_graph, edges, colouring=None, key=None):
    """Draw an interactive graph with scroll zoom and drag-to-pan."""
    import plotly.graph_objects as go
    import streamlit as st

    vertices = my_graph.vertices
    positions = circular_positions(vertices)

    # None ends each line so separate edges don't join together.
    edge_x = []
    edge_y = []
    for u, v in edges:
        x1, y1 = positions[u]
        x2, y2 = positions[v]
        edge_x.extend([x1, x2, None])
        edge_y.extend([y1, y2, None])

    node_colours = "steelblue"
    if colouring:
        node_colours = [
            colour_css(colouring[v]) for v in vertices
        ]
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
        marker=dict(size=26, color=node_colours),
        text=vertices,
        textposition="middle center",
        textfont=dict(size=11, color="#121820" if colouring else "white"),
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
        theme=None, key=key,
        config={"scrollZoom": True, "doubleClick": "reset"}
    )
