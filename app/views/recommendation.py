"""Recommendation: Pareto trade-off between staffing cost and waiting time, with automatic justification."""
import numpy as np
import plotly.graph_objects as go
import streamlit as st

import common
import theme
from airport_sim.stats import mean_ci, paired_ttest

key = common.top_bar("Recommendation")
cfg = common.base_config()
info = common.pipeline_info()
base = common.get_result("baseline")
rec = common.disk_result("recommended")
if info is None or "candidates" not in info or base is None or rec is None:
    theme.callout(f"The recommendation is computed by the staffing search. Run:  {common.RUN_HINT}", "warning")
    st.stop()

cands, chosen = info["candidates"].copy(), info["chosen"]
kb, kr = base.kpis, rec.kpis
cost_b, cost_r = (kb.counter_hours + kb.lane_hours).mean(), (kr.counter_hours + kr.lane_hours).mean()
sec_b, sec_r = kb.security_wait_mean.mean(), kr.security_wait_mean.mean()
ci_b, ci_r = kb.checkin_wait_mean.mean(), kr.checkin_wait_mean.mean()
tot = paired_ttest(kr.total_wait_mean, kb.total_wait_mean) if rec.n_reps == base.n_reps else None
pct = lambda a, b: 100 * (b - a) / a if a else 0.0
meets = (kr.total_wait_mean.mean() <= cfg.total_wait_target_min and ci_r <= cfg.wait_target_min and sec_r <= cfg.wait_target_min)

hero = f"{rec.cfg.checkin_counters} counters, {rec.cfg.security_lanes} lanes" + (f" + up to {rec.cfg.standby_lanes} dynamic standby lanes" if rec.cfg.dynamic.enabled else "")
detail = (f"Keep {rec.cfg.security_lanes} base security lanes open" +
          (f"; automatically open up to {rec.cfg.standby_lanes} more when more than {rec.cfg.dynamic.open_above} passengers are waiting (after a {rec.cfg.dynamic.mobilization_lag_min:g} min mobilization lag) "
           f"and close them when fewer than {rec.cfg.dynamic.close_below} are waiting." if rec.cfg.dynamic.enabled else " (static)."))
h1, h2 = st.columns([8, 3], vertical_alignment="center")
h1.markdown(f'<div class="hero"><small>Optimal staffing policy - cheapest Pareto configuration {"meeting" if meets else "closest to"} the {cfg.total_wait_target_min:g} min target</small>'
            f'<h2>{theme.esc(hero)}</h2><p>{theme.esc(detail)}</p></div>', unsafe_allow_html=True)

summary_md = f"""# AirportSim - recommendation summary

**Recommended configuration:** {hero}
{detail}

| Metric | Baseline | Recommended | Change |
|---|---|---|---|
| Security wait (min) | {sec_b:.1f} | {sec_r:.1f} | {pct(sec_b, sec_r):+.0f}% |
| Check-in wait (min) | {ci_b:.1f} | {ci_r:.1f} | {pct(ci_b, ci_r):+.0f}% |
| Total wait (min) | {kb.total_wait_mean.mean():.1f} | {kr.total_wait_mean.mean():.1f} | {pct(kb.total_wait_mean.mean(), kr.total_wait_mean.mean()):+.0f}% |
| Resource-hours / day | {cost_b:.0f} | {cost_r:.0f} | {pct(cost_b, cost_r):+.1f}% |
| Max system time (min) | {kb.max_system_time.mean():.0f} | {kr.max_system_time.mean():.0f} | {pct(kb.max_system_time.mean(), kr.max_system_time.mean()):+.0f}% |

Replications: {rec.n_reps} per configuration (search used {info.get('grid_reps', '?')}). Paired t-test on total wait: {"p = %.4f" % tot.p_value if tot else "n/a"}.
Data: see data/DATA_NOTES.md (starter data is synthetic unless replaced).
"""
h2.download_button("Export report summary", summary_md, "recommendation_summary.md", "text/markdown", icon=":material/summarize:", width="stretch")
st.write("")

cols = st.columns(4)
tiles = [
    ("Security wait impact", f"{pct(sec_b, sec_r):+.0f}", "%", "", f"{sec_b:.1f} min -> {sec_r:.1f} min", "Improved" if sec_r < sec_b else "Worse", "success" if sec_r < sec_b else "danger"),
    ("Check-in wait impact", f"{pct(ci_b, ci_r):+.0f}", "%", "", f"{ci_b:.1f} min -> {ci_r:.1f} min", "Improved" if ci_r < ci_b else "No change" if abs(ci_r - ci_b) < .05 else "Worse", "success" if ci_r < ci_b else "neutral"),
    ("Resource-hour proxy", f"{pct(cost_b, cost_r):+.1f}", "%", "", f"{cost_b:.0f} -> {cost_r:.0f} hrs/day", "Cost up" if cost_r > cost_b else "Cost down", "warning" if cost_r > cost_b else "success"),
    ("Max system time", f"{kr.max_system_time.mean():.0f}", "min", "", f"Baseline: {kb.max_system_time.mean():.0f} min", "Lower" if kr.max_system_time.mean() < kb.max_system_time.mean() else "Higher", "success" if kr.max_system_time.mean() < kb.max_system_time.mean() else "danger"),
]
for col, t in zip(cols, tiles):
    col.markdown(theme.kpi_card(*t), unsafe_allow_html=True)
