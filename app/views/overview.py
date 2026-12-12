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
tot_w = mean_ci(k.total_wait_mean)
mx, ci_u, sec_u = mean_ci(k.max_system_time), mean_ci(k.checkin_util), mean_ci(k.security_util)
missed_pct = 100 * k.missed.mean() / max(k.pax.mean(), 1)

# Baseline deltas when inspecting an alternative scenario
base_res = common.get_result("baseline") if key != "baseline" else None
def _delta_str(cur: float, ref_col: str, unit: str, lower_better: bool = True, digits: int = 1) -> tuple[str, str]:
    if base_res is None or ref_col not in base_res.kpis.columns:
        return "", "flat"
    diff = cur - float(base_res.kpis[ref_col].mean())
    if abs(diff) < (0.05 if digits == 1 else 0.5):
        return "No change vs. baseline", "flat"
    good = diff < 0 if lower_better else diff > 0
    return f"{diff:+.{digits}f} {unit} vs. baseline", ("good" if good else "bad")

# SLA compliance strip
ci_ok = ci_w.mean <= cfg.wait_target_min
sec_ok = sec_w.mean <= cfg.wait_target_min
tot_ok = tot_w.mean <= cfg.total_wait_target_min
all_ok = ci_ok and sec_ok and tot_ok
st.markdown(
    '<div class="sla-strip">'
    f'<div class="sla-left">{theme.chip("All SLAs met" if all_ok else "SLA breach detected", "success" if all_ok else "danger")}'
    f'<span>Service-level compliance for <strong>{theme.esc(res.label)}</strong></span></div>'
    '<div class="sla-pills">'
    + theme.sla_pill("Check-in", ci_ok, f"{ci_w.mean:.1f} / {cfg.wait_target_min:g} min")
    + theme.sla_pill("Security", sec_ok, f"{sec_w.mean:.1f} / {cfg.wait_target_min:g} min")
    + theme.sla_pill("Total wait", tot_ok, f"{tot_w.mean:.1f} / {cfg.total_wait_target_min:g} min")
    + '</div></div>',
    unsafe_allow_html=True,
)

cols = st.columns(5)
tiles = [
    ("Avg check-in wait", f"{ci_w.mean:.1f}", "min", f"95% CI: {ci_w.low:.1f}-{ci_w.high:.1f}", f"Target <= {cfg.wait_target_min:g} min", *K.wait_status(ci_w.mean, cfg.wait_target_min), *_delta_str(ci_w.mean, "checkin_wait_mean", "min")),
    ("Avg security wait", f"{sec_w.mean:.1f}", "min", f"95% CI: {sec_w.low:.1f}-{sec_w.high:.1f}", f"P95: {k.security_wait_p95.mean():.1f} min", *K.wait_status(sec_w.mean, cfg.wait_target_min), *_delta_str(sec_w.mean, "security_wait_mean", "min")),
    ("Max system time", f"{mx.mean:.0f}", "min", f"95% CI: {mx.low:.0f}-{mx.high:.0f}", f"P95: {k.p95_system_time.mean():.0f} min",
     f"{missed_pct:.1f}% miss boarding", "danger" if missed_pct > 5 else "warning" if missed_pct > 1 else "success", *_delta_str(mx.mean, "max_system_time", "min", digits=0)),
    ("Security utilization", f"{sec_u.mean:.0f}", "%", f"95% CI: {sec_u.low:.0f}-{sec_u.high:.0f}", f"Counters: {ci_u.mean:.0f}%", *K.util_status(sec_u.mean), *_delta_str(sec_u.mean, "security_util", "%", digits=0)),
    ("Check-in utilization", f"{ci_u.mean:.0f}", "%", f"95% CI: {ci_u.low:.0f}-{ci_u.high:.0f}", f"{k.checkin_queue_avg.mean():.0f} pax avg queue", *K.util_status(ci_u.mean), *_delta_str(ci_u.mean, "checkin_util", "%", digits=0)),
]
for col, t in zip(cols, tiles):
    col.markdown(theme.kpi_card(*t), unsafe_allow_html=True)
