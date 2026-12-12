"""Export helpers for simulation results."""
from __future__ import annotations

import pandas as pd

from .kpis import KPI_META
from .stats import mean_ci


EXPORT_COLUMNS = [
    "Scenario",
    "Scenario key",
    "Metric",
    "Unit",
    "Mean",
    "95% CI lower",
    "95% CI upper",
    "Replications",
]


def results_summary(kpis: pd.DataFrame, scenario: str, scenario_key: str) -> pd.DataFrame:
    """Build a tidy summary of the available per-replication KPI results."""
    rows = []
    for key, (label, unit) in KPI_META.items():
        if key not in kpis:
            continue
        ci = mean_ci(pd.to_numeric(kpis[key], errors="coerce"))
        if ci.n == 0:
            continue
        rows.append({
            "Scenario": scenario,
            "Scenario key": scenario_key,
            "Metric": label,
            "Unit": unit,
            "Mean": ci.mean,
            "95% CI lower": ci.low,
            "95% CI upper": ci.high,
            "Replications": ci.n,
        })
    return pd.DataFrame(rows, columns=EXPORT_COLUMNS)
