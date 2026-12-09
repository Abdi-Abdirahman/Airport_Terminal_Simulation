"""Verification (FR-27/FR-28): is the code right? Analytical M/M/c checks, invariants, reproducibility, CRN."""
import math
from dataclasses import replace

import numpy as np
import pytest
import simpy

from airport_sim.config import load_config
from airport_sim.demand import build_passengers
from airport_sim.model import Stage, simulate
from airport_sim.schedule import expected_passengers, generate_synthetic_schedule


def _mmc(lam: float, mu: float, c: int, n: int, layout: str, seed: int = 1) -> float:
    """Simulate an M/M/c queue with the Stage class; return the mean waiting time."""
    rng = np.random.default_rng(seed)
    env = simpy.Environment()
    stage = Stage(env, "t", c, c, layout)
    arrivals = np.cumsum(rng.exponential(1 / lam, n))
    service = rng.exponential(1 / mu, n)
    waits = np.zeros(n)

    def cust(k):
        t0 = env.now
        i = yield stage.acquire()
        waits[k] = env.now - t0
        yield env.timeout(service[k])
        stage.release(i)

    def gen():
        for k in range(n):
            yield env.timeout(arrivals[k] - env.now)
            env.process(cust(k))

    env.process(gen())
    env.run()
    return float(waits[n // 10:].mean())  # drop the warm-up part


def erlang_c_wq(lam: float, mu: float, c: int) -> float:
    a = lam / mu
    rho = a / c
    s = sum(a ** k / math.factorial(k) for k in range(c))
    top = a ** c / (math.factorial(c) * (1 - rho))
    pw = top / (s + top)
    return pw / (c * mu - lam)


def test_mm1_matches_formula():
    lam, mu = 0.8, 1.0
    theory = lam / (mu * (mu - lam))           # Wq = rho / (mu - lambda) = 4.0
    sim = np.mean([_mmc(lam, mu, 1, 60_000, "shared", seed=s) for s in (1, 2, 3)])
    assert sim == pytest.approx(theory, rel=0.10)


@pytest.mark.parametrize("layout", ["shared"])
def test_mmc_matches_erlang_c(layout):
    lam, mu, c = 2.4, 1.0, 3                    # rho = 0.8
    theory = erlang_c_wq(lam, mu, c)
    sim = np.mean([_mmc(lam, mu, c, 60_000, layout, seed=s) for s in (1, 2, 3)])
    assert sim == pytest.approx(theory, rel=0.10)


def test_multiple_queues_are_not_better_than_shared():
    """Pooling theory: one shared queue waits less than separate queues with the same servers."""
    lam, mu, c = 2.4, 1.0, 3
    shared = _mmc(lam, mu, c, 40_000, "shared")
    multi = _mmc(lam, mu, c, 40_000, "multiple")
    assert multi > shared


def test_deterministic_single_server_hand_calculation():
    """Customers arrive at t=0,1,2 and need 2 time units each; one server: waits are 0, 1, 2."""
    env = simpy.Environment()
    stage = Stage(env, "t", 1, 1, "shared")
    waits = []

    def cust(delay):
        yield env.timeout(delay)
        t0 = env.now
        i = yield stage.acquire()
        waits.append(env.now - t0)
        yield env.timeout(2)
        stage.release(i)

    for d in (0, 1, 2):
        env.process(cust(d))
    env.run()
    assert waits == [0, 1, 2]


@pytest.fixture(scope="module")
def small_inputs():
    cfg = replace(load_config(), checkin_counters=40, security_lanes=10)
    sched = generate_synthetic_schedule(n_flights=40, seed=5)
    return cfg, sched


def test_passenger_count_matches_schedule(small_inputs):
    cfg, sched = small_inputs
    assert simulate(cfg, sched, 1).kpis["pax"] == expected_passengers(sched)


def test_invariants(small_inputs):
    cfg, sched = small_inputs
    r = simulate(cfg, sched, 2)
    k = r.kpis
    assert k["checkin_wait_mean"] >= 0 and k["security_wait_mean"] >= 0
    assert 0 <= k["checkin_util"] <= 100.5 and 0 <= k["security_util"] <= 100.5
    assert k["max_system_time"] >= k["p95_system_time"] >= 0
    assert (r.queue_checkin >= 0).all() and (r.queue_security >= 0).all()
    assert k["counter_hours"] == cfg.checkin_counters * cfg.window_hours


def test_capacity_never_exceeded():
    env = simpy.Environment()
    stage = Stage(env, "t", 3, 3, "multiple")

    def cust():
        i = yield stage.acquire()
        yield env.timeout(1)
        stage.release(i)

    for _ in range(50):
        env.process(cust())
    env.run()
    assert stage.max_busy <= 3


def test_same_seed_same_result(small_inputs):
    cfg, sched = small_inputs
    a, b = simulate(cfg, sched, 7).kpis, simulate(cfg, sched, 7).kpis
    assert a == b
    assert simulate(cfg, sched, 8).kpis != a


def test_common_random_numbers_across_scenarios(small_inputs):
    """Scenarios that differ only in resources must see exactly the same passengers (FR-25, FR-37)."""
    cfg, sched = small_inputs
    p1 = build_passengers(cfg, sched, 3)
    p2 = build_passengers(replace(cfg, checkin_counters=99, security_lanes=33), sched, 3)
    for name in ("arrival", "svc_checkin", "svc_security", "uses_counter"):
        assert np.array_equal(getattr(p1, name), getattr(p2, name))


def test_more_servers_never_hurt_much(small_inputs):
    cfg, sched = small_inputs
    tight = simulate(replace(cfg, security_lanes=6), sched, 4).kpis["security_wait_mean"]
    roomy = simulate(replace(cfg, security_lanes=14), sched, 4).kpis["security_wait_mean"]
    assert roomy <= tight


def test_dynamic_lanes_open_and_cost_more_hours(small_inputs):
    cfg, sched = small_inputs
    tight = replace(cfg, security_lanes=6, standby_lanes=4, dynamic=replace(cfg.dynamic, enabled=True, open_above=20, close_below=5))
    static = replace(tight, dynamic=replace(tight.dynamic, enabled=False))
    dyn, sta = simulate(tight, sched, 4), simulate(static, sched, 4)
    assert dyn.lane_open_events, "a standby lane should have been opened"
    assert dyn.kpis["lane_hours"] > sta.kpis["lane_hours"]
    assert dyn.kpis["security_wait_mean"] < sta.kpis["security_wait_mean"]
