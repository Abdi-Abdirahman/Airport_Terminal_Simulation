<p align="center">
  <img src="app/assets/logo-readme.svg" alt="AirportSim" width="280"/>
</p>

<h1 align="center">AirportSim</h1>

<p align="center">
  <strong>Outbound airport terminal simulation & operations analytics</strong><br/>
  Discrete-event model (SimPy) · Activity Cycle Diagram · Streamlit dashboard
</p>

<p align="center">
  <img alt="Python" src="https://img.shields.io/badge/Python-3.10%2B-1E3A8A?logo=python&logoColor=white"/>
  <img alt="SimPy" src="https://img.shields.io/badge/Engine-SimPy-0EA5A4"/>
  <img alt="Streamlit" src="https://img.shields.io/badge/UI-Streamlit-FF4B4B?logo=streamlit&logoColor=white"/>
  <img alt="Status" src="https://img.shields.io/badge/Demo-Harbor%20T1-0EA5A4"/>
</p>

---

## Overview

**AirportSim** simulates a full outbound terminal day — passenger arrivals, check-in, security screening, and walks to the gate — then helps operations teams compare staffing and queue policies with statistical rigor.

The bundled demo profile is **Harbor International — Terminal 1**, driven by a seeded dataset under [`data/raw/`](data/raw/). Replace those CSVs to recalibrate to your own schedule and service-time samples.

```text
Flight schedule + config
        ↓
Passenger generation (common random numbers)
        ↓
SimPy day model  →  N replications
        ↓
Scenarios · staffing grid · Pareto recommendation
        ↓
Streamlit dashboard + tables/figures
```

## Features

- **Discrete-event engine** — check-in and security as server pools with shared or multiple queues
- **Dynamic standby lanes** — open/close security capacity from queue thresholds (with mobilization lag)
- **Scenario experiments** — extra counters, shared queue, stress demand (+25%), dynamic lanes
- **Staffing recommendation** — cost vs wait trade-off with a Pareto frontier
- **Input modeling** — distribution fitting (KS / chi-square / AIC) for lead times and service times
- **Validation** — compare simulated KPIs to reference / demo-baseline targets
- **Ops dashboard** — eight Streamlit pages for overview, data, what-ifs, comparison, and recommendations
- **Reproducible pipeline** — fixed seeds, cache fingerprints, one-command batch run

## Screenshots

<p align="center">
  <img src="results/figures/03_wait_by_hour.png" alt="Wait by hour" width="48%"/>
  <img src="results/figures/02_queues.png" alt="Queue lengths" width="48%"/>
</p>
<p align="center">
  <img src="results/figures/04_scenarios.png" alt="Scenario comparison" width="48%"/>
  <img src="results/figures/06_tradeoff.png" alt="Cost–wait trade-off" width="48%"/>
</p>

## Quick start

**Requirements:** Python **3.10+**

```bash
git clone https://github.com/Abdi-Abdirahman/Airport_Terminal_Simulation.git
cd Airport_Terminal_Simulation

python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate

pip install -r requirements.txt
python run_all.py --quick          # ~3 min — builds cache, tables, figures
streamlit run app/streamlit_app.py
```

Open **http://localhost:8501** in your browser.

| Command                                        | Purpose                     |
| ---------------------------------------------- | --------------------------- |
| `python run_all.py --quick`                  | Fast draft (5 replications) |
| `python run_all.py`                          | Full run (30 replications)  |
| `python run_all.py --workers 4`              | Parallel full run           |
| `streamlit run app/streamlit_app.py`         | Launch dashboard            |
| `pytest`                                     | Verification & unit tests   |
| `make setup` / `make quick` / `make app` | Makefile shortcuts          |

## Dashboard pages

| Page                          | What you get                                            |
| ----------------------------- | ------------------------------------------------------- |
| **Overview**            | KPIs, wait-by-hour, utilization, arrivals, queues       |
| **Data & Inputs**       | Schedule, seeded samples, distribution fits, provenance |
| **Model Diagram**       | Activity Cycle Diagram with activity inspector          |
| **Run Simulation**      | Interactive what-if staffing / layout runs              |
| **Validation**          | Reference targets vs simulated means                    |
| **Scenario Comparison** | Paired tests, CIs, heatmaps, CSV export                 |
| **Recommendation**      | Pareto staffing policy + exportable summary             |
| **Help / About**        | Product playbook and glossary                           |

## Project structure

```text
Airport_Terminal_Simulation/
├── app/                     # Streamlit UI (8 pages)
├── config/
│   ├── baseline.yaml        # Terminal profile, resources, distributions, SLA
│   └── scenarios.yaml       # Scenario deltas + staffing grid
├── data/
│   ├── raw/                 # Seeded demo schedule & service/lead samples
│   ├── reference_kpis.csv   # Validation targets
│   └── DATA_NOTES.md        # Dataset roles & how to replace
├── src/airport_sim/         # Simulation package
│   ├── model.py             # SimPy Stage + simulate()
│   ├── demand.py            # Flights → passengers
│   ├── runner.py            # Replications & cache
│   ├── experiments.py       # Scenarios & staffing search
│   ├── recommend.py         # Feasible / Pareto selection
│   ├── stats.py             # CIs, paired t-tests
│   └── validation.py        # Benchmark comparison
├── results/                 # Generated tables, figures, cache
├── tests/                   # Verification + unit tests
├── run_all.py               # End-to-end batch pipeline
└── requirements.txt
```

## Modelling notes

- **Horizon:** one operating day, 04:00–24:00 (empty start — no warm-up deletion)
- **Passenger flow:** arrive → (optional check-in) → security → gate
- **Common random numbers:** replication *i* uses seed `base + i` in every scenario
- **Queue layouts:** `multiple` (join shortest) or `shared` (one FIFO for all servers)
- **Cost proxy:** counter-hours + lane-hours (equal weight)
- **SLA defaults:** 10 min per stage, 12 min total wait

Details: [`config/baseline.yaml`](config/baseline.yaml) · dataset notes: [`data/DATA_NOTES.md`](data/DATA_NOTES.md)

## Tech stack

- **Python 3.10+** — NumPy, Pandas, SciPy, Statsmodels
- **SimPy** — discrete-event engine
- **Streamlit + Plotly** — interactive dashboard
- **PyYAML / Matplotlib** — config and static report figures

## Data & license notes

Bundled inputs under `data/raw/` are a **seeded demo dataset** (Harbor T1). See [`data/DATA_NOTES.md`](data/DATA_NOTES.md) and [`data/LICENSES.md`](data/LICENSES.md). Replace those files to recalibrate to your terminal.
```
**No**   **NAME                            ID**
1    MUAZ AMIN                         1406874
2    ABDIRAZAK ABDILADIF               1401081
3    LENCHO AHMED                      1406440
4    ABDI ABDIRAHAMAN                  1401040
5    CHERENET DEGEFE                   1406652
6    Ayub Abdi                         1401442
7    Ali Ahmed                         1401301

```
