import streamlit as st

pages = [
    st.Page("gui/graph-setup.py", title="Graph Setup", default=True),
    st.Page("gui/backtracking-solver.py", title="Backtracking"),
]

st.navigation(pages).run()
