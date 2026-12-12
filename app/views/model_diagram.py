"""Model Diagram: the Activity Cycle Diagram with an inspector for every activity."""
import shutil
import subprocess

import streamlit as st

import common
import theme
from airport_sim.acd import ACTIVITIES, activity_info, build_acd_dot

key = common.top_bar("Model Diagram")
cfg = common.scenario_defs()[key][1]
info = activity_info(cfg)

left, right = st.columns([7, 3])
with left:
    with theme.card("md_acd", "Activity Cycle Diagram (ACD)", "Select an activity to inspect its start condition, distribution and end action"):
        sel = st.radio("Selected activity", ACTIVITIES, index=1, horizontal=True, label_visibility="collapsed", key="acd_sel")
        dot = build_acd_dot(cfg, highlight=sel)
        st.graphviz_chart(dot, width="stretch")
        st.markdown(
            f"<div style='font-size:12.5px;color:{theme.palette()['muted']}'>Rectangles = queues / passive states &nbsp;|&nbsp; circles = activities / timed events &nbsp;|&nbsp; "
            "teal = resource idle pools &nbsp;|&nbsp; solid arrows = passenger flow &nbsp;|&nbsp; dashed = release / alternative path</div>", unsafe_allow_html=True)
        b1, b2, _ = st.columns([2, 2, 5])
        b1.download_button("Export Graphviz (.dot)", dot, file_name="airportsim_acd.dot", mime="text/plain", icon=":material/code:")
        if shutil.which("dot"):
            png = subprocess.run(["dot", "-Tpng", "-Gdpi=160"], input=dot.encode(), capture_output=True, check=False).stdout
            if png:
                b2.download_button("Export PNG", png, file_name="airportsim_acd.png", mime="image/png", icon=":material/image:")
        else:
            b2.caption("PNG export needs Graphviz installed (command `dot`).")
with right:
    a = info[sel]
    with theme.card("md_info", f"Selected activity: {sel}", "Activity inspector"):
        st.markdown(f"**Start condition**\n\n{a['start']}")
        st.markdown(f"**Duration / distribution**\n\n{a['duration']}")
        st.markdown(f"**End action**\n\n{a['end']}")
    theme.callout("The simulation is event-driven (SimPy): each passenger is a process; waiting for a resource is a queue, "
                  "a timeout is an activity. Counters and lanes are server pools with exact time-weighted statistics.", "info")
