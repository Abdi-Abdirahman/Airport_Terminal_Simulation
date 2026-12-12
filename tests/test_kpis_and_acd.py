"""Unit tests for KPI metadata/status helpers and Activity Cycle Diagram generation."""
from dataclasses import replace

from airport_sim.acd import ACTIVITIES, activity_info, build_acd_dot
from airport_sim.config import DynamicLanes, TerminalConfig
from airport_sim.kpis import KPI_META, label, unit, util_status, wait_status


def test_kpi_label_and_unit_lookup():
    assert "total_wait_mean" in KPI_META
    assert label("checkin_wait_mean") == "Avg check-in wait"
    assert unit("checkin_wait_mean") == "min"
    assert label("unknown_metric") == "unknown_metric"
    assert unit("unknown_metric") == ""


def test_wait_and_utilization_status_thresholds():
    assert wait_status(8.0, 10.0) == ("SLA OK", "success")
    assert wait_status(10.0, 10.0) == ("SLA OK", "success")
    assert wait_status(12.5, 10.0) == ("Near SLA", "warning")
    assert wait_status(12.6, 10.0) == ("Over SLA", "danger")

    assert util_status(79.9) == ("Healthy", "success")
    assert util_status(80.0) == ("High load", "warning")
    assert util_status(89.9) == ("High load", "warning")
    assert util_status(90.0) == ("Bottleneck", "danger")


def test_acd_activity_info_and_dot_output():
    cfg = TerminalConfig(
        checkin_counters=45,
        security_lanes=14,
        standby_lanes=3,
        dynamic=DynamicLanes(enabled=False),
    )
    info = activity_info(cfg)
    assert list(info.keys()) == ACTIVITIES
    for item in info.values():
        assert {"start", "duration", "end"} == set(item.keys())
        assert all(isinstance(v, str) and v for v in item.values())

    dot_static = build_acd_dot(cfg)
    assert dot_static.startswith("digraph ACD {")
    assert dot_static.endswith("}")
    assert "Counter idle\\nn = 45" in dot_static
    assert "Lane idle\\nn = 14" in dot_static
    assert "standby" not in dot_static

    dyn_cfg = replace(cfg, dynamic=DynamicLanes(enabled=True))
    dot_dyn = build_acd_dot(dyn_cfg, highlight="Screening")
    assert "(+3 standby)" in dot_dyn
    assert '"Screening" [shape=circle, style=filled, fillcolor="#1E3A8A", fontcolor="white"' in dot_dyn
