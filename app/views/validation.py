"""Validation: simulated KPIs against reference benchmark targets."""
import io

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import common
import theme
from airport_sim import validation as V

key = common.top_bar("Validation")
res = common.require_result(key)
common.stale_notice(res)
cfg = res.cfg

ref_path = V.REFERENCE_FILE
with st.expander("Benchmark targets", expanded=V.load_reference() is None):
    st.write("Compare simulated KPIs against the baseline reference targets, or upload a custom benchmark CSV "
             "(columns: `kpi`, `real_value`, `source`).")
    up = st.file_uploader("Upload reference KPI CSV", type="csv", key="ref_upload")
reference = V.load_reference(io.BytesIO(up.getvalue())) if up is not None else V.load_reference()
tol = st.slider("Tolerance (relative error, %)", 1, 30, 10, key="val_tol",
                help="Set the acceptance band before reviewing Pass/Fail status.")
table = V.compare(res.kpis, reference, tol)

if reference is not None:
    passed = int((table["Status"] == "Pass").sum())
    total = int(table["Status"].isin(["Pass", "Fail"]).sum())
    mean_rel = float(table["Rel. error %"].mean())
    worst = float(table["Rel. error %"].max())
    sc_cols = st.columns(4)
    sc_tiles = [
        ("KPIs within tolerance", f"{passed}/{total}", "", f"Scenario: {res.label}", f"{res.n_reps} replications", "Validated" if passed == total else "Review", "success" if passed == total else "warning"),
        ("Mean relative error", f"{mean_rel:.2f}", "%", "", f"Across {total} benchmark KPIs", "Tight fit" if mean_rel <= 2 else "Acceptable" if mean_rel <= tol else "High error", "success" if mean_rel <= 2 else "info" if mean_rel <= tol else "danger"),
        ("Max relative error", f"{worst:.2f}", "%", "", f"Target limit <= {tol}%", "Pass" if worst <= tol else "Exceeds limit", "success" if worst <= tol else "danger"),
        ("Acceptance band", f"±{tol}", "%", "", "Configured relative tolerance", "Active threshold", "info"),
    ]
    for col, tile in zip(sc_cols, sc_tiles):
        col.markdown(theme.kpi_card(*tile), unsafe_allow_html=True)
    st.write("")

with theme.card("va_summary"):
    if reference is None:
        theme.callout("No reference targets loaded. Upload a benchmark CSV above to evaluate pass/fail status.", "warning")
    else:
        passed = int((table["Status"] == "Pass").sum())
        total = int(table["Status"].isin(["Pass", "Fail"]).sum())
        worst = table["Rel. error %"].max()
        theme.callout(f"{passed} of {total} KPIs within the +/-{tol}% tolerance. Max relative error: {worst:.1f}%. "
                      f"Compared against {len(reference)} reference value(s) with {res.n_reps} replications of scenario '{res.label}'.",
                      "success" if passed == total else "warning")
    st.markdown('<div class="card-title">Reference targets vs. simulation</div>'
                '<div class="card-sub">Statistical comparison across independent replications (95% CI of the simulated mean)</div>', unsafe_allow_html=True)
    view = table.copy()
    view["95% CI"] = [f"{a:.1f}-{b:.1f}" for a, b in zip(view["CI low"], view["CI high"])]
    view = view[["KPI", "unit", "Real value", "Simulated mean", "95% CI", "Abs. error", "Rel. error %", "p-value", "Status"]]

    colors = theme.palette()
    def color(v):
        return {
            "Pass": f"background-color:{colors['success_bg']};color:{colors['success_text']}",
            "Fail": f"background-color:{colors['danger_bg']};color:{colors['danger_text']}",
            "Pending": f"background-color:{colors['neutral_bg']};color:{colors['neutral_text']}",
        }.get(v, "")

    styled = view.style.map(color, subset=["Status"]).format({"Real value": "{:.1f}", "Simulated mean": "{:.1f}", "Abs. error": "{:+.1f}",
                                                               "Rel. error %": "{:.1f}", "p-value": "{:.3f}"}, na_rep="-")
    st.dataframe(styled, width="stretch", hide_index=True)
    st.caption("Relative error against the tolerance band is the primary validation criterion; "
               "p-values reflect a one-sample t-test against each reference target.")

c1, c2 = st.columns([7, 5])
hourly_ref_path = common.ROOT / "data" / "reference_hourly.csv"
with c1:
    with theme.card("va_hour", "Real vs simulated waiting time by hour", "Security wait (min) with shaded 95% confidence band"):
        arr = res.hourly_security
        with np.errstate(invalid="ignore"):
            m = np.nanmean(arr, 0)
            hw = 2.045 * np.nanstd(arr, 0, ddof=1) / np.sqrt(arr.shape[0]) if arr.shape[0] > 1 else np.zeros_like(m)
        hours = np.arange(cfg.start_min // 60, cfg.start_min // 60 + len(m))
        fig = go.Figure()
        fig.add_trace(go.Scatter(x=np.r_[hours, hours[::-1]], y=np.r_[m + hw, (m - hw)[::-1]], fill="toself", fillcolor="rgba(14,165,164,.15)", line=dict(width=0), hoverinfo="skip", showlegend=False))
        fig.add_trace(go.Scatter(x=hours, y=m, name="Simulated +/- 95% CI", line=dict(color=theme.TEAL, width=2.5)))
        real_hourly = pd.read_csv(hourly_ref_path) if hourly_ref_path.exists() else None
        if real_hourly is not None and {"hour", "security_wait"}.issubset(real_hourly.columns):
            fig.add_trace(go.Scatter(x=real_hourly["hour"], y=real_hourly["security_wait"], name="Real (reference)", line=dict(color=theme.PRIMARY, dash="dash", width=2.5)))
        fig.update_yaxes(title="Wait (min)", rangemode="tozero")
        fig.update_xaxes(title="Hour of day")
        common.show_plot(theme.style_fig(fig, 320))
        if real_hourly is None:
            st.caption("Showing simulated hourly wait profile with 95% confidence band.")
with c2:
    with theme.card("va_scatter", "Reference vs simulated", "Hourly parity against the diagonal y = x"):
        if real_hourly is not None and {"hour", "security_wait"}.issubset(real_hourly.columns):
            merged = pd.DataFrame({"hour": hours, "sim": m}).merge(real_hourly, on="hour")
            lim = [0, float(max(merged["sim"].max(), merged["security_wait"].max())) * 1.1]
            fig = go.Figure(go.Scatter(x=merged["security_wait"], y=merged["sim"], mode="markers", marker=dict(size=9, color=theme.PRIMARY), name="Hours"))
            fig.add_trace(go.Scatter(x=lim, y=lim, mode="lines", line=dict(color=theme.RED, dash="dash"), name="y = x"))
            fig.update_xaxes(title="Reference value (min)")
            fig.update_yaxes(title="Simulated (min)")
            common.show_plot(theme.style_fig(fig, 320, legend=False))
        else:
            theme.callout("Hourly benchmark curve not provided; day-level validation KPIs are summarized above.", "info")

with st.expander("Calibration change log", expanded=False):
    log = V.load_calibration_log()
    if log.empty:
        st.write("No calibration revisions recorded yet.")
    else:
        common.show_df(log)
