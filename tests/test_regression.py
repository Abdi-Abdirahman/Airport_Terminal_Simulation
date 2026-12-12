from pathlib import Path

import pandas as pd
import pytest

from airport_sim.regression import fit_response_surface

ROOT = Path(__file__).resolve().parents[1]


def _quad_surface(c: float, l: float) -> float:
    dc = c - 100.0
    dl = l - 23.0
    return 18.0 - 0.15 * dc - 0.80 * dl + 0.004 * dc ** 2 + 0.09 * dl ** 2 + 0.01 * dc * dl


def test_fit_recovers_known_quadratic_surface():
    rows = [
        {"counters": c, "lanes": l, "total_wait": _quad_surface(c, l)}
        for c in (80, 90, 100, 110, 120)
        for l in (20, 22, 24, 26)
    ]
    surface = fit_response_surface(pd.DataFrame(rows))

    assert surface.n_obs == 20
    assert surface.r2 == pytest.approx(1.0, abs=1e-9)
    assert surface.adj_r2 == pytest.approx(1.0, abs=1e-9)
    assert surface.rmse == pytest.approx(0.0, abs=1e-9)
    assert surface.predict(110, 25) == pytest.approx(_quad_surface(110, 25), abs=1e-6)

    d_c, d_l = surface.marginal_effects(110, 25)
    assert d_c == pytest.approx(-0.05, abs=1e-6)
    assert d_l == pytest.approx(-0.34, abs=1e-6)


def test_fit_filters_dynamic_rows_by_default():
    rows = [
        {"counters": c, "lanes": l, "dynamic": False, "total_wait": _quad_surface(c, l)}
        for c in (90, 100, 110)
        for l in (21, 23, 25)
    ]
    rows.extend([
        {"counters": 90, "lanes": 23, "dynamic": True, "total_wait": 999.0},
        {"counters": 110, "lanes": 23, "dynamic": True, "total_wait": 999.0},
    ])
    df = pd.DataFrame(rows)

    static_surface = fit_response_surface(df, static_only=True)
    all_surface = fit_response_surface(df, static_only=False)

    assert static_surface.n_obs == 9
    assert static_surface.r2 == pytest.approx(1.0, abs=1e-9)
    assert all_surface.n_obs == 11


def test_fit_handles_two_level_factor_without_collinearity():
    rows = [
        {"counters": c, "lanes": l, "total_wait": 20.0 - 0.1 * (c - 100) - 0.5 * (l - 26) + 0.05 * (l - 26) ** 2}
        for c in (90, 110)
        for l in (22, 26, 30)
    ]
    surface = fit_response_surface(pd.DataFrame(rows))

    assert "Counters^2" not in surface.params
    assert "Security lanes^2" in surface.params
    assert surface.r2 == pytest.approx(1.0, abs=1e-9)


def test_fit_validation_errors():
    with pytest.raises(ValueError, match="Missing required columns"):
        fit_response_surface(pd.DataFrame({"counters": [90, 100], "lanes": [20, 22]}))

    with pytest.raises(ValueError, match="two distinct values"):
        fit_response_surface(pd.DataFrame({"counters": [90, 90, 90], "lanes": [20, 22, 24], "total_wait": [5, 4, 3]}))

    small = pd.DataFrame({
        "counters": [90, 100, 110, 90, 100, 110],
        "lanes": [20, 22, 24, 24, 20, 22],
        "total_wait": [10, 9, 8, 9, 10, 9],
    })
    with pytest.raises(ValueError, match="more observations"):
        fit_response_surface(small)


def test_fit_on_repo_staffing_candidates():
    csv_path = ROOT / "results" / "tables" / "staffing_candidates.csv"
    df = pd.read_csv(csv_path)
    surface = fit_response_surface(df)

    assert surface.n_obs == 16
    assert 0.80 < surface.r2 <= 1.0
    _, d_lanes = surface.marginal_effects(90, 22)
    assert d_lanes < 0
