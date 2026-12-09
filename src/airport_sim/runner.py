"""Replication runner and result container (FR-34, FR-25: deterministic seeds base+i)."""
from __future__ import annotations

import hashlib
import json
import pickle
import time
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

import numpy as np
import pandas as pd

from .config import CACHE_DIR, TerminalConfig
from .model import RepResult, simulate
from .schedule import schedule_fingerprint


def config_fingerprint(cfg: TerminalConfig, schedule: pd.DataFrame) -> str:
    payload = json.dumps(cfg.to_dict(), sort_keys=True, default=str) + schedule_fingerprint(schedule)
    return hashlib.sha1(payload.encode()).hexdigest()[:12]


@dataclass
class ScenarioResult:
    key: str
    label: str
    cfg: TerminalConfig
    fingerprint: str
    kpis: pd.DataFrame                  # one row per replication
    hourly_checkin: np.ndarray          # (reps, hours)
    hourly_security: np.ndarray
    queue_t: np.ndarray
    queue_checkin: np.ndarray           # (reps, samples)
    queue_security: np.ndarray
    open_lanes: np.ndarray
    arrivals15: np.ndarray              # (reps, bins)
    flight_dep15: np.ndarray
    elapsed_s: float = 0.0
    lane_open_events: list = field(default_factory=list)

    @property
    def n_reps(self) -> int:
        return len(self.kpis)

    @classmethod
    def from_reps(cls, key: str, label: str, cfg: TerminalConfig, fingerprint: str,
                  reps: list[RepResult], elapsed_s: float = 0.0) -> "ScenarioResult":
        kpis = pd.DataFrame([{"seed": r.seed, **r.kpis} for r in reps])
        kpis.index.name = "rep"
        return cls(
            key=key, label=label, cfg=cfg, fingerprint=fingerprint, kpis=kpis,
            hourly_checkin=np.vstack([r.hourly_checkin for r in reps]),
            hourly_security=np.vstack([r.hourly_security for r in reps]),
            queue_t=reps[0].queue_t,
            queue_checkin=np.vstack([r.queue_checkin for r in reps]),
            queue_security=np.vstack([r.queue_security for r in reps]),
            open_lanes=np.vstack([r.open_lanes for r in reps]),
            arrivals15=np.vstack([r.arrivals15 for r in reps]),
            flight_dep15=np.vstack([r.flight_dep15 for r in reps]),
            elapsed_s=elapsed_s,
            lane_open_events=[r.lane_open_events for r in reps],
        )


def _one(args: tuple) -> RepResult:
    cfg, schedule, seed = args
    return simulate(cfg, schedule, seed)


def run_replications(cfg: TerminalConfig, schedule: pd.DataFrame, n_reps: int, key: str = "custom",
                     label: str = "Custom run", base_seed: int | None = None, workers: int = 1,
                     on_rep: Callable[[int, int, RepResult], None] | None = None) -> ScenarioResult:
    """Run `n_reps` independent replications. Replication i uses seed base_seed + i (same across scenarios)."""
    base = cfg.seed if base_seed is None else base_seed
    seeds = [base + i for i in range(n_reps)]
    t0 = time.perf_counter()
    reps: list[RepResult] = []
    if workers > 1:
        with ProcessPoolExecutor(max_workers=workers) as pool:
            for i, r in enumerate(pool.map(_one, [(cfg, schedule, s) for s in seeds]), start=1):
                reps.append(r)
                if on_rep:
                    on_rep(i, n_reps, r)
    else:
        for i, s in enumerate(seeds, start=1):
            r = simulate(cfg, schedule, s)
            reps.append(r)
            if on_rep:
                on_rep(i, n_reps, r)
    return ScenarioResult.from_reps(key, label, cfg, config_fingerprint(cfg, schedule), reps,
                                    time.perf_counter() - t0)


# -- disk cache ---------------------------------------------------------------------------------------
def save_result(res: ScenarioResult, directory: Path | None = None) -> Path:
    directory = directory or CACHE_DIR
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / f"scenario_{res.key}.pkl"
    with open(path, "wb") as fh:
        pickle.dump(res, fh)
    return path


def load_result(key: str, directory: Path | None = None) -> ScenarioResult | None:
    path = (directory or CACHE_DIR) / f"scenario_{key}.pkl"
    if not path.exists():
        return None
    try:
        with open(path, "rb") as fh:
            return pickle.load(fh)
    except Exception:  # corrupted / written by an older version of the code
        return None
