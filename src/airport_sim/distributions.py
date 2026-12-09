"""Input modeling (Chapter 3): fit candidate distributions and test goodness-of-fit (FR-5, FR-6).

Note: KS p-values computed with parameters estimated from the same data are optimistic
(Lilliefors effect). Report them as indicative and also look at the Q-Q plot.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy import stats as st

CANDIDATES = {
    "Exponential": st.expon,
    "Erlang": st.erlang,
    "Weibull": st.weibull_min,
    "Lognormal": st.lognorm,
    "Gamma": st.gamma,
}


def _fit(name: str, dist, x: np.ndarray):
    if name == "Erlang":  # gamma with integer shape
        a, loc, scale = st.gamma.fit(x, floc=0)
        k = max(1, int(round(a)))
        return (k, 0.0, x.mean() / k)
    return dist.fit(x, floc=0)


def fit_candidates(data, n_bins: int = 10) -> pd.DataFrame:
    """Fit every candidate family; return KS statistic/p-value, chi-square and AIC, best first."""
    x = np.asarray(data, float)
    x = x[x > 0]
    rows = []
    for name, dist in CANDIDATES.items():
        params = _fit(name, dist, x)
        frozen = dist(*params)
        ks = st.kstest(x, frozen.cdf)
        edges = frozen.ppf(np.linspace(0, 1, n_bins + 1)[1:-1])
        obs = np.bincount(np.searchsorted(edges, x), minlength=n_bins)
        exp = np.full(n_bins, x.size / n_bins)
        n_par = len(params) - 1  # loc fixed at 0
        chi = float(((obs - exp) ** 2 / exp).sum())
        dof = max(n_bins - 1 - n_par, 1)
        loglik = float(np.sum(frozen.logpdf(x)))
        rows.append({"Distribution": name, "KS stat": ks.statistic, "p-value": ks.pvalue,
                     "Chi-sq": chi, "Chi-sq p": float(st.chi2.sf(chi, dof)),
                     "AIC": 2 * n_par - 2 * loglik, "params": params})
    return pd.DataFrame(rows).sort_values("KS stat").reset_index(drop=True)


def lognormal_mu_sigma(data) -> tuple[float, float]:
    """MLE of lognormal(mu, sigma) in the parameterization used by the model config."""
    logs = np.log(np.asarray(data, float)[np.asarray(data, float) > 0])
    return float(logs.mean()), float(logs.std(ddof=0))


def fit_scaled_beta(data, low: float, high: float) -> dict:
    """Fit Beta(a, b) to values rescaled to [0, 1] on [low, high]; returns parameters and KS test."""
    x = (np.asarray(data, float) - low) / (high - low)
    x = np.clip(x, 1e-6, 1 - 1e-6)
    a, b, _, _ = st.beta.fit(x, floc=0, fscale=1)
    ks = st.kstest(x, st.beta(a, b).cdf)
    return {"a": float(a), "b": float(b), "ks_stat": float(ks.statistic), "ks_p": float(ks.pvalue),
            "mean": float(np.mean(data)), "std": float(np.std(data, ddof=1))}