st.write("")

with theme.card("rc_trade", "Cost vs. average total waiting-time trade-off",
                "Daily staffing cost (counter-hours + lane-hours) vs. mean total queue wait (check-in + security, min)"):
    fig = go.Figure()
    bad = cands[~cands["feasible"]]
    fig.add_trace(go.Scatter(x=bad["cost_hours"], y=bad["total_wait"], mode="markers", name="Breaks a service limit", text=bad["name"],
                             marker=dict(size=9, color="#CBD5E1", symbol="x"), hovertemplate="%{text}<br>%{x:.0f} hrs, %{y:.1f} min<extra></extra>"))
    others = cands[cands["feasible"] & ~cands["pareto"]]
    fig.add_trace(go.Scatter(x=others["cost_hours"], y=others["total_wait"], mode="markers", name="Feasible, dominated", text=others["name"],
                             marker=dict(size=9, color="#94A3B8"), hovertemplate="%{text}<br>%{x:.0f} hrs, %{y:.1f} min<extra></extra>"))
    front = cands[cands["pareto"]].sort_values("cost_hours")
    fig.add_trace(go.Scatter(x=front["cost_hours"], y=front["total_wait"], mode="lines+markers", name="Pareto frontier (feasible)", text=front["name"],
                             line=dict(color=theme.PRIMARY, width=2), marker=dict(size=9, color=theme.PRIMARY), hovertemplate="%{text}<br>%{x:.0f} hrs, %{y:.1f} min<extra></extra>"))
    fig.add_trace(go.Scatter(x=[chosen["cost_hours"]], y=[chosen["total_wait"]], mode="markers+text", name=f"Recommended ({chosen['name']})",
                             marker=dict(symbol="star", size=20, color=theme.AMBER, line=dict(color="#0F172A", width=1)), text=["Recommended"], textposition="top right"))
    fig.add_hline(y=cfg.total_wait_target_min, line_dash="dash", line_color=theme.RED, annotation_text=f"Target <= {cfg.total_wait_target_min:g} min")
    fig.update_xaxes(title="Daily staffing cost proxy (counter-hours + lane-hours)")
    fig.update_yaxes(title="Mean total wait (min)", rangemode="tozero")
    common.show_plot(theme.style_fig(fig, 380))
    st.caption(f"Configurations were screened with {info.get('grid_reps', '?')} replications each (same seeds); the recommended one was re-run with {rec.n_reps} replications for the numbers above.")

dominated = int(((cands["cost_hours"] >= chosen["cost_hours"]) & (cands["total_wait"] >= chosen["total_wait"]) &
                 ((cands["cost_hours"] > chosen["cost_hours"]) | (cands["total_wait"] > chosen["total_wait"]))).sum())
c1, c2 = st.columns(2)
with c1:
    with theme.card("rc_why", "Why this option", "Generated from the simulation results"):
        pts = [
            f"Cuts mean total wait from {kb.total_wait_mean.mean():.1f} to {kr.total_wait_mean.mean():.1f} min ({pct(kb.total_wait_mean.mean(), kr.total_wait_mean.mean()):+.0f}%)"
            + (f"; paired t-test p = {tot.p_value:.4f}, difference {tot.mean_diff:+.1f} min (95% CI {tot.low:+.1f} to {tot.high:+.1f})." if tot else "."),
            f"Mean security wait {sec_b:.1f} -> {sec_r:.1f} min; mean check-in wait {ci_b:.1f} -> {ci_r:.1f} min.",
            f"Costs {cost_r:.0f} resource-hours/day ({pct(cost_b, cost_r):+.1f}% vs. baseline {cost_b:.0f}).",
            f"{dominated} of {len(cands)} evaluated configurations cost at least as much and wait at least as long.",
            ("It meets" if meets else "It does not fully meet") + f" every limit: check-in <= {cfg.wait_target_min:g} min, security <= {cfg.wait_target_min:g} min, total <= {cfg.total_wait_target_min:g} min.",
            f"{int(cands['feasible'].sum())} of {len(cands)} screened configurations meet all limits; the recommended one is the cheapest of them.",
        ]
        st.markdown("\n".join(f"- {p}" for p in pts))
with c2:
    with theme.card("rc_lim", "Limitations and assumptions"):
        lims = [
            "Service times are stationary lognormal distributions; weather, equipment faults and irregular operations are not modelled.",
            f"Dynamic lane opening assumes a {rec.cfg.dynamic.mobilization_lag_min:g} min staff mobilization lag.",
            "Results use a single representative flight schedule; no seasonal changes in the domestic/international mix.",
            "The cost proxy weights counter-hours and lane-hours equally (1:1) and ignores shift minimums, overtime and fixed costs.",
            "Passengers never balk, renege or jockey between queues; no boarding-gate resource is modelled.",
            "The search compares a fixed grid of configurations, so a better unexplored configuration may exist.",
        ]
        from airport_sim.config import load_raw_config
        if any(r["source"] == "Synthetic" for r in load_raw_config()["provenance"]):
            lims.insert(0, "**Input data are still SYNTHETIC starter data and the airport size is an assumption: do not present these numbers as real findings until real data replace them.**")
        st.markdown("\n".join(f"- {p}" for p in lims))
