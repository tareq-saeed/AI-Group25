import streamlit as st

from gui.graph_view import draw_graph
from gui.replay import replay_html
from gui.runners import RUNNERS


def show_result(name, graph, edges, result):
    """Show the sampled search first, then the final answer if the search found one."""
    if result.frames:
        st.caption("Search replay · sampled steps")
        html = replay_html(graph, edges, result.frames)
        if hasattr(st, "iframe"):
            st.iframe(html, height=430)
        else:
            import streamlit.components.v1 as components
            components.html(html, height=430)
    st.write(result.status)
    if result.solution:
        draw_graph(graph, edges, result.solution, key="final_" + name)

    # Tareq Saeed added: totals cover the complete run, including all colour limits.
    metrics = [
        ("Elapsed (s)", f"{result.elapsed:.6f}"),
        ("Colours used", result.colours_used if result.solution else "—"),
        ("Conflicts" if result.solution or result.rounds is None else "Best conflicts",
         result.conflicts if result.conflicts is not None else "—"),
    ]
    if result.rounds is not None:
        metrics.extend([("Rounds", result.rounds), ("Seed", result.seed)])
    if result.recursions is not None:
        metrics.append(("Recursive calls", result.recursions))
    metrics.append(("Last colour limit tested", result.last_k if result.last_k is not None else "—"))
    st.table([{"Metric": label, "Value": str(value)} for label, value in metrics])


state = st.session_state
st.title("Solver")
config = state.get("solver_config", {})
if "graph" not in state or not config:
    st.info("Create a graph and select an algorithm first.")
    st.page_link("gui/graph_setup.py", label="Graph Setup")
    st.stop()

st.caption(f"{state['graph_name']} · {len(state['graph'].vertices)} vertices · {len(state['edges'])} edges")
run = st.button("Run selected algorithms", type="primary")
results = state.setdefault("solver_results", {})
if run:
    results.clear()

for column, (name, settings) in zip(st.columns(len(config)), config.items()):
    with column, st.container(border=True):
        st.subheader(name)
        st.caption(f"{settings['mode']} · cap {settings['limit']} · {settings['seconds']} s")
        if run:
            status = st.empty()
            results[name] = RUNNERS[name](state["graph"], settings, status.caption)
            status.empty()
        if name in results:
            show_result(name, state["graph"], state["edges"], results[name])
