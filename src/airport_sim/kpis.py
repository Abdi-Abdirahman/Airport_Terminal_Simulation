"""Names, units and status rules for every KPI (single source of truth for tables and the dashboard)."""
from __future__ import annotations

# key -> (label, unit)
KPI_META: dict[str, tuple[str, str]] = {
    "checkin_wait_mean": ("Avg check-in wait", "min"),
    "security_wait_mean": ("Avg security wait", "min"),
    "total_wait_mean": ("Avg total wait", "min"),
    "checkin_wait_p95": ("P95 check-in wait", "min"),
    "security_wait_p95": ("P95 security wait", "min"),
    "max_system_time": ("Max system time", "min"),
    "p95_system_time": ("P95 system time", "min"),
    "checkin_util": ("Check-in utilization", "%"),
    "security_util": ("Security utilization", "%"),
    "checkin_queue_avg": ("Avg check-in queue", "pax"),
    "security_queue_avg": ("Avg security queue", "pax"),
    "peak_security_queue": ("Peak security queue", "pax"),
    "peak_checkin_queue": ("Peak check-in queue", "pax"),
    "counter_hours": ("Counter-hours", "h"),
    "lane_hours": ("Lane-hours", "h"),
    "missed": ("Missed departures", "pax"),
    "pax": ("Passengers", "pax"),
}


def label(key: str) -> str:
    return KPI_META.get(key, (key, ""))[0]


def unit(key: str) -> str:
    return KPI_META.get(key, ("", ""))[1]


def wait_status(value: float, target: float) -> tuple[str, str]:
    """(chip text, kind) for a waiting-time KPI against its target."""
    if value <= target:
        return "SLA OK", "success"
    if value <= 1.25 * target:
        return "Near SLA", "warning"
    return "Over SLA", "danger"


def util_status(value_pct: float) -> tuple[str, str]:
    if value_pct >= 90:
        return "Bottleneck", "danger"
    if value_pct >= 80:
        return "High load", "warning"
    return "Healthy", "success"
