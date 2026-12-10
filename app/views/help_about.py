"""Help / About: product playbook, page guide, glossary."""
import pandas as pd
import streamlit as st

import common
import theme
import airport_sim

common.top_bar("Help / About")
profile = common.terminal_profile()

with theme.card("ha_run", "How to use AirportSim", f"v{airport_sim.__version__} · {profile['name']}"):
    st.markdown(f"""
1. **Build the result cache once:** `python run_all.py --quick` (~3 min, 5 replications) or `python run_all.py` (30 replications for tighter confidence intervals).
2. **Explore the day:** Overview, Scenario Comparison, and Recommendation read those saved results.
3. **Run a what-if:** open *Run Simulation*, adjust staffing or layout, and run. Results appear as **Custom run** across pages.
4. **Recalibrate inputs:** replace files under `data/raw/` (or upload a flight schedule on *Data & Inputs*), update `config/baseline.yaml`, then re-run the pipeline.
""")

with theme.card("ha_map", "Pages at a glance", "What each screen is for"):
    st.dataframe(pd.DataFrame([
        ["Overview", "Day KPIs with 95% CI, arrival banks, queues, utilization"],
        ["Data & Inputs", "Schedule, seeded service/lead samples, distribution fits, provenance"],
        ["Model Diagram", "Activity Cycle Diagram with activity inspector and export"],
        ["Run Simulation", "What-if parameters, seeds, replications, quick mode"],
        ["Validation", "Demo baseline targets vs simulated KPIs, calibration log"],
        ["Scenario Comparison", "Paired comparisons, CIs, box plots, heatmap, CSV export"],
        ["Recommendation", "Staffing search, Pareto trade-off, exportable summary"],
    ], columns=["Page", "What it shows"]), width="stretch", hide_index=True)

with theme.card("ha_data", "Demo dataset", "Honest scope of the bundled inputs"):
    st.markdown(f"""
- Active profile: **{profile['name']}** ({profile['scope']}).
- Operating window: **{profile['window']}**.
- Bundled CSVs under `data/raw/` are a **seeded demo dataset** for a mid-size outbound terminal — not proprietary airport measurements.
- Swap those files (same column names) to recalibrate to your own schedule and service-time samples.
""")

with theme.card("ha_gloss", "Glossary"):
    st.markdown("""
- **ACD** — Activity Cycle Diagram: queues (passive states) and activities (timed events).
- **Replication** — one independent run of the operating day with its own random seed.
- **95% CI** — interval that contains the true mean in 95 out of 100 repeated experiments.
- **Paired t-test** — compares two scenarios on the *same* random numbers (common random numbers).
- **Utilization** — fraction of open server time that servers are busy.
- **Resource-hours** — counter-hours + lane-hours, the cost proxy.
- **Pareto frontier** — configurations that no other configuration beats on both cost and waiting time.
- **Morning departure bank** — early-day peak when many flights leave close together and queues build.
""")
