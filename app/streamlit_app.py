"""AirportSim dashboard entry point:  streamlit run app/streamlit_app.py"""
from pathlib import Path

import streamlit as st

import common
import theme

st.set_page_config(page_title="AirportSim · Harbor T1", page_icon=":material/flight_takeoff:", layout="wide")
theme.inject_css()
st.logo(str(Path(__file__).parent / "assets" / "logo.svg"), size="large")

profile = common.terminal_profile()
with st.sidebar:
    st.markdown(
        f'<div class="brand-rail"><div class="product">AirportSim</div>'
        f'<div class="tag">{theme.esc(profile["name"])} · {theme.esc(profile["scope"])}</div></div>',
        unsafe_allow_html=True,
    )

pages = [
    st.Page("views/overview.py", title="Overview", icon=":material/dashboard:", default=True),
    st.Page("views/data_inputs.py", title="Data & Inputs", icon=":material/tune:"),
    st.Page("views/model_diagram.py", title="Model Diagram", icon=":material/account_tree:"),
    st.Page("views/run_simulation.py", title="Run Simulation", icon=":material/play_circle:"),
    st.Page("views/validation.py", title="Validation", icon=":material/verified:"),
    st.Page("views/scenario_comparison.py", title="Scenario Comparison", icon=":material/compare_arrows:"),
    st.Page("views/recommendation.py", title="Recommendation", icon=":material/lightbulb:"),
    st.Page("views/help_about.py", title="Help / About", icon=":material/help:"),
]
nav = st.navigation(pages)
common.sidebar_footer()
nav.run()
