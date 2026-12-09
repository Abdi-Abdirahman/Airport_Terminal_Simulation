"""Output analysis (Chapter 8): confidence intervals, paired t-test, number of replications."""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy import stats as st


@dataclass(frozen=True)
class MeanCI:
    mean: float
    low: float
    high: float
    half_width: float
    n: int

    def fmt(self, digits: int = 1) -> str:
        return f"{self.mean:.{digits}f} ({self.low:.{digits}f}-{self.high:.{digits}f})"


def mean_ci(values, confidence: float = 0.95) -> MeanCI:
    x = np.asarray(values, dtype=float)
    x = x[~np.isnan(x)]
    n = x.size
    if n == 0:
        return MeanCI(float("nan"), float("nan"), float("nan"), float("nan"), 0)
    m = float(x.mean())
    if n < 2:
        return MeanCI(m, m, m, 0.0, n)
    se = float(x.std(ddof=1) / np.sqrt(n))
    hw = float(st.t.ppf(0.5 + confidence / 2, n - 1) * se)
    return MeanCI(m, m - hw, m + hw, hw, n)


@dataclass(frozen=True)
class PairedResult:
    mean_diff: float      # scenario - baseline
    low: float
    high: float
    p_value: float
    n: int


def paired_ttest(scenario, baseline, confidence: float = 0.95) -> PairedResult:
    """Two-sided paired t-test on replication differences (scenario - baseline). Needs the same seeds (CRN)."""
    a, b = np.asarray(scenario, float), np.asarray(baseline, float)
    if a.shape != b.shape:
        raise ValueError("paired samples must have the same length")
    d = a - b
    ci = mean_ci(d, confidence)
    if d.size < 2 or np.allclose(d, d[0]):
        p = 0.0 if (d.size and abs(d.mean()) > 0) else 1.0
    else:
        p = float(st.ttest_1samp(d, 0.0).pvalue)
    return PairedResult(ci.mean, ci.low, ci.high, p, d.size)


def one_sample_pvalue(values, reference: float) -> float:
    """t-test of H0: mean(values) == reference (used for validation against one real value)."""
    x = np.asarray(values, float)
    if x.size < 2 or np.allclose(x, x[0]):
        return float("nan")
    return float(st.ttest_1samp(x, reference).pvalue)


def required_replications(values, rel_half_width: float = 0.05, confidence: float = 0.95) -> int:
    """Replications needed so the CI half-width is <= rel_half_width * |mean| (pilot-based estimate)."""
    x = np.asarray(values, float)
    x = x[~np.isnan(x)]
    if x.size < 2 or abs(x.mean()) < 1e-12:
        return int(x.size)
    s, m = x.std(ddof=1), abs(x.mean())
    n = x.size
    for _ in range(50):  # iterate because the t quantile depends on n
        t = st.t.ppf(0.5 + confidence / 2, max(n - 1, 1))
        n_new = int(np.ceil((t * s / (rel_half_width * m)) ** 2))
        if n_new == n:
            break
        n = max(n_new, 2)
    return int(n)


def significance_label(diff: float, p: float, alpha: float = 0.05, lower_is_better: bool = True) -> str:
    if np.isnan(p) or p >= alpha:
        return "No sig. change"
    better = diff < 0 if lower_is_better else diff > 0
    return "Improved" if better else "Degraded"
