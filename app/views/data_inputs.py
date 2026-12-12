"""Data & Inputs: flight schedule upload/validation, arrival curve fit, service-time fits, parameter provenance."""
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from scipy import stats as sst

import common
import theme
from airport_sim.config import load_raw_config
from airport_sim.distributions import fit_candidates, fit_scaled_beta, lognormal_mu_sigma
from airport_sim.schedule import expected_passengers, load_schedule, departure_minutes

common.top_bar("Data & Inputs")
cfg = common.base_config()
RAW = common.ROOT / "data" / "raw"
tab_sched, tab_arr, tab_svc = st.tabs(["Flight schedule", "Arrival curve", "Service times"])

# ---------------------------------------------------------------- flight schedule
with tab_sched:
    with theme.card("di_upload", "Flight schedule", f"Dataset in use: {common.schedule_name()}"):
        up = st.file_uploader("Upload flight schedule CSV", type="csv", key="schedule_upload",
                              help="Required columns: flight_id, departure_time (HH:MM), aircraft_seats, load_factor (0-1), route_type (Domestic/International)")
        if up is not None:
            df_up, problems = load_schedule(up, cfg.start_min, cfg.end_min)
            if problems:
                theme.callout("The file has problems: " + " | ".join(problems), "danger")
            else:
                theme.callout(f"{len(df_up)} flights loaded, 0 errors. Window {cfg.start_min // 60:02d}:00-{cfg.end_min // 60:02d}:00, expected passengers: {expected_passengers(df_up):,}", "success")
                if st.button("Use this schedule for all simulations", type="primary"):
                    st.session_state["schedule_override"] = df_up
                    st.session_state["schedule_name"] = up.name
                    st.session_state["live"] = {}
                    st.rerun()
        if "schedule_override" in st.session_state and st.button("Go back to the default schedule"):
            for k in ("schedule_override", "schedule_name", "live"):
                st.session_state.pop(k, None)
            st.rerun()
        sched = common.current_schedule()
        m = st.columns(4)
        m[0].metric("Flights", f"{len(sched)}")
        m[1].metric("Expected passengers", f"{expected_passengers(sched):,}")
        m[2].metric("Seats per aircraft", f"{int(sched.aircraft_seats.min())}-{int(sched.aircraft_seats.max())}")
        m[3].metric("International share", f"{(sched.route_type == 'International').mean():.0%}")
    c1, c2 = st.columns([7, 5])
    with c1:
        with theme.card("di_table", "Loaded outbound flight schedule", f"{len(sched)} outbound flights"):
            show = sched.rename(columns={"flight_id": "Flight ID", "departure_time": "Departure time", "aircraft_seats": "Aircraft seats",
                                         "load_factor": "Load factor", "route_type": "Domestic / International"})
            common.show_df(show, height=330, column_config={"Load factor": st.column_config.NumberColumn(format="percent")})
    with c2:
        with theme.card("di_hist", "Departures per hour", "Shape of the departure banks"):
            hrs = (departure_minutes(sched) // 60).astype(int)
            counts = pd.Series(hrs).value_counts().sort_index()
            fig = go.Figure(go.Bar(x=[f"{h:02d}:00" for h in counts.index], y=counts.values, marker_color=theme.PRIMARY))
            fig.update_yaxes(title="Flights")
            common.show_plot(theme.style_fig(fig, 330, legend=False))

# ---------------------------------------------------------------- arrival curve
with tab_arr:
    path = RAW / "arrival_lead_times.csv"
    if not path.exists():
        theme.callout("Arrival lead-time dataset is currently unavailable.", "warning")
    else:
        data = pd.read_csv(path)["lead_min"].to_numpy()
        fit = fit_scaled_beta(data, cfg.lead_low, cfg.lead_high)
        c1, c2 = st.columns([7, 5])
        with c1:
            with theme.card("di_lead", "Minutes-before-departure arrival histogram", f"Empirical lead time (n = {len(data):,}) vs fitted Beta({fit['a']:.2f}, {fit['b']:.2f})"):
                x = np.linspace(cfg.lead_low, cfg.lead_high, 200)
                pdf = sst.beta.pdf((x - cfg.lead_low) / (cfg.lead_high - cfg.lead_low), fit["a"], fit["b"]) / (cfg.lead_high - cfg.lead_low)
                fig = go.Figure(go.Histogram(x=data, histnorm="probability density", nbinsx=35, name="Observed", marker_color="rgba(30,58,138,.35)"))
                fig.add_trace(go.Scatter(x=x, y=pdf, name="Fitted density", line=dict(color=theme.AMBER, width=3)))
                fig.update_xaxes(title="Minutes before departure", autorange="reversed")
                fig.update_yaxes(title="Density")
                common.show_plot(theme.style_fig(fig, 330))
        with c2:
            with theme.card("di_lead_sum", "Arrival distribution summary", "Goodness-of-fit and lead-time parameters"):
                rows = [("Selected family", f"Beta({fit['a']:.2f}, {fit['b']:.2f}) on [{cfg.lead_low:g}, {cfg.lead_high:g}] min"),
                        ("Mean lead time", f"{fit['mean']:.1f} min"), ("Std deviation", f"{fit['std']:.1f} min"),
                        ("KS statistic", f"{fit['ks_stat']:.3f}"), ("KS p-value", f"{fit['ks_p']:.3f}"),
                        ("Active model parameter", f"Beta({cfg.lead_a}, {cfg.lead_b})")]
                common.show_df(pd.DataFrame(rows, columns=["Item", "Value"]))
                st.caption(f"International passengers arrive {cfg.intl_shift_min:g} min earlier than domestic passengers.")
                if abs(fit["a"] - cfg.lead_a) / cfg.lead_a > 0.1 or abs(fit["b"] - cfg.lead_b) / cfg.lead_b > 0.1:
                    theme.callout("Fitted parameters differ by more than 10% from the active baseline configuration.", "warning")

# ---------------------------------------------------------------- service times
with tab_svc:
    for idx, (name, title, mu, sigma) in enumerate((("checkin", "Activity 1: Check-in counter service time", cfg.checkin_mu, cfg.checkin_sigma),
                                                    ("security", "Activity 2: Security screening service time", cfg.security_mu, cfg.security_sigma))):
        path = RAW / f"service_times_{name}.csv"
        if not path.exists():
            theme.callout(f"{name.title()} service-time dataset is currently unavailable.", "warning")
            continue
        x = pd.read_csv(path)["minutes"].to_numpy()
        gof = fit_candidates(x)
        best = gof.iloc[0]
        mu_hat, sigma_hat = lognormal_mu_sigma(x)
        with theme.card(f"di_svc_{name}", title, f"n = {len(x):,} observations - best fit by KS statistic: {best['Distribution']} - data mean {x.mean():.2f} min"):
            a, b, c = st.columns([4, 4, 3])
            with a:
                st.markdown("**Histogram & fitted density (min)**")
                grid = np.linspace(max(x.min(), 1e-3), np.percentile(x, 99.5), 200)
                p = best["params"]
                dist = {"Exponential": sst.expon, "Erlang": sst.erlang, "Weibull": sst.weibull_min, "Lognormal": sst.lognorm, "Gamma": sst.gamma}[best["Distribution"]]
                fig = go.Figure(go.Histogram(x=x, histnorm="probability density", nbinsx=40, name="Observed", marker_color="rgba(30,58,138,.35)"))
                fig.add_trace(go.Scatter(x=grid, y=dist(*p).pdf(grid), name=best["Distribution"], line=dict(color=theme.AMBER, width=3)))
                fig.update_xaxes(title="Service time (min)")
                common.show_plot(theme.style_fig(fig, 300), key=f"hist_{name}")
            with b:
                st.markdown("**Goodness-of-fit comparison**")
                show = gof.drop(columns=["params"]).copy()
                common.show_df(show, column_config={"KS stat": st.column_config.NumberColumn(format="%.3f"), "p-value": st.column_config.NumberColumn(format="%.3f"),
                                                   "Chi-sq": st.column_config.NumberColumn(format="%.1f"), "Chi-sq p": st.column_config.NumberColumn(format="%.3f"),
                                                   "AIC": st.column_config.NumberColumn(format="%.0f")})
            with c:
                st.markdown("**Lognormal Q-Q plot**")
                ln = gof[gof["Distribution"] == "Lognormal"].iloc[0]["params"]
                (osm, osr) = sst.probplot(x, dist=sst.lognorm, sparams=ln, fit=False)
                fig = go.Figure(go.Scatter(x=osm, y=osr, mode="markers", marker=dict(size=4, color=theme.PRIMARY, opacity=.5), name="Quantiles"))
                lim = [float(min(osm.min(), osr.min())), float(max(osm.max(), osr.max()))]
                fig.add_trace(go.Scatter(x=lim, y=lim, mode="lines", line=dict(color=theme.RED, dash="dash"), name="y = x"))
                fig.update_xaxes(title="Theoretical quantiles (min)")
                fig.update_yaxes(title="Sample quantiles (min)")
                common.show_plot(theme.style_fig(fig, 300, legend=False), key=f"qq_{name}")
            drift = abs(mu_hat - mu) > 0.05 or abs(sigma_hat - sigma) > 0.05
            msg = f"Empirical fit suggests Lognormal(mu={mu_hat:.3f}, sigma={sigma_hat:.3f}); active model uses Lognormal(mu={mu}, sigma={sigma})."
            theme.callout(msg + (" Parameters differ from the active configuration." if drift else " Parameters align with the active configuration."), "warning" if drift else "success")
    st.caption("Evaluate distribution fit using both the Q-Q plot and goodness-of-fit statistics.")

# ---------------------------------------------------------------- data assets + provenance
with theme.card("di_assets", "Input datasets", "Schedule and empirical sample files used by the model"):
    asset_rows = []
    for name, role, col in (
        ("baseline_terminal_day.csv", "Outbound flight schedule", None),
        ("arrival_lead_times.csv", "Minutes-before-departure arrivals", "lead_min"),
        ("service_times_checkin.csv", "Check-in counter service times", "minutes"),
        ("service_times_security.csv", "Security screening service times", "minutes"),
    ):
        path = RAW / name
        if path.exists():
            df = pd.read_csv(path)
            asset_rows.append({"Dataset": role, "Rows": f"{len(df):,}", "Status": "Loaded"})
        else:
            asset_rows.append({"Dataset": role, "Rows": "—", "Status": "Missing"})
    common.show_df(pd.DataFrame(asset_rows))

with theme.card("di_prov", "Model parameters & provenance", "Active terminal assumptions and source classification"):
    rows = load_raw_config()["provenance"]
    html = "<table style='width:100%;border-collapse:collapse;font-size:13.5px'><tr style='text-align:left;color:#475569'><th>Parameter</th><th>Value / distribution</th><th>Notes</th><th>Source</th></tr>"
    for r in rows:
        src = "Baseline" if r["source"] == "Seeded demo" else r["source"]
        note = (
            r["notes"]
            .split(" — data/raw/")[0]
            .replace("data/raw/arrival_lead_times.csv", "empirical arrival lead-time sample")
            .replace("data/raw/service_times_checkin.csv", "empirical check-in service sample")
            .replace("data/raw/service_times_security.csv", "empirical security service sample")
            .replace("Harbor T1 demo capacity plan — busy but stable baseline", "Harbor T1 baseline capacity plan")
        )
        html += (f"<tr style='border-top:1px solid #E2E8F0'><td style='padding:8px 4px'><b>{theme.esc(r['parameter'])}</b></td><td>{theme.esc(r['value'])}</td>"
                 f"<td style='color:#475569'>{theme.esc(note)}</td><td>{theme.badge(src, '')}</td></tr>")
    st.markdown(html + "</table>", unsafe_allow_html=True)
