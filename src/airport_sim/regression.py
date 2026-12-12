"""Response-surface regression on staffing grid configurations (counters x lanes)."""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
import statsmodels.api as sm


@dataclass(frozen=True)
class ResponseSurface:
    """Fitted quadratic OLS response surface over check-in counters and security lanes."""

    target: str
    c_mean: float
    l_mean: float
    params: dict[str, float]
    r2: float
    adj_r2: float
    rmse: float
    f_pvalue: float
    n_obs: int
    summary_table: pd.DataFrame
    predictions: pd.DataFrame

    def predict(self, counters: float, lanes: float) -> float:
        """Predict the target metric at a given (counters, lanes) staffing point."""
        dc = float(counters) - self.c_mean
        dl = float(lanes) - self.l_mean
        p = self.params
        return float(
            p.get("Intercept", 0.0)
            + p.get("Counters (centered)", 0.0) * dc
            + p.get("Security lanes (centered)", 0.0) * dl
            + p.get("Counters^2", 0.0) * (dc ** 2)
            + p.get("Security lanes^2", 0.0) * (dl ** 2)
            + p.get("Counters x Lanes", 0.0) * (dc * dl)
        )

    def marginal_effects(self, counters: float, lanes: float) -> tuple[float, float]:
        """Return (d_target/d_counters, d_target/d_lanes) at (counters, lanes)."""
        dc = float(counters) - self.c_mean
        dl = float(lanes) - self.l_mean
        p = self.params
        d_counters = (
            p.get("Counters (centered)", 0.0)
            + 2.0 * p.get("Counters^2", 0.0) * dc
            + p.get("Counters x Lanes", 0.0) * dl
        )
        d_lanes = (
            p.get("Security lanes (centered)", 0.0)
            + 2.0 * p.get("Security lanes^2", 0.0) * dl
            + p.get("Counters x Lanes", 0.0) * dc
        )
        return float(d_counters), float(d_lanes)


def fit_response_surface(
    df: pd.DataFrame,
    target: str = "total_wait",
    static_only: bool = True,
) -> ResponseSurface:
    """Fit a centered quadratic OLS response surface for `target` on `counters` and `lanes`."""
    required = {"counters", "lanes", target}
    missing = required - set(df.columns)
    if missing:
        raise ValueError(f"Missing required columns for response surface: {sorted(missing)}")

    data = df.copy()
    if static_only and "dynamic" in data.columns:
        data = data[~data["dynamic"].astype(bool)].copy()

    for col in ("counters", "lanes", target):
        data[col] = pd.to_numeric(data[col], errors="coerce")
    data = data.dropna(subset=["counters", "lanes", target]).reset_index(drop=True)

    if data.empty or data["counters"].nunique() < 2 or data["lanes"].nunique() < 2:
        raise ValueError("Response surface requires at least two distinct values for both counters and lanes.")

    c_mean = float(data["counters"].mean())
    l_mean = float(data["lanes"].mean())
    dc = data["counters"] - c_mean
    dl = data["lanes"] - l_mean

    design: dict[str, pd.Series] = {
        "Intercept": pd.Series(1.0, index=data.index),
        "Counters (centered)": dc,
        "Security lanes (centered)": dl,
    }
    if data["counters"].nunique() >= 3:
        design["Counters^2"] = dc ** 2
    if data["lanes"].nunique() >= 3:
        design["Security lanes^2"] = dl ** 2
    design["Counters x Lanes"] = dc * dl

    X = pd.DataFrame(design, index=data.index)
    y = data[target].astype(float)

    if len(data) <= X.shape[1]:
        raise ValueError(
            f"Need more observations than model terms ({len(data)} rows <= {X.shape[1]} terms)."
        )

    fit = sm.OLS(y, X).fit()
    rmse = float(np.sqrt(np.mean(np.square(fit.resid))))
    f_pval = float(fit.f_pvalue) if fit.f_pvalue is not None else float("nan")

    summary = pd.DataFrame({
        "Term": list(X.columns),
        "Estimate": [float(fit.params[col]) for col in X.columns],
        "Std. Error": [float(fit.bse[col]) for col in X.columns],
        "t-stat": [float(fit.tvalues[col]) for col in X.columns],
        "p-value": [float(fit.pvalues[col]) for col in X.columns],
    })

    preds = data.copy()
    preds["predicted"] = fit.fittedvalues.to_numpy(dtype=float)
    preds["residual"] = fit.resid.to_numpy(dtype=float)

    return ResponseSurface(
        target=target,
        c_mean=c_mean,
        l_mean=l_mean,
        params={col: float(fit.params[col]) for col in X.columns},
        r2=float(fit.rsquared),
        adj_r2=float(fit.rsquared_adj),
        rmse=rmse,
        f_pvalue=f_pval,
        n_obs=len(data),
        summary_table=summary,
        predictions=preds,
    )
