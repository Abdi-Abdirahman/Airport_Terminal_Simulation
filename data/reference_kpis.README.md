# Reference (real) KPI values for validation

Fill `real_value` in `reference_kpis.csv` with the numbers reported by your reference paper
(Norfolk, Brisbane, Henri Coanda, ...) or measured on site, and write the paper in `source`.
Keys you can use: checkin_wait_mean, security_wait_mean, total_wait_mean, max_system_time, p95_system_time,
checkin_util, security_util (percent), checkin_queue_avg, security_queue_avg, missed.

Until at least one value is filled in, the Validation page shows the simulated side only and marks every KPI "Pending".
Do NOT put invented numbers here: the validation result is only meaningful with real values.
Remember to adapt the model's size (counters, lanes, flights) to the reference airport first.
