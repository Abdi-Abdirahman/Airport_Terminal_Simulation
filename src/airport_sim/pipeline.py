"""End-to-end experiment pipeline used by run_all.py (FR-49): scenarios -> grid -> recommendation -> confirmation."""
from __future__ import annotations

import pickle
from dataclasses import replace
from pathlib import Path
from typing import Callable

import pandas as pd

from .config import CACHE_DIR, ROOT, TerminalConfig, load_config, load_scenarios
from .experiments import comparison_table, dynamic_variants, run_scenarios, staffing_grid
from .recommend import choose_recommendation, feasible_mask, pareto_frontier
from .runner import config_fingerprint, run_replications, save_result
from .schedule import load_schedule


def load_baseline_inputs() -> tuple[TerminalConfig, pd.DataFrame]:
    cfg = load_config()
    schedule, problems = load_schedule(ROOT / cfg.schedule_file, cfg.start_min, cfg.end_min)
    if problems:
        raise ValueError("Invalid flight schedule: " + "; ".join(problems))
    return cfg, schedule


def sla_limits(cfg: TerminalConfig) -> dict[str, float]:
    """Service-level limits a recommended configuration must meet."""
    return {"checkin_wait": cfg.wait_target_min, "security_wait": cfg.wait_target_min, "total_wait": cfg.total_wait_target_min}


def run_pipeline(quick: bool = False, workers: int = 1, skip_grid: bool = False,
                 progress: Callable[[str], None] = print) -> dict:
    cfg, schedule = load_baseline_inputs()
    reps = cfg.quick_replications if quick else cfg.replications
    grid_reps = cfg.quick_replications if quick else cfg.grid_replications
    fp = config_fingerprint(cfg, schedule)
    CACHE_DIR.mkdir(parents=True, exist_ok=True)

    results = run_scenarios(cfg, schedule, reps, workers, progress)
    table = comparison_table(results)
    out_tables = ROOT / "results" / "tables"
    out_tables.mkdir(parents=True, exist_ok=True)
    table.drop(columns=["key", "total_mean", "total_low", "total_high", "checkin_mean", "security_mean"]).to_csv(
        out_tables / "scenario_comparison.csv", index=False)

    info: dict = {"fingerprint": fp, "reps": reps, "quick": quick}
    if not skip_grid:
        grid_def = load_scenarios()["grid"]
        grid = staffing_grid(cfg, schedule, grid_def, grid_reps, workers, progress)
        dyn = dynamic_variants(cfg, schedule, grid_def, grid_reps, workers, progress)
        cands = pd.concat([grid, dyn], ignore_index=True)
        limits = sla_limits(cfg)
        cands["feasible"] = feasible_mask(cands, limits)
        cands["pareto"] = pareto_frontier(cands, among=cands["feasible"])
        chosen = choose_recommendation(cands, limits)
        progress(f"recommended: {chosen['name']} - confirming with {reps} replications")
        rec_cfg = replace(cfg, checkin_counters=int(chosen["counters"]), security_lanes=int(chosen["lanes"]),
                          dynamic=replace(cfg.dynamic, enabled=bool(chosen["dynamic"])))
        confirm = run_replications(rec_cfg, schedule, reps, key="recommended", label="Recommended", workers=workers)
        save_result(confirm)
        info.update({"grid": grid, "candidates": cands, "chosen": chosen.to_dict(), "grid_reps": grid_reps})
        cands.drop(columns=["total_wait_low", "total_wait_high"]).to_csv(out_tables / "staffing_candidates.csv", index=False)
    with open(CACHE_DIR / "pipeline_info.pkl", "wb") as fh:
        pickle.dump(info, fh)
    return info


def load_pipeline_info(directory: Path | None = None) -> dict | None:
    path = (directory or CACHE_DIR) / "pipeline_info.pkl"
    if not path.exists():
        return None
    try:
        with open(path, "rb") as fh:
            return pickle.load(fh)
    except Exception:
        return None
