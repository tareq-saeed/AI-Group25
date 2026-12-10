from datetime import datetime
import streamlit as st

from gui.export_results import (
    build_run_record,
    colors_list,
    records_to_csv,
    records_to_json,
    safe_filename,
)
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
        ("Colours list", ", ".join(str(c) for c in colors_list(result.solution)) if result.solution else "—"),
        ("Conflicts" if result.solution or result.rounds is None else "Best conflicts",
         result.conflicts if result.conflicts is not None else "—"),
    ]
    if result.rounds is not None:
        metrics.extend([("Rounds", result.rounds), ("Seed", result.seed)])
    if result.recursions is not None:
        metrics.append(("Recursive calls", result.recursions))
    if result.repairs is not None:
        metrics.append(("Tabu repairs", result.repairs))
        if result.seed is not None:
            metrics.append(("Seed", result.seed))
    elif result.rounds is None and result.recursions is None and result.seed is not None:
        metrics.append(("Seed", result.seed))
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
    state.pop("latest_run_records", None)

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

if run and results:
    run_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    batch = [
        build_run_record(
            state["graph_name"],
            state["graph"],
            state["edges"],
            name,
            config[name],
            results[name],
            timestamp=run_time,
        )
        for name in config
        if name in results
    ]
    state["latest_run_records"] = batch
    state.setdefault("run_history", []).extend(batch)

if results:
    records = state.get("latest_run_records")
    if not records or [r["algorithm"] for r in records] != list(results.keys()):
        records = [
            build_run_record(
                state["graph_name"],
                state["graph"],
                state["edges"],
                name,
                config.get(name, {}),
                results[name],
            )
            for name in results
        ]
    prefix = safe_filename(state["graph_name"])
    st.divider()
    col_csv, col_json, col_stats = st.columns([1, 1, 1])
    col_csv.download_button(
        "Export results (CSV)",
        data=records_to_csv(records),
        file_name=f"{prefix}_results.csv",
        mime="text/csv",
        width="stretch",
    )
    col_json.download_button(
        "Export results (JSON)",
        data=records_to_json(records),
        file_name=f"{prefix}_results.json",
        mime="application/json",
        width="stretch",
    )
    with col_stats:
        st.page_link("gui/run_statistics.py", label="Open Statistics page")
