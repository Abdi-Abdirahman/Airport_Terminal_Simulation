# Harbor T1 demo dataset

AirportSim ships a **seeded demo dataset** for **Harbor International — Terminal 1 (outbound)**. Files under `data/raw/` drive the simulation; replace them with your own CSVs (same column names) to recalibrate.

| File | Role | Schema | How it was built |
|---|---|---|---|
| `raw/baseline_terminal_day.csv` | Outbound flight schedule | `flight_id`, `departure_time` (HH:MM), `aircraft_seats`, `load_factor` (0–1), `route_type` (`Domestic` / `International`) | Seeded generator (`scripts/make_synthetic_data.py`), 320 flights, three departure banks |
| `raw/arrival_lead_times.csv` | Minutes before departure passengers arrive | `lead_min` | Seeded Beta sample matching `config/baseline.yaml` lead-time params |
| `raw/service_times_checkin.csv` | Check-in counter service times | `minutes` | Seeded lognormal sample matching config check-in params |
| `raw/service_times_security.csv` | Security screening service times | `minutes` | Seeded lognormal sample matching config security params |
| `reference_kpis.csv` | Day-level validation targets | `kpi`, `real_value`, `source` | Demo baseline targets from the Harbor T1 baseline run (`demo_baseline`) |

## Recalibrating

1. Replace each `data/raw` file, keeping column names.
2. Update distributions / resources in `config/baseline.yaml` and the provenance table.
3. Record sources in `LICENSES.md`.
4. Re-run `python run_all.py --quick` (or full) and refresh the dashboard.
