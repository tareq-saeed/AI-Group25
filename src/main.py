import streamlit as st

st.set_page_config(page_title="Graph Colouring Solver", layout="wide")
st.navigation([
    st.Page("gui/graph_setup.py", title="Graph Setup", default=True),
    st.Page("gui/graph_solver.py", title="Solver"),
    st.Page("gui/run_statistics.py", title="Statistics"),
]).run()
