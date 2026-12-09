import io

import numpy as np
import pandas as pd
import pytest

from airport_sim import stats
from airport_sim.distributions import fit_candidates, fit_scaled_beta, lognormal_mu_sigma
from airport_sim.recommend import choose_recommendation, feasible_mask, pareto_frontier
from airport_sim.schedule import generate_synthetic_schedule, load_schedule, validate_schedule
from airport_sim.validation import compare, load_reference


# ---- schedule ------------------------------------------------------------------------------------
def test_synthetic_schedule_is_valid_and_large():
    df = generate_synthetic_schedule()
    assert len(df) >= 300
    assert validate_schedule(df) == []


def test_schedule_validation_reports_problems():
    df = generate_synthetic_schedule(10)
    assert "Missing required columns" in validate_schedule(df.drop(columns=["load_factor"]))[0]
    bad = df.copy()
    bad.loc[0, "departure_time"] = "25:99x"
    bad.loc[1, "load_factor"] = 1.7
    bad.loc[2, "flight_id"] = bad.loc[3, "flight_id"]
    msgs = " ".join(validate_schedule(bad))
    assert "HH:MM" in msgs and "load_factor" in msgs and "Duplicate" in msgs


def test_load_schedule_from_buffer():
    csv = generate_synthetic_schedule(5).to_csv(index=False)
    df, problems = load_schedule(io.StringIO(csv))
    assert len(df) == 5 and problems == []


# ---- statistics ----------------------------------------------------------------------------------
def test_mean_ci_known_values():
    ci = stats.mean_ci([10, 12, 14, 16, 18])
    assert ci.mean == 14 and ci.low < 14 < ci.high and ci.n == 5
    assert ci.half_width == pytest.approx(2.776 * np.std([10, 12, 14, 16, 18], ddof=1) / np.sqrt(5), rel=1e-3)


def test_ci_coverage_is_about_95_percent():
    rng = np.random.default_rng(0)
    covered = 0
    for _ in range(2000):
        ci = stats.mean_ci(rng.normal(5, 2, 30))
        covered += ci.low <= 5 <= ci.high
    assert 0.93 < covered / 2000 < 0.97


def test_paired_ttest_detects_difference_and_sign():
    rng = np.random.default_rng(1)
    base = rng.normal(10, 1, 30)
    better = base - 1.5 + rng.normal(0, 0.2, 30)
    r = stats.paired_ttest(better, base)
    assert r.mean_diff == pytest.approx(-1.5, abs=0.2) and r.p_value < 0.001 and r.high < 0
    assert stats.significance_label(r.mean_diff, r.p_value) == "Improved"
    same = stats.paired_ttest(base + rng.normal(0, 0.5, 30), base)
    assert same.p_value > 0.01 or abs(same.mean_diff) < 0.3


def test_paired_requires_equal_length():
    with pytest.raises(ValueError):
        stats.paired_ttest([1, 2, 3], [1, 2])


def test_required_replications_grows_with_variability():
    rng = np.random.default_rng(2)
    low = stats.required_replications(rng.normal(10, 0.5, 10), 0.05)
    high = stats.required_replications(rng.normal(10, 3, 10), 0.05)
    assert high > low


# ---- input modelling ----------------------------------------------------------------------------
def test_fit_picks_the_true_family():
    rng = np.random.default_rng(3)
    x = rng.lognormal(0.8, 0.45, 3000)
    best = fit_candidates(x).iloc[0]["Distribution"]
    assert best in ("Lognormal", "Gamma", "Weibull")  # close families; exponential must lose
    assert fit_candidates(x).set_index("Distribution").loc["Exponential", "p-value"] < 0.001
    mu, sigma = lognormal_mu_sigma(x)
    assert mu == pytest.approx(0.8, abs=0.03) and sigma == pytest.approx(0.45, abs=0.03)


def test_beta_fit_recovers_parameters():
    rng = np.random.default_rng(4)
    x = 15 + 195 * rng.beta(3.2, 4.1, 6000)
    f = fit_scaled_beta(x, 15, 210)
    assert f["a"] == pytest.approx(3.2, rel=0.1) and f["b"] == pytest.approx(4.1, rel=0.1)


# ---- validation ----------------------------------------------------------------------------------
def test_validation_pass_fail_and_pending():
    sim = pd.DataFrame({"checkin_wait_mean": np.random.default_rng(5).normal(6.4, 0.2, 30),
                        "security_wait_mean": np.random.default_rng(6).normal(8.9, 0.2, 30)})
    ref = pd.DataFrame({"kpi": ["checkin_wait_mean", "security_wait_mean"], "real_value": [6.2, 12.0], "source": ["t", "t"]})
    t = compare(sim, ref, tolerance_pct=10).set_index("key")
    assert t.loc["checkin_wait_mean", "Status"] == "Pass"
    assert t.loc["security_wait_mean", "Status"] == "Fail"
    pending = compare(sim, None)
    assert set(pending["Status"]) == {"Pending"}


def test_empty_reference_file_means_no_reference(tmp_path):
    p = tmp_path / "ref.csv"
    p.write_text("kpi,real_value,source\ncheckin_wait_mean,,\n")
    assert load_reference(p) is None
    p.write_text("kpi,real_value,source\ncheckin_wait_mean,6.1,paper\n")
    assert len(load_reference(p)) == 1


# ---- recommendation ------------------------------------------------------------------------------
def test_pareto_and_choice():
    df = pd.DataFrame({"name": list("ABCD"), "cost_hours": [100, 120, 130, 110], "total_wait": [20, 10, 9, 25]})
    assert pareto_frontier(df).tolist() == [True, True, True, False]      # D is dominated by A
    assert choose_recommendation(df, {"total_wait": 12})["name"] == "B"   # cheapest meeting the limit
    assert choose_recommendation(df, {"total_wait": 5})["name"] == "C"    # nothing feasible -> smallest violation


def test_recommendation_respects_every_stage_limit():
    """Cheapest by total wait is NOT acceptable if one stage breaks its own limit (the bug found in review)."""
    df = pd.DataFrame({"name": ["cheap", "ok"], "cost_hours": [100, 120], "total_wait": [9, 9.5],
                       "checkin_wait": [13, 4], "security_wait": [1, 5]})
    limits = {"checkin_wait": 10, "security_wait": 10, "total_wait": 12}
    assert feasible_mask(df, limits).tolist() == [False, True]
    assert choose_recommendation(df, limits)["name"] == "ok"
    assert pareto_frontier(df, among=feasible_mask(df, limits)).tolist() == [False, True]
