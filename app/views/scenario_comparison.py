"""Scenario Comparison: paired statistics, bar/box charts and the staffing sensitivity heatmap."""
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import common
import theme
from airport_sim.experiments import comparison_table
from airport_sim.config import load_scenarios

key = common.top_bar("Scenario Comparison")
cfg = common.base_config()
labels = common.scenario_labels()
avail = {k: common.get_result(k) for k in labels}
avail = {k: v for k, v in avail.items() if v is not None}
if "baseline" not in avail:
    theme.callout(f"The baseline results are needed as the reference. Generate them with:  {common.RUN_HINT}", "warning")
    st.stop()

picked = st.multiselect("Compare", list(avail), default=[k for k in avail if k != "custom"] or list(avail), format_func=lambda k: avail[k].label)
if "baseline" not in picked:
    picked = ["baseline"] + picked
subset = {k: avail[k] for k in picked}
table = comparison_table(subset)
if any(r.n_reps != avail["baseline"].n_reps for r in subset.values()):
    theme.callout("Some scenarios use a different number of replications than the baseline, so no paired test is possible for them. Re-run them with the same n.", "warning")
st.caption(f"Replications per scenario: " + ", ".join(f"{r.label}: {r.n_reps}" for r in subset.values()))

with theme.card("sc_table", "Paired statistical comparison vs. baseline",
                "Two-sided paired t-test on total waiting time (alpha = 0.05) over replications that share random numbers; resource-hour cost proxies"):
    show = table[["Scenario", "Check-in wait (min)", "Security wait (min)", "Total wait (min)", "Counter-hrs", "Lane-hrs", "Paired delta (min)", "p-value", "Significance"]].copy()
    show = show.rename(columns={"Check-in wait (min)": "Check-in (95% CI)", "Security wait (min)": "Security (95% CI)", "Total wait (min)": "Total (95% CI)"})

    colors = theme.palette()
    def color(v):
        return {
            "Improved": f"background-color:{colors['success_bg']};color:{colors['success_text']}",
            "Degraded": f"background-color:{colors['danger_bg']};color:{colors['danger_text']}",
            "Reference": f"background-color:{colors['neutral_bg']};color:{colors['neutral_text']}",
            "No sig. change": f"background-color:{colors['warning_bg']};color:{colors['warning_text']}",
        }.get(v, "")

    st.dataframe(show.style.map(color, subset=["Significance"]).format({"Paired delta (min)": "{:+.2f}", "p-value": "{:.3f}"}, na_rep="-"),
                 width="stretch", hide_index=True)
    st.download_button("Download results (CSV)", show.to_csv(index=False), "scenario_comparison.csv", "text/csv", icon=":material/download:")

c1, c2 = st.columns(2)
names = [r.label for r in subset.values()]
with c1:
    with theme.card("sc_bar", "Average total wait time by scenario (min)", "Stacked check-in + security, whiskers = 95% CI of the total"):
        err_hi, err_lo = table["total_high"] - table["total_mean"], table["total_mean"] - table["total_low"]
        fig = go.Figure()
        fig.add_bar(x=names, y=table["checkin_mean"], name="Check-in", marker_color=theme.PRIMARY)
        fig.add_bar(x=names, y=table["security_mean"], name="Security", marker_color=theme.TEAL)
        fig.add_trace(go.Scatter(x=names, y=table["total_mean"], mode="markers", marker=dict(size=1, color="black"), showlegend=False,
                                 error_y=dict(type="data", symmetric=False, array=err_hi, arrayminus=err_lo, color=theme.palette()["text"], thickness=1.5, width=6), hoverinfo="skip"))
        fig.add_hline(y=cfg.total_wait_target_min, line_dash="dash", line_color=theme.RED, annotation_text="Target")
        fig.update_layout(barmode="stack")
        fig.update_yaxes(title="Wait (min)")
        common.show_plot(theme.style_fig(fig, 340))
with c2:
    with theme.card("sc_box", "Waiting-time distribution per scenario (min)", "Total wait of each replication: P5, Q1, median, Q3, P95"):
        fig = go.Figure()
        for r in subset.values():
            fig.add_trace(go.Box(y=r.kpis["total_wait_mean"], name=r.label, boxpoints="all", jitter=.4, pointpos=0, marker=dict(size=4, opacity=.5),
                                 marker_color=theme.PRIMARY, showlegend=False))
        fig.update_yaxes(title="Total wait per replication (min)")
        common.show_plot(theme.style_fig(fig, 340, legend=False))

info = common.pipeline_info()
with theme.card("sc_heat", "Staffing sensitivity heatmap: average total wait (min)",
                f"Check-in counters (rows) vs. security lanes (columns), static lanes; target <= {cfg.total_wait_target_min:g} min total wait"):
    if info is None or "grid" not in info:
        theme.callout(f"Run the staffing grid first:  {common.RUN_HINT}", "info")
    else:
        g = info["grid"]
        piv = g.pivot(index="counters", columns="lanes", values="total_wait").sort_index()
        tgt = cfg.total_wait_target_min
        band = piv.map(lambda v: 0 if v <= tgt else 1 if v <= 1.35 * tgt else 2)
        fig = go.Figure(go.Heatmap(
            z=band.values, x=[f"{c} lanes" + (" (base)" if c == cfg.security_lanes else "") for c in piv.columns],
            y=[f"{r} counters" + (" (base)" if r == cfg.checkin_counters else "") for r in piv.index],
            text=piv.round(1).astype(str) + " min", texttemplate="%{text}", colorscale=[[0, "#DCFCE7"], [0.5, "#FEF3C7"], [1, "#FEE2E2"]],
            textfont=dict(color="#0F172A"),
            zmin=0, zmax=2, showscale=False, xgap=3, ygap=3, hovertemplate="%{y}, %{x}: %{text}<extra></extra>"))
        fig.update_yaxes(autorange="reversed")
        common.show_plot(theme.style_fig(fig, 300, legend=False))
        st.caption(f"Green: <= {tgt:g} min - amber: up to {1.35 * tgt:.1f} min - red: above. Each cell: {info.get('grid_reps', '?')} replications, no dynamic lane opening.")
