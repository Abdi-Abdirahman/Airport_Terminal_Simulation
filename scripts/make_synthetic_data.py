"""Create SYNTHETIC starter data so the whole pipeline runs before real data is available (DR-1, DR-9).

Replace these files with real / published data as soon as you have it - keep the same column names:
  data/raw/baseline_terminal_day.csv       flight_id, departure_time, aircraft_seats, load_factor, route_type
  data/raw/arrival_lead_times.csv          lead_min
  data/raw/service_times_checkin.csv       minutes
  data/raw/service_times_security.csv      minutes
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from airport_sim.config import load_config  # noqa: E402
from airport_sim.schedule import generate_synthetic_schedule  # noqa: E402


def main(force: bool = False) -> None:
    cfg = load_config()
    raw = ROOT / "data" / "raw"
    raw.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(7)

    files = {
        "baseline_terminal_day.csv": lambda: generate_synthetic_schedule(),
        "arrival_lead_times.csv": lambda: pd.DataFrame(
            {"lead_min": cfg.lead_low + (cfg.lead_high - cfg.lead_low) * rng.beta(cfg.lead_a, cfg.lead_b, 5000)}).round(2),
        "service_times_checkin.csv": lambda: pd.DataFrame(
            {"minutes": rng.lognormal(cfg.checkin_mu, cfg.checkin_sigma, 2000)}).round(3),
        "service_times_security.csv": lambda: pd.DataFrame(
            {"minutes": rng.lognormal(cfg.security_mu, cfg.security_sigma, 2000)}).round(3),
    }
    for name, make in files.items():
        path = raw / name
        if path.exists() and not force:
            print(f"keep   {path.relative_to(ROOT)} (exists)")
            continue
        make().to_csv(path, index=False)
        print(f"wrote  {path.relative_to(ROOT)}")


if __name__ == "__main__":
    main(force="--force" in sys.argv)
