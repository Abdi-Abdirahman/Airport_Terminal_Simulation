"""Validation against real KPIs (FR-29..FR-32)."""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from . import kpis as K
from .config import ROOT
from .stats import mean_ci, one_sample_pvalue

REFERENCE_FILE = ROOT / "data" / "reference_kpis.csv"
CALIBRATION_LOG = ROOT / "data" / "calibration_log.csv"
REFERENCE_COLUMNS = ["kpi", "real_value", "source"]


def load_reference(source: str | Path | None = None) -> pd.DataFrame | None:
    """Read the real KPI values. Returns None when no usable values are present (rows with empty real_value are dropped)."""
    path = source or REFERENCE_FILE
    try:
        df = pd.read_csv(path)
    except (FileNotFoundError, pd.errors.EmptyDataError):
        return None
    if not {"kpi", "real_value"}.issubset(df.columns):
        return None
    df = df.dropna(subset=["real_value"])
    df = df[df["kpi"].isin(K.KPI_META)]
    return df.reset_index(drop=True) if len(df) else None


def compare(sim_kpis: pd.DataFrame, reference: pd.DataFrame | None, tolerance_pct: float = 10.0) -> pd.DataFrame:
    """Validation table: real value vs simulated mean with 95 % CI, errors and pass/fail against the tolerance."""
    keys = list(reference["kpi"]) if reference is not None else ["checkin_wait_mean", "security_wait_mean", "max_system_time",
                                                                  "checkin_util", "security_util"]
    rows = []
    for key in keys:
        if key not in sim_kpis.columns:
            continue
        ci = mean_ci(sim_kpis[key])
        row = {"KPI": K.label(key), "key": key, "unit": K.unit(key), "Simulated mean": ci.mean,
               "CI low": ci.low, "CI high": ci.high, "Real value": np.nan, "Abs. error": np.nan,
               "Rel. error %": np.nan, "p-value": np.nan, "Status": "Pending"}
        if reference is not None:
            real = float(reference.loc[reference["kpi"] == key, "real_value"].iloc[0])
            err = ci.mean - real
            rel = abs(err) / abs(real) * 100 if real else np.nan
            row.update({"Real value": real, "Abs. error": err, "Rel. error %": rel,
                        "p-value": one_sample_pvalue(sim_kpis[key], real),
                        "Status": "Pass" if rel <= tolerance_pct else "Fail"})
        rows.append(row)
    return pd.DataFrame(rows)


def load_calibration_log(path: Path | None = None) -> pd.DataFrame:
    try:
        return pd.read_csv(path or CALIBRATION_LOG)
    except (FileNotFoundError, pd.errors.EmptyDataError):
        return pd.DataFrame(columns=["date", "version", "change", "effect"])
