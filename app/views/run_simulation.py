"""Run Simulation: what-if parameters, presets, capacity preview, and live execution status."""
import math
import time
from dataclasses import replace

import streamlit as st

import common
import theme
from airport_sim.config import min_to_hhmm
from airport_sim.runner import run_replications
from airport_sim.schedule import expected_passengers

key = common.top_bar("Run Simulation")
cfg = common.base_config()

FORM_DEFAULTS = {
    "f_counters": cfg.checkin_counters, "f_lanes": cfg.security_lanes, "f_layout": cfg.queue_layout,
    "f_dyn": cfg.dynamic.enabled, "f_open": cfg.dynamic.open_above, "f_close": cfg.dynamic.close_below,
    "f_standby": cfg.standby_lanes, "f_demand": 100, "f_reps": cfg.replications, "f_seed": cfg.seed, "f_quick": False,
}
for k_, v in FORM_DEFAULTS.items():  # (re)store values so they survive page changes
    st.session_state[k_] = st.session_state.get(k_, v)


def reset_form() -> None:
    for k_, v in FORM_DEFAULTS.items():
        st.session_state[k_] = v


def apply_preset(**overrides) -> None:
    reset_form()
    for k_, v in overrides.items():
        st.session_state[k_] = v


PRESETS = [
    ("Baseline", {}),
    ("Dynamic Surge", {"f_dyn": True}),
    ("Shared Queue", {"f_layout": "shared"}),
    ("High Capacity", {"f_counters": 120, "f_lanes": 30}),
    ("Stress +25%", {"f_demand": 125}),
]

with theme.card("rs_presets", "Quick operational presets", "Apply a standard policy template before fine-tuning parameters below"):
    pcols = st.columns(len(PRESETS))
    for col, (pname, ov) in zip(pcols, PRESETS):
        col.button(pname, on_click=apply_preset, kwargs=ov, width="stretch", key=f"preset_{pname}")
st.write("")


left, right = st.columns([6, 5])
with left:
    with theme.card("rs_form", "What-if scenario parameters", "Adjust staffing, queue discipline, demand level, and replications"):
        c1, c2 = st.columns(2)
        counters = c1.slider("Check-in counters", 20, 220, key="f_counters")
        lanes = c2.slider("Security screening lanes", 6, 60, key="f_lanes")
        layout = st.radio("Queue layout", ["multiple", "shared"], key="f_layout", horizontal=True,
                          format_func=lambda v: "Multiple queues (one per server)" if v == "multiple" else "Single shared queue")
        dyn = st.toggle("Dynamic standby lanes — open extra security lanes during queue surges", key="f_dyn")
        d1, d2, d3 = st.columns(3)
        open_above = d1.number_input("Open when queue exceeds (N)", 1, 2000, key="f_open", disabled=not dyn)
        close_below = d2.number_input("Close when below (M)", 0, 1000, key="f_close", disabled=not dyn)
        standby = d3.number_input("Standby lanes available", 1, 20, key="f_standby", disabled=not dyn)
        demand = st.select_slider("Passenger demand multiplier", options=list(range(80, 135, 5)), key="f_demand", format_func=lambda v: f"{v}%")
        r1, r2 = st.columns(2)
        quick = st.toggle("Quick mode — run 5 replications", key="f_quick")
        st.session_state["quick_mode"] = quick
        reps = r1.number_input("Replications", 1, 100, key="f_reps", disabled=quick)
        seed = r2.number_input("Random seed", 0, 10_000_000, key="f_seed")
        b1, b2 = st.columns([1, 2])
        b1.button("Reset to baseline", on_click=reset_form, icon=":material/restart_alt:")
        go_run = b2.button("Run simulation", type="primary", icon=":material/play_arrow:", width="stretch", key="run_form")

with right:
    ci_mean_svc = math.exp(cfg.checkin_mu + 0.5 * cfg.checkin_sigma ** 2)
    sec_mean_svc = math.exp(cfg.security_mu + 0.5 * cfg.security_sigma ** 2)
    pax_est = expected_passengers(common.current_schedule(), demand / 100)
    ci_cap_hr = int(round(counters * 60.0 / ci_mean_svc))
    sec_cap_hr = int(round(lanes * 60.0 / sec_mean_svc))
    sec_max_hr = int(round((lanes + (standby if dyn else 0)) * 60.0 / sec_mean_svc))
    base_res_hrs = int(round((counters + lanes) * cfg.window_hours))
    with theme.card("rs_preview", "Live capacity preview", "Estimated throughput and daily staffing footprint for current controls"):
        pc = st.columns(4)
        pc[0].metric("Expected pax", f"{pax_est:,}")
        pc[1].metric("Check-in cap.", f"{ci_cap_hr:,}/hr")
        pc[2].metric("Security cap.", f"{sec_cap_hr:,}/hr" if not dyn else f"{sec_cap_hr:,}–{sec_max_hr:,}/hr")
        pc[3].metric("Base resource-hrs", f"{base_res_hrs:,} h")
    st.write("")
    with theme.card("rs_status", "Run status", "Execution progress and live metrics"):
        ph_status = st.empty()
        ph_bar = st.empty()
        ph_metrics = st.empty()
        ph_means = st.empty()
        st.markdown("**Activity log**")
        ph_log = st.empty()