st.write("")

# -- row 2: operating window filter + wait by hour + utilization ----------------------------------------
WINDOWS = {
    "Full day (04:00-24:00)": (cfg.start_min // 60, cfg.end_min // 60),
    "Morning bank (04:00-10:00)": (max(cfg.start_min // 60, 4), min(cfg.end_min // 60, 10)),
    "Midday (10:00-16:00)": (max(cfg.start_min // 60, 10), min(cfg.end_min // 60, 16)),
    "Evening bank (16:00-22:00)": (max(cfg.start_min // 60, 16), min(cfg.end_min // 60, 22)),
}
wf_left, wf_right = st.columns([6, 6], vertical_alignment="center")
with wf_left:
    win_choice = st.segmented_control(
        "Time-window focus",
        list(WINDOWS),
        default="Full day (04:00-24:00)",
        key="ov_window_focus",
    ) or "Full day (04:00-24:00)"
w_h0, w_h1 = WINDOWS[win_choice]
w_m0, w_m1 = w_h0 * 60, w_h1 * 60

# Compute peak metrics for the active window
arr_t_min = cfg.start_min + 15 * np.arange(res.arrivals15.shape[1])
arr_mask = (arr_t_min >= w_m0) & (arr_t_min < w_m1)
q_mask = (res.queue_t >= w_m0) & (res.queue_t <= w_m1)
h0_base = cfg.start_min // 60
hours_all = np.arange(h0_base, h0_base + res.hourly_checkin.shape[1])
h_mask = (hours_all >= w_h0) & (hours_all < w_h1)
sec_h_mean, _ = _band(res.hourly_security)
peak_arr15 = float(res.arrivals15.mean(0)[arr_mask].max()) if arr_mask.any() else 0.0
peak_q_sec = float(res.queue_security.mean(0)[q_mask].max()) if q_mask.any() else 0.0
peak_h_wait = float(np.nanmax(sec_h_mean[h_mask])) if h_mask.any() and not np.all(np.isnan(sec_h_mean[h_mask])) else 0.0
with wf_right:
    st.markdown(
        f'<div style="display:flex;justify-content:flex-end;gap:8px;flex-wrap:wrap">'
        f'{theme.chip(f"Peak arrivals: {peak_arr15:,.0f} pax / 15m", "info")}'
        f'{theme.chip(f"Peak security queue: {peak_q_sec:,.0f} pax", "warning" if peak_q_sec > 150 else "neutral")}'
        f'{theme.chip(f"Max hourly security wait: {peak_h_wait:.1f} min", "danger" if peak_h_wait > cfg.wait_target_min else "success")}'
        f'</div>',
        unsafe_allow_html=True,
    )

left, right = st.columns([8, 4])
with left:
    with theme.card("ov_wait", "Average passenger wait time by hour (min)",
                    f"Hourly mean wait time with 95% confidence band · {win_choice}"):
        hours = hours_all[h_mask]
        fig = go.Figure()
        for arr, name, color in ((res.hourly_checkin, "Check-in", theme.PRIMARY), (res.hourly_security, "Security", theme.TEAL)):
            m_all, hw_all = _band(arr)
            m, hw = m_all[h_mask], hw_all[h_mask]
            fig.add_trace(go.Scatter(x=np.r_[hours, hours[::-1]], y=np.r_[m + hw, (m - hw)[::-1]], fill="toself",
                                     fillcolor={"Check-in": "rgba(30,58,138,.12)", "Security": "rgba(14,165,164,.14)"}[name],
                                     line=dict(width=0), hoverinfo="skip", showlegend=False))
            fig.add_trace(go.Scatter(x=hours, y=m, name=f"{name} (min)", mode="lines+markers", line=dict(color=color, width=2.5)))
        fig.add_hline(y=cfg.wait_target_min, line_dash="dash", line_color=theme.RED, annotation_text=f"{cfg.wait_target_min:g} min SLA", annotation_position="top left")
        fig.update_yaxes(title="Wait (min)", rangemode="tozero")
        _ticks(fig, w_m0, w_m1, step_h=1 if (w_h1 - w_h0) <= 8 else 2)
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
                    f"15-minute passenger arrival volume alongside scheduled departures · {win_choice}"):
        t = arr_t_min[arr_mask] / 60
        fig = make_subplots(specs=[[{"secondary_y": True}]])
        fig.add_trace(go.Scatter(x=t, y=res.arrivals15.mean(0)[arr_mask], name="Passenger arrivals", line=dict(color=theme.PRIMARY, width=2.5), fill="tozeroy",
                                 fillcolor="rgba(30,58,138,.08)"), secondary_y=False)
        fig.add_trace(go.Bar(x=t, y=res.flight_dep15.mean(0)[arr_mask], name="Flight departures", marker_color="rgba(245,158,11,.55)", width=0.2), secondary_y=True)
        fig.update_yaxes(title="Passengers / 15 min", secondary_y=False, rangemode="tozero")
        fig.update_yaxes(title="Flights / 15 min", secondary_y=True, rangemode="tozero", showgrid=False)
        _ticks(fig, w_m0, w_m1, step_h=1 if (w_h1 - w_h0) <= 8 else 2)
        common.show_plot(theme.style_fig(fig, 320))
with c2:
    with theme.card("ov_q", "Queue length over time", f"Average passengers waiting · {win_choice}"):
        tq = res.queue_t[q_mask] / 60
        fig = make_subplots(specs=[[{"secondary_y": True}]])
        fig.add_trace(go.Scatter(x=tq, y=res.queue_checkin.mean(0)[q_mask], name="Check-in queue", line=dict(color=theme.PRIMARY, width=2.2)), secondary_y=False)
        fig.add_trace(go.Scatter(x=tq, y=res.queue_security.mean(0)[q_mask], name="Security queue", line=dict(color=theme.TEAL, width=2.2)), secondary_y=False)
        if cfg.dynamic.enabled:
            fig.add_trace(go.Scatter(x=tq, y=res.open_lanes.mean(0)[q_mask], name="Open security lanes", line=dict(color=theme.AMBER, width=1.6, shape="hv", dash="dot")), secondary_y=True)
            fig.update_yaxes(title="Open lanes", secondary_y=True, showgrid=False, range=[cfg.security_lanes - 1, cfg.security_lanes + cfg.standby_lanes + 1])
        fig.update_yaxes(title="Passengers waiting", secondary_y=False, rangemode="tozero")
        _ticks(fig, w_m0, w_m1, step_h=1 if (w_h1 - w_h0) <= 8 else 2)
        common.show_plot(theme.style_fig(fig, 320))

# -- row 4: stage table ---------------------------------------------------------------------------------
with theme.card("ov_stage", "Outbound passenger stage performance", f"Stage-level performance across ~{k.pax.mean():,.0f} passengers per replication"):
    import pandas as pd
    table = pd.DataFrame([
        {"Terminal stage": "1. Check-in counters", "Servers": cfg.checkin_counters, "Avg wait (min)": ci_w.mean, "P95 wait (min)": k.checkin_wait_p95.mean(),
         "Avg queue (pax)": k.checkin_queue_avg.mean(), "Peak queue (pax)": k.peak_checkin_queue.mean(), "Utilization (%)": ci_u.mean},
        {"Terminal stage": "2. Security screening", "Servers": cfg.security_lanes, "Avg wait (min)": sec_w.mean, "P95 wait (min)": k.security_wait_p95.mean(),
         "Avg queue (pax)": k.security_queue_avg.mean(), "Peak queue (pax)": k.peak_security_queue.mean(), "Utilization (%)": sec_u.mean},
    ])
    common.show_df(table, column_config={c: st.column_config.NumberColumn(format="%.1f") for c in table.columns[2:]})
    st.caption(f"Estimated missed departures (reaching the gate under {cfg.boarding_close_min:g} min before departure): {k.missed.mean():,.0f} passengers/day on average.")
