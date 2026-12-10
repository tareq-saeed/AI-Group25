import plotly.graph_objects as go
import streamlit as st

from gui.export_results import (
    build_run_record,
    colors_list,
    records_to_csv,
    records_to_json,
    safe_filename,
)
from gui.graph_view import draw_graph


def step_label_and_value(result):
    """Return the right step counter label and value for each algorithm."""
    if result.recursions is not None:
        return "Recursive calls", str(result.recursions)
    if result.rounds is not None:
        return "Rounds", str(result.rounds)
    if result.repairs is not None:
        return "Tabu repairs", str(result.repairs)
    return "Iterations / recursions", "N/A"


def step_summary_from_record(rec):
    """Format the main work counter in a saved history record."""
    if rec["recursions"] is not None:
        return f"{rec['recursions']} recursions"
    if rec["rounds"] is not None:
        return f"{rec['rounds']} rounds"
    if rec["repairs"] is not None:
        return f"{rec['repairs']} repairs"
    return "N/A"


def bar_chart(names, values, title, y_label):
    """Draw a simple bar chart comparing the algorithms on one metric."""
    fig = go.Figure(
        data=[go.Bar(x=names, y=values, text=[str(v) for v in values], textposition="auto")]
    )
    fig.update_layout(
        title=title,
        yaxis_title=y_label,
        height=320,
        margin=dict(l=60, r=20, t=50, b=40),
        paper_bgcolor="white",
        plot_bgcolor="white",
        font=dict(color="#121820"),
    )
    return fig


state = st.session_state
st.title("Statistics")

results = state.get("solver_results", {})
config = state.get("solver_config", {})
history = state.get("run_history", [])

if not results and not history:
    st.info("No results yet. Create a graph and run at least one algorithm on the Solver page.")
    st.page_link("gui/graph_setup.py", label="Go to Graph Setup")
    st.stop()

if results and "graph" in state:
    graph = state["graph"]
    edges = state["edges"]
    graph_name = state["graph_name"]

    st.subheader("Latest run")
    st.caption(f"{graph_name} | {len(graph.vertices)} vertices | {len(edges)} edges")

    cols = st.columns(len(results))
    for col, (name, res) in zip(cols, results.items()):
        used_colors = colors_list(res.solution)
        step_label, step_val = step_label_and_value(res)

        with col, st.container(border=True):
            st.subheader(name)
            if res.solution:
                draw_graph(graph, edges, res.solution, key=f"stats_graph_{name}")
            else:
                st.warning("No valid colouring found.")

            st.write("**Statistics**")
            rows = [
                {"Metric": "Number of colours", "Value": str(len(used_colors)) if used_colors else "N/A"},
                {"Metric": "Colours used", "Value": ", ".join(str(c) for c in used_colors) if used_colors else "N/A"},
                {"Metric": step_label, "Value": step_val},
                {"Metric": "Time taken (s)", "Value": f"{res.elapsed:.6f}"},
                {"Metric": "Conflicts", "Value": str(res.conflicts) if res.conflicts is not None else "N/A"},
                {"Metric": "Status", "Value": res.status},
            ]
            st.table(rows)

            if res.solution:
                with st.expander("Vertex colour assignments"):
                    st.table([{"Vertex": v, "Colour": res.solution[v]} for v in graph.vertices])

    # Summary comparison table for the latest run
    summary_rows = []
    for name, res in results.items():
        used_colors = colors_list(res.solution)
        step_label, step_val = step_label_and_value(res)
        summary_rows.append({
            "Algorithm": name,
            "Solved": "Yes" if res.solution else "No",
            "Number of colours": len(used_colors) if used_colors else None,
            "Colours used": ", ".join(str(c) for c in used_colors) if used_colors else "N/A",
            "Time (s)": round(res.elapsed, 6),
            "Work": f"{step_val} ({step_label.lower()})" if step_val != "N/A" else "N/A",
            "Conflicts": res.conflicts,
            "Status": res.status,
        })
    st.subheader("Comparison table")
    st.dataframe(summary_rows, width="stretch", hide_index=True)

    # Bar charts when two or more algorithms ran together
    if len(results) >= 2:
        names = list(results.keys())
        times = [round(results[n].elapsed, 6) for n in names]
        colour_counts = [results[n].colours_used if results[n].solution else 0 for n in names]

        chart_left, chart_right = st.columns(2)
        with chart_left:
            st.plotly_chart(
                bar_chart(names, times, "Time taken by algorithm", "Seconds"),
                theme=None,
                width="stretch",
                key="stats_time_chart",
            )
        with chart_right:
            st.plotly_chart(
                bar_chart(names, colour_counts, "Colours used (0 = unsolved)", "Colours"),
                theme=None,
                width="stretch",
                key="stats_colours_chart",
            )

    latest_records = state.get("latest_run_records")
    if not latest_records or [r["algorithm"] for r in latest_records] != list(results.keys()):
        latest_records = [
            build_run_record(graph_name, graph, edges, name, config.get(name, {}), results[name])
            for name in results
        ]

    prefix = safe_filename(graph_name)
    st.subheader("Export latest run")
    dl_csv, dl_json = st.columns(2)
    dl_csv.download_button(
        "Download latest run (CSV)",
        data=records_to_csv(latest_records),
        file_name=f"{prefix}_results.csv",
        mime="text/csv",
        width="stretch",
    )
    dl_json.download_button(
        "Download latest run (JSON)",
        data=records_to_json(latest_records),
        file_name=f"{prefix}_results.json",
        mime="application/json",
        width="stretch",
    )
else:
    st.info("No results for the current graph yet. Run algorithms on the Solver page to compare them here.")
    st.page_link("gui/graph_solver.py", label="Go to Solver")

if history:
    st.divider()
    st.subheader("Run history")
    history_rows = [
        {
            "Time": rec["timestamp"],
            "Graph": rec["graph_name"],
            "Algorithm": rec["algorithm"],
            "Mode": rec["mode"],
            "Limit": rec["colour_limit"],
            "Solved": "Yes" if rec["solved"] else "No",
            "Colours": rec["colours_used"],
            "Colours used": ", ".join(str(c) for c in rec["colors_list"]) if rec["colors_list"] else "N/A",
            "Elapsed (s)": rec["elapsed_s"],
            "Work": step_summary_from_record(rec),
            "Status": rec["status"],
        }
        for rec in history
    ]
    st.dataframe(history_rows, width="stretch", hide_index=True)

    c1, c2, c3 = st.columns(3)
    c1.download_button(
        "Download all runs (CSV)",
        data=records_to_csv(history),
        file_name="all_solver_results.csv",
        mime="text/csv",
        width="stretch",
    )
    c2.download_button(
        "Download all runs (JSON)",
        data=records_to_json(history),
        file_name="all_solver_results.json",
        mime="application/json",
        width="stretch",
    )
    if c3.button("Clear history", width="stretch"):
        state["run_history"] = []
        st.rerun()
