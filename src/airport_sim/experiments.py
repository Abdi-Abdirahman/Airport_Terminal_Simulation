"""Scenario experiments, paired comparison tables, staffing grid (FR-35..FR-42)."""
from __future__ import annotations

from dataclasses import replace
from pathlib import Path
from typing import Callable

import pandas as pd

from .config import CACHE_DIR, TerminalConfig, load_scenarios, scenario_configs
from .runner import ScenarioResult, load_result, run_replications, save_result
from .stats import mean_ci, paired_ttest, significance_label

BASELINE = "baseline"


def run_scenarios(base: TerminalConfig, schedule: pd.DataFrame, reps: int, workers: int = 1,
                  progress: Callable[[str], None] | None = None, directory: Path | None = None) -> dict[str, ScenarioResult]:
    out: dict[str, ScenarioResult] = {}
    for key, (label, cfg) in scenario_configs(base, load_scenarios()).items():
        if progress:
            progress(f"scenario {label} ({cfg.describe()}) x {reps} replications")
        res = run_replications(cfg, schedule, reps, key=key, label=label, workers=workers)
        save_result(res, directory)
        out[key] = res
    return out


def comparison_table(results: dict[str, ScenarioResult], baseline: str = BASELINE, alpha: float = 0.05) -> pd.DataFrame:
    """One row per scenario: CIs, resource-hours and paired t-test on total waiting time vs baseline."""
    base = results[baseline]
    rows = []
    for key, res in results.items():
        ci, sec = mean_ci(res.kpis["checkin_wait_mean"]), mean_ci(res.kpis["security_wait_mean"])
        tot = mean_ci(res.kpis["total_wait_mean"])
        row = {
            "key": key, "Scenario": f"{res.label} ({res.cfg.checkin_counters} / {res.cfg.security_lanes})",
            "Check-in wait (min)": ci.fmt(), "Security wait (min)": sec.fmt(),
            "Total wait (min)": tot.fmt(),
            "Counter-hrs": round(res.kpis["counter_hours"].mean()), "Lane-hrs": round(res.kpis["lane_hours"].mean()),
            "total_mean": tot.mean, "total_low": tot.low, "total_high": tot.high,
            "checkin_mean": ci.mean, "security_mean": sec.mean, "replications": res.n_reps,
        }
        if key == baseline:
            row.update({"Paired delta (min)": None, "p-value": None, "Significance": "Reference"})
        elif res.n_reps == base.n_reps:
            p = paired_ttest(res.kpis["total_wait_mean"], base.kpis["total_wait_mean"])
            row.update({"Paired delta (min)": p.mean_diff, "p-value": p.p_value,
                        "Significance": significance_label(p.mean_diff, p.p_value, alpha)})
        else:
            row.update({"Paired delta (min)": None, "p-value": None, "Significance": "n/a (different n)"})
        rows.append(row)
    return pd.DataFrame(rows)


def staffing_grid(base: TerminalConfig, schedule: pd.DataFrame, grid: dict, reps: int,
                  workers: int = 1, progress: Callable[[str], None] | None = None) -> pd.DataFrame:
    """Static counters x lanes grid (heatmap) - one row per configuration."""
    rows = []
    for dc in grid["counters_delta"]:
        for dl in grid["lanes_delta"]:
            cfg = replace(base, checkin_counters=base.checkin_counters + dc, security_lanes=base.security_lanes + dl,
                          dynamic=replace(base.dynamic, enabled=False))
            if progress:
                progress(f"grid {cfg.checkin_counters}/{cfg.security_lanes}")
            res = run_replications(cfg, schedule, reps, key="grid", label="grid", workers=workers)
            rows.append(_summary_row(res, dynamic=False))
    return pd.DataFrame(rows)


def dynamic_variants(base: TerminalConfig, schedule: pd.DataFrame, grid: dict, reps: int,
                     workers: int = 1, progress: Callable[[str], None] | None = None) -> pd.DataFrame:
    rows = []
    for dc in grid["counters_delta"]:
        cfg = replace(base, checkin_counters=base.checkin_counters + dc, dynamic=replace(base.dynamic, enabled=True))
        if progress:
            progress(f"dynamic variant {cfg.checkin_counters}/{cfg.security_lanes}+dyn")
        res = run_replications(cfg, schedule, reps, key="dyn", label="dyn", workers=workers)
        rows.append(_summary_row(res, dynamic=True))
    return pd.DataFrame(rows)


def _summary_row(res: ScenarioResult, dynamic: bool) -> dict:
    k, c = res.kpis, res.cfg
    tot = mean_ci(k["total_wait_mean"])
    return {
        "counters": c.checkin_counters, "lanes": c.security_lanes, "dynamic": dynamic,
        "name": f"{c.checkin_counters} / {c.security_lanes}" + (" dynamic" if dynamic else ""),
        "total_wait": tot.mean, "total_wait_low": tot.low, "total_wait_high": tot.high,
        "checkin_wait": k["checkin_wait_mean"].mean(), "security_wait": k["security_wait_mean"].mean(),
        "cost_hours": k["counter_hours"].mean() + k["lane_hours"].mean(),
        "counter_hours": k["counter_hours"].mean(), "lane_hours": k["lane_hours"].mean(),
        "max_system_time": k["max_system_time"].mean(), "p95_system_time": k["p95_system_time"].mean(),
        "missed": k["missed"].mean(), "reps": res.n_reps,
    }


def load_all_cached(directory: Path | None = None) -> dict[str, ScenarioResult]:
    out = {}
    for key in load_scenarios()["scenarios"]:
        res = load_result(key, directory)
        if res is not None:
            out[key] = res
    return out
