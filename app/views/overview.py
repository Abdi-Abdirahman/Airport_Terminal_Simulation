"""Overview: KPIs, waiting time by hour, utilization, arrivals and queue length for the selected scenario."""
import numpy as np
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots
from scipy import stats as sst

import common
import theme
from airport_sim import kpis as K
from airport_sim.config import min_to_hhmm
from airport_sim.exports import results_summary
from airport_sim.stats import mean_ci

key = common.top_bar("Overview")
res = common.require_result(key)
if res.kpis.empty:
    theme.callout("No simulation results are available yet. Run the simulation to generate results.", "warning")
    st.stop()
common.stale_notice(res)
cfg, k = res.cfg, res.kpis
export = results_summary(k, res.label, res.key)
if export.empty:
    st.info("No simulation results are available to export. Run the simulation to generate results.")
else:
    st.download_button(
        "Download CSV",
        export.to_csv(index=False).encode("utf-8-sig"),
        "airport_simulation_results.csv",
        "text/csv",
        icon=":material/download:",
        key="download_simulation_csv",
    )
n_flights = res.flight_dep15.sum(axis=1).mean()


def _band(arr: np.ndarray):
    with np.errstate(invalid="ignore", divide="ignore"):
        n = np.sum(~np.isnan(arr), axis=0)
        m = np.nanmean(arr, axis=0)
        sd = np.nanstd(arr, axis=0, ddof=1) if arr.shape[0] > 1 else np.zeros_like(m)
        hw = sst.t.ppf(0.975, np.maximum(n - 1, 1)) * sd / np.sqrt(np.maximum(n, 1))
    return m, hw