n_reps = cfg.quick_replications if quick else int(reps)


def render(i: int, n: int, state: str, elapsed: float, kp: list, log: list[str]) -> None:
    ph_status.markdown(theme.chip(state, "info" if state == "Running" else "success" if state == "Finished" else "neutral"), unsafe_allow_html=True)
    ph_bar.progress(i / n if n else 0.0, text=f"Replication {i} of {n}")
    remain = (elapsed / i) * (n - i) if i else 0.0
    m = ph_metrics.columns(3)
    m[0].metric("Elapsed", f"{int(elapsed // 60):02d}:{elapsed % 60:04.1f}")
    m[1].metric("Est. remaining", f"{int(remain // 60):02d}:{remain % 60:04.1f}")
    m[2].metric("Replications", f"{i}/{n}")
    mm = ph_means.columns(2)
    ci = sum(x["checkin_wait_mean"] for x in kp) / len(kp) if kp else float("nan")
    se = sum(x["security_wait_mean"] for x in kp) / len(kp) if kp else float("nan")
    mm[0].metric("Check-in wait (running mean)", "-" if not kp else f"{ci:.1f} min")
    mm[1].metric("Security wait (running mean)", "-" if not kp else f"{se:.1f} min")
    ph_log.code("\n".join(log[-9:]) if log else "Ready. Configure parameters and click 'Run simulation'.", language="text")


if go_run:
    run_cfg = replace(cfg, checkin_counters=int(counters), security_lanes=int(lanes), queue_layout=layout, demand_multiplier=demand / 100,
                      seed=int(seed), standby_lanes=int(standby),
                      dynamic=replace(cfg.dynamic, enabled=bool(dyn), open_above=int(open_above), close_below=int(close_below)))
    st.session_state["custom_cfg"] = run_cfg
    t0 = time.perf_counter()
    kp: list = []
    log = [f"seed: {int(seed)}",
           f"[00:00.0] Loaded {len(common.current_schedule())} flights - window {min_to_hhmm(cfg.start_min)}-{min_to_hhmm(cfg.end_min)}",
           f"[00:00.0] Config: {run_cfg.describe()}, demand {demand}%"]
    render(0, n_reps, "Running", 0.0, kp, log)

    def on_rep(i, n, r):
        kp.append(r.kpis)
        el = time.perf_counter() - t0
        line = f"[{int(el // 60):02d}:{el % 60:04.1f}] Rep {i:02d}/{n} complete - Check-in {r.kpis['checkin_wait_mean']:.1f}m | Security {r.kpis['security_wait_mean']:.1f}m"
        if r.lane_open_events:
            line += f" | Dynamic lane first opened at {min_to_hhmm(r.lane_open_events[0])}"
        log.append(line)
        log.append(f"           Peak security queue: {r.kpis['peak_security_queue']:.0f} pax")
        render(i, n, "Running", el, kp, log)

    res = run_replications(run_cfg, common.current_schedule(), n_reps, key="custom", label="Custom run", base_seed=int(seed), on_rep=on_rep)
    common.store_live(res)
    st.session_state["pending_select"] = "custom"
    render(n_reps, n_reps, "Finished", time.perf_counter() - t0, kp, log + [f"Done. {n_reps} replications in {res.elapsed_s:.1f}s"])
    theme.callout("Simulation complete. Results are now available as 'Custom run' across all dashboard views.", "success")
    try:
        lc1, lc2 = st.columns(2)
        lc1.page_link("views/overview.py", label="Open Overview", icon=":material/dashboard:")
        lc2.page_link("views/scenario_comparison.py", label="Compare vs. Baseline", icon=":material/compare_arrows:")
    except Exception:  # page not registered (view run on its own)
        st.caption("Open Overview or Scenario Comparison from the sidebar to review results.")
else:
    render(0, n_reps, "Idle", 0.0, [], [])
