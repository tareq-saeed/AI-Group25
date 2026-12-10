import streamlit as st
from graph_io import EXAMPLES, NO_EXAMPLE, parse_graph, parse_dimacs
from gui.graph_view import draw_graph
from gui.state import reset_graph, save_graph
from gui.runners import BACKTRACKING, GENETIC, MEMETIC, FIXED, MINIMUM

def load_example():
    """Fill the input boxes with the chosen example (you still press Create Graph)."""
    choice = st.session_state["example_box"]
    if choice == NO_EXAMPLE:
        return
    vertices, edges = EXAMPLES[choice]
    st.session_state["name_box"] = choice.split(" (")[0]
    st.session_state["vertices_box"] = vertices
    st.session_state["edges_box"] = "\n".join(edges.split())


st.title("Graph Colouring Solver")

graph_created = False
# Tareq Saeed added: restore inputs when returning from the solver.
if st.session_state.pop("sync_editor", False):
    for key in ("name_box", "vertices_box", "edges_box", "example_box"):
        st.session_state.pop(key, None)
if "graph" in st.session_state:
    st.session_state.setdefault("name_box", st.session_state["graph_name"])
    st.session_state.setdefault("vertices_box", ", ".join(st.session_state["graph"].vertices))
    st.session_state.setdefault("edges_box", "\n".join(f"{u}-{v}" for u, v in st.session_state["edges"]))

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
                "Delete graph", type="primary", on_click=reset_graph, args=(st.session_state,),
                use_container_width=True
            )

            if create_clicked:
                try:
                    vertices, edges = parse_graph(vertices_input, edges_input)
                except ValueError as error:
                    st.error(str(error))
                else:
                    save_graph(st.session_state, graph_name, vertices, edges)
                    graph_created = True

        with st.expander("Import DIMACS graph"):
            uploaded = st.file_uploader("DIMACS file", type=["col"], key="dimacs_file")
            if st.button("Create from file", disabled=uploaded is None):
                try:
                    vertices, edges = parse_dimacs(uploaded.getvalue().decode("utf-8-sig"))
                except ValueError as error:
                    st.error(str(error))
                else:
                    save_graph(st.session_state, uploaded.name, vertices, edges)
                    st.session_state["sync_editor"] = True
                    st.rerun()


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

# Tareq Saeed added: choose the search goal once for a fair side-by-side run.
if "graph" in st.session_state:
    graph = st.session_state["graph"]
    revision = st.session_state.get("graph_revision", 0)
    prefs = st.session_state.setdefault("solver_preferences", {})

    def widget_key(name):
        """Keep widget values local to the current graph."""
        return f"setup_{revision}_{name}"

    with st.container(border=True):
        st.subheader("Algorithms")
        bt = st.checkbox(BACKTRACKING, value=prefs.get("bt", True), key=widget_key("bt"))
        ga = st.checkbox(GENETIC, value=prefs.get("ga", False), key=widget_key("ga"))
        ma = st.checkbox(MEMETIC, value=prefs.get("ma", False), key=widget_key("ma"))
        prefs.update(bt=bt, ga=ga, ma=ma)
        config = {}
        if bt or ga or ma:
            modes = [FIXED, MINIMUM]
            mode = st.radio("Search goal", modes, index=modes.index(prefs.get("mode", FIXED)),
                            horizontal=True, key=widget_key("mode"))
            label = "Maximum colours" if mode == MINIMUM else "Colour limit"
            limit = st.number_input(label, 1, len(graph.vertices),
                                    min(prefs.get("limit", 3), len(graph.vertices)), key=widget_key("k"))
            seconds = st.number_input("Seconds per algorithm", 1, 300, prefs.get("seconds", 60),
                                      key=widget_key("seconds"))
            prefs.update(mode=mode, limit=limit, seconds=seconds)
            settings = dict(mode=mode, limit=limit, seconds=seconds)
            if bt:
                config[BACKTRACKING] = settings.copy()
            if ga:
                a, b, c = st.columns(3)
                population = a.number_input("Population", min_value=1, value=prefs.get("p", 20), key=widget_key("p"))
                mutation = b.number_input("Mutation probability", 0.0, 1.0, prefs.get("pm", 1/len(graph.vertices)),
                                          step=0.01, format="%.6f", key=widget_key("pm"))
                rounds = c.number_input("Rounds per colour limit", min_value=0, value=prefs.get("rounds", 200),
                                        key=widget_key("rounds"))
                prefs.update(p=population, pm=mutation, rounds=rounds)
                config[GENETIC] = dict(settings, population_size=population, pm=mutation, max_iterations=rounds)
            if ma:
                st.caption("Memetic settings")
                c1, c2, c3, c4 = st.columns(4)
                default_dmin = max(1, len(graph.vertices) // 20)
                ma_pop = c1.number_input("Memetic population", min_value=2,
                                         value=prefs.get("ma_pop", 10), key=widget_key("ma_pop"))
                ma_alpha = c2.number_input("Tabu patience (alpha)", min_value=10,
                                           value=prefs.get("ma_alpha", 1000), key=widget_key("ma_alpha"))
                ma_dmin = c3.number_input("Min pool distance", min_value=1, max_value=len(graph.vertices),
                                          value=min(prefs.get("ma_dmin", default_dmin), len(graph.vertices)),
                                          key=widget_key("ma_dmin"))
                step_key = widget_key("ma_step_seconds")
                default_step = min(prefs.get("ma_step_seconds", 5), int(seconds))
                if step_key not in st.session_state:
                    st.session_state[step_key] = default_step
                elif st.session_state[step_key] > int(seconds):
                    st.session_state[step_key] = int(seconds)
                ma_step_seconds = c4.number_input("Seconds per colour limit", min_value=1, max_value=int(seconds),
                                                  key=step_key)
                prefs.update(ma_pop=ma_pop, ma_alpha=ma_alpha, ma_dmin=ma_dmin, ma_step_seconds=ma_step_seconds)
                config[MEMETIC] = dict(
                    settings,
                    pop_size=int(ma_pop),
                    alpha=int(ma_alpha),
                    d_min=int(ma_dmin),
                    per_k_seconds=int(ma_step_seconds),
                )
        if config != st.session_state.get("solver_config"):
            st.session_state.pop("solver_results", None)
        st.session_state["solver_config"] = config
        if st.button("Open solver", disabled=not config, type="primary"):
            st.switch_page("gui/graph_solver.py")
