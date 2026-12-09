"""Help / About: how to run, page guide, requirement traceability, glossary."""
import pandas as pd
import streamlit as st

import common
import theme
import airport_sim

common.top_bar("Help / About")

with theme.card("ha_run", "How to use this dashboard", f"AirportSim v{airport_sim.__version__} - Group 4 - Modeling and Simulation of Discrete-Event Systems"):
    st.markdown(f"""
1. **Generate all results once:** `python run_all.py --quick` (about 3 min) for a draft or `python run_all.py` for the final 30 replications.
2. **Explore:** Overview, Scenario Comparison and Recommendation read those saved results.
3. **Try your own what-if:** open *Run Simulation*, change the sliders and run. The result appears as the scenario "Custom run" on all pages.
4. **Change the inputs:** edit `config/baseline.yaml` and the files in `data/raw/` (or upload a flight schedule on *Data & Inputs*), then re-run.
""")
with theme.card("ha_map", "Pages and the requirements they satisfy"):
    st.dataframe(pd.DataFrame([
        ["Overview", "FR-4, FR-23, FR-39, FR-43, FR-45", "KPIs with 95% CI, arrivals, queues, utilization"],
        ["Data & Inputs", "FR-1, FR-2, FR-5..FR-7, DR-8", "Schedule upload/validation, distribution fitting, parameter provenance"],
        ["Model Diagram", "FR-11..FR-14", "Activity Cycle Diagram with activity inspector, DOT/PNG export"],
        ["Run Simulation", "FR-17..FR-20, FR-24, FR-25, FR-34, FR-45, FR-48", "What-if parameters, seeds, replications, quick demo mode"],
        ["Validation", "FR-29..FR-32, FR-46", "Real vs simulated KPIs, tolerance, change log"],
        ["Scenario Comparison", "FR-35..FR-37, FR-39..FR-42, FR-46", "Paired t-tests, CIs, box plots, heatmap, CSV download"],
        ["Recommendation", "FR-41, FR-42", "Pareto trade-off and generated justification"],
    ], columns=["Page", "Requirements", "What it shows"]), width="stretch", hide_index=True)
with theme.card("ha_gloss", "Glossary"):
    st.markdown("""
- **ACD** - Activity Cycle Diagram: queues (passive states) and activities (timed events).
- **Replication** - one independent run of the operating day with its own random seed.
- **95% CI** - interval that contains the true mean in 95 out of 100 repeated experiments.
- **Paired t-test** - compares two scenarios on the *same* random numbers (common random numbers).
- **Utilization** - fraction of open server time that servers are busy.
- **Resource-hours** - counter-hours + lane-hours, the cost proxy.
- **Pareto frontier** - configurations that no other configuration beats on both cost and waiting time.
""")
