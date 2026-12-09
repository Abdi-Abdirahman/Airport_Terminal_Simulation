"""Typed configuration loaded from YAML (FR-24: no hard-coded model parameters)."""
from __future__ import annotations

import copy
from dataclasses import asdict, dataclass, field, replace
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parents[2]
CONFIG_DIR = ROOT / "config"
CACHE_DIR = ROOT / "results" / "cache"


def hhmm_to_min(text: str) -> int:
    """'04:00' -> 240 (minutes since midnight). '24:00' -> 1440."""
    h, m = str(text).strip().split(":")
    return int(h) * 60 + int(m)


def min_to_hhmm(minutes: float) -> str:
    minutes = int(round(minutes))
    return f"{minutes // 60:02d}:{minutes % 60:02d}"


@dataclass(frozen=True)
class DynamicLanes:
    enabled: bool = False
    open_above: int = 30
    close_below: int = 8
    mobilization_lag_min: float = 5.0
    check_interval_min: float = 1.0


@dataclass(frozen=True)
class TerminalConfig:
    start_min: int = 240
    end_min: int = 1440
    checkin_counters: int = 80
    security_lanes: int = 22
    standby_lanes: int = 4
    queue_layout: str = "multiple"
    dynamic: DynamicLanes = field(default_factory=DynamicLanes)
    demand_multiplier: float = 1.0
    counter_share: float = 0.62
    lead_a: float = 3.2
    lead_b: float = 4.1
    lead_low: float = 15.0
    lead_high: float = 210.0
    intl_shift_min: float = 25.0
    checkin_mu: float = 0.801
    checkin_sigma: float = 0.48
    security_mu: float = -0.887
    security_sigma: float = 0.42
    walk1: tuple[float, float, float] = (1.0, 2.0, 4.0)
    walk2: tuple[float, float, float] = (3.0, 6.0, 10.0)
    boarding_close_min: float = 15.0
    wait_target_min: float = 10.0
    total_wait_target_min: float = 12.0
    seed: int = 42091
    replications: int = 30
    quick_replications: int = 5
    grid_replications: int = 5
    schedule_file: str = "data/raw/baseline_terminal_day.csv"

    @property
    def window_hours(self) -> float:
        return (self.end_min - self.start_min) / 60.0

    @property
    def max_security_lanes(self) -> int:
        return self.security_lanes + (self.standby_lanes if self.dynamic.enabled else 0)

    def describe(self) -> str:
        dyn = " + dynamic" if self.dynamic.enabled else ""
        return f"{self.checkin_counters} counters / {self.security_lanes} lanes{dyn} ({self.queue_layout} queues)"

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def config_from_dict(raw: dict[str, Any]) -> TerminalConfig:
    win, res = raw["operating_window"], raw["resources"]
    dyn, pax = raw.get("dynamic_lanes", {}), raw["passengers"]
    lead, svc = pax["lead_time"], raw["service_times"]
    run, sla = raw["run"], raw["sla"]
    return TerminalConfig(
        start_min=hhmm_to_min(win["start"]),
        end_min=hhmm_to_min(win["end"]),
        checkin_counters=int(res["checkin_counters"]),
        security_lanes=int(res["security_lanes"]),
        standby_lanes=int(res.get("standby_lanes", 0)),
        queue_layout=raw.get("queue_layout", "multiple"),
        dynamic=DynamicLanes(**dyn),
        demand_multiplier=float(raw.get("demand_multiplier", 1.0)),
        counter_share=float(pax["counter_share"]),
        lead_a=float(lead["a"]), lead_b=float(lead["b"]),
        lead_low=float(lead["low"]), lead_high=float(lead["high"]),
        intl_shift_min=float(lead.get("international_shift_min", 0.0)),
        checkin_mu=float(svc["checkin"]["mu"]), checkin_sigma=float(svc["checkin"]["sigma"]),
        security_mu=float(svc["security"]["mu"]), security_sigma=float(svc["security"]["sigma"]),
        walk1=tuple(raw["walking"]["checkin_to_security"]),
        walk2=tuple(raw["walking"]["security_to_gate"]),
        boarding_close_min=float(raw.get("boarding_close_min", 15)),
        wait_target_min=float(sla["wait_target_min"]),
        total_wait_target_min=float(sla["total_wait_target_min"]),
        seed=int(run["seed"]), replications=int(run["replications"]),
        quick_replications=int(run.get("quick_replications", 5)),
        grid_replications=int(run.get("grid_replications", 5)),
        schedule_file=str(run["schedule_file"]),
    )


def load_raw_config(path: Path | None = None) -> dict[str, Any]:
    with open(path or CONFIG_DIR / "baseline.yaml", encoding="utf-8") as fh:
        return yaml.safe_load(fh)


def load_config(path: Path | None = None) -> TerminalConfig:
    return config_from_dict(load_raw_config(path))


def load_scenarios(path: Path | None = None) -> dict[str, Any]:
    with open(path or CONFIG_DIR / "scenarios.yaml", encoding="utf-8") as fh:
        return yaml.safe_load(fh)


def apply_scenario(base: TerminalConfig, spec: dict[str, Any]) -> TerminalConfig:
    """Return a new config = base + the scenario's changes."""
    changes: dict[str, Any] = {}
    if "counters_delta" in spec:
        changes["checkin_counters"] = base.checkin_counters + int(spec["counters_delta"])
    if "lanes_delta" in spec:
        changes["security_lanes"] = base.security_lanes + int(spec["lanes_delta"])
    if "queue_layout" in spec:
        changes["queue_layout"] = spec["queue_layout"]
    if "demand_multiplier" in spec:
        changes["demand_multiplier"] = float(spec["demand_multiplier"])
    if "dynamic" in spec:
        changes["dynamic"] = replace(base.dynamic, enabled=bool(spec["dynamic"]))
    return replace(base, **changes)


def scenario_configs(base: TerminalConfig, scenarios: dict[str, Any]) -> dict[str, tuple[str, TerminalConfig]]:
    out = {}
    for key, spec in scenarios["scenarios"].items():
        out[key] = (spec.get("label", key), apply_scenario(base, spec))
    return out


def clone(cfg: TerminalConfig) -> TerminalConfig:
    return copy.deepcopy(cfg)
