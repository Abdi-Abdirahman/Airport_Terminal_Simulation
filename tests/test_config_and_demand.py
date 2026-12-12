"""Unit tests for configuration loading, passenger demand generation, and replication runner."""
from dataclasses import replace

import numpy as np
import pandas as pd

from airport_sim.config import (
    DynamicLanes,
    TerminalConfig,
    apply_scenario,
    clone,
    hhmm_to_min,
    load_config,
    load_scenarios,
    min_to_hhmm,
    scenario_configs,
)
from airport_sim.demand import build_passengers
from airport_sim.runner import config_fingerprint, load_result, run_replications, save_result
from airport_sim.schedule import generate_synthetic_schedule


def test_time_conversion_roundtrip():
    assert hhmm_to_min("04:00") == 240
    assert hhmm_to_min("24:00") == 1440
    assert min_to_hhmm(240) == "04:00"
    assert min_to_hhmm(245.4) == "04:05"


def test_terminal_config_properties_and_clone():
    cfg = TerminalConfig(
        start_min=240,
        end_min=1440,
        checkin_counters=50,
        security_lanes=12,
        standby_lanes=4,
        dynamic=DynamicLanes(enabled=False),
    )
    assert cfg.window_hours == 20.0
    assert cfg.max_security_lanes == 12
    assert cfg.describe() == "50 counters / 12 lanes (multiple queues)"

    dyn_cfg = replace(cfg, dynamic=DynamicLanes(enabled=True))
    assert dyn_cfg.max_security_lanes == 16
    assert "+ dynamic" in dyn_cfg.describe()

    copied = clone(cfg)
    assert copied == cfg
    assert copied is not cfg
    assert copied.to_dict()["checkin_counters"] == 50


def test_load_baseline_and_scenarios_from_yaml():
    base = load_config()
    scenarios = load_scenarios()
    mapped = scenario_configs(base, scenarios)

    assert base.checkin_counters == 110
    assert base.security_lanes == 26
    assert "baseline" in mapped
    assert "stress_25" in mapped

    _, stress = mapped["stress_25"]
    assert stress.demand_multiplier == 1.25
    assert base.demand_multiplier == 1.0


def test_apply_scenario_does_not_mutate_base():
    base = TerminalConfig(checkin_counters=80, security_lanes=20, queue_layout="multiple")
    updated = apply_scenario(
        base,
        {
            "counters_delta": 10,
            "lanes_delta": -2,
            "queue_layout": "shared",
            "demand_multiplier": 1.2,
            "dynamic": True,
        },
    )

    assert updated.checkin_counters == 90
    assert updated.security_lanes == 18
    assert updated.queue_layout == "shared"
    assert updated.demand_multiplier == 1.2
    assert updated.dynamic.enabled is True
    assert base.checkin_counters == 80
    assert base.dynamic.enabled is False


def test_build_passengers_respects_opening_window_and_multiplier():
    schedule = pd.DataFrame(
        {
            "flight_id": ["F-1", "F-2"],
            "departure_time": ["04:30", "12:00"],
            "aircraft_seats": [100, 150],
            "load_factor": [0.80, 0.80],
            "route_type": ["Domestic", "International"],
        }
    )
    cfg = TerminalConfig(start_min=240, end_min=1440, demand_multiplier=1.0)
    batch = build_passengers(cfg, schedule, seed=123)

    assert batch.n == 200
    assert np.all(np.diff(batch.arrival) >= 0)
    assert np.all(batch.arrival >= cfg.start_min)
    assert np.array_equal(batch.arrival, build_passengers(cfg, schedule, seed=123).arrival)

    scaled = build_passengers(replace(cfg, demand_multiplier=1.25), schedule, seed=123)
    assert scaled.n == 250


def test_build_passengers_international_shift_increases_lead_time():
    dom_sched = pd.DataFrame(
        {
            "flight_id": ["F-1"],
            "departure_time": ["18:00"],
            "aircraft_seats": [100],
            "load_factor": [1.0],
            "route_type": ["Domestic"],
        }
    )
    intl_sched = dom_sched.assign(route_type="International")
    cfg = TerminalConfig(start_min=0, intl_shift_min=25.0)

    dom_batch = build_passengers(cfg, dom_sched, seed=99)
    intl_batch = build_passengers(cfg, intl_sched, seed=99)

    assert intl_batch.lead.mean() > dom_batch.lead.mean()


def test_runner_fingerprint_callbacks_and_cache_roundtrip(tmp_path):
    cfg = replace(load_config(), checkin_counters=40, security_lanes=10)
    sched = generate_synthetic_schedule(n_flights=15, seed=7)

    fp1 = config_fingerprint(cfg, sched)
    fp2 = config_fingerprint(replace(cfg, checkin_counters=42), sched)
    assert len(fp1) == 12
    assert fp1 != fp2

    seen = []
    res = run_replications(
        cfg,
        sched,
        n_reps=2,
        key="unit_test_run",
        label="Unit Test",
        base_seed=10,
        on_rep=lambda i, total, rep: seen.append((i, total, rep.seed)),
    )

    assert res.n_reps == 2
    assert seen == [(1, 2, 10), (2, 2, 11)]
    assert res.hourly_checkin.shape[0] == 2

    save_result(res, tmp_path)
    loaded = load_result("unit_test_run", tmp_path)
    assert loaded is not None
    assert loaded.fingerprint == res.fingerprint
    assert loaded.kpis.equals(res.kpis)

    assert load_result("does_not_exist", tmp_path) is None
    (tmp_path / "scenario_corrupt.pkl").write_bytes(b"not a pickle")
    assert load_result("corrupt", tmp_path) is None
