"""Scenario Comparison: paired statistics, bar/box charts and the staffing sensitivity heatmap."""
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import common
import theme
from airport_sim.experiments import comparison_table
from airport_sim.config import load_scenarios
from airport_sim.regression import fit_response_surface

key = common.top_bar("Scenario Comparison")
cfg = common.base_config()
labels = common.scenario_labels()
avail = {k: common.get_result(k) for k in labels}
avail = {k: v for k, v in avail.items() if v is not None}
if "baseline" not in avail:
    theme.callout("Baseline results are required as a reference. Select Baseline above and click 'Run simulation'.", "warning")
    st.stop()

picked = st.multiselect("Compare", list(avail), default=[k for k in avail if k != "custom"] or list(avail), format_func=lambda k: avail[k].label)
if "baseline" not in picked:
    picked = ["baseline"] + picked
subset = {k: avail[k] for k in picked}
table = comparison_table(subset)
if any(r.n_reps != avail["baseline"].n_reps for r in subset.values()):
    theme.callout("Paired comparison requires matching replication counts across scenarios.", "warning")
st.caption(f"Replications per scenario: " + ", ".join(f"{r.label}: {r.n_reps}" for r in subset.values()))

with theme.card("sc_table", "Paired statistical comparison vs. baseline",
                "Two-sided paired t-test on total waiting time (α = 0.05) and daily resource-hour usage"):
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
st.write("")

# Diverging delta bar chart vs. baseline
delta_rows = table[table["key"] != "baseline"].copy()
if not delta_rows.empty and delta_rows["Paired delta (min)"].notna().any():
    with theme.card("sc_delta", "Net wait-time impact vs. baseline (min)", "Negative values indicate faster passenger throughput; colored by statistical significance"):
        d_plot = delta_rows.dropna(subset=["Paired delta (min)"]).sort_values("Paired delta (min)")
        bar_colors = [
            theme.GREEN if sig == "Improved" else theme.RED if sig == "Degraded" else "#94A3B8"
            for sig in d_plot["Significance"]
        ]
        fig_d = go.Figure(go.Bar(
            y=d_plot["Scenario"],
            x=d_plot["Paired delta (min)"],
            orientation="h",
            marker_color=bar_colors,
            text=[f"{v:+.2f} min ({s})" for v, s in zip(d_plot["Paired delta (min)"], d_plot["Significance"])],
            textposition="outside",
        ))
        fig_d.add_vline(x=0, line_color="#64748B", line_width=1.2)
        fig_d.update_xaxes(title="Change in total wait vs. baseline (min)")
        fig_d.update_yaxes(autorange="reversed")
        common.show_plot(theme.style_fig(fig_d, max(220, 52 * len(d_plot)), legend=False))
st.write("")

c1, c2 = st.columns(2)
names = [r.label for r in subset.values()]
with c1:
    with theme.card("sc_bar", "Average total wait time by scenario (min)", "Check-in and security waiting time with 95% confidence intervals"):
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
    with theme.card("sc_box", "Replication distribution per scenario", "Spread across independent replications (P5, Q1, median, Q3, P95)"):
        metric_map = {
            "Total wait (min)": ("total_wait_mean", "Total wait per replication (min)"),
            "Security wait (min)": ("security_wait_mean", "Security wait per replication (min)"),
            "Check-in wait (min)": ("checkin_wait_mean", "Check-in wait per replication (min)"),
            "Missed departures (pax)": ("missed", "Missed departures per replication (pax)"),
        }
        chosen_metric = st.segmented_control(
            "Distribution metric",
            list(metric_map),
            default="Total wait (min)",
            key="sc_box_metric",
            label_visibility="collapsed",
        ) or "Total wait (min)"
        col_key, y_label = metric_map[chosen_metric]
        fig = go.Figure()
        for r in subset.values():
            fig.add_trace(go.Box(y=r.kpis[col_key], name=r.label, boxpoints="all", jitter=.4, pointpos=0, marker=dict(size=4, opacity=.5),
                                 marker_color=theme.PRIMARY, showlegend=False))
        fig.update_yaxes(title=y_label)
        common.show_plot(theme.style_fig(fig, 310, legend=False))

info = common.pipeline_info()
with theme.card("sc_heat", "Staffing sensitivity heatmap: average total wait (min)",
                f"Check-in counters vs. security lanes (static capacity; target <= {cfg.total_wait_target_min:g} min)"):
    if info is None or "grid" not in info:
        theme.callout("Staffing sensitivity grid is not available yet.", "info")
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
        st.caption(f"Green: within target (<= {tgt:g} min) · Amber: up to {1.35 * tgt:.1f} min · Red: above threshold ({info.get('grid_reps', '?')} replications per cell).")

if info is not None and "grid" in info:
    try:
        surface = fit_response_surface(info["grid"], target="total_wait")
    except ValueError:
        surface = None
    if surface is not None:
        st.write("")
        with theme.card("sc_rsm", "Response-surface regression (counters x lanes)",
                        f"Centered quadratic OLS fit across {surface.n_obs} static staffing grid configurations"):
            d_c, d_l = surface.marginal_effects(cfg.checkin_counters, cfg.security_lanes)
            rm = st.columns(4)
            rm[0].metric("Model fit (R²)", f"{surface.r2:.3f}", f"Adj. R² {surface.adj_r2:.3f}")
            rm[1].metric("RMSE", f"{surface.rmse:.2f} min")
            rm[2].metric("Counter slope at baseline", f"{d_c:+.2f} min/counter")
            rm[3].metric("Lane slope at baseline", f"{d_l:+.2f} min/lane")

            rc1, rc2 = st.columns([6, 5])
            with rc1:
                common.show_df(
                    surface.summary_table,
                    column_config={
                        "Estimate": st.column_config.NumberColumn(format="%.4f"),
                        "Std. Error": st.column_config.NumberColumn(format="%.4f"),
                        "t-stat": st.column_config.NumberColumn(format="%.2f"),
                        "p-value": st.column_config.NumberColumn(format="%.4f"),
                    },
                )
            with rc2:
                preds = surface.predictions
                lo = float(min(preds["total_wait"].min(), preds["predicted"].min()))
                hi = float(max(preds["total_wait"].max(), preds["predicted"].max()))
                pad = 0.05 * max(hi - lo, 1.0)
                lim = [lo - pad, hi + pad]
                fig_r = go.Figure(go.Scatter(
                    x=preds["total_wait"],
                    y=preds["predicted"],
                    mode="markers",
                    text=preds["name"] if "name" in preds.columns else None,
                    marker=dict(size=9, color=theme.PRIMARY),
                    hovertemplate="%{text}<br>Simulated: %{x:.1f} min<br>Predicted: %{y:.1f} min<extra></extra>" if "name" in preds.columns else None,
                    name="Grid points",
                ))
                fig_r.add_trace(go.Scatter(
                    x=lim, y=lim, mode="lines",
                    line=dict(color=theme.RED, dash="dash"),
                    name="y = x",
                ))
                fig_r.update_xaxes(title="Simulated total wait (min)")
                fig_r.update_yaxes(title="Predicted total wait (min)")
                common.show_plot(theme.style_fig(fig_r, 280), key="sc_rsm_parity")
