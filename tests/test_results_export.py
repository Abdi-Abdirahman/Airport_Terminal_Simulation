import io

import pandas as pd

from airport_sim.exports import EXPORT_COLUMNS, results_summary


def test_results_summary_contains_available_metrics_and_csv_values():
    kpis = pd.DataFrame({
        "pax": [100, 120],
        "checkin_wait_mean": [5.0, 7.0],
        "security_util": [60.0, 80.0],
        "unrecognized_metric": [999, 999],
    })

    summary = results_summary(kpis, "Baseline", "baseline")

    assert list(summary.columns) == EXPORT_COLUMNS
    assert summary["Metric"].tolist() == ["Avg check-in wait", "Security utilization", "Passengers"]
    wait = summary.loc[summary["Metric"] == "Avg check-in wait"].iloc[0]
    assert wait["Scenario"] == "Baseline"
    assert wait["Scenario key"] == "baseline"
    assert wait["Mean"] == 6.0
    assert wait["Replications"] == 2
    csv_bytes = summary.to_csv(index=False).encode("utf-8-sig")
    restored = pd.read_csv(io.BytesIO(csv_bytes), encoding="utf-8-sig")
    assert restored.loc[0, "Mean"] == 6.0
    assert restored.loc[0, "95% CI lower"] < 6.0 < restored.loc[0, "95% CI upper"]


def test_results_summary_handles_empty_and_missing_values():
    empty = results_summary(pd.DataFrame(), "Empty", "empty")
    assert empty.empty
    assert list(empty.columns) == EXPORT_COLUMNS

    missing = results_summary(pd.DataFrame({"pax": [float("nan"), float("nan")]}), "Empty", "empty")
    assert missing.empty


def test_results_summary_supports_multiple_scenarios():
    baseline = results_summary(pd.DataFrame({"pax": [100, 110]}), "Baseline", "baseline")
    alternate = results_summary(pd.DataFrame({"pax": [120, 130]}), "Alternate", "alternate")

    assert baseline.iloc[0]["Mean"] == 105
    assert alternate.iloc[0]["Mean"] == 125