def _ticks(fig, start_min: int, end_min: int, step_h: int = 2):
    vals = list(range(start_min // 60, end_min // 60 + 1, step_h))
    fig.update_xaxes(tickvals=vals, ticktext=[f"{v % 24 or 24:02d}:00" if v == 24 else f"{v:02d}:00" for v in vals])


# -- context chips -------------------------------------------------------------------------------------
profile = common.terminal_profile()
st.markdown(
    f'{theme.chip(profile["short_name"], "info")} {theme.chip(f"{n_flights:.0f} outbound flights", "info")} '
    f'{theme.chip(f"~{k.pax.mean():,.0f} passengers", "info")} '
    f'{theme.chip(f"{cfg.checkin_counters} check-in counters", "neutral")} '
    f'{theme.chip(f"{cfg.security_lanes} security lanes" + (" + dynamic" if cfg.dynamic.enabled else ""), "neutral")} '
    f'{theme.chip(f"{res.n_reps} replications · 95% CI", "success")}',
    unsafe_allow_html=True,
)
st.write("")

# -- KPI row -------------------------------------------------------------------------------------------
ci_w, sec_w = mean_ci(k.checkin_wait_mean), mean_ci(k.security_wait_mean)
mx, ci_u, sec_u = mean_ci(k.max_system_time), mean_ci(k.checkin_util), mean_ci(k.security_util)
missed_pct = 100 * k.missed.mean() / max(k.pax.mean(), 1)
cols = st.columns(5)
tiles = [
    ("Avg check-in wait", f"{ci_w.mean:.1f}", "min", f"95% CI: {ci_w.low:.1f}-{ci_w.high:.1f}", f"Target <= {cfg.wait_target_min:g} min", *K.wait_status(ci_w.mean, cfg.wait_target_min)),
    ("Avg security wait", f"{sec_w.mean:.1f}", "min", f"95% CI: {sec_w.low:.1f}-{sec_w.high:.1f}", f"P95: {k.security_wait_p95.mean():.1f} min", *K.wait_status(sec_w.mean, cfg.wait_target_min)),
    ("Max system time", f"{mx.mean:.0f}", "min", f"95% CI: {mx.low:.0f}-{mx.high:.0f}", f"P95: {k.p95_system_time.mean():.0f} min",
     f"{missed_pct:.1f}% miss boarding", "danger" if missed_pct > 5 else "warning" if missed_pct > 1 else "success"),
    ("Security utilization", f"{sec_u.mean:.0f}", "%", f"95% CI: {sec_u.low:.0f}-{sec_u.high:.0f}", f"Counters: {ci_u.mean:.0f}%", *K.util_status(sec_u.mean)),
    ("Check-in utilization", f"{ci_u.mean:.0f}", "%", f"95% CI: {ci_u.low:.0f}-{ci_u.high:.0f}", f"{k.checkin_queue_avg.mean():.0f} pax avg queue", *K.util_status(ci_u.mean)),
]
for col, t in zip(cols, tiles):
    col.markdown(theme.kpi_card(*t), unsafe_allow_html=True)
st.write("")

# -- row 2: wait by hour + utilization ------------------------------------------------------------------
left, right = st.columns([8, 4])
with left:
    with theme.card("ov_wait", "Average passenger wait time by hour (min)",
                    f"Mean across {res.n_reps} replications with 95% confidence band, by hour of arrival at the stage"):
        h0 = cfg.start_min // 60
        hours = np.arange(h0, h0 + res.hourly_checkin.shape[1])
        fig = go.Figure()
        for arr, name, color in ((res.hourly_checkin, "Check-in", theme.PRIMARY), (res.hourly_security, "Security", theme.TEAL)):
            m, hw = _band(arr)
            fig.add_trace(go.Scatter(x=np.r_[hours, hours[::-1]], y=np.r_[m + hw, (m - hw)[::-1]], fill="toself",
                                     fillcolor={"Check-in": "rgba(30,58,138,.12)", "Security": "rgba(14,165,164,.14)"}[name],
                                     line=dict(width=0), hoverinfo="skip", showlegend=False))
            fig.add_trace(go.Scatter(x=hours, y=m, name=f"{name} (min)", mode="lines+markers", line=dict(color=color, width=2.5)))
        fig.add_hline(y=cfg.wait_target_min, line_dash="dash", line_color=theme.RED, annotation_text=f"{cfg.wait_target_min:g} min SLA", annotation_position="top left")
        fig.update_yaxes(title="Wait (min)", rangemode="tozero")
        _ticks(fig, cfg.start_min, cfg.end_min)
        common.show_plot(theme.style_fig(fig, 340))
with right:
    with theme.card("ov_util", "Resource utilization (%)", "Average server busy time over the operating day"):
        st.markdown(
            theme.progress_bar_row(f"Check-in counters ({cfg.checkin_counters})", ci_u.mean, f"{ci_w.mean:.1f} min avg wait")
            + theme.progress_bar_row(f"Security lanes ({cfg.security_lanes}" + (" + standby)" if cfg.dynamic.enabled else ")"), sec_u.mean, f"{sec_w.mean:.1f} min avg wait"),
            unsafe_allow_html=True)
        bott_sec = sec_u.mean >= ci_u.mean
        q_series = res.queue_security if bott_sec else res.queue_checkin
        qm = q_series.mean(axis=0)
        t_peak = min_to_hhmm(res.queue_t[int(qm.argmax())])
        name = "Security" if bott_sec else "Check-in"
        peak_h = int(res.queue_t[int(qm.argmax())] // 60)
        bank = "morning departure bank" if 5 <= peak_h <= 9 else "midday bank" if 10 <= peak_h <= 15 else "evening departure bank" if 16 <= peak_h <= 21 else "operating day"
        theme.insight(
            f"<strong>Ops insight — {name} bottleneck.</strong> "
            f"{name} runs at {max(sec_u.mean, ci_u.mean):.0f}% utilization; the mean queue peaks near "
            f"<strong>{qm.max():.0f}</strong> passengers around <strong>{t_peak}</strong> "
            f"({bank}). Compare staffing and layout options on Scenario Comparison."
        )

# -- row 3: arrivals + queues ---------------------------------------------------------------------------
c1, c2 = st.columns(2)
with c1:
    with theme.card("ov_arr", "Passenger arrivals per 15 minutes",
                    "Arrival process driven by the flight schedule (bars: departures). Morning banks drive the early security spike."):
        t = (cfg.start_min + 15 * np.arange(res.arrivals15.shape[1])) / 60
        fig = make_subplots(specs=[[{"secondary_y": True}]])
        fig.add_trace(go.Scatter(x=t, y=res.arrivals15.mean(0), name="Passenger arrivals", line=dict(color=theme.PRIMARY, width=2.5), fill="tozeroy",
                                 fillcolor="rgba(30,58,138,.08)"), secondary_y=False)
        fig.add_trace(go.Bar(x=t, y=res.flight_dep15.mean(0), name="Flight departures", marker_color="rgba(245,158,11,.55)", width=0.2), secondary_y=True)
        fig.update_yaxes(title="Passengers / 15 min", secondary_y=False, rangemode="tozero")
        fig.update_yaxes(title="Flights / 15 min", secondary_y=True, rangemode="tozero", showgrid=False)
        _ticks(fig, cfg.start_min, cfg.end_min)
        common.show_plot(theme.style_fig(fig, 320))
with c2:
    with theme.card("ov_q", "Queue length over time", "Passengers waiting (mean across replications), sampled every 5 min"):
        tq = res.queue_t / 60
        fig = make_subplots(specs=[[{"secondary_y": True}]])
        fig.add_trace(go.Scatter(x=tq, y=res.queue_checkin.mean(0), name="Check-in queue", line=dict(color=theme.PRIMARY, width=2.2)), secondary_y=False)
        fig.add_trace(go.Scatter(x=tq, y=res.queue_security.mean(0), name="Security queue", line=dict(color=theme.TEAL, width=2.2)), secondary_y=False)
        if cfg.dynamic.enabled:
            fig.add_trace(go.Scatter(x=tq, y=res.open_lanes.mean(0), name="Open security lanes", line=dict(color=theme.AMBER, width=1.6, shape="hv", dash="dot")), secondary_y=True)
            fig.update_yaxes(title="Open lanes", secondary_y=True, showgrid=False, range=[cfg.security_lanes - 1, cfg.security_lanes + cfg.standby_lanes + 1])
        fig.update_yaxes(title="Passengers waiting", secondary_y=False, rangemode="tozero")
        _ticks(fig, cfg.start_min, cfg.end_min)
        common.show_plot(theme.style_fig(fig, 320))

# -- row 4: stage table ---------------------------------------------------------------------------------
with theme.card("ov_stage", "Outbound passenger stage performance", f"End-to-end discrete-event metrics across ~{k.pax.mean():,.0f} simulated passengers per replication"):
    import pandas as pd
    table = pd.DataFrame([
        {"Terminal stage": "1. Check-in counters", "Servers": cfg.checkin_counters, "Avg wait (min)": ci_w.mean, "P95 wait (min)": k.checkin_wait_p95.mean(),
         "Avg queue (pax)": k.checkin_queue_avg.mean(), "Peak queue (pax)": k.peak_checkin_queue.mean(), "Utilization (%)": ci_u.mean},
        {"Terminal stage": "2. Security screening", "Servers": cfg.security_lanes, "Avg wait (min)": sec_w.mean, "P95 wait (min)": k.security_wait_p95.mean(),
         "Avg queue (pax)": k.security_queue_avg.mean(), "Peak queue (pax)": k.peak_security_queue.mean(), "Utilization (%)": sec_u.mean},
    ])
    common.show_df(table, column_config={c: st.column_config.NumberColumn(format="%.1f") for c in table.columns[2:]})
    st.caption(f"Missed departures (reaching the gate later than {cfg.boarding_close_min:g} min before departure): {k.missed.mean():,.0f} passengers per day on average. "
               "No boarding-gate resource is modelled in this version.")
