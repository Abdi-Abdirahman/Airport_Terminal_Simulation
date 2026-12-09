"""Static figures for the report (FR-43, FR-44): generated from cached results, never edited by hand."""
from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from .config import ROOT, min_to_hhmm
from .experiments import comparison_table
from .runner import ScenarioResult
from .stats import mean_ci

NAVY, TEAL, AMBER, RED = "#1E3A8A", "#0EA5A4", "#F59E0B", "#DC2626"


def _save(fig, name: str, out: Path) -> Path:
    out.mkdir(parents=True, exist_ok=True)
    path = out / name
    fig.tight_layout()
    fig.savefig(path, dpi=160)
    plt.close(fig)
    return path


def make_figures(results: dict[str, ScenarioResult], info: dict | None = None, out: Path | None = None) -> list[Path]:
    out = out or ROOT / "results" / "figures"
    base = results["baseline"]
    cfg = base.cfg
    paths: list[Path] = []

    # 1 arrivals
    fig, ax = plt.subplots(figsize=(8, 3.6))
    t = cfg.start_min + 15 * np.arange(base.arrivals15.shape[1])
    ax.plot(t / 60, base.arrivals15.mean(0), color=NAVY, label="Passenger arrivals / 15 min")
    ax.bar(t / 60, base.flight_dep15.mean(0) * 10, width=0.2, color=TEAL, alpha=.5, label="Departures x10")
    ax.set(xlabel="Hour of day", ylabel="Passengers per 15 min", title="Arrival profile (baseline, mean of replications)")
    ax.legend(); paths.append(_save(fig, "01_arrivals.png", out))

    # 2 queues
    fig, ax = plt.subplots(figsize=(8, 3.6))
    tq = base.queue_t / 60
    ax.plot(tq, base.queue_checkin.mean(0), color=NAVY, label="Check-in queue")
    ax.plot(tq, base.queue_security.mean(0), color=TEAL, label="Security queue")
    ax.set(xlabel="Hour of day", ylabel="Passengers waiting", title="Queue length over time (baseline)")
    ax.legend(); paths.append(_save(fig, "02_queues.png", out))

    # 3 waits by hour
    fig, ax = plt.subplots(figsize=(8, 3.6))
    hours = cfg.start_min / 60 + np.arange(base.hourly_checkin.shape[1])
    for arr, name, col in ((base.hourly_checkin, "Check-in", NAVY), (base.hourly_security, "Security", TEAL)):
        ax.plot(hours, np.nanmean(arr, 0), color=col, label=name)
    ax.axhline(cfg.wait_target_min, color=RED, ls="--", label=f"{cfg.wait_target_min:g} min target")
    ax.set(xlabel="Hour of day", ylabel="Mean wait (min)", title="Waiting time by hour (baseline)")
    ax.legend(); paths.append(_save(fig, "03_wait_by_hour.png", out))

    # 4 scenario comparison with CI
    tab = comparison_table(results)
    fig, ax = plt.subplots(figsize=(8, 3.8))
    x = np.arange(len(tab))
    err = np.vstack([tab["total_mean"] - tab["total_low"], tab["total_high"] - tab["total_mean"]])
    ax.bar(x, tab["checkin_mean"], color=NAVY, label="Check-in")
    ax.bar(x, tab["security_mean"], bottom=tab["checkin_mean"], color=TEAL, label="Security")
    ax.errorbar(x, tab["total_mean"], yerr=err, fmt="none", ecolor="black", capsize=3)
    ax.set_xticks(x, [r.label for r in results.values()], rotation=20, ha="right")
    ax.set(ylabel="Mean wait (min)", title="Scenario comparison (95% CI on total wait)")
    ax.legend(); paths.append(_save(fig, "04_scenarios.png", out))

    # 5 box plot
    fig, ax = plt.subplots(figsize=(8, 3.8))
    ax.boxplot([r.kpis["total_wait_mean"] for r in results.values()], tick_labels=[r.label for r in results.values()])
    ax.tick_params(axis="x", rotation=20)
    ax.set(ylabel="Total wait per replication (min)", title="Distribution across replications")
    paths.append(_save(fig, "05_boxplot.png", out))

    # 6 trade-off
    if info and "candidates" in info:
        c = info["candidates"]
        fig, ax = plt.subplots(figsize=(8, 3.8))
        bad = c[~c["feasible"]]
        ax.scatter(bad["cost_hours"], bad["total_wait"], color="#CBD5E1", marker="x", label="Breaks a service limit")
        ax.scatter(c[c["feasible"]]["cost_hours"], c[c["feasible"]]["total_wait"], color="#94A3B8", label="Feasible")
        p = c[c["pareto"]].sort_values("cost_hours")
        ax.plot(p["cost_hours"], p["total_wait"], color=NAVY, label="Pareto frontier")
        ch = info["chosen"]
        ax.scatter([ch["cost_hours"]], [ch["total_wait"]], marker="*", s=240, color=AMBER, zorder=5, label=f"Recommended: {ch['name']}")
        ax.axhline(cfg.total_wait_target_min, color=RED, ls="--", label="Target")
        ax.set(xlabel="Staffing cost proxy (counter-hours + lane-hours)", ylabel="Mean total wait (min)", title="Cost vs waiting time")
        ax.legend(); paths.append(_save(fig, "06_tradeoff.png", out))
    return paths
