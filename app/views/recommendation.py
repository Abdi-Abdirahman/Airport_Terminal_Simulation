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
    theme.callout("Staffing recommendation data is not available yet.", "warning")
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
Profile: Harbor International — Terminal 1 baseline.
"""
h2.download_button("Export report summary", summary_md, "recommendation_summary.md", "text/markdown", icon=":material/summarize:", width="stretch")
st.write("")

pax_hrs_saved = (kb.total_wait_mean.mean() - kr.total_wait_mean.mean()) * kr.pax.mean() / 60.0
missed_b, missed_r = kb.missed.mean(), kr.missed.mean()
cols = st.columns(5)
tiles = [
    ("Security wait impact", f"{pct(sec_b, sec_r):+.0f}", "%", "", f"{sec_b:.1f} min -> {sec_r:.1f} min", "Improved" if sec_r < sec_b else "Worse", "success" if sec_r < sec_b else "danger"),
    ("Check-in wait impact", f"{pct(ci_b, ci_r):+.0f}", "%", "", f"{ci_b:.1f} min -> {ci_r:.1f} min", "Improved" if ci_r < ci_b else "No change" if abs(ci_r - ci_b) < .05 else "Worse", "success" if ci_r < ci_b else "neutral"),
    ("Resource-hour proxy", f"{pct(cost_b, cost_r):+.1f}", "%", "", f"{cost_b:.0f} -> {cost_r:.0f} hrs/day", "Cost up" if cost_r > cost_b else "Cost down", "warning" if cost_r > cost_b else "success"),
    ("Max system time", f"{kr.max_system_time.mean():.0f}", "min", "", f"Baseline: {kb.max_system_time.mean():.0f} min", "Lower" if kr.max_system_time.mean() < kb.max_system_time.mean() else "Higher", "success" if kr.max_system_time.mean() < kb.max_system_time.mean() else "danger"),
    ("Passenger-hrs saved", f"{pax_hrs_saved:+,.0f}", "h/day", "", f"Missed pax: {missed_b:,.0f} -> {missed_r:,.0f}", "Wait reduced" if pax_hrs_saved > 0 else "No gain", "success" if pax_hrs_saved > 0 else "neutral"),
]
for col, t in zip(cols, tiles):
    col.markdown(theme.kpi_card(*t), unsafe_allow_html=True)
st.write("")

with theme.card("rc_trade", "Cost vs. average total waiting-time trade-off",
                "Daily resource-hours vs. mean total waiting time"):
    fig = go.Figure()
    colors = theme.palette()
    bad = cands[~cands["feasible"]]
    fig.add_trace(go.Scatter(x=bad["cost_hours"], y=bad["total_wait"], mode="markers", name="Breaks a service limit", text=bad["name"],
                             marker=dict(size=9, color=colors["subtle"], symbol="x"), hovertemplate="%{text}<br>%{x:.0f} hrs, %{y:.1f} min<extra></extra>"))
    others = cands[cands["feasible"] & ~cands["pareto"]]
    fig.add_trace(go.Scatter(x=others["cost_hours"], y=others["total_wait"], mode="markers", name="Feasible, dominated", text=others["name"],
                             marker=dict(size=9, color=colors["subtle"]), hovertemplate="%{text}<br>%{x:.0f} hrs, %{y:.1f} min<extra></extra>"))
    front = cands[cands["pareto"]].sort_values("cost_hours")
    fig.add_trace(go.Scatter(x=front["cost_hours"], y=front["total_wait"], mode="lines+markers", name="Pareto frontier (feasible)", text=front["name"],
                             line=dict(color=theme.PRIMARY, width=2), marker=dict(size=9, color=theme.PRIMARY), hovertemplate="%{text}<br>%{x:.0f} hrs, %{y:.1f} min<extra></extra>"))
    fig.add_trace(go.Scatter(x=[chosen["cost_hours"]], y=[chosen["total_wait"]], mode="markers+text", name=f"Recommended ({chosen['name']})",
                             marker=dict(symbol="star", size=20, color=theme.AMBER, line=dict(color=colors["text"], width=1)), text=["Recommended"], textposition="top right"))
    fig.add_hline(y=cfg.total_wait_target_min, line_dash="dash", line_color=theme.RED, annotation_text=f"Target <= {cfg.total_wait_target_min:g} min")
    fig.update_xaxes(title="Daily staffing cost proxy (counter-hours + lane-hours)")
    fig.update_yaxes(title="Mean total wait (min)", rangemode="tozero")
    common.show_plot(theme.style_fig(fig, 380))
    st.caption(f"Configurations were screened across {info.get('grid_reps', '?')} replications each and confirmed at {rec.n_reps} replications for the selected policy.")

with theme.card("rc_table", "Interactive policy explorer", "Inspect and filter every evaluated staffing configuration by SLA compliance and Pareto optimality"):
    tier_filter = st.segmented_control(
        "Filter policies",
        ["All evaluated", "SLA-feasible only", "Pareto-optimal only"],
        default="All evaluated",
        key="rc_tier_filter",
        label_visibility="collapsed",
    ) or "All evaluated"
    tbl = cands.copy()
    tbl["Tier"] = np.where(
        tbl["name"] == chosen["name"],
        "Recommended",
        np.where(tbl["pareto"], "Pareto optimal", np.where(tbl["feasible"], "Feasible", "Over SLA")),
    )
    if tier_filter == "SLA-feasible only":
        tbl = tbl[tbl["feasible"]]
    elif tier_filter == "Pareto-optimal only":
        tbl = tbl[tbl["pareto"]]
    tbl = tbl.sort_values(["cost_hours", "total_wait"])
    view = tbl[["name", "counters", "lanes", "dynamic", "checkin_wait", "security_wait", "total_wait", "cost_hours", "missed", "Tier"]].rename(
        columns={
            "name": "Configuration", "counters": "Counters", "lanes": "Base lanes", "dynamic": "Dynamic standby",
            "checkin_wait": "Check-in (min)", "security_wait": "Security (min)", "total_wait": "Total wait (min)",
            "cost_hours": "Resource-hrs", "missed": "Missed pax",
        }
    )

    def _tier_style(v):
        return {
            "Recommended": "background-color:#FEF3C7;color:#472A00;font-weight:600",
            "Pareto optimal": "background-color:#DCE1FF;color:#05297A;font-weight:600",
            "Feasible": "background-color:#DCFCE7;color:#002109",
            "Over SLA": "background-color:#FEE2E2;color:#93000B",
        }.get(v, "")

    styled = view.style.map(_tier_style, subset=["Tier"]).format({
        "Check-in (min)": "{:.1f}", "Security (min)": "{:.1f}", "Total wait (min)": "{:.1f}",
        "Resource-hrs": "{:,.0f}", "Missed pax": "{:,.0f}",
    })
    st.dataframe(styled, width="stretch", hide_index=True, height=280)
st.write("")

dominated = int(((cands["cost_hours"] >= chosen["cost_hours"]) & (cands["total_wait"] >= chosen["total_wait"]) &
                 ((cands["cost_hours"] > chosen["cost_hours"]) | (cands["total_wait"] > chosen["total_wait"]))).sum())
c1, c2 = st.columns(2)
with c1:
    with theme.card("rc_why", "Why this option", "Key performance drivers"):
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
        lims.insert(0, "Results reflect the Harbor International — Terminal 1 baseline dataset and should be recalibrated with site-specific data prior to operational deployment.")
        st.markdown("\n".join(f"- {p}" for p in lims))
