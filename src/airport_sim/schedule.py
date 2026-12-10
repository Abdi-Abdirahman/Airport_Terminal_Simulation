"""Flight schedule: synthetic generator, loader and validator (FR-1, FR-2, DR-1)."""
from __future__ import annotations

from pathlib import Path
from typing import IO

import numpy as np
import pandas as pd

REQUIRED_COLUMNS = ["flight_id", "departure_time", "aircraft_seats", "load_factor", "route_type"]
ROUTE_TYPES = {"Domestic", "International"}


def generate_synthetic_schedule(n_flights: int = 320, seed: int = 2026) -> pd.DataFrame:
    """Harbor T1 seeded demo day with three departure banks. Replace with your schedule CSV to recalibrate."""
    rng = np.random.default_rng(seed)
    n_uniform = int(n_flights * 0.35)
    n_bank = n_flights - n_uniform
    banks = rng.choice(3, size=n_bank, p=[0.38, 0.27, 0.35])
    centers, spreads = np.array([7.25, 12.5, 18.0]), np.array([0.9, 1.2, 1.2])
    bank_times = rng.normal(centers[banks], spreads[banks])
    uniform_times = rng.uniform(5.5, 23.5, n_uniform)
    hours = np.clip(np.concatenate([bank_times, uniform_times]), 5.5, 23.5)
    minutes = np.sort((np.round(hours * 60 / 5) * 5).astype(int))

    seats = rng.choice([120, 150, 162, 180, 220, 290], size=n_flights, p=[0.15, 0.25, 0.20, 0.25, 0.10, 0.05])
    load = np.clip(rng.normal(0.84, 0.05, n_flights), 0.6, 0.97).round(2)
    p_intl = np.where(seats >= 220, 0.6, 0.25)
    route = np.where(rng.random(n_flights) < p_intl, "International", "Domestic")
    return pd.DataFrame({
        "flight_id": [f"AS-{100 + 3 * i}" for i in range(n_flights)],
        "departure_time": [f"{m // 60:02d}:{m % 60:02d}" for m in minutes],
        "aircraft_seats": seats,
        "load_factor": load,
        "route_type": route,
    })


def validate_schedule(df: pd.DataFrame, start_min: int = 240, end_min: int = 1440) -> list[str]:
    """Return a list of human-readable problems (empty list = file is valid)."""
    problems: list[str] = []
    missing = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing:
        return [f"Missing required columns: {', '.join(missing)}"]
    if df.empty:
        return ["The file has no rows."]
    if df["flight_id"].duplicated().any():
        dup = df.loc[df["flight_id"].duplicated(), "flight_id"].tolist()[:5]
        problems.append(f"Duplicate flight_id values, e.g. {dup}")
    minutes = _parse_times(df["departure_time"])
    if minutes.isna().any():
        problems.append("Some departure_time values are not in HH:MM format.")
    else:
        if (minutes < start_min).any() or (minutes > end_min).any():
            problems.append("Some departures are outside the operating window.")
    seats = pd.to_numeric(df["aircraft_seats"], errors="coerce")
    if seats.isna().any() or (seats <= 0).any():
        problems.append("aircraft_seats must be positive numbers.")
    lf = pd.to_numeric(df["load_factor"], errors="coerce")
    if lf.isna().any() or (lf <= 0).any() or (lf > 1).any():
        problems.append("load_factor must be a number in (0, 1].")
    if not set(df["route_type"].astype(str)).issubset(ROUTE_TYPES):
        problems.append("route_type must be 'Domestic' or 'International'.")
    return problems


def _parse_times(series: pd.Series) -> pd.Series:
    def one(value: object) -> float:
        try:
            h, m = str(value).strip().split(":")[:2]
            return int(h) * 60 + int(m)
        except (ValueError, TypeError):
            return float("nan")
    return series.map(one)


def departure_minutes(df: pd.DataFrame) -> np.ndarray:
    return _parse_times(df["departure_time"]).to_numpy(dtype=float)


def expected_passengers(df: pd.DataFrame, demand_multiplier: float = 1.0) -> int:
    pax = np.round(df["aircraft_seats"].to_numpy(float) * df["load_factor"].to_numpy(float) * demand_multiplier)
    return int(pax.sum())


def load_schedule(source: str | Path | IO, start_min: int = 240, end_min: int = 1440) -> tuple[pd.DataFrame, list[str]]:
    df = pd.read_csv(source)
    return df, validate_schedule(df, start_min, end_min)


def schedule_fingerprint(df: pd.DataFrame) -> str:
    import hashlib
    return hashlib.sha1(df.to_csv(index=False).encode()).hexdigest()[:12]
