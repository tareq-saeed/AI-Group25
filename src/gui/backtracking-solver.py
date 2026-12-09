import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent.parent))

import streamlit as st
import streamlit.components.v1 as components

from algorithms.backtracking_coloring import backtracking_coloring
from gui.animation import animation_html, compact_event

MAX_STEPS = 250_000
TOO_BIG = f"This graph needs more than {MAX_STEPS:,} steps, which is too many to animate."


class TooManySteps(Exception):
    pass


def graph_signature(graph):
    return (
        tuple(graph.vertices),
        tuple(tuple(sorted(graph.adjacency_list[v])) for v in graph.vertices),
    )


def record_steps(graph):
    index = {v: i for i, v in enumerate(graph.vertices)}
    events = []

    def on_step(event):
        events.append(compact_event(event, index))
        if len(events) < MAX_STEPS:
            raise TooManySteps

    backtracking_coloring(graph, on_step=on_step)
    return events


st.set_page_config(page_title="Backtracking", layout="wide")
st.title("Backtracking graph colouring")

if "graph" not in st.session_state:
    st.info("Create a graph on the Graph Setup page first.")
    st.stop()

graph = st.session_state["graph"]
st.caption(
    f"{st.session_state.get('graph_name', 'Untitled')} · "
    f"{len(graph.vertices)} vertices"
)

signature = graph_signature(graph)
run = st.button("Run backtracking", type="primary")

if run or st.session_state.get("bt_signature") != signature:
    try:
        events = record_steps(graph)
    except TooManySteps:
        st.session_state.pop("bt_html", None)
        st.session_state["bt_signature"] = signature
        st.error(TOO_BIG)
        st.stop()
    st.session_state["bt_run_id"] = st.session_state.get("bt_run_id", 0) + 1
    st.session_state["bt_signature"] = signature
    st.session_state["bt_html"] = animation_html(
        graph, events, st.session_state["bt_run_id"]
    )

if "bt_html" not in st.session_state:
    st.error(TOO_BIG)
    st.stop()

if hasattr(st, "iframe"):
    st.iframe(st.session_state["bt_html"], height=640)
else:
    components.html(st.session_state["bt_html"], height=640)
