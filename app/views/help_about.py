"""Help / About: dashboard guide, view overview, modeling scope, and glossary."""
import pandas as pd
import streamlit as st

import common
import theme
import airport_sim

common.top_bar("Help / About")
profile = common.terminal_profile()

with theme.card("ha_run", "How to use AirportSim", f"v{airport_sim.__version__} · {profile['name']}"):
    st.markdown("""
1. **Review baseline performance:** Open *Overview* to examine waiting times, utilization, passenger arrival waves, and queue trends across the operating day.
2. **Inspect inputs & model structure:** Use *Data & Inputs* to review the flight schedule and fitted distributions, and *Model Diagram* to inspect stage transition logic.
3. **Test what-if policies:** Open *Run Simulation* to adjust check-in counters, security lanes, queue discipline, dynamic standby lanes, or passenger demand.
4. **Compare & optimize:** Review paired statistical comparisons on *Scenario Comparison*, validation benchmarks on *Validation*, and the Pareto-optimal staffing policy on *Recommendation*.
""")

with theme.card("ha_map", "Dashboard views", "Analytical purpose of each page"):
    st.dataframe(pd.DataFrame([
        ["Overview", "Day-level KPIs with 95% CI, arrival banks, queue trajectories, and utilization"],
        ["Data & Inputs", "Outbound flight schedule, empirical samples, distribution fits, and provenance"],
        ["Model Diagram", "Activity Cycle Diagram (ACD) with interactive stage inspector and export"],
        ["Run Simulation", "Interactive staffing, queue layout, demand, and replication controls"],
        ["Validation", "Reference KPI benchmarks vs. simulated means and relative error tolerance"],
        ["Scenario Comparison", "Paired t-tests, confidence intervals, box plots, staffing heatmap, and CSV export"],
        ["Recommendation", "Feasible staffing space, Pareto trade-off frontier, and exportable summary"],
    ], columns=["Page", "Analytical Focus"]), width="stretch", hide_index=True)

with theme.card("ha_data", "Simulation scope", "Terminal profile and modeled boundaries"):
    st.markdown(f"""
- **Terminal profile:** {profile['name']} ({profile['scope']}).
- **Operating window:** {profile['window']} (empty initial state; simulation completes once all passengers reach the gate).
- **Passenger flow:** Arrival -> Optional Check-in -> Security Screening -> Gate.
- **System boundary:** Covers check-in and security screening stages; boarding-gate operations are outside the modeled scope.
""")

with theme.card("ha_gloss", "Glossary"):
    st.markdown("""
- **ACD (Activity Cycle Diagram):** Graphical representation separating passive queues from timed activities.
- **Replication:** One independent simulated operating day generated with a distinct random seed.
- **95% CI:** Confidence interval estimating the true mean performance metric across replications.
- **Paired t-test:** Compares two policies across identical synthetic passenger arrivals (common random numbers).
- **Utilization:** Percentage of active server time spent serving passengers.
- **Resource-hours:** Sum of daily counter-hours and lane-hours used as a staffing cost proxy.
- **Pareto frontier:** Feasible configurations where no alternative achieves both lower cost and lower waiting time.
- **Departure bank:** Clustered wave of outbound flights driving peak terminal demand.
""")
