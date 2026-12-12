# Reference KPI targets for validation

`reference_kpis.csv` holds day-level targets compared on the Validation page.

Bundled values use `source=demo_baseline` — Harbor T1 baseline model targets so the page works out of the box. Replace `real_value` / `source` with site measurements or published figures when you have thems.

Keys you can use: `checkin_wait_mean`, `security_wait_mean`, `total_wait_mean`, `max_system_time`, `p95_system_time`,
`checkin_util`, `security_util` (percent), `checkin_queue_avg`, `security_queue_avg`, `missed`.

Optional hourly overlay: `data/reference_hourly.csv` with columns `hour`, `security_wait`.
