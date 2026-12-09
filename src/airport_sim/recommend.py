"""Cost vs waiting-time trade-off, Pareto frontier and recommendation (FR-41).

A configuration is *feasible* when it meets every service-level limit (per-stage and total waiting time).
The recommendation is the cheapest feasible configuration; the Pareto frontier is drawn among feasible ones.
"""
from __future__ import annotations

import pandas as pd


def feasible_mask(df: pd.DataFrame, limits: dict[str, float]) -> pd.Series:
    """True where every column in `limits` is <= its limit (e.g. {'checkin_wait': 10, 'security_wait': 10, 'total_wait': 12})."""
    ok = pd.Series(True, index=df.index)
    for col, limit in limits.items():
        ok &= df[col] <= limit
    return ok


def pareto_frontier(df: pd.DataFrame, cost: str = "cost_hours", wait: str = "total_wait", among: pd.Series | None = None) -> pd.Series:
    """True for configurations not dominated by another one (lower-or-equal cost AND wait, one strictly lower).
    If `among` is given, only those rows compete and all others are False."""
    pool = df if among is None else df[among]
    flags = pd.Series(False, index=df.index)
    for i, r in pool.iterrows():
        dominated = ((pool[cost] <= r[cost]) & (pool[wait] <= r[wait]) & ((pool[cost] < r[cost]) | (pool[wait] < r[wait]))).any()
        flags[i] = not dominated
    return flags


def choose_recommendation(df: pd.DataFrame, limits: dict[str, float], cost: str = "cost_hours", wait: str = "total_wait") -> pd.Series:
    """Cheapest configuration meeting all limits (ties: lowest wait). If none is feasible, the one with the smallest
    worst relative violation."""
    ok = feasible_mask(df, limits)
    if ok.any():
        return df[ok].sort_values([cost, wait]).iloc[0]
    viol = pd.concat([(df[c] / lim) for c, lim in limits.items()], axis=1).max(axis=1)
    return df.loc[viol.idxmin()]
