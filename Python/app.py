from pathlib import Path

import streamlit as st

VIEWS = Path(__file__).resolve().parent / "views"

st.set_page_config(page_title="Amazon Financial Intelligence", layout="wide")

page = st.navigation([
    st.Page(VIEWS / "annual_overview.py", title="Annual overview", icon=":material/bar_chart:", default=True),
    st.Page(VIEWS / "quarterly_analysis.py", title="Quarterly analysis", icon=":material/timeline:"),
    st.Page(VIEWS / "customer_analytics.py", title="Customer analytics", icon=":material/group:"),
])
page.run()
